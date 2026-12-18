# 2026-12-19 · 추가 대조 실험 / Controlled comparisons

[한·영 6편의 표](articles.json)를 [원본](results/)에서 다시 계산합니다. 모든 수치는 로컬 합성 데이터 기준입니다. 2회 값을 각각 공개하며 편차는 큰 값에서 작은 값을 뺍니다. 두 번 일치해도 다른 부하에서 재현된다고 보장할 수 없습니다. 파일로 대조한 저장량 표를 앞선 짧은 관측보다 우선합니다.

Recompute the [six bilingual tables](articles.json) from the [captures](results/). All fixtures are synthetic and local. We publish each run and use the range (maximum minus minimum) for spread. Agreement across two runs cannot establish generality. Prefer the file-verified sizing table over the earlier short polls.

```bash
cd labs/controlled
python3 verify.py
```

Offline verification uses Python 3.11+ without third-party packages. It decodes every UDP ID, matches status transitions to recorded deliveries, rescans finalized ML records, checks disk totals, scores answers and literal quotations, and compares the generated rows with both languages. This checks the published sample, including its observed failures. It does not require every future experiment to return these values.

## 실행 조건 / Reproducing the runs

별도의 폐기 가능한 복사본에서만 실행하세요. 기존 결과를 덮어쓰고 로컬 시험용 인덱스와 컨테이너를 삭제합니다. `modes.py`는 해당 노드의 라이선스를 Trial에서 Basic으로 전환합니다. 공용 ECH나 운영 클러스터를 사용하지 않았습니다.

Use a disposable clone in its own parent directory on a trusted machine. Run from `labs/controlled`. Use [the captured environment](environment.json), macOS ARM, Python 3.14.2 and requests 2.32.3. The image inventory includes cached images. Only those named below and the Python sender are used. Preserve the original captures before rerunning. The UDP runner skips existing files, so use an empty results directory. Keep assertions enabled.

```bash
export PYTHONPATH=../field-validation:../replay
mv results results-published && mkdir results
```

### Rancher Desktop

Docker 29.1.3, 2 vCPUs, 6,212,427,776 bytes RAM. Use a fresh local Docker context with no `enfv18*` resources or sibling `.notes-bench-runtime`. The [launcher](../field-validation/lab.py) creates the network and password. The published capture excludes credentials and local alert URLs. Stop only this test stack.

```bash
set -e
python3 ../field-validation/lab.py start
trap 'python3 ../field-validation/lab.py stop' EXIT
python3 ../field-validation/kibana.py
python3 alerts.py
python3 publish.py
python3 -c 'from lab import rm; rm("kb")'
python3 kernel.py
python3 ../field-validation/lab.py stop
trap - EXIT
```

- **Detection 01 and 02** · [Setup](../replay/notify.py) and [rules](../detection/universal-alerting/) on Elasticsearch and Kibana 9.6.0 Trial. [Inputs](results/inputs.json) contain scheduled UTC, send and acknowledgement times, one sample every 10 s. Each phase starts at second 08, 360 s apart. The two services share one scheduler. Classic delay is time to `new-instance`. Compare the two simultaneous rules within each phase. [Events](results/events.json) include other rules from setup. Restrict V2 receipts to the two routed rules. Join on rule, group hash, alert, event time and status as appropriate. The workflow document ID identifies a receipt. The group ID repeats. A status can recur in a longer incident, so the observed unique group/status pairs are specific to this fixture. A local receipt does not measure a human page.
- **Ingest 04** · [Receiver and sender](../replay/udp.py), [counters](kernel.py), `path-{run}-{mode}-{bufferKiB}.json`. Filebeat and Logstash 9.5.5, Python 3.12 Alpine sender, private bridge. Filebeat queue 3,200, two Logstash processes with one worker and 384 MiB heap each. Even the direct arm keeps them running. Send IDs 0–63,999 as 256-byte datagrams in bursts of ten over 8 seconds. Reverse arm order on run two. Request a graceful stop of one target about 2 seconds after launching the sender in the stop arm. Poll output and counts, refresh, then enumerate IDs. `ids` stores the sorted JSON array compressed with zlib and encoded in Base64. Missing = sent − distinct. Extra copies = stored − distinct. Report changes in Linux network-namespace UDP counters and the port 5514 socket separately. Other traffic can affect namespace totals. High loss calls for checking socket pressure, draining queues and retesting a reliable transport. High duplicates warrant checking retries and stable IDs. VM scheduling, process warm-up and downstream latency vary.

### Native Elasticsearch 9.6.0

Use a separate ARM archive with an empty data directory. This gives direct access to Lucene file lengths and local ML. Run only on an isolated loopback host. The last command in the second block changes this **disposable** Trial to Basic. End the node in its own terminal afterward.

```bash
export ES_JAVA_OPTS="-Xms1g -Xmx1g -XX:ActiveProcessorCount=4"
"$ES_HOME/bin/elasticsearch" -Ediscovery.type=single-node -Ehttp.port=19292 \
  -Etransport.port=19392 -Enetwork.host=127.0.0.1 -Expack.security.enabled=false \
  -Expack.license.self_generated.type=trial -Eingest.geoip.downloader.enabled=false \
  -Ecluster.name=controlled-87 -Epath.data="$DATA" -Epath.logs="$LOGS"
```

```bash
# DATA must point at that same node's absolute data path.
python3 sizes.py
python3 settle.py "$DATA"
python3 anomaly.py
python3 modes.py "$DATA"
```

- **Data 07** · [Generator](../data/time-series/run.py), seed 3, 200 hosts × 100 minutes × six samples per minute. Each series records its start and input hash. Use that timestamp to reconstruct inputs offline. Live streams require current timestamps. [Initial polls](results/sizes.json) cover four loads per mode. [Early-read control](results/settle.json) compares reading after 5,000 documents with skipping that read. [Mode comparison](results/modes.json) holds input fixed, reverses mode order within each license and records ten polls about two seconds apart per stream. Require the last three to show one segment, no merge, 120,000 documents and identical primary store, file lengths and disk analysis. Divide by 120,000 for B/doc. Smaller is denser. Excludes replica, translog and operational headroom. Trial ran first, so license and run order are not isolated.
- **ML 07** · [Input generator](anomaly.py) and [detectors](../replay/signals.py), [first](results/anomaly1.json) and [second](results/anomaly2.json) runs. Fresh jobs, 504 hourly buckets, final day held for comparison, hour 492 replaced with a normal, mild or strong profile. Reverse profile order for run two. Use the maximum final record score at the incident hour, substituting zero for no record. Count distinct other hours scoring at least 25. More other hits mean more review work. A low incident score may hide a real incident. The normal profile produced two other hits before the exception and zero after it in both runs. No live datafeed delay or paging was tested.

### Local generation

Run `python3 context.py` with Ollama 0.40.21 on loopback port 11434 and the recorded `gemma4:latest` [digest](../replay/results/models.json). The script checks the digest before generation. No cloud inference or new retrieval is involved.

- **Search 07** · [Prompts and cases](context.py), [first](results/context1.json) and [second](results/context2.json) responses. Use saved BGE-M3 RRF rankings from the earlier retrieval run as fixed inputs for rewritten questions. Reverse condition order on run two. Temperature 0, seed 17, 8,192 context tokens and 192 generated tokens maximum. Literal expected phrase after removing spaces, raw ID, ID stripped of surrounding brackets, and a verbatim substring containing the case cue in the correct section all divide by seven answerable cases. The missing-evidence arm removes every section of the source document. Count abstention only with the expected refusal and empty ID and quotation. High match rates on this small, top-ranked fixture cannot establish end-to-end accuracy. Inspect retrieval misses, formatting errors and unsupported answers separately.

[Elastic disk usage API](https://www.elastic.co/docs/api/doc/elasticsearch/operation/operation-indices-disk-usage) · [UDP input](https://www.elastic.co/docs/reference/beats/filebeat/filebeat-input-udp) · [Universal Alerting](https://www.elastic.co/docs/explore-analyze/alerting/esql/system-overview) · [Anomaly detection rules](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-configuring-detector-custom-rules)
