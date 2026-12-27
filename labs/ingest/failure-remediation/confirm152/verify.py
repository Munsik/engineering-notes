"""Offline only. Validate the captured bodies without importing requests or running Elasticsearch."""
import argparse
import gzip
import json
from datetime import datetime, timedelta, timezone
from pathlib import Path

from protocol import (A, ALT_WRITE, CLONE, D, DS, F, HERE, META, MSEARCH, ORIGINAL,
                      RUNS, SEARCH, VERSIONS, alternate, check, digest, inspect_environment,
                      names_query, provenance)

BASE = datetime(2026, 11, 26, 10, tzinfo=timezone.utc)
ALL = set(range(300))
MAPPING = set(range(3, 300, 10))
PIPELINE = set(range(7, 300, 10))
BAD = MAPPING | PIPELINE
GOOD = ALL - BAD


def dt(value):
    return datetime.fromisoformat(value.replace('Z', '+00:00'))


def member(source, name):
    if name in source:
        return source[name]
    first, last = name.split('.', 1)
    return source.get(first, {}).get(last)


def original(i):
    message = f'broken line {i}' if i in PIPELINE else f'user=u{i} action=login'
    value = f'{i}kb' if i in MAPPING else {'bytes': i}
    return {'@timestamp': (BASE + timedelta(seconds=i)).strftime('%Y-%m-%dT%H:%M:%SZ'),
            'message': message, 'response': value}


def inspect_source(src, stage):
    i = int((dt(src['@timestamp']) - BASE).total_seconds())
    check(i in ALL and dt(src['@timestamp']) == BASE + timedelta(seconds=i), 'timestamp')
    expected = original(i)
    check(src['message'] == expected['message'], (stage, i, 'message'))
    check(member(src, 'user.name') == (None if i in PIPELINE else f'u{i}'), (stage, i, 'user'))
    check(member(src, 'event.action') == (None if i in PIPELINE else 'login'), (stage, i, 'action'))
    if i in MAPPING and stage == 'failure':
        check(src.get('response') == f'{i}kb', (stage, i, 'mapping source'))
    elif i in MAPPING:
        check('response' not in src and 'response.bytes' not in src, (stage, i, 'response'))
    else:
        check(member(src, 'response.bytes') == i, (stage, i, 'bytes'))
    converted = i in MAPPING and stage != 'failure'
    check(member(src, 'labels.response_raw') == (f'{i}kb' if converted else None), (stage, i, 'raw'))
    return i


def hits(reply, n):
    check(reply['timed_out'] is False and reply['_shards']['failed'] == 0, 'partial search')
    check(reply['hits']['total'] == {'value': n, 'relation': 'eq'}, ('total hits', n))
    rows = reply['hits']['hits']
    check(len(rows) == n and len({r['_id'] for r in rows}) == n, ('duplicate or missing hit', n))
    return rows


def inspect_hits(reply, wanted, stage):
    output = {}
    for hit in hits(reply, len(wanted)):
        src = hit['_source']
        if stage == 'failure':
            check(src['document']['index'] == DS, 'failure destination')
            i = inspect_source(src['document']['source'], stage)
            err = src['error']
            check(err['type'] == ('find_match' if i in PIPELINE else 'document_parsing_exception'), i)
            check(bool(err.get('pipeline')) == (i in PIPELINE), (i, 'error.pipeline'))
            check(err['message'] and dt(src['@timestamp']).tzinfo, (i, 'failure metadata'))
        else:
            i = inspect_source(src, stage)
        check(i not in output, ('repeated sequence', i))
        output[i] = (hit['_index'], hit['_id'], src)
    check(set(output) == wanted, ('sequence coverage', stage))
    return output


def bulk(reply, count, errors):
    check(reply['errors'] is errors and len(reply['items']) == count, 'bulk envelope')
    items = [x['create'] for x in reply['items']]
    check(len({x['_id'] for x in items}) == count, 'bulk IDs')
    for x in items:
        if errors:
            check(x['status'] == 409 and x.get('error') and x.get('failure_store') != 'used',
                  'unexpected retry outcome')
        else:
            check(x['status'] == 201 and not x.get('error') and x['_shards']['failed'] == 0,
                  'unexpected create outcome')
    return items


def read_trace(folder):
    bodies, sent = {}, {}
    endpoints = [('start.' + k, 'GET', v) for k, v in META.items()]
    for tag, method, path in ORIGINAL:
        if tag in ('rollover', 'cleanup'):
            before = tag == 'rollover'
            phase = 'before.' if before else 'after.'
            if before:
                endpoints.append((phase + 'count', 'GET', D + '/_count'))
            endpoints.extend([(phase + 'metadata', 'GET', '/_data_stream' + D),
                              (phase + 'mapping', 'GET', D + '/_mapping'),
                              (phase + 'data', 'POST', D + '/_search'),
                              (phase + 'failures', 'POST', F + '/_search')])
            if not before:
                endpoints.append(('values', 'POST', MSEARCH))
        endpoints.append(('original.' + tag, method, path))
    endpoints.extend([('companion.pipeline', 'PUT', CLONE), ('companion.stream', 'PUT', '/_data_stream' + A),
                      ('companion.bulk', 'POST', ALT_WRITE), ('companion.data', 'POST', A + '/_search'),
                      ('companion.repeat', 'POST', ALT_WRITE), ('companion.final', 'POST', A + '/_search'),
                      ('companion.metadata', 'GET', '/_data_stream' + A)])
    endpoints.extend(('end.' + k, 'GET', v) for k, v in META.items())
    with gzip.open(folder / 'http.jsonl.gz', 'rt', encoding='utf-8') as f:
        for n, (line, endpoint) in enumerate(zip(f, endpoints, strict=True), 1):
            seq, begin, end, tag, method, path, kind, data, status, raw = json.loads(line)
            check(seq == n and (tag, method, path) == endpoint and dt(begin) <= dt(end), (n, tag))
            check(status == (404 if tag == 'original.empty' else 200), (tag, status))
            ndjson = tag in ('original.bulk', 'values', 'companion.bulk', 'companion.repeat')
            check(kind == ('application/x-ndjson' if ndjson else 'application/json'), tag)
            sent[tag] = data if ndjson or data is None else json.loads(data)
            body = bodies[tag] = json.loads(raw)
            if status == 200:
                check(not body.get('error') and not body.get('timed_out'), tag)
                check(body.get('_shards', {}).get('failed', 0) == 0 and body.get('acknowledged', True), tag)
            if path.endswith('/_search') and tag != 'original.aggregates':
                check(sent[tag] == SEARCH, tag)
    return bodies, sent


def verify_run(folder, version, n, image):
    b, q = read_trace(folder)
    node = json.loads((folder / 'node.json').read_bytes())
    check((node['version'], node['run'], node['image']) == (version, n, image), 'wrong image or run')
    ids = [inspect_environment({k: b[prefix + k] for k in META}, version, node['cluster'])
           for prefix in ('start.', 'end.')]
    check(ids[0] == ids[1], 'identity drift')
    stream = q['original.bulk']
    expected = ''.join('{"create":{}}\n' + json.dumps(original(i)) + '\n' for i in range(300))
    check(stream == expected, 'bulk input changed')
    check(q['original.template']['template']['data_stream_options']['failure_store']['enabled'] is True,
          'failure store not enabled')
    check(q['original.repair']['processors'][0]['dissect']['ignore_failure'] is True, 'repair')
    check(q['original.reindex'] == {'source': {'index': DS + '::failures',
          'query': {'range': {'@timestamp': {'lte': 'now'}}}},
          'dest': {'index': DS, 'op_type': 'create', 'pipeline': 'lab-remedy-restore'}}, 'reindex request')
    items = bulk(b['original.bulk'], 300, False)
    check(b['before.count']['count'] == 240, 'initial target count')
    initial = inspect_hits(b['before.data'], GOOD, 'initial')
    failures = inspect_hits(b['before.failures'], BAD, 'failure')
    for i, item in enumerate(items):
        stored = failures[i] if i in BAD else initial[i]
        check((item['_index'], item['_id']) == stored[:2], (i, 'bulk-to-storage identity'))
        check((item.get('failure_store') == 'used') == (i in BAD), (i, 'failure_store flag'))
    roll = b['original.rollover']
    check(roll['rolled_over'] and roll['old_index'] != roll['new_index'], 'rollover')
    check({x[0] for x in failures.values()} == {roll['old_index']}, 'unexpected failure index')
    check(inspect_hits(b['after.failures'], BAD, 'failure') == failures, 'failure history changed')
    final = inspect_hits(b['after.data'], ALL, 'final')
    check(all(final[i] == initial[i] for i in GOOD), 'previously stored record changed')
    check(b['original.data_count']['count'] == 300 and b['original.history_count']['count'] == 60, 'counts')
    for key, field, count in [('raw_count', 'labels.response_raw', 30), ('user_count', 'user.name', 270)]:
        check(q['original.' + key] == {'query': {'exists': {'field': field}}}, field)
        check(b['original.' + key]['count'] == count, field)
    rx = b['original.reindex']
    check([rx[k] for k in ('total', 'created', 'version_conflicts', 'failures')] == [60, 60, 0, []],
          'reindex summary')
    check(all(rx.get(k, 0) == 0 for k in ('updated', 'deleted', 'noops')), 'unexpected reindex outcome')
    mode, = b['original.mode'].values()
    check(mode['settings']['index']['mode'] == 'logsdb', 'index mode')
    sim, = b['original.simulate']['docs']
    check(sim['doc']['executed_pipelines'] == ['lab-remedy-restore', 'lab-remedy-default'], 'simulation')
    check(q['values'] == names_query(), 'value probes')
    indices = list(range(300)) + sorted(MAPPING)
    for j, (i, result) in enumerate(zip(indices, b['values']['responses'], strict=True)):
        check(result.get('status', 200) == 200, (j, 'search status'))
        records = hits(result, 0 if i in PIPELINE else 1)
        if records:
            check((records[0]['_index'], records[0]['_id']) == final[i][:2], (i, 'search identity'))
    summary = json.loads((folder / 'summary.json').read_bytes())
    aggregates = b['original.aggregates']['aggregations']
    check({x['key']: x['doc_count'] for x in aggregates['kind']['buckets']} ==
          {'document_parsing_exception': 30, 'find_match': 30}, 'failure types')
    check(aggregates['no_pipeline']['doc_count'] == 30, 'missing pipeline count')
    check(summary['after']['index_mode'] == b['original.mode'] and
          summary['simulate']['source'] == sim['doc']['_source'] and
          summary['simulate']['index'] == sim['doc']['_index'], 'summary does not describe the run')
    del summary['after']['index_mode']
    for path in (LAB / 'results/remediation.json', LAB / '../../replay/results/failure1.json',
                 LAB / '../../replay/results/failure2.json'):
        historical = json.loads(path.read_bytes())
        del historical['after']['index_mode']
        check(summary == historical, ('historical summary mismatch', path.name))
    clone, payload = alternate(q['original.restore'], b['before.failures']['hits']['hits'])
    check(q['companion.pipeline'] == clone and q['companion.bulk'] == q['companion.repeat'] == payload,
          'companion changed')
    first = bulk(b['companion.bulk'], 60, False)
    retry = bulk(b['companion.repeat'], 60, True)
    target = inspect_hits(b['companion.data'], BAD, 'companion')
    check(inspect_hits(b['companion.final'], BAD, 'retry') == target, 'repeat changed data')
    for i, item, duplicate in zip(sorted(BAD, key=lambda x: failures[x][1]), first, retry, strict=True):
        check(item['_id'] == duplicate['_id'] == failures[i][1] == target[i][1], (i, 'companion identity'))
        check(item['_index'] == target[i][0] and item.get('failure_store') != 'used', 'companion target')
    print(folder.name, 'initial 240 + 60, reindex 60/60, final 300, user/raw 270/30, history 60,',
          'companion 60 creates and 60 conflicts, IDs retained by reindex',
          sum(final[i][1] == failures[i][1] for i in BAD))
    return ids[0]


def verify(root):
    recorded = json.loads((root / 'manifest.json').read_bytes())['sha256']
    files = {p.relative_to(root).as_posix(): digest(p) for p in root.rglob('*')
             if p.is_file() and p != root / 'manifest.json'}
    check(files == recorded and len(files) == 13, 'capture files or digests changed')
    start = json.loads((root / 'start.json').read_bytes())
    check(start['pins'] == provenance() and set(start['images']) == set(VERSIONS), 'input drift')
    ids = [verify_run(root / f'{v}-{n}', v, n, start['images'][v]['id']) for v, n in RUNS]
    check(len(set(ids)) == len(RUNS), 'runs were not on distinct clusters')
    print('Verified four independent cluster identities. No inference about the historical raw data.')


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('output', nargs='?', type=Path, default=HERE / 'captures')
    verify(p.parse_args().output)
