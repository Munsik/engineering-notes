"""Check evidence coverage only. Editorial judgment stays with the reviewer."""
from pathlib import Path
import re

CODES = [f"V{i:02}" for i in range(1, 12)]


def outstanding(matrix, entries, directory):
    articles = {row["slug"]: row for row in matrix}
    seen = set()
    pending = set(articles)
    for row in entries:
        slug = row["slug"]
        if slug in seen or slug not in articles:
            raise ValueError(("duplicate or unknown project record", slug))
        seen.add(slug)
        if any(row[k] not in ("P", "E") for k in CODES):
            raise ValueError(("missing or invalid review status", slug))
        note = (Path(directory) / row["evidence"]).resolve()
        if not note.is_relative_to(directory.resolve()) or note.suffix != ".md":
            raise ValueError(("evidence must be a local review", slug))
        text = note.read_text()
        for k in CODES:
            if row[k] == "E" and not re.search(rf"(?m)^- {k} +{re.escape(slug)} +\S.+$", text):
                raise ValueError(("no decision record", slug, k))
        if any(row[k] != articles[slug][k] for k in ("ko_sha256", "en_sha256")):
            print("Reopen changed project evidence:", slug)
            continue
        if all(row[k] == "E" for k in CODES):
            pending.remove(slug)
    return pending


def coverage_gaps(matrix, entries):
    """Run after outstanding(). Never infer decisions for missing or stale records."""
    by_slug = {row["slug"]: row for row in entries}
    for pair in matrix:
        slug = pair["slug"]
        row = by_slug.get(slug)
        if row is None:
            yield slug, "missing", tuple(CODES)
        elif any(pair[k] != row[k] for k in ("ko_sha256", "en_sha256")):
            yield slug, "stale", tuple(CODES)
        else:
            yield slug, "current", tuple(k for k in CODES if row[k] == "P")
