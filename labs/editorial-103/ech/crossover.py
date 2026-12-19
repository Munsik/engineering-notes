"""Print one phase of the ECH crossover for Kibana Console, without network access."""
import argparse
import json
import re


def show(line, body=None):
    print(line)
    if body is not None:
        print(json.dumps(body, separators=(',', ':')))
    print()


def run():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('prefix', help='Fresh notes-test- prefix with 8-20 lowercase letters or digits')
    parser.add_argument('stage', choices=['preflight', 'create', 'input1', 'input2',
                                         'input3', 'warm', 'first', 'second', 'verify', 'after'])
    parser.add_argument('--nodes', nargs=3, metavar=('A', 'B', 'C'), help='Hot node names for create')
    args = parser.parse_args()
    if not re.fullmatch(r'notes-test-[a-z0-9]{8,20}', args.prefix):
        parser.error('Use a fresh test prefix')
    if args.stage == 'create' and (not args.nodes or len(set(args.nodes)) != 3 or
            any(not re.fullmatch(r'[a-zA-Z0-9_.-]+', n) for n in args.nodes)):
        parser.error('Specify three distinct hot node names with --nodes')

    def index(t):
        return args.prefix + '-' + t

    def verify(t):
        show('GET '+index(t)+'/_search?size=0&allow_partial_search_results=false&filter_path='
             'timed_out,_shards.failed,aggregations.v', {'aggs': {'v': {'stats': {'field': 'v'}}}})

    warm = ['w1','w3']
    first = ['a1','a3','b3','b1','c1','c3']
    second = ['d3','d1','e1','e3','f3','f1']
    all_tags = ['src', *warm, *first, *second]
    nodes = 'GET _cat/nodes?h=name,node.role,cpu,heap.percent,version,disk.avail'
    health = 'GET _cluster/health?filter_path=status,initializing_shards,relocating_shards,unassigned_shards,number_of_pending_tasks'
    shards = 'GET _cat/shards/'+index('*')+'?h=index,shard,prirep,state,docs,node'
    stage = args.stage
    if stage in ('preflight', 'after'):
        if stage == 'preflight':
            show(nodes)
        show('GET _cat/indices/'+index('*')+'?h=index')
    elif stage == 'create':
        for t in all_tags:
            single = t.endswith('1')
            settings = {'number_of_shards':1 if single else 3, 'number_of_replicas':0,
                        'refresh_interval':'-1', 'index.routing.allocation.total_shards_per_node':1,
                        'index.routing.allocation.include._tier_preference':'data_hot'}
            if single:
                pos = {'w':1,'a':0,'b':1,'c':2,'d':0,'e':1,'f':2}[t[0]]
                settings['index.routing.allocation.require._name'] = args.nodes[pos]
            show('PUT '+index(t), {'settings':settings, 'mappings':{'dynamic':'strict',
                 'properties':{'v':{'type':'integer'},'group':{'type':'keyword'}}}})
        show('GET _cluster/health/'+index('*')+'?wait_for_status=green&timeout=30s&filter_path=status,timed_out,active_primary_shards')
        show(shards)
    elif stage.startswith('input'):
        lo,hi = {'input1':(0,20000),'input2':(20000,60000),'input3':(60000,100000)}[stage]
        for start in range(lo,hi,2500):
            print('POST '+index('src')+'/_bulk?filter_path=took,errors,items.*.error')
            for v in range(start, start+2500):
                print('{"create":{}}')
                print(json.dumps({'v':v,'group':'g'+str(v%100)}, separators=(',',':')))
            print()
        if stage=='input3':
            show(health)
            show('POST '+index('src')+'/_refresh')
            verify('src')
            show(shards)
    elif stage in ('warm','first','second'):
        for t in {'warm':warm,'first':first,'second':second}[stage]:
            show('POST _reindex?slices=3&refresh=false&filter_path=took,timed_out,total,created,updated,batches,version_conflicts,retries,failures',
                 {'source':{'index':index('src'),'size':500},'dest':{'index':index(t),'op_type':'create'}})
        show(nodes)
    elif stage=='verify':
        show('POST '+','.join(map(index,all_tags))+'/_refresh')
        for t in all_tags:
            verify(t)
        show(shards)
        show('GET '+index('*')+'/_stats/indexing,merge?filter_path=indices.*.primaries.indexing.index_total,indices.*.primaries.indexing.index_failed,indices.*.primaries.merges.total')
    show(health)


if __name__ == '__main__':
    run()
