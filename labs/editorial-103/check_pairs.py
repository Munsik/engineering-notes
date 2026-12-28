"""Offline inventory for numbered Markdown notes, not a rights or translation verdict."""
import re
from collections import Counter
from pathlib import Path
from urllib.parse import unquote

if not __debug__:
    raise RuntimeError("Keep assertions enabled")
root = Path(__file__).resolve().parents[2]
docs = root / "src/content/docs"
assets = root / "src/assets"
articles = [p for p in sorted(docs.rglob("[0-9][0-9]-*.md")) if p.relative_to(docs).parts[0] != "en"]
images = Counter()
blocks = Counter()
illustrated = 0


def inventory(path):
    body = path.read_text()
    assert body.count('id="key-takeaway"') == 1, path
    assert not re.search(r'^draft:\s*true', body.split('---')[1], re.M), path
    assert '—' not in body, path
    # Only fenced examples and inline Markdown images in the existing article format.
    code = re.findall(r'^```([^\n]*)\n[\s\S]*?^```', body, re.M)
    text = re.sub(r'^```[^\n]*\n[\s\S]*?^```', '', body, flags=re.M)
    assert not re.search(r'<(?:img|picture)\b', text, re.I), path
    references = re.findall(r'!\[([^\]]*)\]\(([^)]+)\)', text)
    assert text.count('![') == len(references), path
    local = []
    for alt, raw in references:
        target = (path.parent / unquote(raw)).resolve()
        assert alt.strip() and target.is_file() and target.is_relative_to(assets), (path, raw)
        local.append(target.relative_to(assets))
    return local, code


for article in articles:
    en = docs / 'en' / article.relative_to(docs)
    local, languages = inventory(article)
    assert (local, languages) == inventory(en), article
    illustrated += bool(local)
    images.update(local)
    blocks.update(languages)
print(len(articles), "pairs,", illustrated, "illustrated pairs,", len(images), "local assets")
print(sum(images.values()), "image references and", sum(blocks.values()), "fenced blocks per language")
for path, count in sorted(images.items()):
    print(path, count)
