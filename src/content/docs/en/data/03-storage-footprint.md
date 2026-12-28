---
title: "Comparing Elasticsearch log storage with LogsDB and compression"
description: "Use identical logs and the same baseline for each comparison. The 9.6.0 tests compare storage and source reconstruction across five configurations."
translatedFrom: 6286af5e9ec9e7db0d23897a2d01de11c1b746b7
sidebar:
  label: 03. Storage footprint
  order: 3
tags: [storage, performance, modeling]
measuredVersions: ["9.5.5", "9.6.0"]
lastReviewed: '2026-12-27'
---

How much disk space could LogsDB save when you double log retention? If you already use `best_compression`, that’s your baseline.

If reordering an array in `_source` breaks a downstream application, put the migration on hold even if disk usage drops. For example, an application that routes a request based on the first entry could send it to the wrong destination.

We loaded the same logs under five configurations and compared storage size, indexing cost, query latency and the returned `_source`.
Where storage goes inside segment files is covered in [01. Segment lifecycle](../01-segments/#measured-where-the-storage-goes), and why the comparison runs after a force merge is covered in [02. Merge and force merge](../02-merge-and-force-merge/#space-saved).

:::note[Scope]
- Elasticsearch 9.6.0 (Lucene 10.5.2). I compared the results with an earlier run on 9.5.5 (Lucene 10.5.1). The official documentation was rechecked in December 2026.
- [`logsdb` has been generally available since 8.17](https://www.elastic.co/search-labs/blog/elasticsearch-logsdb-index-mode) on self-managed clusters and Elastic Cloud Hosted. Automatic enablement depends on your deployment and upgrade history. `columnar` and `logsdb_columnar` are tech preview in 9.5 and 9.6 ([Columnar index mode](https://www.elastic.co/docs/reference/elasticsearch/columnar)). The defaults that changed in 9.6 are in [Columnar defaults changed in 9.6](#columnar-defaults-changed-in-96).
- The [self-managed subscription matrix](https://www.elastic.co/pdf/subscriptions-2026-12-07.pdf) (footnote 15) and the [Elastic Cloud Hosted matrix](https://www.elastic.co/subscriptions/cloud) (footnote 13) list synthetic `_source` as an Enterprise feature starting in 8.17. Both Basic and Hosted Standard include LogsDB and columnar modes for logs. The matrices list synthetic source for each mode separately. The size comparison used a trial license.
- The [new comparison](https://github.com/Munsik/engineering-notes/tree/4f11b92971f5efc06161c3ea157957d6e0c50e61/labs/data/storage-footprint/confirm146) ran on December 27, 2026. Each version used two fresh single-node Trial clusters with one CPU and a 1 GiB heap. The second run reversed all 20 combinations. The earlier [`labs/data/storage-footprint/`](https://github.com/Munsik/engineering-notes/tree/main/labs/data/storage-footprint) runs used different machines on November 26 (9.5.5, one vCPU) and December 14 (9.6.0, four vCPUs), each with a 1 GB heap and a local client. Keep timing comparisons within each experiment.
- [Separate behavior checks](https://github.com/Munsik/engineering-notes/tree/4f11b92971f5efc06161c3ea157957d6e0c50e61/labs/data/storage-footprint/confirm146) on December 27, 2026 covered self-managed 9.5.5 and 9.6.0 twice each on Basic and Trial. Each run used a fresh single node with one CPU, 3 GiB of memory and a 1 GiB JVM heap. The December 14 examples from Hosted 9.6.0 were repeated only on self-managed 9.6.0 Trial.
:::

[Key takeaway](#key-takeaway)

## Every savings figure has a baseline

Commonly quoted figures and what each one was compared with:

| Source | Figure | Compared with |
| --- | --- | --- |
| [Logs data streams](https://www.elastic.co/docs/manage-data/data-store/data-streams/logs-data-stream) documentation | Up to 60%, 10% to 20% indexing impact | Baseline settings not stated. Says results vary by data and version |
| [logsdb GA blog](https://www.elastic.co/search-labs/blog/elasticsearch-logsdb-index-mode) (8.17) | Up to 65% | A recent version without logsdb |
| [Observability Labs, LogsDB storage evolution](https://www.elastic.co/observability-labs/blog/elasticsearch-logsdb-storage-evolution) | 77% in the text (161.9GB to 37.5GB), up to 75% in the title | Same data loaded without logsdb in the nightly benchmark. The logsdb side uses an Enterprise license |
| `index.codec` in the [General index settings](https://www.elastic.co/docs/reference/elasticsearch/index-settings/index-modules) documentation | Up to about 28% | `best_compression` versus the `default` codec |

So the same logsdb looks like a big saving against the `default` codec and a much smaller one against an index that already uses `best_compression`.
Check the [effective settings](https://www.elastic.co/docs/api/elasticsearch/operation/operation-indices-get-settings) on the backing index receiving your logs with `include_defaults=true`. If a standard index stores the original source with `best_compression`, use `std-bc` as the baseline in the table below.

## Four structures that take up space

A log document is stored on disk in several forms.

| Structure | Holds | Used by |
| --- | --- | --- |
| stored fields (`_source`) | The original JSON | Search hits, GET, reindex, update |
| inverted index | Term-to-document index | Searches such as `term` and `match` |
| doc values | Per-field columnar storage | Sorting, aggregations, ES\|QL, synthetic `_source` reconstruction |
| points (BKD) | Range index for numbers, dates and IPs | `range` searches |

Each setting shrinks a different structure.

- The default [`index.codec`](https://www.elastic.co/docs/reference/elasticsearch/index-settings/index-modules) uses LZ4 for stored fields. `best_compression` uses ZSTD. If you switch codecs on an existing index, older segments use the new codec only after they merge.
- synthetic `_source`: does not store the original JSON and rebuilds it from doc values and stored fields at read time ([_source field](https://www.elastic.co/docs/reference/elasticsearch/mapping-reference/mapping-source-field#synthetic-source)).
- In this trial, `logsdb` used `best_compression`, synthetic `_source`, and sorting on `host.name` and `@timestamp`. Depending on the subscription, Elasticsearch may store the original source. If `host.name` is unavailable for sorting, only `@timestamp` remains in the default sort ([settings and exceptions](https://www.elastic.co/docs/manage-data/data-store/data-streams/logs-data-stream-configure)).
- With `logsdb_columnar`, the `keyword` fields in this test used doc values without an inverted index by default. Elasticsearch flattens ordinary objects ([Columnar index mode](https://www.elastic.co/docs/reference/elasticsearch/columnar)).

## Measured: same logs, five settings

### Method

- Data: ECS-style synthetic logs from the shared generator [`labs/_datagen/loggen.py`](https://github.com/Munsik/engineering-notes/blob/main/labs/_datagen/loggen.py). The base dataset has about 20 fields, an average `message` of 67 bytes, and about 760 bytes per document as JSON.
- Four datasets:
  - `base`: 50 hosts, 300,000 documents
  - `hicard`: 50,000 possible hosts (49,884 appeared), 300,000 documents
  - `fields200`: 180 extra `attr.*` fields, 100,000 documents
  - `longmsg`: stack trace messages of about 1.5KB to 2.5KB, 100,000 documents
- Mapping: all five settings use the same explicit mapping. Strings are `keyword` and `message` is `match_only_text`, matching how the ECS logs template maps `message`.
- Five settings: each is a data stream created from an index template, with one primary and zero replicas.

| Name | Setting | Applied values |
| --- | --- | --- |
| `std` | `index.mode: standard` | codec `default`, source STORED, no sorting |
| `std-bc` | `std` + `index.codec: best_compression` | codec `best_compression` |
| `std-syn` | `std` + `index.mapping.source.mode: synthetic` | codec `default`, source synthetic |
| `logsdb` | `index.mode: logsdb` | codec `best_compression`, source SYNTHETIC, sort `host.name` asc, `@timestamp` desc |
| `columnar` | `index.mode: logsdb_columnar` | codec `best_compression`, source SYNTHETIC, sort `host.name` asc, `@timestamp` desc |

- We sent 5,000 creates per Bulk request, refreshed and flushed, then measured the primary. After writes stopped, we [force merged](https://www.elastic.co/docs/api/elasticsearch/operation/operation-indices-forcemerge) to one segment and measured again. The new runs verified the count before and after the merge and compared the final size with disk usage. Do not merge a live write index this way.

### Size

In the original 9.6.0 runs, we divided primary bytes after force merge by the document count recorded before the merge. The test issued no writes during the merge. Across 20 combinations, bytes per document changed by at most 0.21% from run 1 to run 2 in either direction. The table shows run 2. Savings are `1 − bytes per document for the candidate / bytes per document for std` on the same dataset, rounded at the end.

| Dataset | `std` | `std-bc` | `std-syn` | `logsdb` | `columnar` |
| --- | --- | --- | --- | --- | --- |
| `base` (50 hosts) | 334.79 | 213.43 (36.2%) | 153.43 (54.2%) | 117.90 (64.8%) | 64.90 (80.6%) |
| `hicard` (50,000 hosts) | 361.16 | 244.49 (32.3%) | 166.88 (53.8%) | 147.74 (59.1%) | 79.43 (78.0%) |
| `fields200` (200 fields) | 1,950.86 | 1,117.92 (42.7%) | 612.15 (68.6%) | 531.79 (72.7%) | 205.69 (89.5%) |
| `longmsg` (2KB message) | 641.55 | 375.27 (41.5%) | 402.84 (37.2%) | 247.09 (61.5%) | 190.49 (70.3%) |

Rounding the columns in the [summary CSV](https://github.com/Munsik/engineering-notes/blob/main/labs/data/storage-footprint/results/9.6.0/summary.csv) a second time changes some values. I used `store_after_fm` and `docs` from the [raw JSONL records](https://github.com/Munsik/engineering-notes/tree/main/labs/data/storage-footprint/results) for both versions.

Can you double retention within the space you use today? Assume a constant daily document count and a fixed number of bytes per document for each configuration. Divide twice the candidate’s bytes per document by your current bytes per document. To stay within the same primary storage budget, you need to save at least 50% per document.

For twice the retention in LogsDB, the original second `base` run on 9.6.0 gave 70.4% of the space used by `std` and 110.5% of the space used by `std-bc`. The [two new runs on 9.6.0](https://github.com/Munsik/engineering-notes/tree/4f11b92971f5efc06161c3ea157957d6e0c50e61/labs/data/storage-footprint/confirm146) gave **70.35% / 70.44% of the default budget** and **110.36% / 110.18% of the `best_compression` budget**. Keeping twice as many days fits only in the first case. These ratios use unrounded primary bytes. Allow separately for replicas and temporary merge space. We did not extend retention in the experiment.

- **Start with the codec you use.** On `base`, switching from `std-bc` to logsdb saved 44.8% and switching to columnar saved 69.6%. The baseline in both comparisons was about 213.43 bytes per document, compared with 334.79 for `std`.
- With 50 hosts in `base` and 50,000 possible hosts in `hicard`, logsdb saved 64.8% and 59.1%, respectively. The corresponding savings for `std-syn` were 54.2% and 53.8%. More distinct hosts could reduce the benefit of sorting, but this comparison cannot isolate that effect.
- On `fields200`, `std-syn` saved 68.6%. Check how much space the original source takes before applying this figure to another dataset with the same field count.
- On `longmsg`, `std-syn` saved 37.2%, compared with 41.5% for `std-bc`. The field estimates below show the cost of storing the original `message` separately on this dataset.

- Changing the data can reverse the decision. In the new 9.5.5 runs, doubling retention with LogsDB required 110.30% / 110.41% of the space used by `std-bc` on `base`. For `fields200`, with 180 extra fields, it required 95.18% / 95.15%. The second dataset fit even against a compressed baseline. Each ratio compares the same documents within a dataset.
- In the original second run on 9.6.0, the largest pre- to post-merge change was in LogsDB on `hicard` (46.4 MB to 44.3 MB). That says little about the temporary space needed during a merge.

### Changes from 9.5.5

The table compares the original second runs. Parentheses use `std` on that version as the baseline. The final column uses `columnar` on 9.5.5. For the other four configurations, the versions differed by less than one byte per document.

| Dataset | `columnar` 9.5.5 | `columnar` 9.6.0 | Change |
| --- | --- | --- | --- |
| `base` | 75.67 (77.4%) | 64.90 (80.6%) | 14.24% smaller |
| `hicard` | 86.79 (76.0%) | 79.43 (78.0%) | 8.47% smaller |
| `fields200` | 258.45 (86.8%) | 205.69 (89.5%) | 20.41% smaller |
| `longmsg` | 199.17 (69.0%) | 190.49 (70.3%) | 4.36% smaller |

For `columnar` on `base`, `_disk_usage` estimated 16.89 MB of doc values on 9.5.5 and 13.35 MB on 9.6.0. Estimated field totals fell from 0.86 to 0.44 MB for `user.name` and from 5.03 to 4.80 MB for `trace.id`. One MB is 1,000,000 bytes. I compared only fields retained in both top-field lists.

The [new comparison](https://github.com/Munsik/engineering-notes/tree/4f11b92971f5efc06161c3ea157957d6e0c50e61/labs/data/storage-footprint/confirm146) covered 16 million successful writes. Across all 20 combinations, the largest absolute change in post-merge bytes per document between new runs was 0.272% on 9.5.5 and 0.447% on 9.6.0. Every new result was within 1% of the corresponding archived run. These figures describe this fixed input. They cannot isolate a version effect.

The [9.6.0 release notes](https://www.elastic.co/docs/release-notes/elasticsearch#elasticsearch-9.6.0-features-enhancements) include "Use the columnar doc values format by default in columnar index modes" ([#161944](https://github.com/elastic/elasticsearch/pull/161944)). In 9.5.0, columnar could not yet choose between dictionary and block compression based on cardinality, so it stored keywords with block compression only ([One field, one copy](https://www.elastic.co/search-labs/blog/columnar-storage-elasticsearch-index-modes)).

The [9.6.0 defaults](https://github.com/elastic/elasticsearch/blob/v9.6.0/libs/columnar/src/main/java/org/elasticsearch/columnar/string/StringColumnOptions.java#L112) cap term bytes in the dictionary at 512 KiB. The [admission test](https://github.com/elastic/elasticsearch/blob/v9.6.0/libs/columnar/src/main/java/org/elasticsearch/columnar/string/DictionaryPolicy.java#L61-L87) requires at least 90% coverage by value count and limits dictionary term bytes to 20% of the column’s value bytes. The larger savings on low-cardinality fields fit this explanation. The test did not trace which encoding each field used.

The [codec selector](https://github.com/elastic/elasticsearch/blob/v9.6.0/server/src/main/java/org/elasticsearch/index/codec/columnar/ColumnarDocValuesFormatSelector.java#L58-L61) checks both columnar mode and the **index creation version**. A force merge on 9.6 cannot change the creation version of a 9.5 index. For a data stream, measure a new backing index after rollover separately. I did not test the same index across an upgrade. Columnar remains in technical preview in 9.6.

### Where the space went: `_disk_usage`

After force merge on `base` in the original second run on 9.6.0, we ran `POST <index>/_disk_usage?run_expensive_tasks=true`. The total is the store size. The [API estimates](https://www.elastic.co/docs/api/elasticsearch/operation/operation-indices-disk-usage) the breakdown by structure and field. Some metadata is excluded and stored fields share compressed blocks, so the parts may not add up to the total. All sizes are in MB. This API has been experimental since Elastic Stack 7.15. It’s resource intensive, so target a single backing index. Estimates for small indices can be inaccurate.

| Setting | Total | stored fields | inverted index | doc values | points | Largest field |
| --- | --- | --- | --- | --- | --- | --- |
| `std` | 100.4 | 63.4 | 16.6 | 15.5 | 4.6 | `_source` 61.3 |
| `std-bc` | 64.0 | 27.0 | 16.6 | 15.5 | 4.6 | `_source` 26.1 |
| `std-syn` | 46.0 | 8.6 | 16.8 | 15.8 | 4.6 | `trace.id` 17.4 |
| `logsdb` | 35.4 | 1.0 | 14.9 | 16.7 | 2.7 | `trace.id` 17.4 |
| `columnar` | 19.5 | 0.0 | 5.8 | 13.4 | 0.0 | `message` 7.6 |

- `best_compression` only shrank stored fields (63.4MB to 27.0MB).
- With synthetic `_source`, stored fields almost disappear. Most of the remaining 8.6MB is `message._original` (6.4MB), the field `match_only_text` uses to keep the original text.
- Once `_source` is gone, the largest field was `trace.id`, a 32-character hex value (17.4MB across all its structures). Almost every value in this field is unique, and it stayed at 17.4MB under `std`, `std-bc`, `std-syn` and `logsdb` on both `base` and `hicard`, so changing the sort and codec did not shrink it in these runs. If size does not drop as expected after moving to logsdb, first check whether high-cardinality keyword fields like this have both an index and doc values.
- `columnar` does not index keyword fields, so the inverted index shrank to 5.8MB, and points went to zero. `trace.id` dropped to 4.8MB.

On `longmsg`, `message._original` in `std-syn` was 24.5MB, larger than the entire `_source` of `std-bc` (22.0MB). logsdb stored the same text in 11.1MB. The raw table is in [`results/9.6.0/disk_usage_run2.csv`](https://github.com/Munsik/engineering-notes/blob/main/labs/data/storage-footprint/results/9.6.0/disk_usage_run2.csv).

### Indexing cost

In the original 9.6.0 runs, Elasticsearch process CPU time per 1,000 documents on `base` was 64.3/29.3 ms for `std`, 36.9/29.0 ms for `std-bc`, 29.0/25.8 ms for `std-syn`, 53.5/26.7 ms for `logsdb`, and 45.9/27.5 ms for `columnar`. Each pair gives run 1 followed by run 2.

On `hicard`, the order reversed. CPU time for `std` and `logsdb` was 38.7/33.9 ms in run 1 and 29.3/32.0 ms in run 2. The configurations ran in a fixed order with the client on the same machine. These runs cannot isolate warm-up or load effects. CPU time alone cannot establish throughput. To estimate operating costs, measure completed writes, rejections, and latency at the same offered load.

The new 9.6.0 runs compared each of four alternatives with `std` on each of four datasets. With the order reversed, 4 of 16 CPU comparisons and 4 of 16 comparisons of documents per second tied or changed direction. The elapsed time includes recording responses and refreshing the index.

### Query latency

In the [new 9.6.0 comparison](https://github.com/Munsik/engineering-notes/tree/4f11b92971f5efc06161c3ea157957d6e0c50e61/labs/data/storage-footprint/confirm146), we turned off the request cache and kept the first three calls separate. The table shows median client times in milliseconds for the next 15 calls in runs 1 and 2. Times include JSON decoding. We recorded each request and the server’s `took` separately.

| Request | `std` | `std-bc` | `std-syn` | `logsdb` | `columnar` |
| --- | --- | --- | --- | --- | --- |
| `service.name` term + count (`base`) | 2.90 / 1.71 | 2.72 / 2.10 | 2.11 / 2.01 | 2.62 / 2.39 | 2.30 / 2.45 |
| `@timestamp` range + `host.name` terms aggregation (`base`) | 5.26 / 3.24 | 3.66 / 3.61 | 3.48 / 3.17 | 3.60 / 3.14 | 10.63 / 8.64 |
| Same aggregation (`hicard`) | 4.59 / 4.11 | 4.41 / 4.00 | 4.02 / 4.25 | 3.79 / 5.16 | 15.28 / 35.38 |
| Fetch 100 `_source` documents (`base`) | 7.82 / 4.73 | 11.85 / 11.33 | 7.77 / 5.76 | 8.18 / 5.91 | 7.60 / 5.26 |

Fetching 100 documents from `base` took 6.13–53.79 / 4.29–5.80 ms with `std` and 9.14–15.57 / 9.25–36.30 ms with `std-bc` (minimum–maximum in each run). The 10–33% estimate in the [documentation](https://www.elastic.co/docs/reference/elasticsearch/index-settings/index-modules) concerns retrieval by ID. Here we searched for `log.level: ERROR` and retrieved up to 100 results. Use the fields and batch size your application needs.

The range starting at 00:30 UTC matched 120,000 documents on `base` and `hicard` each, and none on the other two datasets. Across four queries and four alternatives on four datasets, excluding eight empty comparisons left 56 comparisons against `std`. Of those, 17 tied or changed direction between runs. Smaller files do not guarantee faster aggregations.

The earlier [raw JSONL records](https://github.com/Munsik/engineering-notes/tree/main/labs/data/storage-footprint/results) retain only medians for search latency. The three-field [Elastic Cloud Hosted 9.5.5](https://github.com/Munsik/engineering-notes/blob/main/labs/data/storage-footprint/results/9.5.5/logsdb_hicard_ech-9.5.5.json) summary lacks the full requests, generator, seed and individual samples. We excluded it from the local comparison. The different workloads cannot establish a CPU or version effect.

### The `_source` you get back is different

To check what an app can read, we indexed the same document in four data streams with different settings and retrieved it by search. The mapping uses `ip` for `dns.answers`, ordinary objects for the `links` array and `enabled: false` for the `debug` object. Here is the input.

```json
{
  "@timestamp": "2026-11-26T10:00:00.000Z",
  "host": { "name": "host-1" },
  "message": "dns lookup ok",
  "dns": { "answers": ["10.0.0.3", "10.0.0.1", "10.0.0.3"] },
  "links": [ { "trace_id": "t1", "span_id": "s1" }, { "trace_id": "t2", "span_id": "s2" } ],
  "service.name": "checkout",
  "debug": { "raw": { "k": "v" } }
}
```

| Item | `std` | `std-syn` (no keep) | `logsdb` (keep `arrays`) | `logsdb_columnar` |
| --- | --- | --- | --- | --- |
| `dns.answers` IP array | Unchanged | Sorted and deduplicated to `["10.0.0.1", "10.0.0.3"]` | Original order and duplicates | Original order and duplicates under the top-level key `"dns.answers"` |
| `links` object array | Unchanged | Split into `{"span_id": [...], "trace_id": [...]}` | Unchanged | Split into two arrays, `links.trace_id` and `links.span_id` |
| Top-level key `"service.name"` | Unchanged | `{"service":{"name":"checkout"}}` | `{"service":{"name":"checkout"}}` | Top-level key retained |
| `host` object | Unchanged | Unchanged | Unchanged | Top-level key `"host.name"` |
| `debug` with `enabled: false` | Present | Present | Present | Dropped |
| Top-level key order | Input order | Alphabetical | Alphabetical | Alphabetical |

We compared the [earlier search results](https://github.com/Munsik/engineering-notes/blob/main/labs/data/storage-footprint/results/9.6.0/fidelity.json) with the [new responses](https://github.com/Munsik/engineering-notes/tree/4f11b92971f5efc06161c3ea157957d6e0c50e61/labs/data/storage-footprint/confirm146). Two runs per configuration on Trial yielded 16 search results across [9.5.5](https://github.com/Munsik/engineering-notes/blob/424953c457a35a9b16adcba8c38f67cff737b2d4/labs/data/storage-footprint/confirm146/checks/9.5.5-summary.json) and [9.6.0](https://github.com/Munsik/engineering-notes/blob/424953c457a35a9b16adcba8c38f67cff737b2d4/labs/data/storage-footprint/confirm146/checks/9.6.0-summary.json). Each matched the earlier result for its version and configuration, including the JSON values and top-level key order. The table shows where those results differ from the input.

- With the `logsdb` default of `index.mapping.synthetic_source_keep: arrays`, this document retained the IP order, duplicates, and pairs in `links`. The dotted key `service.name` became an object. The [array setting](https://www.elastic.co/docs/manage-data/data-store/data-streams/logs-data-stream-configure#logsdb-synthetic-source) does not guarantee an exact copy of every object structure.
- In `std-syn`, a standard index with [default synthetic source settings](https://www.elastic.co/docs/reference/elasticsearch/mapping-reference/mapping-source-field), the IP addresses came back sorted and deduplicated. Synthetic source follows the field names in the mapping. Dynamic mapping treats dots as object boundaries by default. Within an object with `subobjects` disabled, dots remain part of the field name.
- In `logsdb_columnar`, `links` split into arrays by property and `debug` disappeared. Arrays of equal length do not guarantee the original pairings. [Columnar source rules](https://www.elastic.co/docs/reference/elasticsearch/columnar#columnar-source-fidelity) reject `synthetic_source_keep` and `store: true`. If the pairs matter, test the app with one level of `nested` mapping before switching. The table does not cover `nested`.

If anything reads `_source` verbatim, check these differences before switching. Typical examples are reindex jobs, scripts that read the original with dotted keys such as `params._source['a.b']`, and integrations that pass the original document to another system unchanged.

In a [separate 9.6.0 trial test](https://github.com/Munsik/engineering-notes/tree/3b2e86b36a6b2c281aa28abbcb77e6cdf39aa63b/labs/editorial-103/ids-and-source), we wrote `["b","a","b"]` to two keyword fields, `route` and `tags`, in standard indices. In both runs, GET returned the original arrays with stored source and `["a","b"]` for both fields with synthetic source. Setting `synthetic_source_keep: all` on `route` restored only that field. Defer the switch if an application also relies on the order of `tags`. This test did not use the default array settings for logsdb.

[When to switch storage modes](#key-takeaway)

If you reconstruct a request path, check which duration belongs to each hop. In [two runs on self-managed 9.6.0 with a trial license](https://github.com/Munsik/engineering-notes/tree/9c86b0f0067b5e6ea42123b8637f2a9cf3454768/labs/editorial-103/objects-and-receipts), we indexed two hops in a standard index, first `z` at 10 ms and then `a` at 90 ms. With the default synthetic source behavior, the names came back as `[a, z]` and the durations as `[10, 90]`. Joining by position would assign 10 ms to `a`. Storing the original source or setting [`synthetic_source_keep: all`](https://www.elastic.co/docs/reference/elasticsearch/mapping-reference/mapping-source-field) on the `hops` object with synthetic source preserved both pairs in order in both runs. Measure the extra storage separately.

## What changes with the license and the index template

Check the effective source mode and sort order separately. Even when creation succeeds, the subscription can affect source storage and the creation path can affect sorting.

<span id="without-a-license-synthetic-_source-silently-becomes-stored"></span>

### Source storage in the Basic tests

First, use [`GET _license`](https://www.elastic.co/docs/api/elasticsearch/operation/operation-license-get) to check for `active` status and the expected tier. In the [follow-up checks](https://github.com/Munsik/engineering-notes/tree/4f11b92971f5efc06161c3ea157957d6e0c50e61/labs/data/storage-footprint/confirm146), the first lookup returned 404 on all eight fresh nodes. We waited for the expected tier and status before creating standalone indices. We did not repeat the preactivation case in the [earlier lab notes](https://github.com/Munsik/engineering-notes/tree/main/labs/data/storage-footprint).

We tested each tier twice per version on 9.5.5 and 9.6.0. All 32 standalone index creation requests in this comparison returned HTTP 200 without a `Warning` header. The table shows `index.mapping.source.mode` read after creation, normalized to uppercase.

| Requested setting | Basic | Trial |
| --- | --- | --- |
| Default standard index | `STORED` | `STORED` |
| Standard index with `index.mapping.source.mode: synthetic` | `STORED` | `SYNTHETIC` |
| `index.mode: logsdb` | `STORED` | `SYNTHETIC` |
| `index.mode: logsdb_columnar` | `COLUMNAR_STORED` | `SYNTHETIC` |

The new Basic results agreed with [two earlier 9.6.0 Basic runs](https://github.com/Munsik/engineering-notes/tree/a2fb0439fd4ca3c4fd619920239e9d62b203016e/labs/editorial-103/basic-and-silence). With all four settings, GET returned the original `route` array, `["b","a","b"]`. On Trial, only the standard index requesting synthetic source returned `["a","b"]`.

On both tiers, `logsdb_columnar` returned `{"service":{"name":"red"}}` as `{"service.name":"red"}`. Even if the order in `route` matches, hold off on switching until an app that expects a `service` object can read the same value.

Without the subscription required for synthetic source, [`logsdb`](https://www.elastic.co/docs/manage-data/data-store/data-streams/logs-data-stream-configure) stores the original JSON. In [`logsdb_columnar`](https://www.elastic.co/docs/reference/elasticsearch/columnar), the fallback is `columnar_stored`. It stores a flattened document at index time. You get the same content as you would with reconstruction at query time, so this fallback won’t restore the pairs in an array of objects. Check the [Hosted subscription matrix](https://www.elastic.co/subscriptions/cloud) separately for each mode and its synthetic source feature.

In 9.5.5, `LogsdbIndexModeSettingsProvider.java` can select stored source based on the decision in `LogsdbLicenseService.java`. Legacy exceptions depend on the license start date and specific uses such as time series. Do not assume they cover ordinary logs.

[Get the index settings](https://www.elastic.co/docs/api/elasticsearch/operation/operation-indices-get-settings) and record the mode, codec, source mode and sort fields for each backing index. Replace `logs-*` with the stream name you want to check.

```console
GET logs-*/_settings/index.mode,index.codec,index.mapping.source.mode,index.sort.field?include_defaults=true&flat_settings=true
```

<span id="hostname-sorting-only-applies-through-a-data-stream-template"></span>

### Default `host.name` sorting by template

Check the [default sort settings](https://www.elastic.co/docs/manage-data/data-store/data-streams/logs-data-stream-configure#logsdb-sort-settings) on the actual write target. In the [behavior checks](https://github.com/Munsik/engineering-notes/tree/4f11b92971f5efc06161c3ea157957d6e0c50e61/labs/data/storage-footprint/confirm146), we read settings and mappings immediately after creation, with no explicit sort. Each path below gave the same result in all eight checks, two runs per tier on Basic and Trial for each of 9.5.5 and 9.6.0.

| How it was created | Resulting `index.sort.field` |
| --- | --- |
| Standalone create request with `index.mode: logsdb` and `host.name` mapped as `keyword` | `["@timestamp"]` |
| Template with `index.mode: logsdb` and no `data_stream` | `["@timestamp"]`, no `host.name` mapping |
| Template with `index.mode: logsdb` and `data_stream: {}` | `["host.name", "@timestamp"]` |
| New `logs-footprint-default` data stream matching the built-in `logs` template | `["host.name", "@timestamp"]` |

All four paths sorted `@timestamp` in descending order. Both data streams already mapped `host.name` as `keyword` and sorted it in ascending order before the first write. The standalone index in the first row had the same field type but no host sort. In 9.5.5, `retrieveIndexModeFromTemplate` in `ProjectMetadata.java` reads the mode from a data stream template. `LogsdbIndexModeSettingsProvider.java` uses it to determine default sorting and field injection.

A comparison using two ordinary indices may omit the sort applied to a data stream. The five storage configurations all used data streams created from data stream templates.

## How to apply it

### New data streams

[The defaults for `logs-*-*` streams](https://www.elastic.co/docs/manage-data/data-store/data-streams/logs-data-stream#logsdb-availability) depend on your deployment. Starting in Elastic Stack 9.0, new streams matching this pattern default to `logsdb`. If you upgraded from 8.x and had no matching streams at the time, new matching streams get `logsdb` automatically. If you already had matching streams, check the effective template and the settings of the new backing index.

In Elasticsearch, Observability and Security Serverless projects, `logsdb` is generally available and [applies automatically](https://www.elastic.co/docs/manage-data/data-store/data-streams/logs-data-stream) to both new and existing matching streams. [`columnar` and `logsdb_columnar` on Serverless](https://www.elastic.co/docs/release-notes/cloud-serverless) are in technical preview. [Vector Database projects](https://www.elastic.co/docs/reference/elasticsearch/index-settings/index-modules) reject all three modes. The license checks and force merges in this article are specific to the self-managed tests. Here’s how to set the mode for a different naming pattern on Elastic Stack.

```console
PUT _index_template/app-logs
{
  "index_patterns": ["app-logs-*"],
  "data_stream": {},
  "priority": 200,
  "template": {
    "settings": {
      "index.mode": "logsdb"
    }
  }
}
```

To try `logsdb_columnar`, put `"index.mode": "logsdb_columnar"` in the same place. It is a preview feature and the mode cannot be changed after creation, so test it on a separate data stream first.

### Columnar defaults changed in 9.6

For new [columnar indices](https://www.elastic.co/docs/reference/elasticsearch/columnar) on 9.6, check search behavior and malformed values as well as the [doc values format](#changes-from-955). The storage comparison used `match_only_text` for `message`, which omits positions and norms. The following checks of `text` defaults used a separate fixture.

The December 14, 2026 [Dev Tools record](https://github.com/Munsik/engineering-notes/blob/main/labs/data/storage-footprint/columnar-96.console) from Elastic Cloud Hosted 9.6.0 contains requests and comments about the results. The responses below come from [run 1](https://github.com/Munsik/engineering-notes/blob/4f11b92971f5efc06161c3ea157957d6e0c50e61/labs/data/storage-footprint/confirm146/checks/9.6.0-1/complete.json) and [run 2](https://github.com/Munsik/engineering-notes/blob/4f11b92971f5efc06161c3ea157957d6e0c50e61/labs/data/storage-footprint/confirm146/checks/9.6.0-2/complete.json) with the same inputs on self-managed 9.6.0 Trial. We queried each index separately and requested ES|QL results in JSON. The original Hosted responses and variation across runs remain unknown.

- **Phrase search.** With `message` mapped as `text`, `index_options` and `norms` were `positions` and `true` in standard mode, and `docs` and `false` in columnar mode. A separate columnar index held document 1, “disk full on node a,” and document 2, “full disk on node b.” In both runs, `match_phrase` and ES|QL `MATCH_PHRASE` on `message` returned only document 1 for “disk full.”
- **Unindexed text.** We also put the two sentences in `raw`, a `text` field with `index: false`. In both runs, `match_phrase` for “disk full” matched only document 1, and a `term` query for “disk” matched both. Each hit on `raw` scored 1 in the new responses. The [documentation](https://www.elastic.co/docs/reference/elasticsearch/columnar) says full-text queries on `text` and `match_only_text` with `index: false` read and analyze values, so `search.allow_expensive_queries: false` blocks them. We did not test that restriction or the cost under production load.
- **Long keywords.** We mapped `tag` as a `keyword` with `ignore_above: 10` and sent 26 lowercase ASCII letters. In both runs, the standard index listed `tag` in `_ignored`, the `term` query had zero hits and ES|QL returned `null`. The columnar index returned one hit and the original value in ES|QL. Seeing `ignore_above` in the mapping is insufficient to conclude that long values are excluded.
- **Malformed numbers.** With `n` mapped as `long` and `ignore_malformed: true`, sending `not-a-number` produced `null` for `n` in ES|QL in both modes. The columnar index listed `n` in `_ignored` and returned the original string in `_source`. The [internal column](https://www.elastic.co/docs/reference/elasticsearch/mapping-reference/doc-values) `n._on_failure` was absent from the mapping and `docvalue_fields`. Naming it in ES|QL returned HTTP 400 with `Unknown column` in both runs.

**Check values over 32,766 bytes separately.** The two 33,000-byte requests in the Hosted notes differed in both `index` and `ignore_above`. After repeating those requests on self-managed nodes, we varied the settings independently. In each run, we omitted `index` or set it to `false` or `true`, each with `ignore_above` omitted or set to 10. For each combination, we submitted one value at each of 32,766, 32,767 and 33,000 bytes, using the ASCII character `x`.

Across the 36 writes in two runs, `index: true` stored all four 32,766-byte values and rejected all eight longer values with HTTP 400 for exceeding the length limit. Omitting `index` gave an effective value of `false`. All 24 writes with `index` omitted or explicitly set to `false` returned HTTP 201. In both runs, the stored count per combination was 1 of 3 with `index: true` and 3 of 3 otherwise. Changing `ignore_above` did not affect these results.

The [columnar documentation](https://www.elastic.co/docs/reference/elasticsearch/columnar) says indexing fails above 32,766 bytes. Successful writes to unindexed fields in this test do not establish search or migration compatibility for oversized values. Keep production input limits in place. Indices created before 9.6 retain their previous behavior for `ignore_above` and `ignore_malformed`.

The `vectordb_columnar` mode entered technical preview in 9.6. Designed for vector and hybrid search, it indexes `dense_vector` fields and uses `index_options: positions` and `norms: true` for `text`. Dynamic mapping creates indexed `text` fields for strings without a `.keyword` multi-field. We did not test this mode.

### Existing data streams and integration data streams

- On a cluster upgraded from 8.x to 9.x, existing `logs-*-*` data streams do not become logsdb automatically ([Logs data streams](https://www.elastic.co/docs/manage-data/data-store/data-streams/logs-data-stream#logsdb-availability)).
- A template change applies from the next rollover. Backing indices that already exist stay as they are.
- For an integration data stream, leave the managed template intact and use the [`@custom` component template](https://www.elastic.co/docs/manage-data/data-store/data-streams/logs-data-stream-integrations) for that dataset.

First check [`GET _component_template/logs-nginx.access@custom`](https://www.elastic.co/docs/api/elasticsearch/operation/operation-cluster-get-component-template). The following `PUT` overwrites a template with the same name. Use the example only when the template is absent. If it exists, preserve its mappings and settings when adding `index.mode`. After rollover, check the settings and ingested documents on the new backing index.

```console
PUT _component_template/logs-nginx.access@custom
{
  "template": {
    "settings": {
      "index.mode": "logsdb"
    }
  }
}

POST logs-nginx.access-default/_rollover
```

Check these before switching:

- If `host.name` is already mapped as something other than keyword, you can get a mapping error. You can sort by `@timestamp` alone to avoid the conflict. When you set [`index.sort.field`](https://www.elastic.co/docs/reference/elasticsearch/index-settings/sorting) explicitly, Elasticsearch [doesn’t add `@timestamp` to the sort automatically](https://www.elastic.co/docs/manage-data/data-store/data-streams/logs-data-stream-configure#logsdb-sort-settings), even if it’s in the mapping. To keep the newest logs first within each group in a segment, list `@timestamp` last and set its entry in `index.sort.order` to `desc`.
- In [two 9.6.0 trial runs](https://github.com/Munsik/engineering-notes/tree/acd6b036fee784d923cd377ab7210b1ece3028dd/labs/editorial-103/defaults), logsdb defaulted to `ignore_malformed: true`, `ignore_above: 8191` and `ignore_dynamic_beyond_limit: true`. With `unknown` in an integer field, standard returned 400. Logsdb returned 201 and listed the field in `_ignored`. Other mapping errors can still reject the document.
- Use the table above to check whether anything reads `_source` verbatim.

## Decision guide

In a [separate 9.6.0 trial test](https://github.com/Munsik/engineering-notes/tree/e1df2540c1b63e2195ee8ce43b4b65078ccdc96b/labs/editorial-103/first-value-and-counts), we wrote `b, a, b` to both `route` and `tags`. An application that reads the first value of each field expects `b, b` from the original document. On a standard index, synthetic `_source` returned `a, a` as the first values. Setting `synthetic_source_keep: all` on `route` alone gave `b, a`. Applying it to both fields restored `b, b` in both runs. Comparing sets of values would have shown no difference across the four configurations.

Even when the array matches, the application may look for the wrong key. In [two 9.6.0 trial runs](https://github.com/Munsik/engineering-notes/tree/6d8116d696bc628930bd8c7a2afa99cd7861e358/labs/editorial-103/keys-and-senders) on a standard index with synthetic `_source` and `index.mapping.synthetic_source_keep: arrays`, GET returned the original `route` array, `["b","a","b"]`. But the value `"shop"` from the literal top-level key `"service.name"` came back as `{"service":{"name":"shop"}}`. Code looking for the literal key at the top level missed it in both runs.

Suppose a vacant first slot means no one is assigned. In [two tests on self-managed Elasticsearch 9.6.0 with a trial license](https://github.com/Munsik/engineering-notes/tree/bae74f4be812fa78e124ebe0a38acf9731c6423d/labs/editorial-103/recovery-and-arrays), we wrote `[null,"b","c"]` to a [keyword field](https://www.elastic.co/docs/reference/elasticsearch/mapping-reference/keyword) in standard indices without setting `null_value`. Stored source kept all three positions. With default synthetic reconstruction, GET returned `["b","c"]` in `_source`. The app would read b as the assignee. Setting `synthetic_source_keep: all` on that field brought back the leading `null`. If position matters, compare empty slots and array length along with the values.

<aside id="key-takeaway" aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">Key takeaway</p>

**Put the LogsDB migration on hold and keep the original source if a change in array order or key structure breaks an application.**

First, have app owners compare both configurations with the same logs. Record the values each app reads and the routes it selects. In a search test, `logsdb` preserved DNS answer order but moved `"checkout"` from the top-level key `"service.name"` into the `service` object. If the app handles both forms as expected, that change alone needn’t block migration.

To check whether you can double retention, have the operations team record the effective `index.codec` and `_source` mode and measure primary bytes per document with identical input and merge conditions. If daily document counts and bytes per document for each configuration stay constant, the candidate must use at most half the current space per document.

In run 2 on a 9.6.0 trial license, `logsdb` saved 64.8% over the default codec on synthetic `base` logs. If you already store the original source with `best_compression`, use that baseline instead. Savings fell short on `base` (44.8%) and met the target on `fields200` (52.4%). Reconsider migration once every app returns the expected results and representative logs meet the storage target.

</aside>

```mermaid
flowchart TD
    S["Want to reduce<br/>log storage"] --> L{"Can you use<br/>synthetic _source?"}
    L -- No --> BC["best_compression<br/>(with logsdb, _source stays STORED)"]
    L -- Yes --> F{"Does anything read<br/>_source verbatim?"}
    F -- Yes --> K["Keep stored source<br/>Verify the full document with the consumer"]
    F -- No --> P{"OK to run preview<br/>features in production?"}
    P -- No --> LD["logsdb"]
    P -- Yes --> C{"OK if keyword term filters<br/>and aggregations get slower?"}
    C -- Yes --> LC["logsdb_columnar<br/>(test on a separate data stream)"]
    C -- No --> LD
```

| Situation | Recommendation |
| --- | --- |
| Sizing for a longer retention period | Use your current settings as the baseline, load the same shareable synthetic sample with both settings, and measure bytes per document. Do not multiply by a published savings figure |
| Logs that already use `best_compression` | In run 2 on 9.6.0, logsdb used 44.8% less space than `std-bc` on `base`, 39.6% less on `hicard`, and 34.2% less on `longmsg`. Measure again with input representative of your own logs. |
| Logs with many fields | On synthetic `fields200` logs, logsdb used 72.7% less space than `std` and 52.4% less than `std-bc`. Check the value distribution and the share taken by the source even when field counts match. |
| Logs with long stack traces | On `longmsg`, `std-bc` was smaller than `std-syn`. Compare both with a representative share of long messages. |
| Moving a live data stream to logsdb | At the same offered load over equal intervals, compare CPU headroom, documents processed, and the increase in `rejected` separately for [`write_coordination` and `write`](https://www.elastic.co/docs/reference/elasticsearch/configuration-reference/thread-pool-settings). |
| Size does not drop as much as expected | Look at per-field size with `_disk_usage` and check whether high-cardinality ID fields have both an index and doc values |
| Estimating savings in advance | Load identical input into two isolated data streams and stop writes before a [force merge](https://www.elastic.co/docs/api/elasticsearch/operation/operation-indices-forcemerge). Compare primary bytes per document and investigate differences with `_disk_usage`. See `labs/data/storage-footprint/run.py`. |

## References

- [Logs data streams](https://www.elastic.co/docs/manage-data/data-store/data-streams/logs-data-stream)
- [Configure a logs data stream](https://www.elastic.co/docs/manage-data/data-store/data-streams/logs-data-stream-configure)
- [Enable logsdb for integrations](https://www.elastic.co/docs/manage-data/data-store/data-streams/logs-data-stream-integrations)
- [_source field](https://www.elastic.co/docs/reference/elasticsearch/mapping-reference/mapping-source-field)
- [Columnar index mode](https://www.elastic.co/docs/reference/elasticsearch/columnar)
- [General index settings](https://www.elastic.co/docs/reference/elasticsearch/index-settings/index-modules)
- [Analyze the index disk usage API](https://www.elastic.co/docs/api/elasticsearch/operation/operation-indices-disk-usage)
- Search Labs: [LogsDB index mode](https://www.elastic.co/search-labs/blog/elasticsearch-logsdb-index-mode), [One field, one copy: How Elasticsearch columnar storage drops the inverted index](https://www.elastic.co/search-labs/blog/columnar-storage-elasticsearch-index-modes)
- Observability Labs: [Elasticsearch over the years: how LogsDB cuts index size](https://www.elastic.co/observability-labs/blog/elasticsearch-logsdb-storage-evolution)
- Elasticsearch 9.5.5 source: [`ProjectMetadata.java`](https://github.com/elastic/elasticsearch/blob/v9.5.5/server/src/main/java/org/elasticsearch/cluster/metadata/ProjectMetadata.java), [`LogsdbIndexModeSettingsProvider.java`](https://github.com/elastic/elasticsearch/blob/v9.5.5/x-pack/plugin/logsdb/src/main/java/org/elasticsearch/xpack/logsdb/LogsdbIndexModeSettingsProvider.java), [`LogsdbLicenseService.java`](https://github.com/elastic/elasticsearch/blob/v9.5.5/x-pack/plugin/logsdb/src/main/java/org/elasticsearch/xpack/logsdb/LogsdbLicenseService.java)
