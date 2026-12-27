"""Verify request bytes and independently check outcomes. No Docker or network access."""
import argparse
from collections import Counter
import gzip
from itertools import zip_longest
import json
from pathlib import Path
import re
from statistics import median

from protocol import (HERE, META, RUNS, VERSIONS, check, compact, digest, inspect_environment,
                      protocol, provenance, status_for)


def read(path):
    return json.loads(path.read_text(encoding='utf-8'))


def exact(row, ids, tag, index):
    block = row['hits']
    expected = list(ids)
    check(block['total'] == {'value': len(expected), 'relation': 'eq'}, tag)
    actual = block['hits']
    check(Counter(h['_id'] for h in actual) == Counter(expected), ('ID mismatch', tag))
    check(all(h['_index'] == index for h in actual), ('origin', tag))
    return {h['_id']: h for h in actual}


def trace(folder, version):
    rows, elapsed, warnings = {}, {}, []
    with gzip.open(folder / 'http.jsonl.gz', 'rt', encoding='utf-8') as f:
        for n, (line, item) in enumerate(zip_longest(f, protocol(version)), 1):
            check(line is not None and item is not None, ('trace length', n))
            tag, method, path, body = item
            sample = json.loads(line)
            raw = isinstance(body, str)
            kind = 'application/x-ndjson' if raw else 'application/json'
            wire = body if raw or body is None else compact(body)
            check(tag not in rows and (sample['n'], sample['tag'], sample['method'], sample['path'],
                  sample['kind'], sample['body']) == (n, tag, method, path, kind, wire), ('request', tag))
            check(sample['end_ns'] >= sample['start_ns'] and sample['utc'], ('clock', tag))
            elapsed[tag] = sample['end_ns'] - sample['start_ns']
            check(sample['status'] == status_for(tag, version), ('status', tag))
            if sample['warning']:
                warnings.append(tag)
            r = rows[tag] = json.loads(sample['response'])
            if sample['status'] == 400:
                check(tag == 'candidate.create' and version == '9.5.7' and 'error' in r and
                      'index_terms' in compact(r['error']), 'unexpected rejection')
                continue
            check(not any(r.get(k) for k in ('error', 'errors', 'timed_out')), ('failed', tag))
            check(r.get('acknowledged', True) and r.get('_shards', {}).get('failed', 0) == 0, tag)
            if path.split('?')[0].endswith('/_search'):
                check(r['timed_out'] is False and r['_shards']['total'] == r['_shards']['successful'] == 1
                      and r['took'] >= 0, ('incomplete search', tag))
            if raw:
                items = r['items']
                check(len(items) == len(body.splitlines()) // 2 and r['errors'] is False and
                      all(v['create']['status'] == 201 for v in items), ('bulk', tag))
    return rows, elapsed, warnings


def decisions(rows):
    wanted = {'alone': 'abde', 'negative': 'abe', 'service': 'abceg', 'added': 'abceg',
              'required': 'abe', 'inside': 'abe', 'back': 'abceg'}
    shape = {}
    for case, ids in wanted.items():
        validation, count = rows['validate.' + case], rows['count.' + case]
        check(validation['valid'] is True and validation['_shards']['successful'] == 1, case)
        check(count['count'] == len(ids) and count['_shards']['successful'] == 1, ('count', case))
        hits = exact(rows['bool.' + case], ids, case, 'dsl154-docs')
        scored = {i for i, hit in hits.items() if hit['_score'] > 0}
        expected = set() if case in ('service', 'inside') else set(ids) - set('cg')
        check(scored == expected and all(h['_score'] >= 0 for h in hits.values()), ('score', case))
        shape[case] = [ids, ''.join(sorted(scored))]
    clock = {'exact': 'bc', 'start': 'abcg', 'both': 'abcdg', 'end': 'bcd', 'again': 'bc'}
    for case, ids in clock.items():
        exact(rows['clock.' + case], ids, case, 'dsl154-docs')
    return {'ids_positive': shape, 'boundaries': clock}


def fields(rows):
    results = {}
    for key in ('dynamic', 'host', 'ip', 'explicit'):
        index = 'dsl154-' + key
        props = rows[key + '.mapping'][index]['mappings']['properties']
        host = props['host']['properties']
        typed = key != 'dynamic'
        network = key in ('ip', 'explicit')
        types = [host['name']['type'], host['ip']['type'], props['message']['type']]
        check(types == ['keyword' if typed else 'text', 'ip' if network else 'text',
                        'match_only_text' if key == 'explicit' else 'text'], ('mapping', key))
        check(props['marker']['fields']['keyword']['ignore_above'] == 256, key)
        tokens = [v['token'] for v in rows[key + '.tokens']['tokens']]
        check(tokens == (['host-00007'] if typed else ['host', '00007']), ('tokens', key))
        cases = {'direct': 'x' if typed else '', 'sub': '' if typed else 'x',
                 'ip': 'x' if network else '', 'phrase': 'x', 'marker': 'x'}
        for name, ids in cases.items():
            tag = 'field.' + key + '.' + name
            exact(rows[tag], ids, tag, index)
        results[key] = {'mapping': types, 'ids': cases}
    app = 'lab-app-logs-2026.11'
    schema = rows['app.mapping'][app]['mappings']['properties']
    check(schema['user']['type'] == 'keyword' and schema['user']['ignore_above'] == 1024 and
          schema['order_id']['fields']['num']['type'] == 'long' and
          schema['host']['properties']['ip']['type'] == 'ip' and schema['message']['type'] == 'match_only_text',
          'application mapping')
    doc = rows['app.sample']
    check(doc['_index'] == app and doc['result'] == 'created', 'sample')
    for key in ('check', 'cidr', 'range', 'term', 'again'):
        positive = key in ('check', 'again')
        exact(rows['app.' + key], [doc['_id']] if positive else [], key, app)
    return results


def identifiers(rows, version):
    controls = {'term_text': ['plain'], 'term_num': ['plain', 'lead'],
                'list_text': ['lead', 'eight'], 'list_num': ['lead', 'plain', 'eight'],
                'range': ['lead', 'plain'], 'again': ['plain']}
    found = {}
    for key, index in [('standard', 'dsl154-numbers'), ('candidate', 'dsl154-terms')]:
        if key == 'candidate' and version == '9.5.7':
            found[key] = {'mapping_status': 400, 'error': rows['candidate.create']['error']['type']}
            continue
        props = rows[key + '.mapping'][index]['mappings']['properties']
        check(props['code']['type'] == 'keyword' and props['num']['type'] == 'long', key)
        check(props['num'].get('index_terms', False) is (key == 'candidate'), ('index_terms', key))
        for case, ids in controls.items():
            tag = 'id.' + key + '.' + case
            exact(rows[tag], ids, tag, index)
        found[key] = {'mapping_status': 200, 'ids': controls}
    return found


def totals(rows):
    first_ten = [str(n) for n in range(16383, 16350, -1) if n % 4 != 3][:10]
    out = {}
    for case in ('default', 'exact', 'disabled', 'back'):
        hits = rows['total.' + case]['hits']
        check([h['_id'] for h in hits['hits']] == first_ten, ('top 10', case))
        if case == 'disabled':
            check('total' not in hits, case)
        elif case == 'exact':
            check(hits['total'] == {'value': 12288, 'relation': 'eq'}, case)
        else:
            check(hits['total'] in [{'value': 10000, 'relation': 'gte'},
                                    {'value': 12288, 'relation': 'eq'}], case)
        out[case] = hits.get('total', 'omitted')
    check(out['default'] == out['back'], 'default total changed')
    return out


def caches(rows, elapsed):
    # Each bit mask repeats 1,024 times. The arithmetic here does not call the input generator.
    term = {0, 2, 4, 6, 8, 10, 12, 14}
    terms = {0, 1, 2, 3, 8, 9, 10, 11}
    high = set(range(8))
    wanted = {'term': term, 'terms': terms, 'range': high, 'term_terms': term & terms,
              'term_range': term & high, 'terms_range': terms & high, 'all': term & terms & high,
              'filter_all': term & terms & high, 'filter_term': term, 'rc_off': None, 'rc_on': None}

    def stats(tag):
        data = rows[tag]['_all']['primaries']
        check(data['docs']['count'] == 16384 and data['docs']['deleted'] == 0 and
              data['segments']['count'] == 1, ('input population', tag))
        return {k: data[group][metric] for k, group, metric in (
            ('added', 'query_cache', 'cache_count'), ('retained', 'query_cache', 'cache_size'),
            ('hits', 'query_cache', 'hit_count'), ('misses', 'query_cache', 'miss_count'),
            ('request_hits', 'request_cache', 'hit_count'), ('request_misses', 'request_cache', 'miss_count'))}

    stats('large.stats')
    out = {}
    for k, accepted in wanted.items():
        prefix = 'cache.' + k + '.'
        before, after = stats(prefix + 'before'), stats(prefix + 'after')
        delta = {key: after[key] - prev for key, prev in before.items()}
        check(all(v >= 0 for key, v in delta.items() if key != 'retained'), ('counter reset', k))
        if k != 'rc_on':
            check(delta['request_hits'] == delta['request_misses'] == 0, ('request cache used', k))
        times, latency = [], []
        for i in range(4 if accepted is None else 40):
            tag = prefix + str(i)
            r = rows[tag]
            times.append(r['took'])
            latency.append(elapsed[tag])
            hits = r['hits']
            total = 16384 if accepted is None else len(accepted) * 1024
            check(hits['total'] == {'value': total, 'relation': 'eq'}, ('total', tag))
            if accepted is None:
                agg = r['aggregations']['by_service']
                check(agg['sum_other_doc_count'] == 0 and agg['doc_count_error_upper_bound'] == 0 and
                      sorted((b['key'], b['doc_count']) for b in agg['buckets']) == [('cart', 8192), ('payment', 8192)]
                      and hits['hits'] == [], ('buckets', tag))
            else:
                ids = [int(h['_id']) for h in hits['hits']]
                check(len(set(ids)) == len(ids) == 10 and all(0 <= x < 16384 and x % 16 in accepted for x in ids),
                      ('returned sample', tag))
                check(all(h['_index'] == 'dsl154-cache' for h in hits['hits']), tag)
                check((hits['max_score'] == 0 if k.startswith('filter') else hits['max_score'] > 0),
                      ('score', tag))
        out[k] = {'requests': len(times), 'matching': total, **delta,
                  'took_median_ms': median(times), 'client_median_ms': round(median(latency) / 1e6, 6)}
    return out


def verify_one(folder, version, seq, image):
    meta = read(folder / 'node.json')
    check(meta['image'] == image and meta['version'] == version and meta['run'] == seq, 'run metadata')
    check({'--pull=never', '--cpus=1', '--memory=2600m', '127.0.0.1::9200',
           'cluster.name=' + meta['cluster']} <= set(meta['opts']), 'container settings')
    check(read(folder / 'removed.json')['removed'] is True, 'missing cleanup')
    ready = [json.loads(x) for x in (folder / 'ready.jsonl').read_text().splitlines()]
    check(ready[-1][1:] == [200, True] and all(r[2] is False for r in ready[:-1]), 'initialization')
    rows, elapsed, warnings = trace(folder, version)
    first, last = [{k: rows[stage + '.' + k] for k in META} for stage in ('start', 'end')]
    uid = inspect_environment(first, version, meta['cluster'])
    check(uid == inspect_environment(last, version, meta['cluster']), 'identity')
    check(first['version']['version'] == last['version']['version'], 'build identity')
    return uid, {'file': folder.name, 'build': first['version']['version']['build_hash'],
                 'startup_attempts': len(ready), 'http_records': len(rows), 'warnings': warnings,
                 'bool': decisions(rows), 'fields': fields(rows), 'numbers': identifiers(rows, version),
                 'totals': totals(rows), 'cache': caches(rows, elapsed)}


def verify(root):
    start = read(root / 'start.json')
    check(provenance() == start['pins'], 'protocol or source digest changed')
    wanted = read(root / 'manifest.json')['sha256']
    files = {p.relative_to(root).as_posix(): digest(p) for p in sorted(root.rglob('*'))
             if p.is_file() and p != root / 'manifest.json'}
    check(files == wanted, 'artifact manifest')
    ids, outcomes = set(), {}
    for v, n in RUNS:
        meta = start['images'][v]
        check(meta['tag'] == 'docker.elastic.co/elasticsearch/elasticsearch:' + v and
              re.fullmatch(r'sha256:[0-9a-f]{64}', meta['id']), 'image tag or ID')
        uid, current = verify_one(root / f'{v}-{n}', v, n, meta['id'])
        check(uid not in ids, 'cluster reused')
        ids.add(uid)
        outcomes[v, n] = current
        print(json.dumps(current, indent=2))
    for v in VERSIONS:
        a, b = outcomes[v, 1], outcomes[v, 2]
        for key in ('build', 'http_records', 'bool', 'fields', 'numbers', 'totals'):
            check(a[key] == b[key], ('different result, hold', v, key))
        delta = {k: {m: round(b['cache'][k][m] - x, 6) for m, x in row.items()} for k, row in a['cache'].items()}
        print(json.dumps({'version': v, 'B_minus_A': delta}, indent=2))
    for key in ('bool', 'fields'):
        check(outcomes[VERSIONS[0], 1][key] == outcomes[VERSIONS[1], 1][key], ('different versions', key))
    print('Four fresh nodes checked. Review warnings, cache variation and scope before drawing conclusions.')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, default=HERE / 'captures')
    verify(parser.parse_args().output)
