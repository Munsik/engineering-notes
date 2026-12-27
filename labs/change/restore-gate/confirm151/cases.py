"""Fixed inputs for two independent, same-version rehearsals per image."""
from hashlib import sha256
from pathlib import Path

HERE = Path(__file__).resolve().parent
VERSIONS = ('9.5.5', '9.6.0')
CPU, MEMORY, HEAP = 1, 2160, 768
ORDER, STREAM, COPY = 'orders151', 'events151-orders', 'recovered151'
REPO = '_snapshot/fixture151/'
SETTINGS = {'number_of_shards': 1, 'number_of_replicas': 0}
BASE = {'seq': 1, 'status': 'paid'}
JOURNAL = [('A', {'seq': 2, 'status': 'cancelled'}), ('B', {'seq': 1, 'status': 'paid'})]
ANALYSIS = [('letters', 'notes-96-simplepattern', 'ab|ac', 'abac xx ab', 'abac'),
            ('dates', 'notes-96-dates', '[0-9]{2}/[0-9]{2}/[0-9]{4}|[0-9]{4}-[0-9]{2}-[0-9]{2}',
             'on 12/14/2026 and 2026-12-14', 'on 12/14/2026 and 2026-12-14')]
POLL_LIMIT = 90


def manifest():
    return {name: sha256((HERE/name).read_bytes()).hexdigest()
            for name in ('cases.py', 'run.py', 'verify.py', 'PLAN.md', 'PLAN.ko.md')}


def image(version):
    if version not in VERSIONS:
        raise ValueError(version)
    return 'docker.elastic.co/elasticsearch/elasticsearch:' + version


def calls(version):
    image(version)
    yield 'root', 'GET', '', None
    yield 'license', 'GET', '_license?filter_path=license.type,license.status', None
    yield 'node', 'GET', ('_nodes/_local/os,jvm,settings?filter_path=nodes.*.os.allocated_processors,'
                           'nodes.*.os.arch,nodes.*.jvm.version,nodes.*.jvm.mem.heap_max_in_bytes,'
                           'nodes.*.settings.xpack.security.enabled,nodes.*.settings.xpack.ml.enabled'), None
    yield 'deprecations', 'GET', '_migration/deprecations', None
    yield 'repository', 'PUT', REPO[:-1], {'type': 'fs', 'settings': {'location': 'local'}}
    yield 'order-index', 'PUT', ORDER, {'settings': SETTINGS, 'mappings': {'properties': {
        'status': {'type': 'keyword'}, 'seq': {'type': 'integer'}}}}
    yield 'order-a', 'PUT', ORDER+'/_doc/A?refresh=true', BASE
    yield 'template', 'PUT', '_index_template/events151', {
        'index_patterns': ['events151-*'], 'data_stream': {}, 'template': {'settings': SETTINGS}}
    yield 'stream', 'PUT', '_data_stream/'+STREAM, None
    yield 'event', 'PUT', STREAM+'/_create/receipt?refresh=true', {
        '@timestamp': '2026-12-01T00:00:00Z', 'order': 'A'}
    yield 'inventory', 'GET', '_data_stream/'+STREAM, None
    for snap, members in [('short', ORDER), ('full', ORDER+','+STREAM)]:
        yield 'accept-'+snap, 'PUT', REPO+snap+'?wait_for_completion=false', {
            'indices': members, 'include_global_state': False, 'feature_states': ['none']}
        yield 'poll-'+snap, 'GET', REPO+snap, None
    yield 'restore', 'POST', REPO+'full/_restore?wait_for_completion=true', {
        'indices': ORDER, 'include_global_state': False, 'feature_states': ['none'],
        'include_aliases': False, 'rename_pattern': '^orders151$', 'rename_replacement': COPY}
    yield 'health', 'GET', '_cluster/health/'+COPY+'?wait_for_status=green&timeout=40s', None
    for phase in ('restored', 'partial', 'replayed'):
        if phase != 'restored':
            key, body = JOURNAL[1 if phase == 'partial' else 0]
            yield 'write-'+key, 'PUT', COPY+'/_doc/'+key+'?refresh=true', body
        for kind, query in [('all', {'match_all': {}}), ('paid', {'term': {'status': 'paid'}})]:
            yield phase+'-'+kind, 'POST', COPY+'/_search', {
                'size': 5, 'track_total_hits': True, 'query': query}
    yield 'pattern-control', 'POST', '_analyze', {
        'tokenizer': {'type': 'simple_pattern', 'pattern': '[a-z]+'}, 'text': 'abac xx ab'}
    for key, index, pattern, text, indexed in ANALYSIS:
        tok = {'type': 'simple_pattern', 'pattern': pattern}
        yield 'pattern-'+key, 'POST', '_analyze', {'tokenizer': tok, 'text': text}
        if version == '9.6.0':
            yield 'pattern-'+key+'-create', 'PUT', index, {
                'settings': {'number_of_replicas': 0, 'analysis': {
                    'tokenizer': {'t1': tok}, 'analyzer': {'a1': {'type': 'custom', 'tokenizer': 't1'}}}},
                'mappings': {'properties': {'m': {'type': 'text', 'analyzer': 'a1'}}}}
            yield 'pattern-'+key+'-index', 'POST', index+'/_analyze', {'analyzer': 'a1', 'text': indexed}
            yield 'pattern-'+key+'-health', 'GET', '_cluster/health/'+index+'?wait_for_status=green&timeout=15s', None
