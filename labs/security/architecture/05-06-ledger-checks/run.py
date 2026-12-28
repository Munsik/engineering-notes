"""Local exercise. Read PLAN.md before using capture or verify. No network or live data."""
import argparse
import hashlib
import json
import platform
import sqlite3
from contextlib import closing
from pathlib import Path
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
FILES = ('PLAN.md', 'PLAN.ko.md', 'inputs.json', 'expected.json', 'run.py')


def check(ok, reason):
    if not ok:
        raise ValueError(reason)


def read(name):
    return json.loads((HERE / name).read_bytes())


def manifest():
    return {name: hashlib.sha256((HERE / name).read_bytes()).hexdigest() for name in FILES}


def rules(db, bits):
    check(len(bits) == 3 and set(bits) <= set('01?'), bits)
    args = [None if c == '?' else int(c) for c in bits]
    row = db.execute('''WITH f(signal,open_step,violation) AS (VALUES(?,?,?))
                        SELECT signal,signal AND open_step,open_step AND violation FROM f''',
                     args).fetchone()
    stage = bits[1]
    ordered = bits[2] if stage == '1' else stage
    return ''.join('?' if x is None else str(x) for x in row) + ordered


def ledger(db, key):
    return list(db.execute('SELECT state,stopped,posted,routed FROM payments WHERE id=?',
                           (key,)).fetchone())


def act(db, key, step, event, method):
    tick, action, *params = event
    state = ledger(db, key)[0]
    rev, attempt = db.execute('SELECT rev,attempt FROM payments WHERE id=?', (key,)).fetchone()
    pending = db.execute('SELECT version,command FROM inbox WHERE id=?', (key,)).fetchone()
    info = {'position': step, 'input': event, 'version': rev, 'attempt': attempt,
            'inbox_before': list(pending) if pending else None}
    if action == 'ask':
        check(not pending and len(params) == 1, event)
        signal, proof = params[0]
        open_step = '1' if state in ('pending', 'held') else '0'
        bits = signal + open_step + proof
        choices = rules(db, bits)
        verdict = choices[0 if method == 'alert' else 3]
        attempt += 1
        db.execute('UPDATE payments SET attempt=? WHERE id=?', (attempt, key))
        info.update(attempt=attempt, bits=bits, choices=choices, verdict=verdict)
        if state == 'stopped':
            outcome = 'closed'
        elif state == 'settled' and verdict == '0':
            db.execute('UPDATE payments SET routed=? WHERE id=?', (tick, key))
            outcome = 'review'
        else:
            command = {'1': 'stop', '0': 'release', '?': 'hold'}[verdict]
            db.execute('INSERT INTO inbox VALUES(?,?,?)', (key, rev, command))
            outcome = 'ask-' + command
    elif action == 'revise':
        db.execute('UPDATE payments SET rev=rev+1 WHERE id=?', (key,))
        outcome = 'new-version'
    elif action in ('analyst', 'apply'):
        if not pending:
            outcome = 'idle'
        elif action == 'analyst':
            outcome = 'no-authority'
        else:
            version, command = pending
            db.execute('DELETE FROM inbox WHERE id=?', (key,))
            if version != rev:
                outcome = 'stale'
            elif state == 'settled':
                db.execute('UPDATE payments SET routed=? WHERE id=?', (tick, key))
                outcome = 'late'
            else:
                new = {'stop': 'stopped', 'release': 'ready', 'hold': 'held'}[command]
                changed = db.execute("""UPDATE payments SET state=?, stopped=?
                                        WHERE id=? AND state IN ('pending','held')""",
                                     (new, tick if new == 'stopped' else None, key)).rowcount
                check(changed == 1, (key, event))
                outcome = command
    elif action in ('send', 'retry'):
        changed = db.execute("""UPDATE payments SET state='settled', posted=?
                                WHERE id=? AND state IN ('pending','ready')""", (tick, key)).rowcount
        outcome = 'posted' if changed else 'refused'
    else:
        raise ValueError(action)
    return info, outcome


def trace(cases, method):
    history, final = {}, {}
    with closing(sqlite3.connect(':memory:')) as db:
        db.executescript('''
          PRAGMA foreign_keys = ON;
          CREATE TABLE payments(id TEXT PRIMARY KEY, parent TEXT REFERENCES payments(id),
              state TEXT, stopped INTEGER, posted INTEGER, routed INTEGER,
              rev INTEGER DEFAULT 1, attempt INTEGER DEFAULT 0);
          CREATE TABLE inbox(id TEXT PRIMARY KEY REFERENCES payments(id),
              version INTEGER, command TEXT);
        ''')
        for key, parent, events in cases:
            db.execute("INSERT INTO payments(id,parent,state) VALUES(?,?,'pending')", (key, parent))
            db.commit()
            rows = history[key] = []
            for step, event in enumerate(events, 1):
                with db:
                    info, outcome = act(db, key, step, event, method)
                info.update(result=outcome, ledger=ledger(db, key))
                rows.append(info)
            check(db.execute('SELECT count(*) FROM inbox').fetchone() == (0,), key)
        for key, parent, events in cases:
            check(db.execute('SELECT parent FROM payments WHERE id=?', (key,)).fetchone() == (parent,), key)
            final[key] = ledger(db, key)
    return {'history': history, 'ledger': final}


def copy_db(source, dest):
    check(source.is_file() and not dest.exists(), 'copy endpoints')
    with closing(sqlite3.connect(source)) as src, closing(sqlite3.connect(dest)) as dst:
        src.backup(dst)


def snapshot(path):
    check(path.is_file(), 'missing database')
    with closing(sqlite3.connect(path)) as db:
        rows = [list(row) for row in db.execute('SELECT id,amount FROM entries ORDER BY id')]
        balance, = db.execute('SELECT balance FROM account').fetchall()
    return {'entries': rows, 'balance': balance[0]}


def restore(spec, folder):
    source, archive, clean, tested, renumbered = [
        folder / name for name in ('source', 'archive', 'clean', 'tested', 'renumbered')]
    with closing(sqlite3.connect(source)) as db, db:
        db.execute('CREATE TABLE entries(id INTEGER PRIMARY KEY, amount INTEGER)')
        db.execute('CREATE TABLE account(balance INTEGER)')
        db.executemany('INSERT INTO entries VALUES(?,?)', spec['source'])
        db.execute('INSERT INTO account SELECT SUM(amount) FROM entries')
    copy_db(source, archive)
    result = {'archive_before': snapshot(archive)}
    for target in (clean, tested, renumbered):
        copy_db(archive, target)
    before = result['probe_before'] = snapshot(tested)
    with closing(sqlite3.connect(tested)) as db, db:
        db.execute('INSERT INTO entries VALUES(?,?)', spec['probe'])
        db.execute('UPDATE account SET balance=balance+?', (spec['probe'][1],))
    after = result['probe_after'] = snapshot(tested)
    with closing(sqlite3.connect(renumbered)) as db, db:
        check(db.execute('UPDATE entries SET id=9 WHERE id=2').rowcount == 1, 'renumber')
    table = {'clean': clean, 'tested': tested, 'renumbered': renumbered}
    rows = result['checks'] = {}
    for key, available, which in spec['checks']:
        candidate = snapshot(table[which])
        statement = spec['statement'] if available else None
        saved = (after['entries'] == before['entries'] + [spec['probe']] and
                 after['balance'] == before['balance'] + spec['probe'][1])
        if statement is None:
            verdict = 'unknown'
        elif saved and before == statement and candidate == statement:
            verdict = 'review'
        else:
            verdict = 'hold'
        rows[key] = {'copy': which, 'statement': statement, 'candidate': candidate,
                     'probe_saved': saved, 'verdict': verdict}
    result['archive_after'] = snapshot(archive)
    return result


def capture(folder):
    folder.mkdir(exist_ok=False)
    inputs = read('inputs.json')
    with closing(sqlite3.connect(':memory:')) as db:
        boundary = {k: rules(db, v) for k, v in inputs['boundary'].items()}
    result = {'inputs': inputs, 'boundary': boundary,
              'environment': [platform.system(), platform.machine(), platform.python_version(),
                              sqlite3.sqlite_version]}
    for method in ('alert', 'checked'):
        result[method] = trace(inputs['payments'], method)
    with TemporaryDirectory(dir=folder) as scratch:
        result['restore'] = restore(inputs['restore'], Path(scratch))
    # Hash the answer key only after collecting all observations. Parse it only in verify.
    result['hashes'] = manifest()
    with (folder / 'capture.json').open('x', encoding='utf-8', newline='\n') as out:
        json.dump(result, out, sort_keys=True, indent=2)
        out.write('\n')


def verify_payments(actual, oracle, method):
    traces, final = actual[method]['history'], actual[method]['ledger']
    submitted = actual['inputs']['payments']
    keys = [row[0] for row in submitted]
    targets = oracle['targets']
    check(len(keys) == len(set(keys)) == 10 and len(submitted) == len(traces), 'payment count')
    check(sorted(keys) == sorted(sum(targets.values(), [])), 'target partition')
    check(set(keys) == set(traces) == set(final) == set(oracle['traces']), 'payment IDs')
    count = 0
    for key, parent, events in submitted:
        item = oracle['traces'][key]
        masks, results, ending = item.get('both') or item[method]
        seen = []
        expected = ['pending', None, None, None]
        inbox = None
        attempt, version = 0, 1
        for pos, (event, row, out) in enumerate(zip(events, traces[key], results.split(), strict=True), 1):
            tick, op, *params = event
            check(row['input'] == event and row['position'] == pos and row['result'] == out,
                  (method, key, pos, 'action', row, out))
            check(row['version'] == version and row['inbox_before'] == inbox, (method, key, pos, 'inbox'))
            if op == 'ask':
                attempt += 1
                seen.append(row['bits'] + '/' + row['choices'])
                check(row['bits'][::2] == params[0] and
                      row['verdict'] == row['choices'][0 if method == 'alert' else -1],
                      (method, key, pos, 'rule'))
            check(row['attempt'] == attempt, (method, key, pos, 'attempt'))
            if out.startswith('ask-'):
                inbox = [version, out[4:]]
            if op == 'apply':
                inbox = None
            if out == 'new-version':
                version += 1
            if out == 'stop':
                expected[0:2] = ['stopped', tick]
            elif out == 'hold':
                expected[0] = 'held'
            elif out == 'release':
                expected[0] = 'ready'
            elif out == 'posted':
                expected[0], expected[2] = 'settled', tick
            elif out in ('review', 'late'):
                expected[3] = tick
            check(row['ledger'] == expected, (method, key, pos, 'ledger', row['ledger'], expected))
            count += 1
        check(seen == masks.split() and inbox is None and final[key] == ending == expected,
              (method, key, 'final', seen, final[key]))
    stopped = {k for k, row in final.items() if row[1] is not None}
    routed = {k for k, row in final.items() if row[3] is not None}
    wanted = set(targets['stop'])
    check(set(targets['already_settled']) <= routed, (method, 'initial settlement'))
    print(method, 'events', count, 'stopped', sorted(stopped),
          'missed stops', sorted(wanted - stopped), 'wrong stops', sorted(stopped - wanted),
          'routed', sorted(routed), 'missed without route', sorted(wanted - stopped - routed))


def verify_restores(raw, template):
    for field in ('archive_before', 'archive_after', 'probe_before'):
        check(raw[field] == template['close'], field)
    check(raw['probe_after'] == template['debit'], 'probe')
    check(set(raw['checks']) == set(template['checks']) and len(raw['checks']) == 4, 'restore IDs')
    for key, (name, available, state, status) in template['checks'].items():
        check(raw['checks'][key] == {'copy': name, 'statement': template['close'] if available else None,
              'candidate': template[state], 'probe_saved': True, 'verdict': status}, ('restore', key))
    print('candidates', {k: v['verdict'] for k, v in raw['checks'].items()})


def verify(left, right):
    a, b = left / 'capture.json', right / 'capture.json'
    check(not a.samefile(b), 'distinct output files required')
    raw = a.read_bytes()
    check(raw == b.read_bytes(), 'runs differ, retain both')
    data = json.loads(raw)
    check(data['hashes'] == manifest() and data['inputs'] == read('inputs.json'), 'input drift')
    expected = read('expected.json')
    check(data['boundary'] == expected['boundary'], ('boundary', data['boundary']))
    print('environment', data['environment'], 'boundary', data['boundary'])
    for method in ('alert', 'checked'):
        verify_payments(data, expected, method)
    verify_restores(data['restore'], expected['restore'])
    print('Matched the preregistered observations including negative cases. SHA-256',
          hashlib.sha256(raw).hexdigest())


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest='mode', required=True)
    commands.add_parser('capture').add_argument('folder', type=Path)
    verify_args = commands.add_parser('verify')
    verify_args.add_argument('left', type=Path)
    verify_args.add_argument('right', type=Path)
    args = parser.parse_args()
    if args.mode == 'capture':
        capture(args.folder)
    else:
        verify(args.left, args.right)
