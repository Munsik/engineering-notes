"""Reconcile distinct denominators, rounded observations and stored summaries in both articles."""
from pathlib import Path
from statistics import median
from collections import Counter, defaultdict
from decimal import Decimal
import json

if not __debug__:
    raise RuntimeError("Enable assertions")
labs=Path(__file__).resolve().parent.parent
docs=labs.parent/'src/content/docs'


def read(name):
    return json.loads((labs/name).read_text())


def check(slug,*values):
    for language in ('','en'):
        item, = (docs/language).glob(slug+'-*.md')
        text=item.read_text()
        for value in values:
            assert str(value) in text,(item,value)
    print(slug,*values)


# The output's denominator starts after a UDP datagram has reached Filebeat.
for run, unique in enumerate((38520,50063),1):
    d=read(f'replay/results/udp-{run}-stop-8000.json')
    _,stored,last,*_=d['samples'][-1]
    assert not d['sent']['errors'] and d['sent']['n']==64000
    assert last['out']['acked']==last['in']['received_events_total']==d['distinct']==unique
    assert stored==d['stored']==unique+1600
    check('ingest/06', f"{100*unique/d['sent']['n']:.2f}", '100%')

# Measure the first observed online revision, not the request ACK.
policy=read('field-validation/policy.json')
times=defaultdict(list)
for row in policy:
    name=row['name']
    first=next(t for t,state in row['polls'] if state[name][:2]==[row['target'],'online'])
    assert first>=row['ack']
    times[name,row['logs']].append(first)
assert len(times)==4
for samples in times.values():
    assert len(samples)==2
    check('ingest/08',' / '.join(f'{t:.2f}' for t in samples))

# Do not treat two different authorization contexts as interchangeable.
answers=read('search/context-assembly/results/ech-9.5.5.json')['agent_builder']
for role,expected in [('admin',1),('api_key_audience_all',3)]:
    assert answers[role]['tool_calls']==expected
    check('search/07',f"{answers[role]['ms']/1000:.1f}")
for n in (1,2):
    records=read(f'replay/results/answer{n}.json')
    duration=median(r['ms'] for r in records if r['n']==10)
    check('search/07',f'{duration:,.2f}')

# Match the dashboard aggregate only. This record cannot reproduce per-request quantiles.
dash=read('search/agent-traces/results/ech-9.6.0.json')['dashboard']
assert dash['conversations']==150 and dash['llm_requests']==487
check('search/11',dash['conversations'],dash['llm_requests'],
      *(f"{dash['conversation_latency'][k]:.2f}" for k in ('avg_s','p95_s','max_s')))

# The older high-rate trials count documents and unique sender sequences separately.
for mode in ('pair','stop'):
    runs=[read(f'replay/results/udp-{n}-{mode}-8000.json') for n in (1,2)]
    check('ingest/03', *(f"{row['distinct']:,}" for row in runs),
          *(f"{row['stored']:,}" for row in runs))

# Check the worked example where totals match despite missing sequences.
sent={1,2,3}
stored=Counter([1,1,1])
assert len(sent)==sum(stored.values())
assert sent-set(stored)=={2,3}
assert [k for k,v in stored.items() if v>1]==[1] and sum(stored.values())-len(stored)==2

# The two batch trials sum API round trips and the final reload. Preserve run order.
for run in (1,2):
    records=read(f'replay/results/syn{run}.json')
    assert [r['refresh'] for r in records]==([False,True] if run==1 else [True,False])
    for row in records:
        assert len(row['put_ms'])==20 and 'model' in row['after']
        put=sum(Decimal(str(v)) for v in row['put_ms'])
        reload_time=Decimal(str(row['reload_ms']))
        check('search/05',f'{put+reload_time:.3f}')
        if not row['refresh']:
            assert 'model' not in row['mid']
            check('search/05',f'{put:.3f}',f'{reload_time:.3f}')

# Inspect the specific paragraphs and tables. Global number matches alone can be misleading.
for lang in ('','en'):
    def article(slug):
        item,=(docs/lang).glob(slug+'-*.md')
        return item.read_text()

    notice=article('detection/02')
    assert '19 + 22 + 19 + 10 + 20 = 90' in notice
    assert '08:54:' not in notice and 'notifications.py' in notice
    assert '1 + 19 + 36 + 97' in notice and '1 + 16 + 36 + 97' in notice
    gaps=article('ingest/03').split('id="key-takeaway"')[1].split('</aside>')[0]
    assert ('송신 목록에는 있지만 저장소에 없는' if not lang else 'missing from storage') in gaps
    synonym=article('search/05')
    table=synonym.split('/labs/editorial-103/synonym-cache)',1)[1].split('request_cache=false',1)
    assert table[0].count('| 0건 | 0건 |' if not lang else '| 0 | 0 |')==2
    assert ('| 1건 | 1건 |' if not lang else '| 1 | 1 |') in table[1].splitlines()[0]
    assert ('p95를 다시 계산할 수 없습니다' if not lang else 'needed to recompute p95 are missing') in article('search/11')
print('Notification counts, delivery comparison, synonym cache and dashboard scope checked in both languages.')
