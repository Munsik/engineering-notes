"""Compare both archived series to the CSV and the published time and storage units."""
from pathlib import Path
import json
import csv

if not __debug__:
    raise RuntimeError('Enable assertions')

base = Path(__file__).resolve().parent
root = base.parents[2]
data = base / 'results'
with (data/'C_peak_samples.csv').open() as f:
    rows = list(csv.DictReader(f))
assert len(rows) == 63
for copies, file, key, field, count, lo, hi in [
    (1, 'raw.json', 'C_peak', 'samples_ms_store_fsavail_mergescurrent', 51, 278, 315),
    (2, 'raw_run3.json', 'C_peak_replica1', 'samples_ms_primary_total_mergescurrent', 12, 237, 293)
]:
    experiment = json.loads((data/file).read_text())[key]
    samples = experiment[field]
    exported = [row for row in rows if int(row['replicas']) == copies - 1]
    assert len(samples) == len(exported) == count
    for (ms, primary, third, merges), row in zip(samples, exported):
        assert row['index'] == experiment['index'].split()[0]
        assert (ms, merges) == (int(row['elapsed_ms']), int(row['merges_current']))
        assert f'{primary/1e6:.1f}' == row['primary_store_mb']
        # The first series stores free filesystem space in column three.
        assert (f'{third/1e6:.1f}' if copies == 2 else '') == row['total_store_mb']
    gaps = [b[0] - a[0] for a, b in zip(samples, samples[1:])]
    assert (min(gaps), max(gaps)) == (lo, hi)
    peak = max(samples, key=lambda s: s[1])
    last = samples[-1]
    if copies == 1:
        assert experiment['before']['cat_segments'] == 22 and experiment['after']['compound'] == 1
        start = experiment['before']['store']
        sizes = [start, peak[1], last[1], experiment['after']['store']]
    else:
        assert experiment['segments_listed_before_all_copies'] == 6
        assert peak[2] == max(s[2] for s in samples) == experiment['peak_total_store']
        start = experiment['primary_store_before']
        sizes = [start, peak[1], peak[2], last[2]]
    terms = [f'{peak[0]:,}', f'{peak[1]/start:.2f}', *(f'{v/1e6:,.1f}' for v in sizes)]
    if copies == 1:
        terms.append(f'{last[0]:,}')
    for locale in ('', 'en'):
        article = (root/'src/content/docs'/locale/'data/02-merge-and-force-merge.md').read_text()
        section = article.split('index.store.stats_refresh_interval: 0s')[1].split('####')[0]
        assert all(v in section for v in terms), (locale, terms)
        assert (f'{lo} to {hi} ms' if locale else f'{lo}~{hi}ms') in section
        assert (f'{count} samples' if locale else f'표본 {count}개') in section
    print(file, count, 'samples, min/max gap in ms', lo, hi,
          'archived timer minus last observation in ms', experiment['forcemerge_ms'] - last[0])
