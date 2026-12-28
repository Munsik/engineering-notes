"""Offline synthetic observations. See PLAN.md before running or interpreting."""
import argparse
import csv
import hashlib
import json
import platform
import sqlite3
from contextlib import closing
from pathlib import Path

HERE = Path(__file__).resolve().parent
FILES = ('run.py', 'events.tsv', 'expected.json', 'PLAN.md', 'PLAN.ko.md')
VECTORS = {
    '03': '0100 1111 1110 1011 1100 111? 1110 11?1 ?110 110?'.split(),
    '04': '1100 0?11 0?01 0?10 1001 1100 0?1? ??11 1?11 1101'.split(),
}
SQL = {
    '03': '''WITH f(network,reader,proxy,scope_ok) AS (VALUES(?,?,?,?))
             SELECT network, network AND reader AND (NOT proxy OR scope_ok) FROM f''',
    '04': '''WITH f(online,grant_ok,limited,fallback) AS (VALUES(?,?,?,?))
             SELECT NOT online OR grant_ok,
                    CASE WHEN online THEN grant_ok WHEN limited AND fallback THEN 1 END FROM f''',
}


def check(ok, reason):
    if not ok:
        raise ValueError(reason)


def decide(db, topic, bits):
    """Two archived predicates and a separate ordered policy. No answer key."""
    check(len(bits) == 4 and set(bits) <= set('01?'), bits)
    values = [None if c == '?' else int(c) for c in bits]
    first, third = db.execute(SQL[topic], values).fetchone()
    a, b, c, d = bits
    if topic == '03':
        if '0' in (a, b):
            result = '0'
        elif '?' in (a, b, c):
            result = '?'
        else:
            result = '1' if c == '0' else d
    elif a == '1':
        result = b
    else:
        result = '1' if a == '0' and c == d == '1' else '?'
    return ['?' if x is None else str(x) for x in (first, third)] + [result]


def fixtures():
    with (HERE / 'events.tsv').open(encoding='utf-8', newline='') as f:
        return list(csv.DictReader(f, delimiter='\t'))


def service(db, r, granted):
    """Read one toy row or insert a one-unit marker. Delivery is a separate step."""
    attempt, task, event = r['id'], r['task'], r['event']
    request = attempt.split('.')[0]
    made = shown = late = '-'
    if event == 'resume':
        check(db.execute('SELECT task FROM jobs WHERE id=?', (request,)).fetchone() == (task,), attempt)
        db.execute('DELETE FROM jobs WHERE id=?', (request,))
    if granted and event == 'schedule':
        db.execute('INSERT INTO jobs VALUES(?,?)', (request, task))
        made = 'queued'
    elif granted:
        if task == 'P':
            target = 'Q4' if event == 'swap' else request
            cur = db.execute('INSERT OR IGNORE INTO markers VALUES(?,?)', (target, attempt))
            made = target if cur.rowcount == 1 else 'dup'
        else:
            target = 'X' if event == 'swap' else task
            made, = db.execute('SELECT payload FROM records WHERE id=?', (target,)).fetchone()
        if event == 'delay':
            db.execute('INSERT INTO delayed VALUES(?,?,?)', (request, attempt, made))
        else:
            shown = made
    # Delayed replies belong to the earlier attempt, even after a later denial.
    if event == 'recover':
        old = db.execute('SELECT origin,body FROM delayed WHERE id=?', (request,)).fetchone()
        if old:
            late = '='.join(old)
            db.execute('DELETE FROM delayed WHERE id=?', (request,))
    db.commit()
    return [made, shown, late]


def trace(events, index):
    with closing(sqlite3.connect(':memory:')) as db:
        db.executescript("""
            PRAGMA temp_store=MEMORY;
            CREATE TABLE records(id TEXT PRIMARY KEY, payload TEXT);
            INSERT INTO records VALUES('L','L'),('X','X'),('B','B');
            CREATE TABLE jobs(id TEXT PRIMARY KEY, task TEXT);
            CREATE TABLE markers(id TEXT PRIMARY KEY, origin TEXT);
            CREATE TABLE delayed(id TEXT PRIMARY KEY, origin TEXT, body TEXT);
        """)
        observations = []
        for r in events:
            task, bits = r['task'], r['input']
            check(task in ('L', 'X', 'P', 'B'), r)
            check(r['event'] in ('now', 'schedule', 'resume', 'delay', 'recover', 'swap'), r)
            if r['until'] != '-':
                check(task == 'B' and bits.endswith('*'), r)
                bits = bits[:3] + str(int(int(r['tick']) < int(r['until'])))
            decision = decide(db, '03' if task in ('L', 'X') else '04', bits)[index]
            outcome = service(db, r, decision == '1')
            observations.append([r['id'], bits, decision, *outcome])
        for statement in ('SELECT count(*) FROM delayed', 'SELECT count(*) FROM jobs'):
            check(db.execute(statement).fetchone() == (0,), 'unfinished work')
        ledger = dict(db.execute('SELECT id,origin FROM markers ORDER BY id'))
    return {'events': observations, 'ledger': ledger}


def manifest():
    return {name: hashlib.sha256((HERE / name).read_bytes()).hexdigest() for name in FILES}


def capture(destination):
    destination.mkdir(exist_ok=False)
    with closing(sqlite3.connect(':memory:')) as db:
        frames = {topic: [[key, bits, *decide(db, topic, bits)]
                          for key, bits in zip('ABCDEFGHIJ', group, strict=True)]
                  for topic, group in VECTORS.items()}
    events = fixtures()
    result = {'environment': [platform.system(), platform.machine(), platform.python_version(),
                              sqlite3.sqlite_version],
              'frames': frames, 'inputs': events,
              'first': trace(events, 0), 'ordered': trace(events, 2)}
    # The oracle is hashed after the last simulated action. Only verify parses it.
    result['hashes'] = manifest()
    with (destination / 'capture.json').open('x', encoding='utf-8', newline='\n') as out:
        json.dump(result, out, indent=2, sort_keys=True)
        out.write('\n')


def verify(left, right):
    a, b = left / 'capture.json', right / 'capture.json'
    check(not a.samefile(b), 'supply two distinct captures')
    raw = a.read_bytes()
    check(raw == b.read_bytes(), 'different captures, keep both for review')
    actual = json.loads(raw)
    check(actual['hashes'] == manifest() and actual['inputs'] == fixtures(), 'input drift')
    oracle = json.loads((HERE / 'expected.json').read_bytes())
    for topic, target in oracle['frames'].items():
        rows = actual['frames'][topic]
        check([x[:2] for x in rows] == [list(p) for p in zip('ABCDEFGHIJ', VECTORS[topic], strict=True)], topic)
        for field, column in (('first', 2), ('rule3', 3), ('ordered', 4)):
            check(''.join(row[column] for row in rows) == target[field], (topic, field))
        print(topic, 'rule3 vs ordered', [row[0] for row in rows if row[3] != row[4]])
    keys = [r['id'] for r in actual['inputs']]
    check(len(set(keys)) == len(keys) == 26 and keys == [r[0] for r in oracle['events']], 'event IDs')
    masks = {r['id']: r['input'] for r in actual['inputs']}
    for name, col in (('first', 2), ('ordered', 3)):
        observed, exceptions = actual[name], []
        for row, reference in zip(observed['events'], oracle['events'], strict=True):
            signature = ':'.join(row[2:])
            check(row[0] == reference[0] and signature == reference[col], (name, row, reference))
            check(row[1] == oracle['clock'].get(row[0], masks[row[0]]), ('resolved input', row))
            if signature != reference[1]:
                exceptions.append(row[0])
        ledger = observed['ledger']
        check(ledger == oracle['ledgers'][name], (name, ledger))
        wanted = oracle['ledgers']['policy']
        changed = sorted(k for k in ledger.keys() | wanted.keys() if ledger.get(k) != wanted.get(k))
        print(name, 'policy discrepancies', exceptions, 'different ledger keys or origins', changed)
    print('Matched the registered observations, including negative controls. SHA-256', hashlib.sha256(raw).hexdigest())


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    modes = parser.add_subparsers(dest='mode', required=True)
    modes.add_parser('capture').add_argument('new_directory', type=Path)
    command = modes.add_parser('verify')
    command.add_argument('left', type=Path)
    command.add_argument('right', type=Path)
    args = parser.parse_args()
    if args.mode == 'capture':
        capture(args.new_directory)
    else:
        verify(args.left, args.right)
