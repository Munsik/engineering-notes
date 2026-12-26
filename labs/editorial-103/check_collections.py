"""Check bilingual collection coverage and navigation, without judging prose."""
from collections import Counter
from pathlib import Path
import re

if not __debug__:
    raise RuntimeError("Keep assertions enabled")

docs = Path(__file__).resolve().parents[2] / "src/content/docs"
pattern = "[0-9][0-9]-*.md"


def index_entries(file, names):
    text = file.read_text()
    internal = [url for url in re.findall(r"\]\(([^)]+)\)", text)
                if not url.startswith(("https://", "http://"))]
    # Direct article entries are distinct from FAQ links into a subsection.
    for slug in names:
        assert slug + "/" in internal, (file, slug)
    # Heading IDs and FAQ text are localized. Check paths, not literal fragments.
    destinations = Counter(url.split("#")[0] for url in internal)
    return destinations, len(re.findall(r"^\| ", text, re.M)), len(re.findall(r"^### ", text, re.M))


ko = {p.relative_to(docs) for p in docs.rglob(pattern) if p.relative_to(docs).parts[0] != "en"}
en = {p.relative_to(docs / "en") for p in (docs / "en").rglob(pattern)}
assert ko == en, ko ^ en
collections = {p.parent for p in ko}
for group in sorted(collections):
    names = sorted(p.stem for p in ko if p.parent == group)
    a, b = [index_entries(folder / group / "index.md", names) for folder in (docs, docs / "en")]
    assert a == b, (group, a, b)
    print(group, len(names), "articles,", a[1], "table lines,", a[2], "level-three headings")
print(len(ko), "article pairs,", len(collections), "collection pairs")
