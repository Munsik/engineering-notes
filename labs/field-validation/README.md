# Five field checks · 2026-12-18

수집 경로와 자원, Fleet 변경, 접근 통제는 Rancher Desktop에서 측정했습니다. 제조 A2 분석과 승인 분기는 별도 ECH 9.6.0에서 실행했습니다. 아래 명령은 이 디렉터리에서 실행합니다. 원본 보존을 위해 재실행은 별도 복사본을 사용하세요. 데이터는 전부 합성했습니다.

| Article | Experiment | Evidence |
| --- | --- | --- |
| Ingest 01 | Four paths, normal and paused target, twice each | [Samples](samples/), [generator and pipeline settings](collect.py) |
| Ingest 07 | Four direct presets, twice each. Reuses the two balanced runs and the two Logstash queue pairs above | [CPU and RSS counters](samples/), [calculations](report.py) |
| Ingest 08 | Two managed clients, eight revisions, four image changes | [Policy](policy.json), [rollout](rollout.json), [re-enrollment](pilot.json) |
| Access 05 | Four role descriptors × two fresh keys | [Requests](access.py), [returned fields, HTTP status and audit events](access.json) |
| ML 09 | Two fresh jobs, six manual workflow runs | [Generator](mes.mjs), [ML](mes.json), [workflow](mes.yaml), [steps](steps.json) |

## Verify the archived evidence offline

```sh
python3 report.py
node mes.mjs
```

The Python report checks counts, scopes and outcomes and prints both runs and absolute differences before display rounding. It verifies the overlap between the final polling intervals in the second Kafka and memory runs, computes CPU time from the container counters, and checks the sent and searchable counts at each qualifying rollout poll separately from the final ID reconciliation. The Node script checks SHA-256 over JSON.stringify of the Console inputs and response projections. Neither command needs a cluster. Two runs show repeatability only. They cannot estimate tail latency or establish a causal speedup.

## Local replay in a disposable copy

[Environment and image digests](environment.json) · [container setup](lab.py). macOS 26.7.3, Rancher Desktop Docker engine 29.1.3, arm64, two vCPUs and 6,212,427,776 bytes shared by the VM. No dedicated cores or disk. Elasticsearch 9.6.0 trial, one node, 768 MiB heap, security and auditing enabled. Port 19600 for Elasticsearch and 15601 for Kibana bind only to loopback. Use a private test machine. HTTP and the temporary administrator account simplify this isolated test. Do not copy those settings into production.

Use Python 3.14.2 with `requests==2.32.3` and the Docker CLI. Pull the six tagged images in environment.json before starting and compare digests. Fleet also needs access to the Elastic Package Registry. Confirm the Docker context and use a clean copy under a writable parent. The lab reserves `enfv18` names and a private `.notes-bench-runtime` beside that copy. It generates disposable secrets there and in container environments. Keep runtime state and unfiltered logs private. Run the stop command even after a partial test. It deletes only these lab containers, named state volumes, network and runtime directory.

```sh
docker context show
python3 lab.py start
# Keep the archived samples in the original checkout.
mv samples archived-samples
python3 collect.py
python3 access.py
python3 kibana.py
python3 server.py
python3 install.py
python3 policy.py
python3 rollout.py
python3 report.py
python3 lab.py stop
```

### Collector

The 22 JSON files cover 16 path runs and six additional preset runs. Run order is fixed in collect.py. Elasticsearch stays warm, each Agent starts fresh, and each relay type starts a fresh Logstash process. We cleared the data stream's documents between runs. The default logs template, refresh timing, file scan, retries, JVM startup effects, sampling overhead and competing VM work can all affect completion. No steady-state warm-up correction. The fixture contains a 24-character padded run label, two separators, six sequence digits, 479 x characters and a newline. The 8,192,000 bytes are highly compressible.

Each `samples` row holds elapsed seconds at count observation, searchable count (null during pause), cumulative cgroup CPU microseconds and summed process VmRSS in KiB. Reading the counters via Docker exec immediately follows the count. The sampler also consumes resources. CPU % = counter delta / (10,000 × elapsed seconds). RSS MiB = max sum / 1,024. EPS = 16,000 / elapsed seconds. Elapsed time includes publishing the file and the first poll that sees the full batch. The last poll interval estimates timing resolution. `resume` records seconds to the return of unpause, including sampling and command overhead. Only subtract it in the paused tests.

Three seconds after the count threshold, refresh and scroll every message. Verify label and payload, then retain total, unique, missing and unexpected sequence numbers. The files preserve the counters and reconciliation results without duplicating 352,000 generated messages. Later retries are outside this window. No crash, disk loss, broker failover or sustained production load was tested.

### Authorization

Each case stores the exact read privilege, synthetic hit sources, HTTP status for search, create and post-revocation search, and the invalidation result. The trial node wrote JSON audit events to Docker output. The first attempt looked for a file inside the container. We repeated the matrix on a fresh index with new keys and kept only the complete run with audit records. The four selected fields associate the search, shard query, denied write and anonymous denial with one opaque ID per case. No request headers, API key values, account IDs or cluster identifiers are published.

### Fleet policy and version tests

[Kibana](kibana.py) → [Fleet Server and clients](server.py) → [Custom Filestream Logs](install.py) → [policy changes](policy.py) → [image replacement](rollout.py). We used fleet_server 1.6.1 and filestream 2.5.1. Kibana listed a loopback output initially. The setup points clients at the test service names on a private Docker network. The first Fleet Server bound to localhost, so we recreated it listening on all interfaces inside that network without publishing 8220. A macOS bind mount for Agent state failed with a socket chmod error. The successful setup uses named Docker volumes for state, plus a read-only bind mount for the input. The canary is the only file reader. The control checks policy isolation, not throughput.

- Each policy poll holds seconds and a map from hostname to [revision, status, version, upgradeable]. The clock starts before the PUT. The first online observation at the target revision includes the request itself and polling delay. An API acknowledgement alone does not establish that a client is ready.
- The rollout uses one append-only file across all four changes. Each poll holds elapsed seconds at count observation, sent count, searchable count and Fleet state. `observed − start` includes stopping and replacing the container, startup, batching, refresh and polling. `received` stores every [sequence, version] pair. Identity comparisons use the Fleet ID without publishing its value.
- The first image change used `enroll("canary", "9.5.5")` after removing the 9.5.4 container, reusing its volume. The hostname matched two online entries. Picking one by list order timed out after 145 seconds despite 9.5.5 events reaching Elasticsearch. [Pilot](pilot.json) captures the list projection and counts during that attempt. We reset the test enrollment, volume, file and data stream before the timed series. The replay now stops on duplicate hostnames.
- For an optional second check, run `python3 reenroll.py` **after** rollout.py and before stopping. [Trial two](reenroll.json) captures both online entries again. Only the first trial had ongoing input during re-enrollment, so compare the two agent lists, not their event counts. The second aggregation covers the completed timed series. We did not time the expiry of stale entries. [Container deployment](https://www.elastic.co/docs/reference/fleet/elastic-agent-container) · [Fleet upgrades](https://www.elastic.co/docs/reference/fleet/upgrade-elastic-agent)

## ECH replay in Kibana Console

ECH 9.6.0, four data nodes, green before and after. No local Docker dependency. Use an isolated test deployment with ML, Workflows, a permitted AI connector and permission to read execution records. This test sends only synthetic evidence to the configured model and can incur inference charges. Do not use a production connector or real incident data.

1. Run `node mes.mjs load` and paste its output into Dev Tools only after checking that the index, both ML jobs, datafeeds and workflow names are unused. Use each following argument the same way. The script prints requests without sending them. Stop on a conflict. For a fresh run with the same names, restrict execution lookups to the six newly returned run IDs.
2. Run `start` then `reads` after both bounded datafeeds finish. Compare the two jobs, each with one partition, a 64 MB model limit and a 15-minute bucket. Summary counts are input weights. The normal comparison starts at 2026-11-14 00:00 UTC and the injection at 2026-11-15 00:00 UTC. No APM integration or raw one-minute aggregation is involved.
3. Use `create` to install the manual workflow. `runs` replays the archived record responses in order, jobs 1 and 2 for approval, jobs 1 and 2 for rejection, then the same jobs for normal controls. To exercise new ML results instead, substitute the corresponding filtered response objects in `inputs.evidence` as JSON strings. Retain the six execution IDs locally. The default connector observed was `.anthropic-claude-4.8-opus-chat_completion`. Other deployments or model revisions can differ.
4. Use `check` and verify the four waiting gates. Replace the placeholders in `resume` with the corresponding new execution IDs. Approve only the two simulated actions specified. Check again after completion. [Step results](steps.json) are grouped in request order. They retain the actual AI category, connector, approval boolean, marker and step duration, excluding run identifiers and conditional wrappers. Gate times include the operator delay. All six final execution statuses were completed. No real restart, incident ticket or message was sent.
5. Run `clean` for only the objects you created. The archived run returned HTTP 200 for the six deletion requests. Normal Kibana history and audit retention still apply.

[Record scores](https://www.elastic.co/docs/api/doc/elasticsearch/operation/operation-ml-get-records) · [Approval](https://www.elastic.co/docs/explore-analyze/workflows/steps/wait-for-approval) · [Resume API](https://www.elastic.co/docs/api/kibana/operation/operation-post-workflows-executions-executionid-resume)
