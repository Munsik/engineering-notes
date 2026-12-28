"""Recheck selected historical observations without contacting Elasticsearch."""
import json
from pathlib import Path

LABS = Path(__file__).resolve().parents[2]


def read(folder, name):
    return json.loads((LABS / folder / 'results' / (name + '.json')).read_text())


def time_windows():
    data = read('data/time-series', 'exp_a_time_range')
    for key, outside in [('without_failure_store', (400, 'not_enabled')),
                         ('with_failure_store', (201, 'used'))]:
        stream = data[key]
        for point, expected in [('now', (201, None)), ('minus_1h', (201, None)),
                                ('minus_3h', outside), ('plus_1h', outside)]:
            item = stream[point]
            assert (item['status'], item['failure_store']) == expected, (key, point)
    past = read('data/time-series', 'exp_c_past_index')
    assert past['setting_off_minus_5h']['status'] == 400
    assert 'setting_off_minus_30d' not in past
    for age in ['5h', '5h_again', '30d']:
        assert past['setting_on_minus_' + age]['status'] == 201
    print('Past indices disabled: 5h rejected, no 30d observation')


def cache_counts():
    a = read('search/query-dsl', 'exp_a')
    b = read('search/query-dsl', 'exp_b')
    for n, rounded in [(1, (34, 9)), (2, (38, 5))]:
        for kind, median in [('must', 7 if n == 1 else 1), ('filter', 1)]:
            entry = a[f'{kind}_round{n}']
            assert entry['hits'] == {'value': 677, 'relation': 'eq'}
            assert entry['took']['runs'] == 40 and entry['took']['median_ms'] == median
        cache = a[f'filter_round{n}']['cache_delta']['query_cache']
        hits, misses = cache['hit_count'], cache['miss_count']
        assert (hits, misses) == (84, 48)
        print(f'Round {n}: {hits / (hits + misses):.1%} of cache lookups')
        for prefix, expected in [('now', (19, 24)), ('now_rounded', rounded)]:
            listing = b[f'{prefix}_size10_round{n}']
            counts = b[f'{prefix}_size0_round{n}']
            assert listing['took']['runs'] == counts['took']['runs'] == 20
            stat = listing['cache_delta']['query_cache']
            assert (stat['hit_count'], stat['miss_count']) == expected
            assert counts['cache_delta']['request_cache']['hit_count'] == 0


if __name__ == '__main__':
    if not __debug__:
        raise RuntimeError('Enable assertions')
    time_windows()
    cache_counts()
