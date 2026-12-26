"""Recount earlier exports. No API calls or new product measurements."""
from collections import Counter
from datetime import datetime
import json
from pathlib import Path

LABS = Path(__file__).resolve().parents[2]


def read(path):
    return json.loads((LABS / path).read_text())


if not __debug__:
    raise RuntimeError('Enable assertions')
cloud = read('anomaly-detection/alert-ingested/results/ech-9.6.0.json')
assert [(r['score'], r['event_ingested']) for r in cloud['buckets']
        if r['ts'] in ('12:20', '12:25')] == [(56.2, '12:25:30'), (35.7, '12:30:30')]
assert '12:30:44 new' in cloud['alerts']['rule4']
assert '모두 0' in cloud['alerts']['rule3'][-1]
spike = read('replay/results/spike.json')
assert len(spike) == 1440 and sum(x['latency_ms'] == 900 for x in spike) == 15
assert all(b['ts'] - a['ts'] == 60000 for a, b in zip(spike, spike[1:]))
timing = read('replay/results/timing.json')
for job, expected in [('timed-1', 41226), ('timed-2', 47260)]:
    buckets = [x for x in timing['.ml-anomalies-*'] if x['job_id'] == job and x['anomaly_score'] >= 25]
    assert len({x['timestamp'] for x in buckets}) == len(buckets) == 3
    assert round(max(x['anomaly_score'] for x in buckets), 2) == 53.99
    start = min(x['event']['ingested'] for x in buckets)
    for delay in ('1', '2'):
        events = [x for x in timing['.kibana-event-log-*'] if x['rule']['id'] == job + '-' + delay]
        assert any(x['event']['action'] == 'execute' for x in events)
        times = [round(datetime.fromisoformat(x['@timestamp'].replace('Z', '+00:00')).timestamp() * 1000)
                 - start for x in events if x['event']['action'] == 'new-instance']
        print(job, delay, times)
        assert times == ([expected] if delay == '1' else [])
wf = read('search/agents-in-production/results/ech-9.5.5.json')
runs = wf['stale_api_key']['runs']
assert Counter(x['status'] for x in runs if 'status' in x) == {'completed': 3, 'failed': 2}
queue = wf['concurrency_queue']
assert queue['statuses_at_t0'] == ['waiting', 'queued', 'queued', 'skipped']
assert [x['run'] for x in queue['timeline'] if 'finished' in x] == [1, 2]
writes = read('ops-checks/results/token-on.json')
counts = Counter((x['workflow'], x['execution']['status'], x['after'] - x['before']) for x in writes)
print(counts)
assert counts == {('ops-control', 'completed', 1): 2, ('managed-grant', 'completed', 1): 2,
                  ('managed-forbid', 'failed', 0): 2, ('managed-grant', 'failed', 0): 2}
assert all('401' in x['execution']['error']['message'] for x in writes[-2:])
