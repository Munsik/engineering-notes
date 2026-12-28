"""Recalculate saved aggregates only. No product requests."""
from datetime import datetime
import json
from pathlib import Path
from statistics import median

labs = Path(__file__).resolve().parents[2]


def read(name):
    return json.loads((labs / name).read_text())


def stamp(d):
    return datetime.fromisoformat(d.replace('Z', '+00:00'))


def verdict(n):
    raw = read(f'replay/results/verdict{n}.json')
    assert not raw['response']['is_partial']
    assert len(set(a['kibana.alert.uuid'] for a, v in raw['input'])) == len(raw['input']) == 7
    for group in ('mix', 'pending'):
        rows = [(a, v) for a, v in raw['input'] if a['kibana.alert.job_id'] == group]
        done = [(a, v) for a, v in rows if v and v['verdict'] in ('true_positive', 'false_positive', 'planned')]
        waits = [(stamp(v['decided_at']) - stamp(a['kibana.alert.start'])).total_seconds() / 60 for a, v in done]
        tp = sum(v['verdict'] == 'true_positive' for a, v in done)
        total, count = len(rows), len(done)
        expected = [total, count, tp, median(waits) if waits else None, group,
                    round(100 * count / total, 1), round(100 * tp / count, 1) if count else None,
                    round(100 * (total - count) / total, 1)]
        assert expected in raw['response']['values']
        print(n, expected)
    return raw['input'], raw['query']


if __name__ == '__main__':
    if not __debug__:
        raise RuntimeError('Enable assertions')
    assert verdict(1) == verdict(2)
    job = read('anomaly-detection/operating-loop/results/ech-9.5.5.json')
    assert [r['score'] for r in job['custom_rule_timing']['h07_records_both_jobs']] == [100, 99, 71, 51, None]
    assert sum(score >= 75 for _, score in job['h12_incident_records']) == 5
    prefix = 'data/mappings-and-fields/results/exp_'
    a = read(prefix + 'a_field_count.json')
    assert len(a) == 5
    for row in a:
        assert row['estimated_overhead_delta_bytes'] == (row['fields'] + 17) * 1024
        print(row['fields'], round(row['mapping_json_bytes'] / 1024, 1))
    b = read(prefix + 'b_field_limit.json')['logsdb']
    assert b['_ignored_count'] + b['attr_keys_mapped'] == b['attr_keys_sent'] == 1200
    c = read(prefix + 'c_uuid_keys.json')
    for key, count, last in [('object_default_limit', 123, 0), ('object_logsdb', 2000, 0), ('flattened', 2000, 1)]:
        r = c[key]
        assert r['docs_indexed'] == count and r['term_query_hits_on_first_doc_key'] == 1
        assert r['term_query_hits_on_last_doc_key'] == last
    d = read(prefix + 'd_subobjects.json')
    assert d['default']['counted_toward_limit'] - d['subobjects_false']['counted_toward_limit'] == 7
    assert all(r['query_host.os.name'] == 1 for r in d.values())
