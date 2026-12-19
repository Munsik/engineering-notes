"""Check units and denominators in both languages against the archived records."""
import csv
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
