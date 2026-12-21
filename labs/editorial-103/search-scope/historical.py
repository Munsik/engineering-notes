"""Validate historical records only. Do not infer missing repetitions."""
import json
from pathlib import Path

if not __debug__:
    raise RuntimeError('Enable assertions')
labs = Path(__file__).resolve().parents[2]
folder = labs / 'data/tiers-and-retention/results'
rows = list(map(json.loads, (folder / 'latency_ech_s3.jsonl').read_text().splitlines()))
fetch = [x for x in rows if x.get('index') == 'partially_mounted'
         and x.get('query') == 'fetch_100']
assert [(x['run'], x['first_took'], x['rep_took_p50']) for x in fetch] == [
    (1, 1832, 64.5), (2, 1789, 53)]
assert rows[-1]['dsl_all']['failed'] == 1
assert rows[-1]['dsl_no_partial'] == 'search_phase_execution_exception'
assert rows[-1]['esql_all_partial'] and not rows[-1]['esql_tier_excluded_partial']
tier = json.loads((folder / 'tier.jsonl').read_text())
for name, n in [('without_filter', 3), ('must_not_tier_frozen', 2)]:
    assert sum(b['doc_count'] for b in tier[name]['buckets']) == n * 1000000
    assert tier[name]['shards']['skipped'] == 3 - n
print('ECH server took and local bucket counts verified separately')
counts = json.loads((labs / 'search/query-languages/results/result.json').read_text())
keys = ['query_dsl_bool', 'query_dsl_kql_query', 'query_dsl_query_string(Lucene)',
        'esql_where', 'esql_kql_function', 'esql_qstr_function', 'sql']
assert all(counts[key] == 677 for key in keys)
print('Seven counts of 677. Check IDs separately in labs/replay.')
