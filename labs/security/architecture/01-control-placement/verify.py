"""Score the receiver independently and export a replay for both languages."""
import csv
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
PUBLIC = ROOT.parents[3] / 'public/labs/control-placement/replay.json'
# Policy labels fixed by hand, not read by the sender or receiver.
LABEL = dict(D1='normal', B1='normal', P1='normal', D2='expired', B2='expired',
             P2='expired', B3='hold', P3='hold', D3='expired')
EXPECTED = {
    'intake': (3, 3, 2), 'source': (3, 3, 2), 'desk': (3, 2, 2),
    'shared': (3, 1, 1), 'direct': (3, 2, 1), 'all': (3, 0, 0)
}


def load(path):
    with path.open() as f:
        return list(csv.DictReader(f))


def verify(folder):
    sender = load(folder / 'sender.csv')
    receipts = load(folder / 'receiver.csv')
    assert len(sender) == 77 and len(receipts) == 48
    by_number = {r['number']: r for r in receipts}
    assert len(by_number) == len(receipts)
    result = {}
    for row in sender:
        trial, job = row['trial'], row['id']
        if row['ack']:
            ref = by_number[row['ack']]
            assert (trial, job) == (ref['trial'], ref['job'])
        matches = [r for r in receipts if (trial, job, row['route'], row['dispatch'], row['version'])
                   == (r['trial'], r['job'], r['route'], r['minute'], r['version'])]
        assert len(matches) == int(row['http'] in ('201', 'unknown'))
        if row['http'] == '201':
            assert matches[0]['number'] == row['ack']
        result.setdefault(trial, []).append(dict(row, receipt=matches[0]['number'] if matches else ''))
    for trial, expected in EXPECTED.items():
        rows = result[trial]
        assert [r['id'] for r in rows] == list(LABEL)
        accepted = [r['job'] for r in receipts if r['trial'] == trial]
        counts = tuple(sum(LABEL[k] == label for k in accepted)
                       for label in ('normal', 'expired', 'hold'))
        assert counts == expected and 'D3' not in accepted
        assert [r['id'] for r in rows if r['receipt']] == accepted
        if trial == 'all':
            assert [r['decision'] for r in rows] == [
                'send', 'send', 'send', 'deny', 'deny', 'deny', 'hold', 'hold', 'deny']
        print(trial, counts, ' '.join(accepted))
    checks = {'early': 'E V X', 'dispatch': 'X', 'reuse9': 'H', 'recheck9': 'H',
              'reuse10': 'H', 'recheck10': '', 'route': 'R R', 'business': 'R', 'outage': 'P1'}
    for trial, jobs in checks.items():
        assert [r['job'] for r in receipts if r['trial'] == trial] == jobs.split()
    for trial in ('route', 'business'):
        first, second = result[trial]
        assert first['http'] == 'unknown' and not first['ack'] and first['receipt']
        assert (first['receipt'] == second['ack']) == (trial == 'business')
    assert [r['decision'] for r in result['outage']] == ['hold', 'hold', 'send', 'deny', 'deny']
    return {'labels': LABEL, 'trials': result}


if __name__ == '__main__':
    if not __debug__:
        raise RuntimeError('Run without -O')
    folders = [Path(x) for x in sys.argv[1:] if x != '--export'] or [ROOT/'run1', ROOT/'run2']
    a, b = folders
    for name in ('sender.csv', 'receiver.csv'):
        assert (a/name).read_bytes() == (b/name).read_bytes()
    data = verify(a)
    assert verify(b) == data
    # One record per line, generated from the raw pair. Do not maintain a JS policy engine.
    text = json.dumps(data, ensure_ascii=False).replace('}, {', '},\n{') + '\n'
    if '--export' in sys.argv:
        PUBLIC.write_text(text)
    else:
        assert PUBLIC.read_text() == text
    print('Two identical runs. Replay verified.')
