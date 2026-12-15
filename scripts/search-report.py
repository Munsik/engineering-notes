"""Summarize local Search Console page exports and manual citation checks.

No network access. See planning/search-measurement.md for input formats.
"""
import argparse
import csv
from collections import defaultdict
from pathlib import Path
from urllib.parse import urlsplit


def percent(numerator, denominator):
    return f"{100 * numerator / denominator:.2f}%" if denominator else "—"


def rows(path):
    with path.open(encoding="utf-8-sig", newline="") as file:
        yield from csv.DictReader(file)


def summarize_pages(path, root):
    columns = [
        ("Top pages", "Pages", "인기 페이지", "페이지", "상위 페이지"),
        ("Clicks", "클릭수", "클릭 수"),
        ("Impressions", "노출", "노출수", "노출 수"),
    ]
    groups = {"ko": {}, "en": {}}
    for row in rows(path):
        url, clicks, impressions = [
            next((row[k] for k in keys if k in row), None) for keys in columns
        ]
        if None in (url, clicks, impressions) or not url.startswith(root):
            raise ValueError(f"{path}: check the Pages CSV headers and property URL")
        relative = urlsplit(url[len(root):]).path
        bucket = groups["en" if relative.split("/")[0] == "en" else "ko"]
        if url in bucket:
            raise ValueError(f"{path}: duplicate URL in Pages export")
        c, n = (int(x.replace(",", "")) for x in (clicks, impressions))
        if not 0 <= c <= n:
            raise ValueError(f"{path}: invalid counts")
        bucket[url] = c, n
    print(f"\n{path.name} (page totals)")
    for language, pages in groups.items():
        clicks = sum(c for c, _ in pages.values())
        impressions = sum(n for _, n in pages.values())
        visible = sum(n > 0 for _, n in pages.values())
        print(f"{language}: {visible} visible URLs, {clicks} clicks, "
              f"{impressions} impressions, CTR {percent(clicks, impressions)}")
        for url, (c, n) in sorted(pages.items(), key=lambda item: -item[1][1]):
            if n and not c:
                print(f"  {n} impressions without clicks: {url}")


def summarize_citations(path, root):
    groups = defaultdict(dict)
    for row in rows(path):
        key = (row["date"], row["engine"], row["language"])
        question = row["question_id"]
        if not all(key) or not question or question in groups[key]:
            raise ValueError("Expected one completed answer per date, engine, language and question")
        if row["result"] == "skipped":
            continue
        if row["result"] not in ("cited", "miss"):
            raise ValueError("Expected cited, miss or skipped")
        cited = row["result"] == "cited"
        if cited != row["source_url"].startswith(root):
            raise ValueError("Check whether citation status matches the source URL")
        groups[key][question] = cited
    for key, samples in sorted(groups.items()):
        hits = sum(samples.values())
        print(*key, f"citations {hits}/{len(samples)}", percent(hits, len(samples)))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("pages", nargs="*", type=Path)
    parser.add_argument("--citations", type=Path)
    parser.add_argument("--root", default="https://munsik.github.io/engineering-notes/")
    args = parser.parse_args()
    if not args.pages and not args.citations:
        parser.error("Provide at least one Pages CSV or --citations")
    root = args.root.rstrip("/") + "/"
    for path in args.pages:
        summarize_pages(path, root)
    if args.citations:
        summarize_citations(args.citations, root)
