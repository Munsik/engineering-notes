# 장애·수집·권한 실측 / Operations, ingestion and access tests

2026-12-18 · 로컬 Rancher Desktop에서 각 조건을 두 번씩 측정했습니다. 클러스터 장애와 전체 알림에 영향을 줄 수 있어 공유 ECH에서는 실행하지 않았습니다. [원본](results/)에서 직접 계산하려면 이 디렉터리에서 `python3 report.py`를 실행합니다. 운영 환경에서 장애 주입 스크립트를 실행하지 마세요.

Each comparison has two runs. Read the [recorded observations](results/) or run `python3 report.py` here with Python 3.11+ and assertions enabled. This offline check validates the recorded cases and prints the measured values. Some checks intentionally describe this sample. A different exit code, scheduling offset or response on replay deserves investigation. Two observations support a range, not a population estimate.

| 글 / Article | 관측한 값 / Measured outcome | 입력과 원본 / Fixtures and records |
| --- | --- | --- |
| Operations 03 | SIGKILL 137 vs OOM flag with exit 70, twice each | [diagnostics.py](diagnostics.py), [exit](results/exit.json) |
| Operations 04 | 차단 7.33–9.88초, 해제 9.92–9.93초 / block and release | [disk.py](disk.py), [water](results/water.json) |
| Operations 05 | 거절률 / rejection 0% vs 52.40–52.50% | [load.py](load.py), [requests](results/load.json) |
| Operations 07 | 첫 조회 timeout, red까지 / first red after 32.50–32.86 s | [partition.py](partition.py), [polls](results/partition.json) |
| Ingest 05 | 기본값에서 필드 무시 6건, 엄격한 매핑에서 4건 복구 / 6 ignored vs 4 restored | [strict.py](strict.py), [dlq.py](dlq.py), [1](results/dlq-1/), [2](results/dlq-2/) |
| Ingest 06 | 중복률 / duplicate ratio 3% and null | [counters.py](counters.py), [1](results/counter1.json), [2](results/counter2.json) |
| Operations 09 | 응답 파일 / bodies 37, HTTP 200 × 36 | [collector](../operations/offline-collect.sh), [status and sizes](results/offline.json) |
| Change 09 | 버전 일치 / matching versions 3/3 | [script](../change/version-inventory.sh), [inventory.py](inventory.py), [reports](results/inventory.json) |
| Detection 03 | 구간 내 억제 / suppressed 0/4 vs 2/4 | [omitted](results/windows.json), [V2](results/explicit.json), [status](results/window-status.json), [events](results/alerts.json) |
| Search 09 | 허용 2/2, 거부 및 비활성 0/2 / allowed, forbidden, disabled | [ES only](results/es-only.json), [Kibana](results/roles.json), [token probe](results/token-off.json), [final](results/token-on.json) |

## 실행 환경 / Environment

macOS 26.7.3, Rancher Desktop Docker 29.1.3 aarch64, shared 2 vCPUs and 6,212,427,776 bytes. Python 3.14.2, requests 2.32.3, bash, curl and jq. See [cluster metadata](results/cluster.json) and [trial metadata](environment.json) for builds and image digests. The image list includes cached images. Kafka did not run in these tests. Other Docker tasks and background JVM work were not controlled.

Use a clean, trusted local Docker context, a disposable checkout and synthetic inputs only. The scripts create and remove resources, disconnect a data node, kill isolated containers and change settings. They bind HTTP only to loopback. The first lab disables security. The second uses temporary credentials visible to local Docker administrators, a private bridge and HTTP without TLS. Never point these scripts at a shared deployment. No third-party notification destination is used. The images and Fleet packages require network access.

## 재현 / Replay

저장된 결과를 덮어쓰므로 별도 복사본을 쓰세요. 아래 두 환경은 순서대로 실행합니다. `notesops18*`, `enfv18*` 이름과 저장소 옆 `.notes-bench-runtime` 경로가 비어 있어야 합니다. 중단되면 본인이 시작한 환경의 stop 명령으로 정리하세요.

Run from `labs/ops-checks` in a spare copy. The commands overwrite results. Reserve ports 19281, 19600 and 15601. Keep the two labs separate. If interrupted, use the corresponding stop command only for a successfully created lab. An interrupted DLQ test can leave its own `enfv18dlq` volume. Verify ownership before removing it.

### A. Three-node Elasticsearch 9.6.0

```sh
python3 cluster.py start
python3 disk.py
python3 load.py
python3 partition.py
python3 diagnostics.py
python3 cluster.py stop
```

[cluster.py](cluster.py) sets n1 and n2 as master-eligible and n3 as data/ingest. Each JVM has 512 MiB heap and a 256 MiB tmpfs data path. mmap is off to avoid changing the VM map limit. The isolated exit tests use separate containers without networking.

- Watermark usage is 100 × (1 − available/total). Polling starts after each file operation. The 10 s stats interval and 0.5 s polling affect both times. This measures capacity thresholds, not disk throughput.
- Load rows are [seconds since start, HTTP status, round-trip ms, server took ms or null]. Use nearest-rank p95 of HTTP 200 only. Rejections are 429/all. CPU is 100 × process CPU ms/elapsed ms, one core per 100%. GC sums collector time deltas. Each six-second submission interval includes draining outstanding requests in elapsed time. The search queue was deliberately limited to four.
- For the disconnect, read health then single-copy and replicated documents sequentially. Time is sampled at health response. A 10 s read timeout stopped a pilot. The retained runs record 0.8 s timeouts explicitly. A successful local replica read does not prove all clients can reach all shards.
- The offline collector retains request status, byte counts and OS line counts. Raw system dumps can identify the machine and are excluded. Empty sections are missing evidence.

### B. Elasticsearch and Kibana 9.6.0 trial

```sh
export PYTHONPATH=../field-validation
python3 ../field-validation/lab.py start
python3 counters.py
python3 strict.py
python3 ../field-validation/kibana.py
```

If the last Fleet setup call returns 503 during license initialization, wait for Kibana readiness and retry only `python3 -c 'from kibana import fleet; print(list(fleet("setup", {})))'`. That happened during this run. Allow Fleet Server package 1.6.1 to install. Use an empty default space.

```sh
python3 ../field-validation/server.py
python3 inventory.py
python3 -c 'from lab import rm; rm("canary","control","fs")'
python3 identity.py
python3 managed.py
# Archive the old schedule so the next step only sees a new one.
if test -f results/windows.json; then mv results/windows.json results/windows.previous; fi
python3 -u alerts.py &
sender=$!
while ! test -s results/windows.json; do
  kill -0 "$sender" || exit 1
  sleep 1
done
python3 explicit.py
python3 finish.py
wait "$sender"
```

The sender and window poller run concurrently for about eleven minutes. Continue once both finish. The retry changes only the disposable node and restarts it.

```sh
python3 retry_identity.py
python3 ../field-validation/lab.py stop
python3 report.py
```

- Counters use two fresh TSDS per run, three samples per component and long counter fields. The query comes from the Korean article. Zero acknowledgments yield null. This does not measure live transport loss.
- Logstash 9.5.5 runs one worker. Each matrix uses a new DLQ volume per configuration. Compare main, retry1 and retry2. Each retry reads the same closed DLQ with a different cursor. Read the 400 reasons in TRACE records and compare actual IDs and counts. The stdout pattern counters missed these errors and cannot establish bulk status or conflict counts. Auto-generated IDs are labeled `auto`. The two unrelated code errors remain unresolved.
- Inventory runs with different keys and output folders. The report replaces the container hostname with `node1`. Count matches by version against a separate Fleet request. The measurements cover one page and include shell startup.
- [alerts.py](alerts.py) uses the [original rule and workflow](../detection/silencing/02-setup.console) and one every-time policy. [explicit.py](explicit.py) adds two V2 windows. [finish.py](finish.py) samples status and captures the final events. Use UTC [start, end) on each record and suppression = suppress/(fire + suppress). The receiver serialized group keys as `[object Object]`, so only compare receipt totals. Check group hashes on rule and action records. The archived status trace starts after the first window. This replay starts polling earlier. Scheduling jitter can change the counts.
- [identity.py](identity.py) creates the restricted role and control. [managed.py](managed.py) uses the 9.6.0 Kibana internal route solely to reproduce local setup. Use the [supported UI](https://www.elastic.co/docs/explore-analyze/workflows/authoring-techniques/run-workflow-as-service-account) elsewhere. [retry_identity.py](retry_identity.py) records the rejected token probe and repeats the managed-account matrix after enabling the token service. Count successful executions against refreshed document deltas. The excerpts omit credentials and retain failure messages for these synthetic accounts.
