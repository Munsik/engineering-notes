"""Print a bounded synthetic Console exercise. Never connect or delete indices."""
import json
import re
import sys

if len(sys.argv)!=3 or not re.fullmatch(r'notes-test-[a-z0-9]{8,20}',sys.argv[1]):
    raise SystemExit('python3 requests.py notes-test-XXXXXXXX stage (see README)')
prefix, stage = sys.argv[1:]
name = lambda tag: prefix+'-'+tag
tests = ['warm1','warm3','a1','a3','b3','b1','c3','c1','d1','d3']
def show(request, *objects):
    print(request)
    for o in objects:
        print(json.dumps(o,separators=(',',':')))
    print()

def create(tag,n):
    show('PUT '+name(tag),dict(settings={'number_of_shards':n,'number_of_replicas':0,
        'refresh_interval':'-1','index.routing.allocation.total_shards_per_node':1,
        'index.routing.allocation.include._tier_preference':'data_hot'},
        mappings={'dynamic':'strict','properties':{'v':{'type':'integer'},'group':{'type':'keyword'}}}))

def bulk(tag,start,n):
    print('POST '+name(tag)+'/_bulk?filter_path=errors,took,ingest_took,items.*.error')
    for i in range(start,start+n):
        print('{"create":{}}')
        print(json.dumps({'v':i,'group':'g'+str(i%100)},separators=(',',':')))
    print()

def verify(tag):
    show('GET '+name(tag)+'/_search?allow_partial_search_results=false&size=0&filter_path=_shards.failed,aggregations',
         {'aggs':{'v':{'stats':{'field':'v'}}}})

def reads(tag):
    print('POST '+name(tag)+'/_msearch?max_concurrent_searches=4&filter_path=took,responses.took,responses.status,responses._shards.failed,responses.hits.total.value,responses.error')
    for i in range(48):
        print('{"request_cache":false}')
        print(json.dumps(dict(size=0,track_total_hits=True,query={'range':{'v':{'gte':100*i}}},
            aggs={'by_group':{'terms':{'field':'group','size':100},'aggs':{'mean':{'avg':{'field':'v'}}}}})))
    print()

def set_replicas(tag,n):
    show('PUT '+name(tag)+'/_settings',{'index':{'number_of_replicas':n}})
def stats():
    show('GET '+name('*')+'/_stats/bulk,indexing?filter_path=indices.*.primaries.bulk,indices.*.primaries.indexing.index_total,indices.*.primaries.indexing.index_failed')

if stage=='preflight':
    show('GET _cat/nodes?h=node.role,cpu,heap.percent,version')
    show('GET _cat/indices/'+name('*')+'?h=index')
elif stage=='create':
    create('input',3)
    for tag in tests: create(tag,int(tag[-1]))
    show('GET _cluster/health/'+name('*')+'?wait_for_status=green&timeout=30s')
elif stage=='input':
    for start in range(0,20000,2000): bulk('input',start,2000)
    show('POST '+name('input')+'/_refresh')
    verify('input')
elif stage in ('warm','write'):
    for t in tests[:2] if stage=='warm' else tests[2:]:
        show('POST _reindex?slices=3&refresh=false&filter_path=took,timed_out,total,created,updated,batches,version_conflicts,retries,failures',
             {'source':{'index':name('input'),'size':500},'dest':{'index':name(t),'op_type':'create'}})
    if stage=='write':
        show('POST '+name('*')+'/_refresh')
        for t in tests[2:]: verify(t)
elif stage in ('copies1','copies2','prime1','prime2','read1','read2'):
    single,rep = ('a1','d1') if stage[-1]=='1' else ('d1','a1')
    if stage.startswith('copies'):
        if stage=='copies2': set_replicas(single,0)
        set_replicas(rep,2)
        show('GET _cluster/health/'+name(rep)+'?wait_for_status=green&timeout=30s')
    elif stage.startswith('prime'):
        reads(single)
        reads(rep)
    else:
        for r in (0,1,1,0,1,0,0,1): reads([single,rep][r])
elif stage=='baseline':
    set_replicas('a1',0)
    for t in tests[:2]: bulk(t,20000,5000)
    stats()
elif stage in ('direct1','direct2'):
    for t in tests[2:6] if stage=='direct1' else tests[6:]: bulk(t,20000,5000)
    if stage=='direct2':
        stats()
        show('POST '+','.join(map(name,tests))+'/_refresh')
        for t in tests[2:]: verify(t)
else:
    raise SystemExit('Unknown stage')
show('GET _cluster/health?filter_path=status,unassigned_shards,relocating_shards,initializing_shards')
show('GET _cat/shards/'+name('*')+'?h=index,shard,prirep,state,docs,node,search.query_total')
