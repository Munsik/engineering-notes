"""Closed request sequence. No network access or node addresses in this module."""
from datetime import datetime, timezone
from hashlib import sha256
from pathlib import Path
import json

HERE = Path(__file__).resolve().parent
LAB = HERE.parent
FILES = ('PLAN.md', 'PLAN.ko.md', 'protocol.py', 'record.py', 'verify.py')
PINS = {
    'README.md': '97bc145a370c0dc0b11a28a23f7de7bd8ca2bb60561c0c95e4a618b0240c9bb3',
    'run.py': '0f6a4490e4296c8054fb59c006ebc6a21f2dc09bdc55ba7c5d706baf72b698fb',
    '../common.py': 'a5609649400bc83a04dfa5a6825e26d150616b5913f6cdec38a792ab15d55f9a',
    '../query-dsl/run.py': '8424446944d5b40984e8a25a667ff20a6cb033cd1ab081b828ec5c4e411bc629',
    '../console/03-esql-runtime-search-96.console': '1612a9cbd93ceebd90eb9096502f9b261d4405d6a448d3d4e03697b27c20b5d3',
    'rerun-local/PLAN.md': 'eb63ea5c2adc1e08c1dbeb3fee4cefb606673625dd3b977bec3a63c6418308f2',
    'rerun-local/run.py': '83510d20ed87ae47805a5e664c1960209e2f94e33242e61af622329c9a6fc603',
    'rerun-local/README.md': '2d19c3ff5fffd4c8afd9e1162627aa4bc0c9dade7091d5dcdf9d0191680c8e7a',
    'rerun-local/results/node1/environment.json': 'c74d579cf488b9ca9981053e5c39829d3de89b6d13c9acc28eb1c015a3fe83b2',
    'rerun-local/results/node1/round1.json': '0775f47c742fcf3d2e688bb078591e14c7c22f829f96d705a1e6e362da8a4478',
    'rerun-local/results/node1/round2.json': 'a133bf3733fa4499a8a9805b23b516088fe12989cf37efd10d2c2baf45dcbf9e',
    'rerun-local/results/node2/environment.json': '49b38f0a7f3f58a1b1a0d754b32c375270b17c000e58c10c7c7eaa50cacf6af5',
    'rerun-local/results/node2/round1.json': '3284809432a63ff7caabcde8f239e7c5e08955892ed645af9aa867411d582c1b',
    'rerun-local/results/node2/round2.json': 'd93a282b1050f27bd41dda246095aebb6ba683ede4d15275cd1c3f12e22793ca',
    'results/exp_a.json': '23c797f6996d8dda322fd10541a8dead47595c1540957d22249f15367cf991eb',
    'results/exp_b.json': '9d9d3f607151467f7b491750f2439107cef40a88e36025c4c9fe51b861b9420f',
    'results/exp_c.json': '85af0bc88b62f186a425039a1c2af6ab3ab604c999135a5791ed45a61c2364c1',
    'results/exp_d.json': '011e788be4cd715d9b31d155395e15011aa678961fd9b5d52e31c592b590b1ad',
    'results/exp_e.json': '3e0f078c9c13bf4ae23246ae7ee26719f703393cae1581df1583011f3296ff47',
    'results/exp_f.json': '25d4522891136e9e3b5f253d96c5c8c772a0fc19ecc906780c0ab27fb7f8ae35',
    'results/exp_g.json': '36fa81e56349f475de754b2d384473853ea41479137d64f4a91f2d71bdb52387',
    'results/exp_h.json': 'fceeccf9c7fcb58c83a79519208f7e20aff9d167499547c7974afb28959a3994'
}
VERSIONS = ('9.5.7', '9.6.0')
RUNS = (('9.5.7', 1), ('9.6.0', 1), ('9.6.0', 2), ('9.5.7', 2))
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


TEXT = 'esql154-text'
MATCH_ONLY = 'esql154-matchonly'
CORE = 'esql154-scope'
FILTER = 'esql154-filter'
FACTS = 'esql154-facts'
MIXED = 'esql154-mixed'
RUNTIME = 'esql154-runtime'
PLURAL = 'esql154-plural'
BEGIN = '2026-11-29T10:00:00.000Z'
END = '2026-11-29T14:00:00.000Z'
WINDOW = f'@timestamp >= TO_DATETIME("{BEGIN}") AND @timestamp < TO_DATETIME("{END}")'
ERR = WINDOW + ' AND log.level == "ERROR"'
KW = {'type': 'keyword'}
TXT = {'type': 'text'}
ONLY = {'type': 'match_only_text'}


def sql(tag, query, *, profile=False):
    payload = {'query': query}
    if profile:
        payload['profile'] = True
    return tag, 'POST', '/_query?allow_partial_results=false', payload


def members(tag, idx, clauses):
    return sql(tag, f'FROM {idx} METADATA _index, _id | {clauses} | KEEP _index, _id | LIMIT 200')


def scope():
    docs = [('A', {'service.name': 'payment', 'message': 'request handled'}),
            ('B', {'service.name': 'cart', 'message': 'payment failed'}),
            ('C', {'service.name': 'payment', 'message': 'payment failed'})]
    yield from dataset('scope', CORE, {'service.name': KW, 'message': TXT}, docs)
    msg = 'WHERE MATCH(message, "payment")'
    svc = 'WHERE service.name == "payment"'
    combined = 'EVAL m = TO_TEXT(CONCAT(message, " ", service.name)) | WHERE MATCH(m, "payment")'
    cases = [('message', msg), ('replace', svc), ('restore', msg), ('add', svc+' | '+msg),
             ('reset', msg), ('combined', combined), ('prefilter', svc+' | '+combined),
             ('unfiltered', combined)]
    for key, clauses in cases:
        yield members('scope.'+key, CORE, clauses)
        yield sql('count.'+key, f'FROM {CORE} | {clauses} | STATS n = COUNT(*)')


def strings():
    data = [('a', 'connection pool exhausted', 'host-00007'),
            ('b', 'exhausted pool', 'host-00008'),
            ('c', 'POOL exhausted now', 'host-00009'),
            ('d', 'pool almost exhausted', 'host-00010'),
            ('e', 'pool healthy', 'host-00011'),
            ('f', 'request handled', 'host-00012')]
    docs = [(i, {'message': m, 'host.name': h}) for i,m,h in data]
    for label, idx, fields in [('text', TEXT, None), ('only', MATCH_ONLY, {'message': ONLY})]:
        yield from dataset(label, idx, fields, docs)
        for key, expr in [('like', 'message LIKE "*pool exhausted*"'),
                          ('and','MATCH(message, "pool exhausted", {"operator":"AND"})'),
                          ('phrase','MATCH_PHRASE(message, "pool exhausted")'),
                          ('restore','message LIKE "*pool exhausted*"')]:
            yield members('a.'+label+'.'+key, idx, 'WHERE '+expr)
        # Identical search term and output order. Only the score metadata changes.
        yield members('f.'+label+'.plain', idx, 'WHERE MATCH(message,"pool")')
        yield sql('f.'+label+'.score',f'FROM {idx} METADATA _index, _id, _score '
                  '| WHERE MATCH(message, "pool") | KEEP _index, _id, _score | LIMIT 200')
        yield members('f.'+label+'.eval', idx, 'EVAL x = 1 | WHERE MATCH(message, "pool")')
    for key, expr in [('partial','message == "pool exhausted"'),
                      ('full','message == "connection pool exhausted"'),
                      ('upper','host.name == "HOST-00007"'),
                      ('lower','host.name == "host-00007"')]:
        yield members('f.'+key, TEXT, 'WHERE '+expr)
    yield sql('f.after_stats',f'FROM {MATCH_ONLY} | STATS c = COUNT(*) BY message '
              '| WHERE MATCH(message,"pool") | LIMIT 1')


def filters():
    fields = {'service.name': KW, 'log.level': KW, 'host.ip': {'type':'ip'},
              'http.response.status_code': {'type':'long'}}
    docs = [(i, {'service.name':s, 'log.level':level, 'host.ip':'10.0.0.'+str(ip),
                 'http.response.status_code':status})
            for i,s,level,ip,status in [('a','payment','ERROR',0,500),
                ('b','Payment','INFO',127,499), ('c','payroll','WARN',128,503),
                ('d','cart','ERROR',255,200), ('e','payment','INFO',130,201)]]
    yield from dataset('filter', FILTER, fields, docs)
    tests = [('raw','WHERE service.name == "payment"'),
             ('level','WHERE log.level IN ("ERROR","WARN")'),
             ('range','WHERE http.response.status_code >= 500'),
             ('cidr','WHERE CIDR_MATCH(host.ip,"10.0.0.0/25")'),
             ('prefix','WHERE service.name LIKE "pay*"'),
             ('lower','WHERE TO_LOWER(service.name) == "payment"'),
             ('concat','EVAL s = CONCAT(service.name,"") | WHERE s == "payment"'),
             ('restore','WHERE service.name == "payment"')]
    for key, expr in tests:
        yield members('b.ids.'+key, FILTER, expr)
        q = f'FROM {FILTER} | {expr} | STATS n = COUNT(*)'
        yield sql('b.count.'+key, q)
        yield sql('b.profile.'+key, q, profile=True)


def fixture():
    # Three documents each for h03 and h04 make a tie spanning the tenth place.
    rows = []
    for host, num in enumerate((1,2,3,3,4,5,6,7,8,9,10,11,12),1):
        for j in range(num):
            when = BEGIN if (host,j)==(3,0) else f'2026-11-29T10:00:00.{len(rows)+1:03d}Z'
            key = f'h{host:02d}-{j:02d}'
            rows.append((key, {'@timestamp':when, 'row_key':key, 'host.name':key[:3],
                        'service.name':'payment' if host%2 else 'cart',
                        'log.level':'ERROR','message':'payment failed'}))
    extras = [('p','payment','WARN','2026-11-29T13:59:59.999Z'),
              ('c','cart','WARN','2026-11-29T11:00:00.000Z'),
              ('i','auth','INFO','2026-11-29T12:00:00.000Z'),
              ('m','auth',None,'2026-11-29T13:00:00.000Z'),
              ('before','payment','ERROR','2026-11-29T09:59:59.999Z'),
              ('upper','payment','ERROR',END)]
    for key,svc,level,when in extras:
        doc={'@timestamp':when, 'row_key':key, 'host.name':'other',
             'service.name':svc, 'message':'other'}
        if level:
            doc['log.level']=level
        rows.append((key,doc))
    return rows


def windowed():
    fields = {'@timestamp': {'type':'date'}, 'row_key': KW, 'host.name': KW,
              'service.name': KW, 'log.level': KW, 'message': ONLY}
    yield from dataset('facts', FACTS, fields, fixture())
    src = 'FROM '+FACTS+' | WHERE '
    keep = ' | KEEP row_key, @timestamp, host.name, log.level'
    sort = ' | SORT @timestamp DESC, row_key ASC | LIMIT '
    for key, projected, limit in [('full','',10), ('four',keep,10),
                                  ('five',keep,5), ('restore',keep,10)]:
        yield sql('c.'+key, src+ERR+projected+sort+str(limit))
    yield members('d.ids', FACTS,'WHERE '+WINDOW)
    case = (' | EVAL is_err = CASE(log.level == "ERROR", 1, 0), '
            'is_warn = CASE(log.level == "WARN", 1, 0) '
            '| STATS total = COUNT(*), errors = SUM(is_err), warns = SUM(is_warn) BY service.name')
    agg = (' | STATS total = COUNT(*), errors = COUNT(*) WHERE log.level == "ERROR", '
           'warns = COUNT(*) WHERE log.level == "WARN" BY service.name')
    for key, expr in [('case',case), ('where',agg), ('restore',case)]:
        yield sql('d.'+key,src+WINDOW+expr+' | SORT service.name | LIMIT 50')
    terms = {'field':'host.name', 'size':10,'order':[{'_count':'desc'},{'_key':'asc'}]}
    for k, lo, hi in [('closed_open','gte','lt'),('drop_start','gt','lt'),
                      ('add_end','gte','lte'),('restore','gte','lt')]:
        cond = ERR.replace('>=','>') if lo=='gt' else ERR
        if hi=='lte':
            cond = cond.replace(' < ',' <= ')
        filters = [{'range':{'@timestamp':{lo:BEGIN,hi:END}}}, {'term':{'log.level':'ERROR'}}]
        body = {'size':200,'_source':False,'track_total_hits':True,
                'query':{'bool':{'filter':filters}}, 'aggs':{'by_host':{'terms':terms}}}
        yield 'e.dsl.'+k, 'POST', '/'+FACTS+'/_search?request_cache=false', body
        yield members('e.ids.'+k, FACTS, 'WHERE '+cond)
        yield sql('e.rank.'+k, src+cond+' | STATS c = COUNT(*) BY host.name '
                  '| SORT c DESC, host.name ASC | LIMIT 10')


def parsers():
    data = [('ok','GET /p completed status=200 duration=31ms user=uma'),
            ('fail','POST /cart completed status=503 duration=7ms user=jin'),
            ('bad','GET /p completed status=BAD duration=31ms user=uma'),
            ('other','no matching pattern')]
    docs = [(k,{'row_key':k,'message':m,'@timestamp':BEGIN,'service.name':'payment'}) for k,m in data]
    fields = {'row_key':KW,'message':ONLY,'@timestamp':{'type':'date'},'service.name':KW}
    yield from dataset('parse', MIXED, fields, docs)
    src = f'FROM {MIXED} | WHERE {WINDOW} AND service.name == "payment" | '
    dissect = 'DISSECT message "%{verb} %{path} completed status=%{st} duration=%{dur}ms user=%{u}"'
    grok = 'GROK message "%{WORD:verb} %{URIPATH:path} completed status=%{NUMBER:st} duration=%{NUMBER:dur}ms user=%{WORD:u}"'
    for key,expr in [('dissect',dissect),('grok',grok),('restore',dissect)]:
        yield sql('g.fields.'+key,src+expr+' | KEEP row_key, verb, path, st, dur, u | SORT row_key | LIMIT 20')
        yield sql('g.count.'+key,src+expr+' | WHERE st IS NOT NULL | STATS n = COUNT(*)')


def runtime(version):
    yield from dataset('runtime',RUNTIME,{'message':TXT,'svc':KW},
                       [('one',{'message':'connection pool exhausted','svc':'a'})])
    base = f'FROM {RUNTIME} | '
    m = 'CONCAT(message, " ", svc)'
    for key,expr in [('indexed','WHERE MATCH(message,"pool")'),
          ('keyword',f'EVAL m = {m} | WHERE MATCH(m,"pool")'),
          ('entire',f'EVAL m = {m} | WHERE MATCH(m,"connection pool exhausted a")'),
          ('text',f'EVAL m = TO_TEXT({m}) | WHERE MATCH(m,"pool")'),
          ('negative',f'EVAL m = TO_TEXT({m}) | WHERE MATCH(m,"absent")'),
          ('restore',f'EVAL m = {m} | WHERE MATCH(m,"pool")')]:
        yield sql('h.'+key,base+expr+' | STATS n = COUNT(*)')
    yield sql('h.after_stats',base+'STATS c = COUNT(*) BY message | WHERE MATCH(message,"pool")')
    yield sql('h.after_limit',base+'LIMIT 5 | WHERE MATCH(message,"pool") | STATS n = COUNT(*)')
    if version == '9.6.0':
        docs = [('one',{'title':'Pools','description':'available'})]
        yield from dataset('plural', PLURAL, {'title':TXT,'description':TXT},docs)
        for analyzer in ('standard','english'):
            yield 'i.tokens.'+analyzer,'POST','/'+PLURAL+'/_analyze',{'analyzer':analyzer,'text':'Pools'}
            for label,val in [('literal','"Pools"'),('field','CONCAT(title, " ", description)'),
                              ('same','CONCAT(title, "")')]:
                for term in ('pool','pools'):
                    expr = 'TO_TEXT('+val+', {"analyzer":"'+analyzer+'"})'
                    q = f'FROM {PLURAL} | EVAL s = {expr} | WHERE MATCH(s,"{term}") | STATS n = COUNT(*)'
                    yield sql(f'i.{label}.{analyzer}.{term}',q)


def protocol(version):
    check(version in VERSIONS, version)
    for k,path in META.items():
        yield 'start.'+k,'GET',path,None
    yield from scope()
    yield from strings()
    yield from filters()
    yield from windowed()
    yield from parsers()
    yield from runtime(version)
    for k,path in META.items():
        yield 'end.'+k,'GET',path,None


def status_for(tag, version):
    return 400 if tag in ('f.after_stats','h.after_stats','h.after_limit') else 200
