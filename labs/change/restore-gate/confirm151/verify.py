"""Offline input and evidence checks. This file has no service or Docker client."""
import argparse
import json
import re
from pathlib import Path

from cases import CPU, HEAP, MEMORY, POLL_LIMIT, VERSIONS, calls, image, manifest

# Ledger at cutoff and expected query results are specified independently of ES responses.
INITIAL = {'A': {'seq': 1, 'status': 'paid'}}
NEW = {'B': {'seq': 1, 'status': 'paid'}}
TARGET = {'A': {'seq': 2, 'status': 'cancelled'}, **NEW}
PAID = {'term': {'status': 'paid'}}
LETTERS = ('ab', 'ac', 'ab')
DATES = ('12/14/2026', '2026-12-14')


def check(value, message):
    if not value:
        raise ValueError(message)


def inputs(version):
    rows = list(calls(version))
    req = {k: (m, p, b) for k, m, p, b in rows}
    check(len(rows) == len(req) == (28 if version == '9.5.5' else 34), 'request set')
    for method, path, body in req.values():
        check(method in ('GET', 'PUT', 'POST') and '://' not in path and '..' not in path, path)
        check(json.loads(json.dumps(body)) == body, 'body')
    check(req['order-a'][2] == INITIAL['A'] and req['write-B'][2] == TARGET['B']
          and req['write-A'][2] == TARGET['A'], 'ledger')
    for step, selected in [('short', 'orders151'), ('full', 'orders151,events151-orders')]:
        check(req['accept-'+step] == ('PUT', f'_snapshot/fixture151/{step}?wait_for_completion=false',
              {'indices': selected, 'include_global_state': False, 'feature_states': ['none']}), step)
    for phase in ('restored', 'partial', 'replayed'):
        check(req[phase+'-paid'][2]['query'] == PAID, phase)
    check(req['pattern-control'][2] == {'tokenizer': {'type': 'simple_pattern', 'pattern': '[a-z]+'},
           'text': 'abac xx ab'}, 'control')
    check(req['pattern-letters'][2] ==
              {'tokenizer': {'type': 'simple_pattern', 'pattern': 'ab|ac'}, 'text': 'abac xx ab'}, 'letter input')
    if version == '9.6.0':
        check(req['pattern-letters-index'][2] == {'analyzer': 'a1', 'text': 'abac'}, 'short letter input')
    check(req['pattern-dates'][2] == {'tokenizer': {'type': 'simple_pattern',
              'pattern': '[0-9]{2}/[0-9]{2}/[0-9]{4}|[0-9]{4}-[0-9]{2}-[0-9]{2}'},
              'text': 'on 12/14/2026 and 2026-12-14'}, 'date input')
    return rows


def hits(result, expected):
    result_hits = result['hits']
    check(not result['timed_out'] and result['_shards']['failed'] == 0, 'failed or timed out search')
    check(result_hits['total'] == {'value': len(expected), 'relation': 'eq'}, 'total')
    raw = result_hits['hits']
    check(len(raw) == len(expected) and all(h['_index'] == 'recovered151' for h in raw), 'hit scope')
    check({h['_id']: h['_source'] for h in raw} == expected, 'order id, revision or status differs')


def healthy(result):
    check(result['status'] == 'green' and result['timed_out'] is False
          and result['active_primary_shards'] == 1 and result['number_of_nodes'] == 1, 'index health')


def verify(path, version, attempt):
    header, *records, trailer = [json.loads(x) for x in path.read_text(encoding='utf-8').splitlines()]
    check(header['version'] == version and header['tag'] == image(version)
          and header['attempt'] == attempt and header['manifest'] == manifest()
          and header['network'] == 'none' and header['cpu'] == CPU
          and header['memory_mib'] == MEMORY and header['heap_mib'] == HEAP
          and re.fullmatch(r'sha256:[0-9a-f]{64}', header['digest']), 'source or environment mismatch')
    check(trailer.get('done') is True, 'incomplete capture')
    found, cursor, discrepancies = {}, 0, []
    for name, method, uri, body in inputs(version):
        poll = name.startswith('poll-')
        for _ in range(POLL_LIMIT if poll else 1):
            r = records[cursor]
            cursor += 1
            check((r['step'], r['method'], r['path'], r['body']) == (name, method, uri, body), name+' request')
            expected_http = 201 if name in ('order-a', 'event', 'write-B') else 200
            res = r['response']
            if name.startswith('pattern-'):
                negative = version == '9.5.5' and name in ('pattern-letters', 'pattern-dates')
                if negative:
                    if r['status'] != 400 or 'please determinize the incoming automaton first' not in json.dumps(res):
                        discrepancies.append(f'{name}: expected a determinization error, got {r["status"]} {res}')
                elif r['status'] != 200 or 'error' in res or 'non_json_body' in res:
                    discrepancies.append(f'{name}: expected success, got {r["status"]} {res}')
                found[name] = res
                break
            check(r['status'] == expected_http and 'error' not in res and 'non_json_body' not in res,
                  f'{name} HTTP {r["status"]}. Preserve and review the observed result.')
            if poll:
                snap, = res['snapshots']
                check(snap['snapshot'] == name[5:] and snap['state'] in ('IN_PROGRESS', 'SUCCESS'), name)
                if snap['state'] == 'IN_PROGRESS':
                    continue
            found[name] = res
            break
        check(name in found, name+' incomplete')
    check(cursor == len(records), 'unexpected rows')
    root = found['root']
    check(root['version']['number'] == version and root['version']['build_type'] == 'docker'
          and re.fullmatch(r'[a-f0-9]{40}', root['version']['build_hash']) and root['cluster_uuid'] not in ('', '_na_'), 'version')
    check(found['license']['license'] == {'type': 'basic', 'status': 'active'}, 'license')
    node, = found['node']['nodes'].values()
    check(node['os']['allocated_processors'] == CPU and node['jvm']['mem']['heap_max_in_bytes'] == HEAP*2**20,
          'CPU or heap')
    check(all(node['settings']['xpack'][k]['enabled'] == 'false' for k in ('security', 'ml')), 'settings')
    warnings = found['deprecations']
    check(isinstance(warnings, dict) and 'index_settings' in warnings, 'missing deprecation response')
    for op in ('repository', 'order-index', 'template', 'stream'):
        check(found[op]['acknowledged'] is True, op)
    for op, identifier, result in [('order-a', 'A', 'created'), ('event', 'receipt', 'created'),
                                   ('write-B', 'B', 'created'), ('write-A', 'A', 'updated')]:
        doc = found[op]
        check(doc['_id'] == identifier and doc['result'] == result and doc['_shards']['failed'] == 0, op)
    stream, = found['inventory']['data_streams']
    backing, = stream['indices']
    backing_name = backing['index_name']
    check(stream['name'] == 'events151-orders' and found['event']['_index'] == backing_name, 'inventory')
    for key, expected_streams, indices in [('short', [], {'orders151'}),
                                           ('full', ['events151-orders'], {'orders151', backing_name})]:
        check(found['accept-'+key].get('accepted') is True, 'acceptance '+key)
        snap, = found['poll-'+key]['snapshots']
        check(snap['state'] == 'SUCCESS' and not snap.get('failures') and not snap.get('feature_states')
              and snap.get('include_global_state') is not True,
              'snapshot '+key)
        check(snap.get('data_streams', []) == expected_streams and set(snap['indices']) == indices, 'contents '+key)
        check(snap['shards'] == {'total': len(indices), 'successful': len(indices), 'failed': 0}, 'shards '+key)
    restored = found['restore']['snapshot']
    check(restored['indices'] == ['recovered151'] and
          restored['shards'] == {'total': 1, 'successful': 1, 'failed': 0}, 'selective restore')
    healthy(found['health'])
    for phase, all_rows, paid in [('restored', INITIAL, INITIAL), ('partial', {**INITIAL, **NEW}, {**INITIAL, **NEW}),
                                  ('replayed', TARGET, NEW)]:
        hits(found[phase+'-all'], all_rows)
        hits(found[phase+'-paid'], paid)
    print(path.name, 'records', cursor, 'cluster', root['cluster_uuid'], 'build', root['version']['build_hash'],
          'deprecations', json.dumps(warnings, sort_keys=True), 'inventory short/full 1/2; paid IDs A,AB,B')
    check(not discrepancies, '\n'.join(discrepancies))
    check([r['token'] for r in found['pattern-control']['tokens']] == ['abac', 'xx', 'ab'], 'pattern control')
    if version == '9.6.0':
        for label, first, second in [('letters', LETTERS, LETTERS[:2]), ('dates', DATES, DATES)]:
            k = 'pattern-'+label
            for which, tokens in [(k, first), (k+'-index', second)]:
                check(tuple(v['token'] for v in found[which]['tokens']) == tokens, which)
            check(found[k+'-create']['acknowledged'] and found[k+'-create']['shards_acknowledged'], k)
            healthy(found[k+'-health'])
    print(path.name, 'tokenizer outcomes match the plan')
    return root['cluster_uuid'], (header['digest'], root['version']['build_hash'])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument('--plan', action='store_true')
    group.add_argument('--raw', type=Path)
    opts = parser.parse_args()
    if opts.plan:
        for v in VERSIONS:
            print(v, len(inputs(v)), 'steps including two polling steps')
        print(json.dumps(manifest(), sort_keys=True))
        return
    identities, builds, failures = set(), set(), []
    for v in VERSIONS:
        pair = set()
        for n in (1, 2):
            record = opts.raw/f'{v}-run{n}.jsonl'
            try:
                uuid, fingerprint = verify(record, v, n)
            except (OSError, KeyError, ValueError, TypeError, IndexError) as exc:
                failures.append(f'{record.name}: {exc}')
                continue
            check(uuid not in identities, 'reused cluster')
            identities.add(uuid)
            pair.add(fingerprint)
        if len(pair) != 1:
            failures.append(v+' no complete pair with a consistent build')
        builds.update(pair)
    if failures:
        raise SystemExit('\n'.join(failures))
    check(len(builds) == 2, 'same image and build under different versions')
    print('All four independent records match the predeclared checks.')


if __name__ == '__main__':
    main()
