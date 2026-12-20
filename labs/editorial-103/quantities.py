"""Reconcile distinct denominators, rounded observations and stored summaries in both articles."""
from pathlib import Path
from statistics import median
from collections import defaultdict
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
