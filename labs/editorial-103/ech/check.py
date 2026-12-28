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

# In the shorter series, the first run in each pair won. For the follow-up
# compare both orders at each single-primary location, excluding warm-ups.
assert all(a[1] < b[1] for a,b in zip(data['reindex'][::2],data['reindex'][1::2]))
assert data['reindex'][0][4] == data['reindex'][6][4]
rates = [median(20000000/ms for ms in t) for t in times.values()]
assert round(100*(rates[1]/rates[0]-1),1) == 7.1
phases = [[median(x[2] for x in phase if x[1]==r) for r in (0,2)]
          for phase in (q['series'][:8], q['series'][8:])]
assert phases == [[40,34],[33.5,34]]

cross = json.loads((p/'crossover.json').read_text())
n = cross['settings']['source_bulk_requests']*cross['settings']['source_bulk_size']
assert n == 100000
assert cross['common_to_14_reindex_responses'] == dict(
    timed_out=False,total=n,created=n,updated=0,batches=201,version_conflicts=0,
    failures=[], retries={'bulk':0,'search':0})
assert cross['final_each_of_15'] == dict(
    count=n,min=0,max=n-1,avg=(n-1)/2,sum=n*(n-1)//2,timed_out=False,
    failed_shards=0,index_total=n,index_failed=0)
measured = cross['first'] + cross['second']
records = [cross['input']] + cross['warmup'] + measured
assert len(set(r[0] for r in records)) == len(records) == 15
assert cross['refresh'] == {'total':31,'successful':31,'failed':0}
assert sum(len(r[2]) for r in records) == 31
for tag,ms,locations,counts,merges in records:
    size = 3 if tag=='src' else int(tag[-1])
    assert len(set(locations)) == len(locations) == len(counts) == size
    assert sum(counts)==n and (size==1 or counts==cross['input'][3])
    assert tag=='src' or ms>0
    assert merges>=0
assert [x[0] for x in measured] == 'a1 a3 b3 b1 c1 c3 d3 d1 e1 e3 f3 f1'.split()
seen, rows, runs = set(), [], {1:[],3:[]}
for a,b in zip(measured[::2],measured[1::2]):
    one,three = sorted([a,b], key=lambda x:len(x[2]))
    assert one[0][0] == three[0][0] and set(three[2]) == set('ABC')
    seq = a[0][-1] + '→' + b[0][-1]
    seen.add((one[2],seq))
    rows.append(f'| {one[2]} | {seq} | {one[1]} | {three[1]} |')
    for v in [one,three]:
        runs[len(v[2])].append(n*1000/v[1])
assert seen == {(k,s) for k in 'ABC' for s in ('1→3','3→1')}
assert sum(x>y for x,y in zip(runs[3],runs[1]))==3
results = [round(median(x)) for x in runs.values()]
assert results == [111984,110134]
for lang in ('','en'):
    body = (docs/lang/'data/04-shards-and-bulk.md').read_text()
    assert all(body.count(row)==1 for row in rows)
    assert all(f'{v:,}' in body for v in results + cross['input'][3])
    assert '33.5' in body and '7.1%' in body
assert cross['cleanup']['status']=='green' and not cross['cleanup']['remaining_indices']
print('100k, both orders on A/B/C, median rates',results,'search phase medians',phases)
