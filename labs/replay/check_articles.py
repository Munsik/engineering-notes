"""Check both locales against the published captures and the built home pages.

Use a Git checkout with full history for links to archived captures.
"""

import json
import re
import subprocess
from collections import Counter
from datetime import datetime
from pathlib import Path
from statistics import median

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
DOCS = ROOT / "src/content/docs"
if not __debug__:
    raise RuntimeError("Run without -O")


def read(name):
    return json.loads((HERE / "results" / f"{name}.json").read_text())


def matched(prefix):
    """The two numbered files are separate runs, not two arms of one run."""
    return [read(prefix + str(r)) for r in (1, 2)]


def evidence():
    """Primary reported values, in display precision. verify.py checks fixture details."""
    values = {}

    def check(article, runner, files, metrics):
        assert article not in values
        assert (HERE / (runner + ".py")).is_file(), runner
        for f in files:
            assert (HERE / "results" / (f + ".json")).is_file(), f
        values[article] = (files, list(metrics))

    def pair(article, runner, prefix, metrics):
        check(article, runner, [prefix + "1", prefix + "2"], metrics)

    maps = [x for x in read("mapping") if x["n"] == 50000]
    assert Counter((x["run"], x["dynamic"]) for x in maps) == Counter(
        (r, d) for r in [1, 2] for d in [True, False]
    )
    check(
        "data/06",
        "storage",
        ["mapping"],
        [
            f"{v:.2f}"
            for row in maps
            for a, b, c in [row["create_first_second_ms"]]
            for v in (b, c, a + b)
        ],
    )
    storage = read("storage")
    assert len(storage) == 4 and [x["round"] for x in storage] == [1, 2, 1, 2]
    sizes = []
    for x in storage:
        d = next(v for k, v in x.items() if k.startswith("exp_d_"))
        sizes.extend(
            f"{d[m]['store_bytes'] / d[m]['docs']:.1f}"
            for m in ("standard", "logsdb", "time_series")
        )
    check("data/07", "storage", ["storage", "pilot-storage"], sizes)
    udp = [
        f"udp-{r}-{mode}-{rate}"
        for r in [1, 2]
        for mode in ["direct", "pair", "stop"]
        for rate in [500, 8000]
    ]
    hi = [read(f) for f in udp if f.endswith("-8000") and "direct" not in f]
    check("ingest/03", "udp", udp, [x["distinct"] for x in hi])
    check(
        "ingest/04",
        "udp",
        udp,
        [f"{100 * (x['sent']['n'] - x['distinct']) / x['sent']['n']:.2f}" for x in hi],
    )
    check(
        "ingest/06",
        "udp",
        udp,
        [
            f"{100 * x['distinct'] / x['sent']['n']:.2f}"
            for x in hi
            if "stop" in x["tag"]
        ],
    )
    pair(
        "ingest/02",
        "failure",
        "failure",
        [x["after"]["data_stream_docs"] for x in matched("failure")],
    )
    pair(
        "change/03",
        "controls",
        "custom",
        [
            f"{sum(x['rows'][-1].values())}/{len(x['rows'][-1])}"
            for x in matched("custom")
        ],
    )
    pair(
        "change/05",
        "objects",
        "objects",
        [f"{x[1]['ms']:.2f}" for x in matched("objects")],
    )
    pair(
        "change/06",
        "objects",
        "objects",
        [
            re.search(
                "HTTP (\\d+)", next(y["out"] for y in x if "HTTP " in y.get("out", ""))
            )[1]
            for x in matched("objects")
        ],
    )
    pair(
        "change/08",
        "major",
        "major",
        [
            f"{n:.2f}"
            for x in matched("major")
            for n in (x["restore"]["seconds"], x["9.6.0"]["es_s"], x["9.6.0"]["kb_s"])
        ],
    )
    # The English role example spells out these counts.
    pair(
        "access/01",
        "controls",
        "access",
        [len(v["docs"]) for x in matched("access") for v in x["matrix"]],
    )
    pair(
        "access/04",
        "controls",
        "access",
        [x["expiry"][-1][0] for x in matched("access")],
    )
    pair(
        "search/01",
        "language",
        "language",
        [len(set(x["bool"])) for x in matched("language")],
    )
    pair(
        "search/04",
        "language",
        "nori",
        [
            x["exp_c.json"]["size"][m]["title"]
            for x in matched("nori")
            for m in ("discard", "mixed", "none")
        ],
    )
    pair(
        "search/05",
        "language",
        "syn",
        [f"{sum(v['put_ms']) + v['reload_ms']:.3f}" for x in matched("syn") for v in x],
    )
    hits = []
    for x in matched("rank"):
        for v in x["models"].values():
            for key in ("lex", "vec", "rrf"):
                rows = v["rows"][:36]
                hits.append(
                    f"{sum(bool(set(t[key][:3]) & set(t['gold'])) for t in rows)}/{len(rows)}"
                )
    pair("search/06", "retrieval", "rank", hits)
    pair(
        "search/07",
        "retrieval",
        "answer",
        [
            f"{median(t['ms'] for t in x if t['n'] == 10):.2f}"
            for x in matched("answer")
        ],
    )
    pair(
        "search/08",
        "retrieval",
        "rank",
        [v[2] for x in matched("rank") for v in x["changes"][1:]],
    )

    def stamp(t):
        return datetime.fromisoformat(t).timestamp()

    a = read("notifications")
    waits = []
    delays = []
    for i in [1, 2]:
        first = min(
            stamp(v["@timestamp"])
            for v in read("signal-input")
            if v["service.name"] == f"app{i}"
        )
        starts = sorted(
            stamp(v["@timestamp"])
            for v in a[".kibana-event-log-*"]
            if v["event"]["action"] == "new-instance"
            and v["kibana"]["alerting"]["instance_id"] == f"app{i}"
        )
        assert len(starts) == 2
        waits.extend(f"{s - first:.2f}" for s in starts)
        t = read("timing")
        start = (
            min(
                v["event"]["ingested"]
                for v in t[".ml-anomalies-*"]
                if v["job_id"] == f"timed-{i}"
            )
            / 1000
        )
        opened = next(
            stamp(v["@timestamp"])
            for v in t[".kibana-event-log-*"]
            if v["rule"]["id"] == f"timed-{i}-1"
            and v["event"]["action"] == "new-instance"
        )
        delays.append(f"{opened - start:.2f}")
    check("detection/01", "notify", ["notifications", "signal-input"], waits)
    check(
        "detection/02",
        "notify",
        ["notifications", "signal-input"],
        [len(a["notes-96-ua-notify"])],
    )
    ml = "ml/anomaly-detection/"
    check(ml + "06", "timing", ["timing", "spike"], delays)
    pair(
        ml + "07",
        "signals",
        "ml",
        [
            f"{v['score']:.2f}"
            for x in matched("ml")
            for k, v in x["cases"].items()
            if len(k) == 2 and v["score"]
        ],
    )
    pair(
        ml + "08",
        "hands",
        "web",
        [
            v["predictions"]["count"]
            for x in matched("web")
            for v in x["jobs"].values()
            if "predictions" in v
        ],
    )
    pair(
        ml + "10",
        "verdict",
        "verdict",
        [
            f"{100 * row[2] / row[1]:.1f}"
            for x in matched("verdict")
            for row in x["response"]["values"]
            if row[1]
        ],
    )
    assert (HERE / "siem.py").is_file() and len(read("siem")) == 4
    pair(
        "security-detection/01",
        "controls",
        "kql",
        [
            f"{100 * tp / (tp + fp):.1f}"
            for x in matched("kql")
            for tp, fp, fn, tn in [x["rows"][0]["tp_fp_fn_tn"]]
        ],
    )
    return values


REPO = re.escape("https://github.com/Munsik/engineering-notes/")
REF = r"(?:main|[0-9a-f]{40})"
LAB = re.compile(r"\(" + REPO + rf"tree/{REF}/labs/replay\)")
TARGET = re.compile(
    r"\(" + REPO + rf"(tree|blob)/({REF})/(labs/replay(?:/[\w.-]+)*)\)"
)


def check_target(kind, ref, path):
    target = ROOT / path
    assert ".." not in target.parts, path
    assert (target.is_dir() if kind == "tree" else target.is_file()), path
    if ref == "main":
        return
    # The local checkout supplies the published captures. Check a pinned
    # result against its exact bytes, even if the setup uses another ref.
    spec = f"{ref}:{path}"
    query = ["git", "cat-file"]
    actual = subprocess.check_output([*query, "-t", spec], cwd=ROOT).strip()
    assert actual == kind.encode(), spec
    if kind == "blob" and path.startswith("labs/replay/results/"):
        data = subprocess.check_output([*query, "blob", spec], cwd=ROOT)
        assert data == target.read_bytes(), spec


def evidence_section(text, files, article):
    # A setup link may occur in the introduction, and one row can contain
    # both a current and a historical setup. Count complete rows, not links.
    rows = []
    for line in re.finditer(r"^.*$", text, re.M):
        anchor = LAB.search(line[0])
        if not anchor:
            continue
        targets = TARGET.findall(line[0])
        paths = {path for _, _, path in targets}
        if all(
            (name.startswith("udp-") and "labs/replay/results" in paths)
            or f"labs/replay/results/{name}.json" in paths
            for name in files
        ):
            rows.append((line.start() + anchor.start(), targets))
    assert len(rows) == 1, (article, len(rows))
    end, targets = rows[0]
    for kind, ref, path in targets:
        check_target(kind, ref, path)
        if path == "labs/replay/results" and ref != "main":
            for name in files:
                if name.startswith("udp-"):
                    check_target("blob", ref, f"{path}/{name}.json")
    before = text[:end]
    assert "\n## " in before, article
    return before.rsplit("\n## ", 1)[1]


def normalized(text):
    # Keep the link labels but never use digits from a commit ID as evidence.
    text = re.sub(r"\]\(https?://[^)]+\)", "]", text)
    months = (
        "January February March April May June July August September "
        "October November December"
    ).split()
    for month, name in enumerate(months, 1):
        text = re.sub(rf"\b{name}(?= \d{{1,2}}\b)", str(month), text)
    text = re.sub(r"\bhalf (?:a )?second\b", "0.5 seconds", text, flags=re.I)
    text = re.sub(r"(?<=\d),(?=\d{3}\b|\d{3}[^0-9])", "", text)
    text = re.sub(r"(\d+)만", lambda m: str(int(m[1]) * 10000), text)
    for word, number in [
        ("one of three", "1/3"),
        ("a million", "1000000"),
        ("twenty", "20"),
        ("twelve", "12"),
        ("열 개", "10개"),
    ]:
        text = re.sub(word, number, text, flags=re.IGNORECASE)
    words = [
        "zero",
        "one",
        "two",
        "three",
        "four",
        "five",
        "six",
        "seven",
        "eight",
        "nine",
        "ten",
    ]
    return re.sub(
        r"\b(" + "|".join(words) + r")\b",
        lambda m: str(words.index(m[0].lower())),
        text,
        flags=re.IGNORECASE,
    )


def numeric_signature(body):
    return Counter(re.findall(r"(?<![\d.])(?:\d+\.\d+|\d{2,})(?!\d|\.\d)", body))


def main():
    version = json.loads((HERE / "environment.json").read_text())["version"]["number"]
    assert version == "9.6.0"
    signatures = {}
    facts = evidence()
    for locale in ("", "en"):
        home = (ROOT / "dist" / locale / "index.html").read_text()
        data = json.loads(re.search(r"data-ra-data>(.*?)</script>", home, re.DOTALL)[1])
        posts = {x["h"]: x for x in data["posts"]}
        updates = {
            p["h"]
            for u in data["updates"]
            if u["d"] == "2026-12-19"
            for p in u["posts"]
        }
        seen = set()
        for key, (files, metrics) in facts.items():
            (f,) = (DOCS / locale).glob(key + "-*.md")
            path = f.relative_to(DOCS).with_suffix("")
            href = "/engineering-notes/" + path.as_posix() + "/"
            seen.add(f)
            assert href in updates, href
            if not key.startswith("security-"):
                assert (
                    posts[href]["v"] == version and posts[href]["k"] == version[:-2]
                ), href
            text = f.read_text()
            body = normalized(evidence_section(text, files, f))
            assert metrics, key
            for v in set(map(str, metrics)):
                assert re.search(r"(?<![\d.])" + re.escape(v) + r"(?!\d|\.\d)", body), (
                    f,
                    v,
                )
            nums = numeric_signature(body)
            if not locale:
                signatures[key] = nums
            else:
                assert nums == signatures[key], (
                    f,
                    nums - signatures[key],
                    signatures[key] - nums,
                )
        linked = {
            f
            for f in (DOCS / locale).rglob("*.md")
            if (locale or "en" not in f.relative_to(DOCS).parts)
            and LAB.search(f.read_text())
        }
        assert seen == linked, seen ^ linked
        print(locale or "ko", len(facts), "articles checked")


if __name__ == "__main__":
    main()
