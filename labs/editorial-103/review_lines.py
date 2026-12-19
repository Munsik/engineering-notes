"""Map the frozen numeric triage list to a checkout. Requires full git history."""
from pathlib import Path
from difflib import SequenceMatcher
import re
import subprocess

if not __debug__:
    raise RuntimeError("Enable assertions")
root = Path(__file__).resolve().parents[2]
docs = Path('src/content/docs')
base = 'fb7ede4fee33ada9ce94ebf9e859972d6665610e'
report = root / 'planning/reviews/evidence-recheck.md'


def compare():
    paths = set()
    for row in report.read_text().split('## 편별 수치 재검토 위치')[-1].splitlines():
        if not row.startswith('| ['):
            continue
        label, ko, en = row.strip('|').split('|')
        p = Path(re.search(r'\]\(../../(src/[^)]+)\)',label)[1])
        assert p not in paths
        paths.add(p)
        counts = []
        changed = []
        for lang, field in [('',ko),('en',en)]:
            f = docs / lang / p.relative_to(docs)
            if field.strip()=='추가 표기 없음':
                counts.append(0)
                changed.append([])
                continue
            nums = list(map(int, re.search(r'\[([0-9, ]+)\]',field)[1].split(',')))
            assert nums==sorted(set(nums)) and f'/blob/{base}/{f}#L{nums[0]})' in field
            before = subprocess.check_output(['git','show',f'{base}:{f}'],cwd=root,text=True).splitlines()
            after = (root / f).read_text().splitlines()
            assert 1 <= nums[0] <= nums[-1] <= len(before)
            same = {n for a,b,length in SequenceMatcher(None,before,after,autojunk=False).get_matching_blocks()
                    for n in range(a+1,a+length+1)}
            counts.append(len(nums))
            changed.append(sorted(set(nums)-same))
        if sum(counts):
            yield p,counts,changed
    assert paths == {p.relative_to(root) for p in (root/docs).rglob('[0-9][0-9]-*.md')
                     if p.relative_to(root/docs).parts[0]!='en'}


if __name__=='__main__':
    rows = list(compare())
    for p,counts,edits in rows:
        print(p.relative_to(docs), *counts, *edits)
    total = sum(sum(counts) for _,counts,_ in rows)
    changed = sum(len(nums) for _,_,edits in rows for nums in edits)
    assert (len(rows),total)==(57,688)
    print('pairs',len(rows),'lines',total,'unchanged',total-changed,'edited or deleted',changed)
