"""Reconcile the units and denominators behind Data 05 and Search 03, 09."""
from pathlib import Path
from decimal import Decimal, ROUND_HALF_UP
import json

if not __debug__:
    raise RuntimeError("Keep assertions enabled")

root = Path(__file__).resolve().parents[2]
source = root / "labs/data/tiers-and-retention/results"


def records(name):
    return [json.loads(line) for line in (source / (name + ".jsonl")).read_text().splitlines()]


def articles(slug):
    for lang in ("", "en"):
        p, = (root / "src/content/docs" / lang).glob(slug + "-*.md")
        yield p.read_text()


def timing_table(records, first, repeat, rounded=False):
    by_id = {(r["index"], r["query"], r["run"]): r for r in records if "query" in r}
    assert len(by_id) == sum("query" in r for r in records) == 18

    def show(value):
        if rounded:
            return str(Decimal(str(value)).quantize(Decimal("1"), rounding=ROUND_HALF_UP))
        return str(value)

    return [[" / ".join(show(by_id[mode, q, n][field]) for n in (1, 2))
             for mode in ("regular", "fully_mounted", "partially_mounted")
             for field in (first, repeat)]
            for q in ("range_terms_agg", "term_count", "fetch_100")]


ech = records("latency_ech_s3")
expected = timing_table(records("latency"), "first_ms", "repeat_p50_ms", True)
expected += timing_table(ech, "first_took", "rep_took_p50")
for article in articles("data/05"):
    observed = [[v.strip().replace(",", "") for v in line.split("|")[2:-1]]
                for line in article.splitlines() if line.startswith("|") and line.count(" / ") == 6]
    assert observed == expected, (observed, expected)
    assert "1,886 / 1,854" in article and "116,895,744" in article

assert [r["first_wall"] for r in ech if r.get("index") == "partially_mounted"
        and r["query"] == "fetch_100"] == [1886, 1854]
assert records("setup")[0]["snapshot_secs"] == records("restore")[0]["restore_secs"] == 3.2
for row in records("cache_stats"):
    before, after = [next(iter(row[key]["nodes"].values()))["shared_cache"] for key in ("before", "after")]
    assert after["region_size_in_bytes"] == 16 * 1024**2
    assert after["bytes_written_in_bytes"] - before["bytes_written_in_bytes"] == 115769344
    assert after["writes"] - before["writes"] == 7
c1, c2 = [row["frozen_cache_after"] for row in ech if "frozen_cache_after" in row]
assert c2["bytes_written"] - c1["bytes_written"] == 116895744
assert c2["writes"] - c1["writes"] == 7
print("Data 05: 72 timing values in each language, two clocks and cache counters checked")

search = root / "labs/search"
for exp, tests in (("d", ("case", "agg_where")), ("g", ("dissect", "grok"))):
    data = json.loads((search / f"esql/results/exp_{exp}.json").read_text())
    for test in tests:
        times = [data[f"{test}_round{r}"]["took"]["median_ms"] for r in (1, 2)]
        for article in articles("search/03"):
            assert " / ".join(f"{v:,g}" for v in times) in article

context = json.loads((search / "context-assembly/results/ech-9.5.5.json").read_text())
pair, = [v for v in context.values() if isinstance(v, dict) and "api_key_audience_all" in v]
for key, count in (("admin", 1), ("api_key_audience_all", 3)):
    assert pair[key]["tool_calls"] == count
    for article in articles("search/09"):
        assert f'{pair[key]["ms"]/1000:.1f}' in article
print("Search 03 and 09: four pairs of medians and two separate permission contexts checked")
