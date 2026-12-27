"""Immutable inputs and closed request sequence for the local confirmation."""
from datetime import datetime, timezone
from hashlib import sha256
from pathlib import Path
import copy
import json

HERE = Path(__file__).resolve().parent
LAB = HERE.parent
FILES = ('PLAN.md', 'PLAN.ko.md', 'protocol.py', 'record.py', 'verify.py')
PINS = {
    'run.py': 'a57cd6a2d74f268a1f1fffcd0bc6c92143999726618d158a1f9be48ed0a56ebf',
    'remediate.console': '4e05a595633de22c6e890bd71111c98665ee5ee953214d219ca7a395abb8e7ff',
    'results/remediation.json': '5c218b7c39a28eac9bed5d9f13b06b04762be5686aeeabbd2bfd9fbc2562ddcf',
    '../../replay/failure.py': '435dd34827ef510eb362b93f1bd8b75889a31381e1edfbe21cb61fb4db06e37b',
    '../../replay/results/failure1.json': '70f4930bec137665d4c3a17ed900f49f901c413832d2b73abd38fe50f09fde96',
    '../../replay/results/failure2.json': '70f4930bec137665d4c3a17ed900f49f901c413832d2b73abd38fe50f09fde96',
}
VERSIONS = ('9.5.5', '9.6.0')
RUNS = [(v, n) for n in (1, 2) for v in VERSIONS]
DS = 'logs-lab.remedy-default'
ALT = 'logs-lab.remedy-confirm'
D = '/' + DS
F = D + '::failures'
A = '/' + ALT
DEFAULT = '/_ingest/pipeline/lab-remedy-default'
RESTORE = '/_ingest/pipeline/lab-remedy-restore'
CLONE = '/_ingest/pipeline/lab-remedy-confirm'
ALT_WRITE = A + '/_bulk?pipeline=lab-remedy-confirm&refresh=true&list_executed_pipelines=true'
META = {
    'version': '/?filter_path=cluster_name,cluster_uuid,version.number,version.build_hash,version.build_type',
    'license': '/_license?filter_path=license.status,license.type',
    'nodes': '/_nodes?filter_path=_nodes,nodes.*.version,nodes.*.settings.xpack.security.enabled,nodes.*.jvm.mem.heap_max_in_bytes,nodes.*.os.allocated_processors',
    'disk': '/_nodes/stats/fs?filter_path=_nodes,nodes.*.fs.total.total_in_bytes,nodes.*.fs.total.available_in_bytes',
    'health': '/_cluster/health?wait_for_status=yellow&timeout=30s&filter_path=cluster_name,status,timed_out,number_of_nodes',
}
ORIGINAL = [
    ('empty', 'DELETE', '/_data_stream' + D),
    ('default', 'PUT', DEFAULT),
    ('template', 'PUT', '/_index_template/lab-remedy'),
    ('bulk', 'POST', D + '/_bulk?refresh=true'),
    ('refresh', 'POST', F + '/_refresh'),
    ('aggregates', 'POST', F + '/_search'),
    ('rollover', 'POST', F + '/_rollover'),
    ('repair', 'PUT', DEFAULT),
    ('restore', 'PUT', RESTORE),
    ('simulate', 'POST', '/_ingest/_simulate?pipeline=lab-remedy-restore'),
    ('reindex', 'POST', '/_reindex?refresh=true'),
    ('refreshed', 'POST', F + '/_refresh'),
    ('data_count', 'GET', D + '/_count'),
    ('history_count', 'GET', F + '/_count'),
    ('raw_count', 'GET', D + '/_count'),
    ('user_count', 'GET', D + '/_count'),
    ('mode', 'GET', D + '/_settings?filter_path=*.settings.index.mode'),
    ('cleanup', 'DELETE', '/_data_stream' + D),
]
SEARCH = {'size': 301, 'track_total_hits': True}
MSEARCH = D + '/_msearch?max_concurrent_searches=4'


def check(condition, detail):
    if not condition:
        raise ValueError(detail)


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def provenance(lab=LAB):
    for name, expected in PINS.items():
        check(digest(lab / name) == expected, ('historical input changed', name))
    return {'history': PINS, 'protocol': {p: digest(HERE / p) for p in FILES}}


def stamp():
    return datetime.now(timezone.utc).isoformat()


def save(path, obj):
    with path.open('x', encoding='utf-8') as f:
        json.dump(obj, f, ensure_ascii=False, indent=2, allow_nan=False)
        f.write('\n')


def inspect_environment(rows, version, cluster):
    info, lic = rows['version'], rows['license']['license']
    check(info['cluster_name'] == cluster and info['cluster_uuid'] not in ('', '_na_'), 'wrong cluster')
    check(info['version']['number'] == version and info['version']['build_type'] == 'docker', 'version')
    check(lic == {'status': 'active', 'type': 'trial'}, 'license')
    check(rows['health']['number_of_nodes'] == 1 and rows['health']['status'] in ('yellow', 'green')
          and not rows['health']['timed_out'], 'node not ready')
    for key in ('nodes', 'disk'):
        counts = rows[key]['_nodes']
        check(counts['total'] == counts['successful'] == 1 and counts['failed'] == 0, key)
    node, = rows['nodes']['nodes'].values()
    check(node['version'] == version and node['jvm']['mem']['heap_max_in_bytes'] == 1 << 30
          and node['os']['allocated_processors'] == 1, 'node')
    check(str(node['settings']['xpack']['security']['enabled']).lower() == 'false', 'node security')
    disk, = rows['disk']['nodes'].values()
    total = disk['fs']['total']['total_in_bytes']
    avail = disk['fs']['total']['available_in_bytes']
    check(total >= avail >= 1 << 30 and avail * 100 > total * 15, 'low disk')
    return info['cluster_uuid']


def names_query():
    tests = [('user.name', f'u{i}') for i in range(300)]
    tests += [('labels.response_raw', f'{i}kb') for i in range(3, 300, 10)]
    return ''.join('{}\n' + json.dumps({'query': {'match': {field: value}}, 'size': 2,
        '_source': False, 'track_total_hits': True}) + '\n' for field, value in tests)


def alternate(pipeline, failures):
    """Direct Bulk companion test. Never redirect a response into the original target."""
    clone = copy.deepcopy(pipeline)
    target = clone['processors'][-1]['reroute']
    check(target == {'destination': DS}, 'restore changed')
    target['destination'] = ALT
    lines = []
    for hit in sorted(failures, key=lambda h: h['_id']):
        src = copy.deepcopy(hit['_source'])
        check(src['document']['index'] == DS, 'unexpected source stream')
        src['document']['index'] = ALT
        lines.extend([json.dumps({'create': {'_id': hit['_id']}}), json.dumps(src)])
    check(len(lines) == 120, 'not exactly 60 failures')
    return clone, '\n'.join(lines) + '\n'
