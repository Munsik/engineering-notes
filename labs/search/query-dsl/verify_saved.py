"""Check reported observations against the archived summaries, without running a cluster."""
import json
from pathlib import Path

root = Path(__file__).parent / "results"


def read(name):
    return json.loads((root / f"exp_{name}.json").read_text())


a, c, d, e, f, i = map(read, ("a", "c", "d", "e", "f", "i_ech-9.5.5"))
for n in (1, 2):
    for name, adds, hits, first, second in (
        ("must", 1, 42, 7, 1), ("filter", 3, 84, 1, 1), ("filter_term_only", 0, 0, 0, 0)
    ):
        row = a[f"{name}_round{n}"]
        cache = row["cache_delta"]["query_cache"]
        assert (cache["cache_count"], cache["hit_count"]) == (adds, hits)
        assert row["took"]["runs"] == 40 and row["took"]["median_ms"] == (first, second)[n-1]
    for option, medians, total in (
        ("default", [14, 14.5], {"value": 10000, "relation": "gte"}),
        ("true", [13, 15.5], {"value": 900108, "relation": "eq"}),
        ("false", [8, 8], None),
    ):
        row = c[f"{option}_round{n}"]
        assert row["took"]["runs"] == 30 and row["took"]["median_ms"] == medians[n-1]
        assert row["total"] == total
    for field, times in (("id_long", [43.8, 42.2]), ("id_kw", [51.7, 43.2])):
        row = e[f"{field}_round{n}"]
        assert (row["runs"], row["median_ms"]) == (300, 0)
        assert row["profile_query_median_us"] == times[n-1]
assert d["filter_only"] == d["filter_plus_should"] == 125063
assert d["filter_plus_should_msm1"] == d["filter_with_nested_should_bool"] == 8652
assert e["disk_usage_bytes"] == {"id_long": 10179978, "id_kw": 16548229}
for name, ten, count in (
    ("lab-map-dynamic", 6, 0.5), ("lab-map-explicit", 357.5, 1), ("logs-lab-default", 322.5, 1.5)
):
    for mode, runs, ms in (("size10", 20, ten), ("count", 10, count)):
        row = f[name][f"match_phrase_{mode}_took"]
        assert (row["runs"], row["median_ms"]) == (runs, ms)
assert round(100 * (f["lab-map-dynamic"]["store_bytes"] / f["lab-map-explicit"]["store_bytes"] - 1)) == 24
assert {key for key, row in i["must"].items() if row["cache_count_delta"]} == {
    "terms", "term_terms", "terms_range", "all"
}
print("Query DSL archived A, C, D, E, F and I checked")
