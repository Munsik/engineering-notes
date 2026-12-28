"""Paired simulation. Import only the local recording harness, never the old runner."""
import gzip
import json
from pathlib import Path
import sys
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
BASE = HERE.parent
sys.path.insert(0, str(BASE))
import record
from protocol import D, ORIGINAL, RUNS, check, digest, save


def prior(version, n):
    with gzip.open(BASE / 'captures' / f'{version}-{n}' / 'http.jsonl.gz', 'rt') as f:
        rows = {r[3]: r for r in map(json.loads, f)}
    return rows


def sequence(version, n):
    rows = prior(version, n)
    # No DELETE or reindex. A fresh node has no user documents.
    for name, method, route in ORIGINAL[1:9]:
        old = rows['original.' + name]
        check(old[4:6] == [method, route], name)
        yield name, method, route, old[7]
    _, method, route = ORIGINAL[9]
    original = rows['original.simulate']
    check(original[4:6] == [method, route], 'simulate')
    doc = json.loads(original[7])
    check(len(doc['docs']) == 1 and '_id' not in doc['docs'][0], 'initial ID')
    doc['docs'][0]['_id'] = 'sample-1'
    variants = [('omitted', original[7]), ('supplied', json.dumps(doc))]
    for label, body in (variants if n == 1 else variants[::-1]):
        yield label, method, route, body
    yield 'count', 'GET', D + '/_count', None


def trial(_requests, trace, folder):
    v, n = folder.name.split('-')
    for label, method, route, body in sequence(v, int(n)):
        trace.call(label, method, route, body, ndjson=label == 'bulk')


def pinned():
    return {str(p.relative_to(BASE)): digest(p) for p in
            [HERE / 'compare.py', HERE / 'PLAN.md', HERE / 'PLAN.ko.md',
             BASE / 'record.py', BASE / 'protocol.py', BASE / 'captures/manifest.json']}


def verify(root):
    check(json.loads((root / 'pins.json').read_text()) == pinned(), 'source changed')
    for file, expected in json.loads((root / 'manifest.json').read_text())['sha256'].items():
        check(digest(root / file) == expected, file)
    ids = set()
    for version, n in RUNS:
        folder = root / f'{version}-{n}'
        with gzip.open(folder / 'http.jsonl.gz', 'rt') as f:
            lines = list(map(json.loads, f))
        check(len(lines) == 21 and all(r[8] == 200 for r in lines), folder.name)
        check([(r[3], r[4], r[5], r[7]) for r in lines[5:-5]] == list(sequence(version, n)), 'inputs')
        resp = {r[3]: json.loads(r[9]) for r in lines}
        meta = json.loads((folder / 'node.json').read_text())
        for stage in ('start', 'end'):
            info = {k: resp[stage + '.' + k] for k in record.META}
            uid = record.inspect_environment(info, version, meta['cluster'])
            if stage == 'start':
                check(uid not in ids, 'reused')
                first = uid
                ids.add(uid)
            check(first == uid, 'changed')
        omit, given = [resp[k]['docs'][0]['doc'] for k in ('omitted', 'supplied')]
        check(omit['executed_pipelines'] == given['executed_pipelines'] ==
              ['lab-remedy-restore', 'lab-remedy-default'], 'pipelines')
        check(omit['_source'] == given['_source'] and given['_source']['user']['name'] == 'kim', 'source')
        check(omit['_index'] == given['_index'] == D[1:], 'index')
        print(folder.name, omit.get('error', {}).get('reason'), given.get('error'), resp['count']['count'])
        check(omit['error']['type'] == 'document_parsing_exception' and '_id' in omit['error']['reason'], 'missing ID')
        check(not given.get('error') and given['_id'] == 'sample-1', 'supplied ID')
        check(resp['count']['count'] == 240, 'writes')


if __name__ == '__main__':
    if len(sys.argv) != 3 or sys.argv[1] not in ('capture', 'verify'):
        raise SystemExit('compare.py capture|verify DIRECTORY')
    root = Path(sys.argv[2])
    if sys.argv[1] == 'capture':
        pins = pinned()
        # The pinned harness controls local Docker lifecycle, endpoints and evidence logging.
        with patch.object(record, 'run_original', trial), patch.object(record.Trace, 'companion', lambda self: None):
            record.capture(root)
        save(root / 'pins.json', pins)
    verify(root)
