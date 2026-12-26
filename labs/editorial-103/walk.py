"""Replay hand-selected Mermaid paths and verify the OSCAL control identities.
Offline by default. Pass a local SP 800-53 revision 5.2.0 JSON catalog to
check the original control statements as well. Paths are editorial examples,
not additional execution results or a test of the effectiveness of a control.
"""
import csv
import hashlib
import json
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[2]
DOCS = ROOT/"src/content/docs"
EVIDENCE = ROOT/"planning/reviews/evidence-103"
PLANS = ROOT/"labs/security/decisions"


def check(test, message):
    if not test:
        raise ValueError(message)


def digest(obj):
    return hashlib.sha256(json.dumps(obj, ensure_ascii=False, sort_keys=True).encode()).hexdigest()


def graph(text):
    block = text.split("```mermaid")[-1].split("```")[0]
    edges = {}
    for line in block.splitlines():
        if "-->" in line:
            parts = re.match(r'^\s*(\w+).*?-->\s*\|([^|]+)\|\s*(\w+)', line)
            check(parts, line)
            a, label, b = parts.groups()
            check((a,b) not in edges, line)
            edges[a,b] = label
    return edges, block


def table(name):
    with (EVIDENCE/(name+".tsv")).open() as stream:
        return list(csv.DictReader(stream, delimiter="\t"))


def catalog(path):
    data = json.loads(path.read_text())["catalog"]
    check("5.2.0" in data["metadata"]["title"], "unexpected catalog")
    ctrls = [c for g in data["groups"] for c in g["controls"]]
    items = {}
    for control in ctrls:
        for child in [control] + control.get("controls", []):
            statements = [p for p in child.get("parts", []) if p["name"] == "statement"]
            if statements:
                items[child["id"].upper()] = (child["title"], digest(statements))
    return items


def main():
    reference = {r["id"]:(r["heading"],r["statement_sha256"]) for r in table("controls")}
    if len(sys.argv) == 2:
        items = catalog(Path(sys.argv[1]))
        check(all(items[k] == v for k,v in reference.items()), "OSCAL changed")
    entries = table("paths")
    expected = {p.relative_to(DOCS).as_posix() for p in DOCS.glob("security*/**/[0-9][0-9]-*.md")}
    check({r["slug"] for r in entries} == expected and len(entries)==36, "security inventory")
    used = set()
    for r in entries:
        slug = r["slug"]
        plans = {}
        if r["sequence"]:
            folder, = PLANS.glob(r["sequence"]+"-*")
            data = json.loads((folder/"plan.json").read_text())
            plans[""] = data["inputs"]
            extra = PLANS.parent/"rechecks"/r["sequence"]/"plan.json"
            if extra.exists():
                plans["추가"] = json.loads(extra.read_text())["cases"]
            check(data["controls"] == r["controls"].split(","), slug)
            used.update(data["controls"])
        previous = None
        for locale in ("ko","en"):
            text = (DOCS/("" if locale=="ko" else locale)/slug).read_text()
            if plans:
                check(all(k in text for k in data["controls"]), slug)
            edges, block = graph(text)
            check(digest(block)==r[locale+"_graph_sha256"], (slug, "re-read diagram"))
            check(previous is None or previous==edges.keys(), slug)
            previous = edges.keys()
            for kind in ("reference","contrast","unknown"):
                label, path = r[kind].split(":")
                key = re.fullmatch("(추가)?([A-Z])", label)
                if key and plans:
                    check(key[2] in plans[key[1] or ""], (slug, label))
                nodes = path.split(">")
                check(nodes[0]=="A" and nodes[-1] not in {k[0] for k in edges}, path)
                for edge in zip(nodes,nodes[1:]):
                    check(edge in edges, (slug, edge))
    check(used==reference.keys(), "control set")
    print(f"{len(entries)} decisions, {len(entries)*6} localized paths, {len(used)} controls")


if __name__ == "__main__":
    main()
