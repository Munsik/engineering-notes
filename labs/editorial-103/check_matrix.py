"""Fail on drift in the frozen editorial evidence. This cannot certify prose."""
from collections import Counter
from pathlib import Path
import csv
import json
import re
import sys
import coverage
from project_review import outstanding, coverage_gaps, CODES

HERE = Path(__file__).parent
DIR = coverage.REVIEWS / "evidence-103"


def table(name):
    with (DIR / (name + ".tsv")).open() as f:
        return list(csv.DictReader(f, delimiter="\t"))


def ensure(condition, detail):
    if not condition:
        raise ValueError(detail)


def main():
    rules = table("criteria")
    ids = [f"C{i:02}" for i in range(1, 55)]
    ensure([r["id"] for r in rules] == ids, "Unexpected checklist order")
    ensure([r["checklist"] for r in rules] == re.findall(
        r"^- \[ \] (.*)$", (coverage.PLANS / "ARTICLE-CHECKLIST.md").read_text(), re.M
    ), "Review rubric changed")
    sources = {r["id"]: r["url"] for r in table("sources")}
    locations = table("locations")
    counts = Counter()
    records = {}
    for name in ("after", "challenge"):
        records[name] = [json.loads(line) for line in
                         (HERE / "reader" / (name + ".jsonl")).read_text().splitlines()]
    matrix = table("matrix")
    ensure(len(matrix) == 103 and len(locations) == 206, "Incomplete review")
    technical = table("technical")
    security = table("paths")
    ensure([r["slug"] for r in technical+security] == [r["slug"] for r in matrix],
           "Missing or reordered article findings")
    for entry in technical:
        for col in ("reproduction", "record_or_procedure"):
            path = (coverage.BASE / entry[col]).resolve()
            ensure(path.is_relative_to(coverage.BASE / "labs") and path.exists(), entry[col])
        ensure(entry["editorial_finding"].strip(), entry["slug"])
    markers = table("availability")
    expected = {k for k, u in sources.items()
                if u.startswith("https://www.elastic.co/docs/") and "/docs/api/" not in u}
    ensure(len(expected) == len(markers) and {r["source_id"] for r in markers} == expected,
           "Official documentation inventory")
    for entry in markers:
        ensure(re.fullmatch("[0-9a-f]{64}",entry["page_sha256"]),entry["source_id"])
        positions = [int(v) for part in entry["placement_in_article"].split(" | ") if part
                     for v in part.rsplit("@",1)[1].split(",")]
        ensure(sorted(positions)==list(range(1, int(entry["badges"])+1)),entry["source_id"])
    print(len(markers), "release pages,", sum(int(r["badges"]) for r in markers), "badges")

    for i, ((row, pair), review) in enumerate(zip(coverage.inspect(), matrix, strict=True)):
        slug = row[0]
        ensure([review[k] for k in coverage.COLUMNS] == list(map(str, row)), (slug, "reopen review"))
        values = [review[key] for key in ids]
        ensure(set(values) <= {"E", "N", "P"}, (slug, "missing decision"))
        ensure(values[17] == "N", (slug, "existing publication"))
        if not review["security"]:
            ensure(set(values[29:41]) == {"N"}, (slug, "security scope"))
        counts.update(values)
        for j, (lang, text) in enumerate(zip(("ko", "en"), pair)):
            loc = locations[i*2+j]
            ensure((loc["language"], loc["article"]) == (lang, slug), (lang, slug))
            ensure(sum(int(loc[k]) for k in ("on_line", "lab_nearest", "external_nearest", "unmatched"))
                   == int(loc["prose_or_table_spans"]), ("inventory", slug))
            cited = set(url.partition("#")[0] for url in re.findall(r"\]\((https?://[^ )\n]+)", text))
            ensure(cited == {sources[k] for k in loc["cited_ids"].split(",")}, ("links", lang, slug))
            lead = text.split("## ", 1)[0]
            ensure("2026" in lead and "/labs/" in lead, ("scope", lang, slug))
            for key, target in (("after", int(review[lang+"_response_line"])),
                                ("challenge", int(review["challenge_response_line"] or 0))):
                if not target:
                    ensure(not any(a["slug"] == slug for a in records[key]), ("challenge", slug))
                    continue
                rec = records[key][target-1+(j if key=="challenge" else 0)]
                ensure((rec["lang"], rec["slug"]) == (lang, slug), ("response", lang, slug))
    print("103 pairs × 54 criteria", dict(counts))
    print("E = recorded evidence, N = outside scope, P = pending. No automatic editorial approval.")
    entries = table("project-v1")
    pending = outstanding(matrix, entries, DIR)
    gaps = list(coverage_gaps(matrix, entries))
    ensure({s for s, _, codes in gaps if codes} == pending, "Evidence gap disagreement")
    by_state = Counter(state for _, state, _ in gaps)
    per_code = Counter(code for _, _, codes in gaps for code in codes)
    cells = sum(per_code.values())
    total = len(matrix) * len(CODES)
    print(f"Project v1.0: {total-cells}/{total} current E, {cells} unverified "
          f"({cells-(by_state['missing']+by_state['stale'])*len(CODES)} explicit P on current rows, "
          f"{by_state['missing']} missing rows, {by_state['stale']} stale rows)")
    print("Outstanding by code:", {code: per_code[code] for code in CODES})
    if "--show-pending" in sys.argv:
        print("slug\tC_pending\tproject_record\tV_unverified")
        for record, (slug, state, codes) in zip(matrix, gaps, strict=True):
            open_c = [key for key in ids if record[key] == "P"]
            if open_c or codes:
                print(slug, ",".join(open_c) or "-", state, ",".join(codes) or "-", sep="\t")
    print(f"Project v1.0 evidence pending or stale for {len(pending)} pairs")
    if "--require-complete" in sys.argv and (counts["P"] or pending):
        raise SystemExit("DRAFT: unresolved criteria remain")


if __name__ == "__main__":
    main()
