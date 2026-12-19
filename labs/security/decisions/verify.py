"""Fresh double replay of all plans. Run from this directory without -O."""
import csv
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

from run import ROOT, write


def main():
    folders = sorted(ROOT.glob('[0-9][0-9]-*/plan.json'))
    numbers = [int(plan.parent.name[:2]) for plan in folders]
    if numbers != list(range(3, 37)):
        raise ValueError(f'Unexpected order {numbers}')
    cases = rules = observations = 0
    with TemporaryDirectory() as tmp:
        for plan in folders:
            folder = plan.parent
            data = json.loads(plan.read_text(encoding='utf-8'))
            assert data['sequence'] == folder.name[:2]
            ids = set(data['inputs'])
            assert ids == set(data['answers']) == set(data['cases'])
            assert set(data['rules']) == set(data['methods'])
            cases += len(ids)
            rules += len(data['rules'])
            expected = {(key, rule) for key in ids for rule in data['rules']}
            for i in (1, 2):
                target = Path(tmp) / folder.name / f'run{i}'
                write(folder, target)
                for filename in ('input.sha256', 'observations.csv'):
                    archived = folder / f'run{i}' / filename
                    assert archived.read_bytes() == (target / filename).read_bytes(), archived
                with (target / 'observations.csv').open(newline='') as handle:
                    rows = list(csv.DictReader(handle))
                assert {(r['case'], r['rule']) for r in rows} == expected
                assert len(rows) == len(expected)
                observations += len(rows)
        restore = ROOT / '35-restore-test'
        for i in (1, 2):
            result = subprocess.check_output([sys.executable, str(restore / 'restore.py')])
            assert result == (restore / f'restore{i}.csv').read_bytes()
    print(f'{len(folders)} plans, {cases} cases, {rules} predicates, '
          f'{observations} decisions over two runs, two restore suites matched')


if __name__ == '__main__':
    if not __debug__:
        raise ValueError('Run without -O')
    main()
