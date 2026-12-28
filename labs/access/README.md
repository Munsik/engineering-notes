# Access control experiments

[한국어](README.ko.md)

The [access control collection](https://munsik.github.io/engineering-notes/en/access/) uses the following experiments.

| Resource | What it checks | Notes |
| --- | --- | --- |
| [Local 9.6.0 replay](../replay/) | Role combinations, space privileges and authentication after account deletion, twice each | 01, 04 |
| [Access and audit checks](../field-validation/) | DLS, FLS, rejected writes, key invalidation and audit events on a local 9.6.0 trial | 05 |
| [Kibana script](run_in_kibana.js) | Build a two-million-document index, compare API keys and role combinations, measure three searches, check visible fields, key expiry, invalidation and derived keys, and compare Discover privilege names | [01](https://munsik.github.io/engineering-notes/en/access/01-roles-and-spaces/), [02](https://munsik.github.io/engineering-notes/en/access/02-dls-fls/), [04](https://munsik.github.io/engineering-notes/en/access/04-api-keys/) |
| [Audit queries](03-audit-log.console) | Enable auditing, create events and run five queries on ECH elastic-cloud-logs-* | [03](https://munsik.github.io/engineering-notes/en/access/03-audit-log/) |
| [ECH summary](results/ech-9.5.5.json) | Recorded results and shared lab key inventory | |

The [expanded index counts](../editorial-103/counting/) and [missing request IDs and per-user totals](../editorial-103/grouping/) use synthetic input on local 9.6.0. The original ECH audit events are unavailable.

## Replaying the original setup

Use a dedicated 9.5.5 Elastic Cloud Hosted lab with no existing lab-acl data. Run the script from the developer console of a browser signed into Kibana. The console proxy requests use the API key in the Authorization header and omit browser credentials. Each key needs Console access through `feature_dev_tools.all`.

Pass the source index name to `buildIndex()`. The test used two million synthetic syslog events with `message` and `@timestamp`. Keys expire after one day by default. The short lifecycle test uses one minute and the Discover test uses one hour. Run `cleanup()` to invalidate the test keys and remove lab-acl.

## Correcting the median and checking access independently

December 20, 2026. In the [9.5.5 archive](results/ech-9.5.5.json), `dls_perf` labels the seventh of 12 sorted values as `median`. The [old collector](https://github.com/Munsik/engineering-notes/blob/96f74870e018d9a5658c70aa3fb4a738cc7e42ce/labs/access/run_in_kibana.js#L55-L59) discarded the sixth value. The midpoint cannot be reconstructed. The original JSON is unchanged. The corrected collector retains the first request and all 12 subsequent values in order. It reports the mean of ranks six and seven, the seventh value and nearest-rank p90 at rank eleven separately. Elasticsearch reports `took` in milliseconds. Zero does not mean the request was free.

The [new experiment](replay.py) used two fresh Elasticsearch 9.6.0 trial containers on Rancher Desktop, one at a time, each with two CPUs, a 2,050 MiB memory limit, a 768 MiB heap, no external network and no exposed ports. Each index held 20,000 synthetic documents on one primary with no replicas. For n from 0 to 19,999, the department is n modulo 20 and salary is 3,000 plus n modulo 7,000. Each search returns one hit, the exact count and the mean salary. For each of five privilege combinations, clear the query and request caches and run 13 searches with the request cache off. [Run two](results/access-9.6.0-2.json) reverses the order of [run one](results/access-9.6.0-1.json). Report the first request separately and compute the distribution on the next 12.

In both runs, limiting access to department 3 and hiding salary yielded 1,000 hits and a null mean. Adding unrestricted read access on the same index produced 20,000 hits and a mean of 6,349.5. The verifier checks counts, means, a returned document and error flags for each response against the input formula. Whichever combination ran first had the slowest initial request. These runs cannot recover the 9.5.5 samples or estimate production performance.

Run from the repository root. Only the final command needs a local Docker image and a new output directory.

```sh
node labs/access/check-perf.mjs
python3 -B labs/access/replay.py
python3 -B labs/access/replay.py new-access-run
```
