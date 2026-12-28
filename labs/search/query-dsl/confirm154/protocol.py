"""Closed request sequence. No network access or node addresses in this module."""
from datetime import datetime, timezone
from hashlib import sha256
from pathlib import Path
import json

HERE = Path(__file__).resolve().parent
LAB = HERE.parent
FILES = ('PLAN.md', 'PLAN.ko.md', 'protocol.py', 'record.py', 'verify.py')
PINS = {
    'run.py': '8424446944d5b40984e8a25a667ff20a6cb033cd1ab081b828ec5c4e411bc629',
    '../common.py': 'a5609649400bc83a04dfa5a6825e26d150616b5913f6cdec38a792ab15d55f9a',
    'results/exp_a.json': '6076c1357083814a92ec498ca3039e50eaaf086068af4d8b53ca2e435ba8ad3d',
    'results/exp_b.json': '9be301bbac2f7495a39ffdaa5fa2962117fb6d1335bcc43d102f5d2f7f7391fa',
    'results/exp_c.json': '1201a30dc542d649590faf65ebc810f13713f10241e1dccf93f8af2c0075c32d',
    'results/exp_d.json': '5444f91b061efbac8dbba48fab5ad1ecf439b7469328226cd0483982f22e2072',
    'results/exp_e.json': '0d861d076d293a86b574a66fda319b2153e45e287379049d9d9fc1d28d5fd3ab',
    'results/exp_f.json': 'cc61bd57db96124534aa580ccb52828b788e50d326e5874d08bc770eb463e48d',
    'results/exp_g.json': '8774bd03e3eef31cb28a6a9e13a2f15911c52cd7a7d2e5dee7e4cadc81d1850e',
    'results/exp_i_ech-9.5.5.json': 'e6077095aadb255a5dad07e505eea285dd0cf4543824ef5b6f6888d169b9653b',
    'results/exp_j_numeric_id_ech-9.5.5.json': 'f500f33c835ee9809e5c24c1e4295ed49eb5cb8ae7558b9aac3fb924376f6c7f',
}
VERSIONS = ('9.5.7', '9.6.0')
RUNS = (('9.5.7', 1), ('9.6.0', 1), ('9.6.0', 2), ('9.5.7', 2))
D, BIG = 'dsl154-docs', 'dsl154-cache'
DYN, EXPL = 'dsl154-dynamic', 'dsl154-explicit'
BASE, ALT = 'dsl154-numbers', 'dsl154-terms'
APP = 'lab-app-logs-2026.11'
N = 16384
BATCH = 1024
REPEATS = 40
META = {
    'version': '/?filter_path=cluster_name,cluster_uuid,version.number,version.build_hash,version.build_type',
    'license': '/_license?filter_path=license.status,license.type',
    'nodes': '/_nodes?filter_path=_nodes,nodes.*.version,nodes.*.settings.xpack.security.enabled,nodes.*.jvm.mem.heap_max_in_bytes,nodes.*.os.allocated_processors',
    'disk': '/_nodes/stats/fs?filter_path=_nodes,nodes.*.fs.total.total_in_bytes,nodes.*.fs.total.available_in_bytes',
    'health': '/_cluster/health?wait_for_status=yellow&timeout=30s&filter_path=cluster_name,status,timed_out,number_of_nodes',
}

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
    check(lic == {'status': 'active', 'type': 'basic'}, 'license')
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


TEMPLATE = {
  "index_patterns": ["lab-app-logs-*"],
  "priority": 200,
  "template": {
    "settings": { "number_of_shards": 1 },
    "mappings": {
      "dynamic_templates": [
        { "strings_as_keyword": {
            "match_mapping_type": "string",
            "mapping": { "type": "keyword", "ignore_above": 1024 }
        } }
      ],
      "properties": {
        "@timestamp": { "type": "date" },
        "message":    { "type": "match_only_text" },
        "host":       { "properties": { "name": { "type": "keyword" }, "ip": { "type": "ip" } } },
        "order_id":   { "type": "keyword", "fields": { "num": { "type": "long" } } },
        "env":        { "type": "constant_keyword", "value": "prod" }
      }
    }
  }
}
SAMPLE = { "@timestamp": "2026-11-29T01:00:00Z", "message": "order failed: payment timeout", "host": { "name": "host-00001", "ip": "10.0.0.1" }, "order_id": "1000123", "user": "user0001" }
COMBINED = {
  "query": {
    "bool": {
      "filter": [
        { "term": { "host.ip": "10.0.0.0/24" } },
        { "range": { "order_id.num": { "gte": 1000000 } } },
        { "term": { "user": "user0001" } }
      ]
    }
  }
}

LOG = {'@timestamp': {'type': 'date'}, 'service.name': {'type': 'keyword'},
       'log.level': {'type': 'keyword'}, 'http.response.status_code': {'type': 'integer'},
       'labels.env': {'type': 'keyword'}}
PAY = {'term': {'service.name': 'payment'}}
SHOULD = [{'term': {'log.level': 'ERROR'}}, {'term': {'http.response.status_code': 503}}]
SMALL = [('a', 'payment', 'ERROR', 200, '09:15:29.999'),
         ('b', 'payment', 'INFO', 503, '09:15:30.000'),
         ('c', 'payment', 'INFO', 200, '10:15:30.000'),
         ('d', 'cart', 'ERROR', 503, '10:15:59.999'),
         ('e', 'payment', 'ERROR', 503, '09:14:59.999'),
         ('f', 'cart', 'INFO', 200, '10:16:00.000'),
         ('g', 'payment', 'WARN', 500, '09:15:00.000')]


def compact(obj):
    return json.dumps(obj, ensure_ascii=True, separators=(',', ':'), allow_nan=False)


def bulk(index, docs):
    lines = []
    for key, doc in docs:
        lines.extend([compact({'create': {'_id': key}}), compact(doc)])
    return '/' + index + '/_bulk?filter_path=errors,items.*.status,items.*.error', '\n'.join(lines) + '\n'


def dataset(name, index, fields, docs):
    path = '/' + index
    create = {'settings': {'number_of_shards': 1, 'number_of_replicas': 0, 'refresh_interval': '-1'}}
    if fields is not None:
        create['mappings'] = {'properties': fields}
    yield name + '.create', 'PUT', path, create
    yield name + '.bulk', 'POST', *bulk(index, docs)
    yield name + '.refresh', 'POST', path + '/_refresh', None
    yield name + '.mapping', 'GET', path + '/_mapping', None


def search(label, index, query):
    return label, 'POST', '/' + index + '/_search?request_cache=false', {
        'size': 12, 'track_total_hits': True, 'query': query}


def relevance():
    docs = [(i, {'service.name': svc, 'log.level': lv, 'http.response.status_code': code,
                 '@timestamp': '2026-11-29T' + clock + 'Z'}) for i, svc, lv, code, clock in SMALL]
    yield from dataset('small', D, LOG, docs)
    cases = {
        'alone': {'should': SHOULD},
        'negative': {'should': SHOULD, 'must_not': [{'term': {'service.name': 'cart'}}]},
        'service': {'filter': [PAY]},
        'added': {'filter': [PAY], 'should': SHOULD},
        'required': {'filter': [PAY], 'should': SHOULD, 'minimum_should_match': 1},
        'inside': {'filter': [PAY, {'bool': {'should': SHOULD}}]},
        'back': {'filter': [PAY], 'should': SHOULD},
    }
    for label, clauses in cases.items():
        q = {'bool': clauses}
        yield 'validate.' + label, 'POST', '/' + D + '/_validate/query?explain=true&all_shards=true', {'query': q}
        yield 'count.' + label, 'POST', '/' + D + '/_count', {'query': q}
        yield search('bool.' + label, D, q)
    t = '2026-11-29T'
    lo, hi = t + '09:15:30.000Z', t + '10:15:30.000Z'
    for label, left, right in [('exact', '', ''), ('start', '||/m', ''), ('both', '||/m', '||/m'),
                               ('end', '', '||/m'), ('again', '', '')]:
        yield search('clock.' + label, D, {'range': {'@timestamp': {'gte': lo + left, 'lte': hi + right}}})


def mapping():
    docs = [('x', {'host': {'name': 'host-00007', 'ip': '10.0.0.7'},
                   'message': 'connection pool exhausted', 'marker': 'a' * 256}),
            ('y', {'host': {'name': 'host-00008', 'ip': '10.0.1.8'},
                   'message': 'connection exhausted pool', 'marker': 'b' * 257})]
    by_name = {'host': {'properties': {'name': {'type': 'keyword'}}}}
    by_ip = {'host': TEMPLATE['template']['mappings']['properties']['host']}
    explicit = {**by_ip, 'message': {'type': 'match_only_text'}}
    tests = {'direct': {'term': {'host.name': 'host-00007'}},
             'sub': {'term': {'host.name.keyword': 'host-00007'}},
             'ip': {'term': {'host.ip': '10.0.0.0/24'}},
             'marker': {'exists': {'field': 'marker.keyword'}},
             'phrase': {'match_phrase': {'message': 'connection pool exhausted'}}}
    for name, ix, fields in [('dynamic', DYN, None), ('host', 'dsl154-host', by_name),
                             ('ip', 'dsl154-ip', by_ip), ('explicit', EXPL, explicit)]:
        yield from dataset(name, ix, fields, docs)
        yield name + '.tokens', 'POST', '/' + ix + '/_analyze', {'field': 'host.name', 'text': 'host-00007'}
        for case, condition in tests.items():
            yield search('field.' + name + '.' + case, ix, condition)
    yield 'app.template', 'PUT', '/_index_template/lab-app-logs', TEMPLATE
    yield 'app.sample', 'POST', '/' + APP + '/_doc?refresh=true', SAMPLE
    yield 'app.mapping', 'GET', '/' + APP + '/_mapping', None
    yield 'app.check', 'GET', '/' + APP + '/_search', COMBINED
    for case, field, op, target in [('cidr', 'host.ip', 'term', '10.0.1.0/24'),
                                     ('range', 'order_id.num', 'range', {'gte': 1000124}),
                                     ('term', 'user', 'term', 'user0002')]:
        q = json.loads(compact(COMBINED))
        q['query']['bool']['filter'][{'cidr': 0, 'range': 1, 'term': 2}[case]] = {op: {field: target}}
        yield 'app.' + case, 'GET', '/' + APP + '/_search', q
    yield 'app.again', 'GET', '/' + APP + '/_search', COMBINED


def identifiers(version):
    docs = [('lead', {'code': '0007', 'num': 7}), ('plain', {'code': '7', 'num': 7}),
            ('eight', {'code': '8', 'num': 8})]
    tests = {'term_text': {'term': {'code': '7'}}, 'term_num': {'term': {'num': 7}},
             'list_text': {'terms': {'code': ['0007', '8']}}, 'list_num': {'terms': {'num': [7, 8]}},
             'range': {'range': {'num': {'gte': 7, 'lt': 8}}}, 'again': {'term': {'code': '7'}}}
    for name, ix, flag in [('standard', BASE, {}), ('candidate', ALT, {'index_terms': True})]:
        fields = {'code': {'type': 'keyword'}, 'num': {'type': 'long', **flag}}
        steps = dataset(name, ix, fields, docs)
        yield next(steps)
        if version == '9.5.7' and flag:
            continue
        yield from steps
        for case, condition in tests.items():
            yield search('id.' + name + '.' + case, ix, condition)


def large_document(i):
    return str(i), {'service.name': 'payment' if i % 2 == 0 else 'cart',
                    'log.level': ('ERROR', 'WARN', 'INFO', 'INFO')[i // 2 % 4],
                    'http.response.status_code': 200 if i % 16 >= 8 else 503,
                    'labels.env': 'dev' if i % 4 == 3 else 'prod', '@timestamp': 1795910400000 + i}


def cache():
    path = '/' + BIG
    yield 'large.create', 'PUT', path, {'settings': {'number_of_shards': 1, 'number_of_replicas': 0,
        'refresh_interval': '-1'}, 'mappings': {'properties': LOG}}
    for start in range(0, N, BATCH):
        docs = (large_document(i) for i in range(start, start + BATCH))
        yield 'large.batch.' + str(start), 'POST', *bulk(BIG, docs)
    yield 'large.refresh', 'POST', path + '/_refresh', None
    yield 'large.merge', 'POST', path + '/_forcemerge?max_num_segments=1', None
    yield 'large.visible', 'POST', path + '/_refresh', None
    yield 'large.mapping', 'GET', path + '/_mapping', None
    stats = path + '/_stats/docs,segments,query_cache,request_cache?filter_path=_all.primaries,_shards'
    yield 'large.stats', 'GET', stats, None
    for label, setting in [('default', {}), ('exact', {'track_total_hits': True}),
                           ('disabled', {'track_total_hits': False}), ('back', {})]:
        body = {'query': {'bool': {'filter': [{'term': {'labels.env': 'prod'}}]}},
                'sort': [{'@timestamp': 'desc'}], 'size': 10, '_source': False, **setting}
        yield 'total.' + label, 'POST', path + '/_search?request_cache=false', body
    ts = {'terms': {'log.level': ['ERROR', 'WARN']}}
    rg = {'range': {'http.response.status_code': {'gte': 500}}}
    groups = [('term', [PAY]), ('terms', [ts]), ('range', [rg]), ('term_terms', [PAY, ts]),
              ('term_range', [PAY, rg]), ('terms_range', [ts, rg]), ('all', [PAY, ts, rg]),
              ('filter_all', [PAY, ts, rg]), ('filter_term', [PAY])]
    for name, conds in groups + [('rc_off', None), ('rc_on', None)]:
        label = 'cache.' + name
        yield label + '.clear', 'POST', path + '/_cache/clear?query=true&request=true', None
        yield label + '.before', 'GET', stats, None
        if conds is None:
            body = {'size': 0, 'track_total_hits': True, 'aggs': {'by_service': {'terms': {'field': 'service.name'}}}}
        else:
            key = 'filter' if name.startswith('filter') else 'must'
            body = {'size': 10, '_source': False, 'track_total_hits': True, 'query': {'bool': {key: conds}}}
        target = path + '/_search?request_cache=' + ('true' if name == 'rc_on' else 'false')
        for i in range(REPEATS if conds else 4):
            yield label + '.' + str(i), 'POST', target, body
        yield label + '.after', 'GET', stats, None


def protocol(version):
    check(version in VERSIONS, version)
    for k, path in META.items():
        yield 'start.' + k, 'GET', path, None
    yield from relevance()
    yield from mapping()
    yield from identifiers(version)
    yield from cache()
    for k, path in META.items():
        yield 'end.' + k, 'GET', path, None


def status_for(tag, version):
    if tag == 'candidate.create' and version == '9.5.7':
        return 400
    return 201 if tag == 'app.sample' else 200
