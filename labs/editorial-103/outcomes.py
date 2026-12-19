"""Check counts and units for Detection 02, Ingest 03 and Search 06, 10 and 11."""
from collections import Counter
import json
from pathlib import Path
import re

if not __debug__:
    raise RuntimeError("Keep assertions enabled")
labs = Path(__file__).resolve().parents[1]
docs = labs.parent / 'src/content/docs'


def read(file):
    return json.loads((labs / file).read_text())


def in_both(article, *pieces):
    for language in ('', 'en'):
        path, = (docs / language).glob(article + '-*.md')
        text = path.read_text()
        for piece in pieces:
            assert piece in text, (path, piece)


# The summary is per policy. Do not infer a total of unmatched actions from this table.
counts = read('detection/silencing/results/ech-9.6.0.json')['alert_actions_counts_since_0829']
for key in ('fire', 'notified'):
    numbers = [counts[key][p] for p in ('crit','int3','pst3','rep1')]
    in_both('detection/02', ' + '.join(map(str, numbers)) + f' | {sum(numbers)}')
assert counts['fire']['int3'] - counts['notified']['int3'] == 3
throttled = [int(n) for n in re.findall(r'\b\d+\b', counts['suppress']['throttled policy'])]
assert throttled == [23,32,74]
in_both('detection/02', ' + '.join(map(str,throttled)) + f' | {sum(throttled)}')
actions = read('controlled/results/events.json')['.alert-actions']
assert Counter(x['data']['rule_id'] for x in actions if x['data']['action_type']=='unmatched') == {
    'notes-96-ua-ignore': 10}

for r in (1,2):
    packet = read(f'replay/results/udp-{r}-stop-500.json')
    assert packet['sent']['n'] == packet['distinct'] == 4000
    assert not packet['sent']['errors'] and packet['stored']-packet['distinct'] == (0 if r==1 else 130)
    # The original shutdown remains in the historical archive. The published
    # comparison uses the separate, controlled response-delay experiments.
    for arm in ('normal', 'delay', 'stable'):
        delivery = read(f'editorial-103/delivery/ack/{arm}-{r}.json')
        assert delivery['count'] == (4130 if arm == 'delay' else 4000)
        assert delivery['unique_messages'] == 4000
        in_both('ingest/03', f"{delivery['count']:,} / {delivery['unique_messages']:,}")
    for mode in ('pair','stop'):
        record=read(f'replay/results/udp-{r}-{mode}-8000.json')
        assert record['sent']['n']==64000
        in_both('ingest/03', f"{record['distinct']:,}", f"{record['stored']:,}" if mode=='stop' else '64,000')

hybrid = read('search/retrieval-layer/results/ech-9.5.5.json')['D_hybrid']['rows']
assert len(hybrid) == 6
for row in hybrid:
    cells = [row[k] for k in ('sec_hit1','keyword','paraphrase','mixed')]
    assert sum(round(x*12) for x in cells[1:]) == round(cells[0]*36)
    in_both('search/06', '| ' + ' | '.join(f'{x:.3f}' for x in cells) + ' |')

rag = read('search/rag-eval/results/ech-9.6.0.json')['tokens_from_workflows_step_executions']
agent = rag['ai.agent (answer, haiku 4.5 + flash-lite)']
in_both('search/10', '| {n} | {avg_input:,} | {avg_output:,} |'.format(**agent))
judges = rag['ai.prompt by model (avg input / avg output)']
assert len(judges) == 7
for name, (x,y) in judges.items():
    n = int(re.search(r'n=(\d+)',name)[1])
    if 'inline' in name:
        assert n==184
        continue
    in_both('search/10', f'| {n} | {x:,.1f} | {y:,.1f} |')
trace = read('search/agent-traces/results/ech-9.6.0.json')
times = trace['dashboard']['conversation_latency']
assert trace['dashboard']['llm_requests'] - trace['normal_runs_3_days']['tokens']['chat_spans'] == 25
in_both('search/11', *(f'{times[k]:.2f}' for k in ('avg_s','max_s')))
print('Verified action units, sent IDs, stored counts, hybrid results, workflow tokens and latency display.')
