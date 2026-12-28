"""Resolve the repository links of every numbered page against a chosen base and its pinned commits."""
from collections import defaultdict
from pathlib import Path
import re
import subprocess
import sys
from urllib.parse import unquote, urlsplit

ROOT = Path(__file__).resolve().parents[2]
DOCS = ROOT/'src/content/docs'
PREFIX = 'https://github.com/Munsik/engineering-notes/'


def check(base):
    if not re.fullmatch('[a-f0-9]{40}',base):
        raise ValueError('Pass the full base commit ID')
    wanted = defaultdict(set)
    files = sorted(DOCS.rglob('[0-9][0-9]-*.md'))
    if len(files) != 206:
        raise ValueError('Check article count')
    for path in files:
        for url in re.findall(r'\]\((https?://[^ )]+)',path.read_text()):
            if not url.startswith(PREFIX):
                continue
            route = urlsplit(url[len(PREFIX):]).path
            if not route.startswith(('tree/','blob/')):
                continue
            kind, ref, name = route.split('/',2)
            if ref != 'main' and not re.fullmatch(r'[a-f0-9]{7,40}',ref):
                raise ValueError((path, 'unrecognized ref', ref))
            name = unquote(name).rstrip('/')
            if any(c in name for c in '\r\n\0'):
                raise ValueError((path,name))
            wanted[ref, name, kind].add(path.relative_to(DOCS))
    items = list(wanted)
    specs = ''.join(f"{base if ref == 'main' else ref}:{name}\n" for ref,name,_ in items)
    data = subprocess.run(['git','cat-file','--batch-check=%(objecttype)'],input=specs,
                          cwd=ROOT,check=True,text=True,capture_output=True)
    failures = []
    for key, actual in zip(items,data.stdout.splitlines(),strict=True):
        if key[2] != actual:
            failures.append((key,actual,sorted(map(str,wanted[key]))))
    if failures:
        raise ValueError(failures)
    moving = sum(1 for ref,_,_ in items if ref=='main')
    print(f'{len(files)} pages: {moving} paths on base {base}, {len(items)-moving} pinned.')
    print('Git objects and types only. Publication, anchors and meaning require separate review.')


if __name__ == '__main__':
    if len(sys.argv) != 2:
        raise SystemExit('python3 -B references.py BASE_COMMIT_SHA')
    check(sys.argv[1])
