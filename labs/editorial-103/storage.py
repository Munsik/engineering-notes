"""Check units and denominators in both languages against the archived records."""
import csv
import re
import json
from pathlib import Path

if not __debug__:
    raise RuntimeError("Keep assertions enabled")
root = Path(__file__).resolve().parents[2]
data = root / "labs/data"
segments = data / "segments-and-merge/results"


def verify(number, evidence):
    for locale in ("", "en"):
        file, = (root / "src/content/docs" / locale / "data").glob(f"{number:02}-*.md")
        body = file.read_text()
        for item in evidence:
            assert item in body, (file, item)
    print(f"Data {number:02}: {len(evidence)} comparisons per language")


def load(path):
    return json.loads(path.read_text())


disk = load(segments / "raw.json")["disk_usage"]
parts = ("stored_fields", "inverted_index", "doc_values", "points", "norms")
total = disk["total_in_bytes"]
assert sum(disk[name] for name in parts) == total
verify(1, [f"{total:,}"] + [
    f'| {name.replace("_", " ")} | {disk[name]/1024**2:.1f} MiB | {disk[name]/total:.0%} |'
    for name in parts])

with (segments / "D_policy.csv").open() as f:
    policies = list(csv.DictReader(f))
comparisons = []
for run in ("1", "2"):
    def merged(prefix):
        row, = [r for r in policies if r["run"] == run and r["index"].startswith(prefix)]
        return int(row["merged_docs"])

    tiered, log = merged("policy-ts-field"), merged("refresh-1s")
    comparisons.extend((f"{tiered:,}", f"{log:,}", f"{tiered/log:.2f}"))
with (segments / "C_forcemerge.csv").open() as f:
    peaks = [r for r in csv.DictReader(f) if r["peak_ratio"]]
assert len(peaks) == 2
for peak in peaks:
    start = float(peak["primary_store_mb_before"])
    end = float(peak["peak_primary_store_mb"])
    assert f"{end/start:.2f}" == peak["peak_ratio"]
    comparisons.append(peak["peak_ratio"])
    if peak["replicas"] == "0":
        comparisons.append(f"{end-start:.1f}")
verify(2, comparisons)

mapping = load(data / "mappings-and-fields/results/exp_a_field_count.json")
assert len(mapping) == 5
values = []
for row in mapping:
    n = row["fields"]
    size = row["mapping_json_bytes"]
    overhead = row["estimated_overhead_delta_bytes"]
    assert overhead == (n + 17) * 1024
    a = row["first_doc_ms(dynamic mapping update)"]
    b = row["second_doc_ms(same fields)"]
    values.append(f"| {n:,} | {size/1024:,.1f} KiB | {overhead//1024:,} KiB | {a:,}ms | {b:,}ms |")
verify(6, values)

modes = ("standard", "logsdb", "time_series")
cells = {m: [] for m in modes}
ratios = []
for lic in ("basic", "trial"):
    results = load(data / f"time-series/results/exp_d_size_{lic}.json")
    assert results["license"] == lic
    for m in modes:
        row = results[m]
        assert row["docs"] == row["indexed"] == 120000
        size = row["store_bytes"]
        assert round(size / row["docs"], 1) == row["bytes_per_doc"]
        cells[m].extend((f"{size/1e6:.1f}MB", f"{size/row['docs']:.1f}B"))
    ratios.append(f'{results["time_series"]["store_bytes"]/results["standard"]["store_bytes"]:.0%}')
verify(7, ratios + ["| " + " | ".join([m, *cells[m]]) + " |" for m in modes])


def table(name):
    with (segments / (name + ".csv")).open() as stream:
        return list(csv.DictReader(stream))


# Resolve rows by condition, preserving run order and the original display precision.
def pair(rows, key, convert=str):
    assert [r["run"] for r in rows] == ["1", "2"]
    return " / ".join(convert(r[key]) for r in rows)


for locale in ("", "en"):
    folder = root / "src/content/docs" / locale / "data"
    one, = folder.glob("01-*.md")
    two, = folder.glob("02-*.md")
    lines = [v.replace("회", "").replace("개", "") for v in one.read_text().splitlines()]
    second = two.read_text().replace("초", "s").replace("개", "")
    for variant in ("default", "1s", "30s", "off"):
        group = [r for r in table("A_refresh") if r["variant"] == variant]
        sizes = pair(group, "store_mb_after_load", lambda v: v + "MB")
        line, = [v for v in lines if sizes in v]
        assert pair(group, "external_refreshes") in line and pair(group, "merges") in line
        for r in group:
            assert "{listed_segments_after_load} ({searchable_after_load} / {committed_after_load})".format(**r) in line
    for row in table("B_update"):
        if row["step"] == "round 4":  # The table prints rounds 0, 1, 2, 3 and 5.
            continue
        tail = f'| {int(row["docs"]):,} | {int(row["docs_deleted"]):,} | {row["store_mb"]}MB | {row["searchable_segments"]} |'
        assert sum(v.endswith(tail) for v in lines) == 1, row["step"]

    def docs(value, exact=False):
        v = int(value)
        if not locale:
            return f"{v / 10000:.1f}만"
        if exact:
            return f"{round(v, -3):,}"
        return f"{v/1e6:.3f}M" if v >= 1000000 else f"{v/1e3:.0f}K"

    for copy in ("primary", "replica"):
        group = [r for r in table("D2_policy_per_copy") if r["copy"] == copy]
        assert " | ".join([pair(group, "merges"), pair(group, "merged_docs", lambda v: docs(v, True)),
                           pair(group, "segments_after_load")]) in second
    assert len(policies) == 8
    for offset in range(0, 8, 2):
        group = policies[offset:offset + 2]
        assert " | ".join([pair(group, "merges"), pair(group, "merged_docs", docs),
                           pair(group, "merged_mb", lambda v: f"{float(v):.0f}MB"),
                           pair(group, "merge_io_throttled_s", lambda v: v + "s"),
                           pair(group, "searchable_segments_after")]) in second
    for row in table("C_snapshot"):
        tail = f'{row["incremental_files"]} | {float(row["incremental_mb"]):g}MB | {row["total_mb"]}MB |'
        assert tail in second, row
    print(locale or "ko", "refresh, update, merge policy, per-copy and snapshot rows checked")


# Reconcile the two archive formats before using the rounded throughput figures.
tenant_dir = data / "shards-and-bulk/results"
with (tenant_dir / "B_multitenant.csv").open() as stream:
    summary = list(csv.DictReader(stream))
raw = [json.loads(s) for s in (tenant_dir / "B_multitenant.jsonl").read_text().splitlines()]
assert len(summary) == len(raw) == 4
for row, sample in zip(summary, raw):
    delta = sample.pop("delta")
    assert {k: str(v) for k, v in {**sample, **delta}.items()} == row
    assert sample["docs"] == 300000 and delta["dedup_mapping_bytes"] == 357
    assert delta["indices"] == delta["shards"] == sample["shard_ops_per_request"]

separate, shared = raw[::2], raw[1::2]
rates = []
evidence = []
for run, (a, b) in enumerate(zip(separate, shared), 1):
    assert a["run"] == b["run"] == run
    assert (a["layout"], b["layout"]) == ("per-tenant", "shared")
    assert (a["shard_ops_per_request"], b["shard_ops_per_request"]) == (300, 3)
    rates.append(f'{b["docs_per_sec"]/a["docs_per_sec"]:.2f}')
    evidence.extend([rates[-1], f'{a["store_bytes"]/b["store_bytes"]:.2f}',
                     f'{a["all_tenants_agg_p50_ms"]/b["all_tenants_agg_p50_ms"]:.1f}',
                     f'{abs(a["one_tenant_query_p50_ms"] - b["one_tenant_query_p50_ms"]):.1f}'])
    assert int(summary[2*run-2]["field_mapper_overhead_bytes"]) == (
        100 * int(summary[2*run-1]["field_mapper_overhead_bytes"]))
for key, fmt, divisor, unit in (("store_bytes", ".2f", 1e6, " MB"),
                               ("es_cpu_ms_per_1k_docs", ".1f", 1, " ms"),
                               ("all_tenants_agg_p50_ms", ".1f", 1, " ms"),
                               ("docs_per_sec", ",d", None, "")):
    cells = [" / ".join(format(x[key] / divisor if divisor else x[key], fmt)
                        for x in group) + unit for group in (separate, shared)]
    evidence.append("| " + " | ".join(cells) + " |")
verify(4, evidence)
for locale in ("", "en"):
    folder = root / "src/content/docs" / locale / "data"
    overview = (folder / "index.md").read_text()
    for slug, values in (("04-shards-and-bulk/", rates),
                         ("02-merge-and-force-merge/", [p["peak_ratio"] for p in peaks])):
        assert any(f"]({slug}#" in line and all(v in line for v in values)
                   for line in overview.splitlines()), slug
    article, = folder.glob("07-*.md")
    lines = [line for line in article.read_text().splitlines() if re.match(r"^\| [ab] \|", line)]
    for n in (1, 2):
        record = load(root / f"labs/editorial-103/tsds/run{n}.json")
        items = record["http"][4][4]["items"]
        inputs = record["http"][4][2][1::2]
        assert len(lines) == len(items) == len(inputs) == 6
        for line, point, item in zip(lines, inputs, items):
            device, time, value, change, status = map(str.strip, line.strip("|").split("|"))
            assert (device, int(value)) == (point["device"], point["used"])
            assert int(re.fullmatch(r"(\d+)(?:초| s)", time)[1]) * 1000 == point["@timestamp"] - record["start_ms"]
            assert int(status.split("/")[n-1]) == item["create"]["status"]
    print(locale or "ko", "data FAQ ratios and six bulk item outcomes checked in both runs")
