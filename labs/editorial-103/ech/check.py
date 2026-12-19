"""Recompute comparisons from the sanitized Console observations. No network."""
import json
from math import ceil
from pathlib import Path
from statistics import median

if not __debug__:
    raise SystemExit('Assertions must be enabled')
p = Path(__file__).parent
data = json.loads((p/'observations.json').read_text())
assert data['hot_nodes'] == 3 and data['version'] == '9.6.0'
order = ['a1','a3','b3','b1','c3','c1','d1','d3']
assert [r[0] for r in data['reindex']] == order
c = data['common_to_all_eight']
assert not any(c[k] for k in ('timed_out','updated','version_conflicts','index_failed','bulk_errors','failures'))
assert c['retries'] == {'bulk':0,'search':0}
for label,n in [('before',20000),('after',25000)]:
    assert c[label] == dict(count=n,min=0,max=n-1,sum=n*(n-1)//2,failed=0)
times = {1:[],3:[]}
for tag,ms,batches,n,nodes,before,t0,t1,response,after in data['reindex']:
    count = int(tag[-1])
    assert n == sum(before) == 20000 and sum(after) == 25000
    assert len(set(nodes)) == count == len(before) == len(after)
    assert all(x>y for x,y in zip(after,before))
    assert c['bulk_operations_after_by_primaries'][str(count)]-c['bulk_operations_before'] == count
    assert 0 < t0 < t1 and batches == 42 and ms > 0
    times[count].append(ms)
assert [median(x) for x in times.values()] == [204.5,191]
assert sum(a>b for a,b in zip(*times.values())) == 2
assert sum(x[-2]==0 for x in data['reindex']) == 7
print('Reindex ms and median per-run documents/s',[(t,round(median([20000000/m for m in t]))) for t in times.values()])
q = data['search']
assert len(q['series']) == 16 and q['verified_hit_counts'] == 768
for phase,(start,end) in enumerate(q['counters']):
    single,primary,a,b = [v-u for v,u in zip(end,start)]
    assert single == primary+a+b == 192 and min(a,b,primary)>0
    print('Queries by copy',single,primary,a,b)
    for row,r in zip(q['series'][phase*8:phase*8+8],(0,2,2,0,2,0,0,2)):
        index,replicas,ms,items = row
        assert index == ('a1' if (phase==0)==(r==0) else 'd1') and replicas==r
        assert len(items)==48 and 0<=min(items)<=max(items)<=ms
for r in (0,2):
    elapsed = [v[2] for v in q['series'] if v[1]==r]
    items = sorted(t for v in q['series'] if v[1]==r for t in v[3])
    assert len(items)==384 and items[ceil(.95*len(items))-1] == 4
    assert median(elapsed) == (37 if r==0 else 34)
    print('replicas',r,'batch ms',elapsed,'p95',items[ceil(.95*len(items))-1])

# Check the two translations against the observed timings and placement.
replica_queries = sum(sum(y-x for x,y in zip(start[2:],end[2:])) for start,end in q['counters'])
assert replica_queries == 258
docs = p.parents[2]/'src/content/docs'
for lang in ('', 'en'):
    article = (docs/lang/'data/04-shards-and-bulk.md').read_text()
    for count, series in times.items():
        durations = ' / '.join(map(str,series))
        rate = median(20000000/ms for ms in series)
        assert f'| {durations} | {rate:,.0f} |' in article
    assert all(str(n) in article for n in (replica_queries,384-replica_queries))
    assert all(f'{ms}ms' in article.replace(' ms','ms') for ms in (37,34,4))
