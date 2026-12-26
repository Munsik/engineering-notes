"""Verify the saved observations, independently of the collector."""
from pathlib import Path
import json
import sys

root = Path(__file__).resolve().parent
data = Path(sys.argv[1]) if len(sys.argv) > 1 else root / 'raw'
history = json.loads((root / '../../ops-checks/results/exit.json').read_text())
assert [(x['case'], x['limit'], x['ExitCode'], x['OOMKilled']) for x in history] == [
    ('kill', '1400m', 137, False), ('oom', '384m', 70, True)] * 2
commands = (root.parent / 'node-triage.console').read_text().splitlines()
assert len(commands) == 7
pressures = []
for i in (1, 2):
    trial = json.loads((data / f'run{i}.json').read_text())
    assert 'explicit=143 signal=143' in trial['shell']
    live, stopped = trial['cases']
    assert live['limit'] == '1400m' and live['state']['Running'] and not live['state']['OOMKilled']
    assert stopped['limit'] == '384m' and not stopped['rows']
    s = stopped['state']
    assert s['Status'] == 'exited' and s['OOMKilled'] and s['ExitCode'] == 70
    rows = live['rows']
    assert [x['request'] for x in rows[2:]] == commands and all(x['code'] == 200 for x in rows)
    assert json.loads(rows[0]['body'])['version']['number'] == '9.6.0'
    assert json.loads(rows[1]['body'])['license']['type'] == 'basic'

    def node(index):
        single, = json.loads(rows[index]['body'])['nodes'].values()
        return single

    assert 'triage' in rows[2]['body'] and 'Hot threads' in rows[5]['body']
    assert 'nodes' in json.loads(rows[6]['body'])
    assert 'mlockall' in node(7)['process'] and node(8)['process']['max_file_descriptors'] > 0
    for name, percent in [('parent', 95), ('request', 60), ('fielddata', 40), ('inflight_requests', 100)]:
        b = node(3)['breakers'][name]
        assert b['limit_size_in_bytes'] == 512 * 2**20 * percent // 100 and b['tripped'] == 0
    mem = node(4)['jvm']['mem']
    old = mem['pools']['old']
    pressures.append(100 * old['used_in_bytes'] / old['max_in_bytes'])
    print(i, 'heap %', mem['heap_used_percent'], 'old %', pressures[-1])
print('absolute difference (percentage points)', abs(pressures[1] - pressures[0]))
