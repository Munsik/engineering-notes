# 2026-12-18 · 반복 실측 / Repeated measurements

[한국어 글](../../src/content/docs/)과 [영어 글](../../src/content/docs/en/) 25쌍이 공유하는 실험입니다. [회차별 원본](results/)의 1과 2는 같은 비교의 실행 순서입니다. 모든 조건을 독립 표본으로 합치지 않습니다. 본문에 두 값을 병기하고 같은 값은 한 번만 표시했습니다. 동일한 합성 사례를 반복한 결과로 운영 환경의 신뢰구간을 추정하지 마세요.

These runs support 25 bilingual articles. Values separated by a slash are runs 1 and 2. Where they agree the text may show one value. Several articles use different measurements from the same run. The two repetitions measure repeatability on these fixtures. They cannot estimate production variability. Earlier 9.5.x records remain separate.

6편의 후속 대조 실험과 저장량 산정에 우선할 수치는 [추가 실험](../controlled/)에 있습니다. For six follow-up comparisons and the file-verified sizing table, see [controlled runs](../controlled/).

## 원본 검산 / Offline checks

```bash
cd labs/replay
python3 verify.py
# After npm run build at the repository root
python3 check_articles.py
```

Python 3.11+ standard library only. [verify.py](verify.py) checks the captured data, including decoding all UDP IDs, reading rule events, comparing seven result sets and recalculating retrieval hits. It checks the committed observations. New runs can change times, counts and rankings. Keep them separate from the published captures.

| 글 / Articles | 실행 / Runner | [결과 파일](results/)과 비교 범위 / Captures and scope |
| --- | --- | --- |
| data 06, 07 | [storage.py](storage.py) | `mapping`, `storage`, `pilot-storage`. New indices, dynamic vs explicit, Basic then Trial, downsampling on Trial. |
| ingest 02 | [failure.py](failure.py) | `failure1/2`. Two empty streams in sequence, 300 inputs each. Created counts and field checks, no per-ID deduplication claim. |
| ingest 03, 04, 06 | [udp.py](udp.py) | `udp-{1,2}-{direct,pair,stop}-{500,8000}`. Filebeat and Logstash 9.5.5, Elasticsearch 9.6.0. |
| change 03, access 01, 04 | [controls.py](controls.py) | `custom1/2`, `access1/2`. Rollover with a real component, role descriptors on fresh API keys, token and account deletion. |
| change 05, 06 | [objects.py](objects.py) | `objects1/2`, `objects-pilot`, `objects-conflict`. Shell exit status, elapsed ms and selected output in two fresh space pairs. |
| change 08 | [major.py](major.py) | `major1/2`, `major-timeout`. Disposable data and snapshot volumes per run. No downgrade. |
| ML 06 | [timing.py](timing.py) | `spike`, `timing`. Two jobs sharing one fixed input. Four preinstalled rules on the same clock. |
| ML 07 | [signals.py](signals.py) | `ml1/2`. Fresh jobs, detector configs, counts, record projections and predictions. |
| ML 08 | [hands.py](hands.py) | `web1/2`. Fixed Kibana Web logs installation, three fresh job configurations per run. |
| ML 10 | [verdict.py](verdict.py) | `verdict1/2`. Real ES|QL lookup with synthetic alert inputs and a fixed clock. |
| search 01, 04, 05 | [language.py](language.py) | `language1/2`, `nori1/2`, `syn1/2`. Same seeded logs, fresh catalog indices, fresh synonym sets with reversed order. |
| search 06, 07, 08 | [retrieval.py](retrieval.py) | `rank1/2`, `answer1/2`, [model digests](results/models.json). Local models, client fusion and alias swaps. |
| detection 01, 02 | [notify.py](notify.py) | `signal-input`, `notifications`. Sequential independent service names, same schedules and policy. |
| security-detection 01 | [controls.py](controls.py), [siem.py](siem.py) | `kql1/2`, `siem`. Two synthetic fixtures, four scheduled Custom query rules with no external actions. |

[본문 대조](check_articles.py)는 이 디렉터리에 연결된 25편의 회차별 원본과 실행 파일, 한·영 주요 지표 및 빌드된 홈페이지의 버전·업데이트 분류를 확인합니다. 소수와 두 자리 이상 숫자를 언어별로 대조합니다. 일상적인 수 표현을 일부 정규화하므로 문장 의미나 모든 단일 자릿수까지 자동으로 검증하지는 않습니다. 새 비교를 연결하면 `evidence()`에 원본에서 계산할 지표도 등록하세요.

The PR check runs both commands offline against committed captures. It checks selected results against both languages, compares decimal and multi-digit values in the measured sections and reads the built home metadata. A passing check does not establish experimental independence, causal attribution or semantic equivalence. Add newly linked comparisons to `evidence()`. Live jobs are never started in CI.

## 실행 조건 / Environment

macOS 26.7.3, Apple Silicon, Python 3.14.2, requests 2.32.3. Rancher Desktop Docker 29.1.3 aarch64, 2 CPUs and 5.79 GiB shared in the VM. See [environment.json](environment.json), [image digests](results/images.txt), [disk and settings](results/dataenv.json) and [pilot settings](results/pilot-dataenv.json). Image inventories include cached images. The scripts identify which were run. Some experiments overlapped on the same host. Absolute times include scheduling, caches and resource contention.

**격리된 복제본에서만 실행하세요.** 아래 코드는 로컬 인덱스와 템플릿을 만들고 지우며 일부 노드는 인증이 꺼져 있습니다. 실제 운영 환경이나 ECH를 가리키지 마세요. 기존 결과를 덮어쓰므로 별도 복제본을 사용하세요. 비밀번호, 키, 사용자 프로필과 원본 export는 공개하지 않습니다. JSON은 검증에 사용한 필드와 API 응답을 선별한 기록입니다.

Run from a **throwaway checkout**, in `labs/replay`, with a clean local Docker context and no existing `enfv18*`, `notesmajor84-*` or `enreplay-data` resources. Use Bash, curl, jq and Python with requests. Do not disable assertions. The helpers use loopback ports, temporary credentials and destructive cleanup on their own fixtures. Keep all listed ports free. Use a separate copy for each new capture. These tests never require ECH. We retained response fields used for evaluation, synthetic inputs or deterministic generators, and projected command output. Credentials, raw saved objects and user metadata are excluded.

### Rancher · 저장량 / Storage

Run this function twice with **fresh** storage. Wait for the HTTP endpoint each time. Use only the container started by this function.

```bash
start_storage() {
  docker run -d --name enreplay-data --label notes=replay -p 127.0.0.1:19287:9200 -e discovery.type=single-node -e xpack.security.enabled=false -e xpack.ml.enabled=false -e ingest.geoip.downloader.enabled=false -e ES_JAVA_OPTS="-Xms1024m -Xmx1024m" docker.elastic.co/elasticsearch/elasticsearch:9.6.0 || return 1
  curl -fsS --retry 30 --retry-connrefused --retry-delay 2 http://127.0.0.1:19287/
}
start_storage && python3 storage.py --mapping --immediate &&
  mv results/storage.json results/pilot-storage.json &&
  mv results/dataenv.json results/pilot-dataenv.json &&
  docker rm -fv enreplay-data
start_storage && python3 storage.py && docker rm -fv enreplay-data
```

[Original generator](../data/time-series/run.py). Both rounds align to the same five-minute boundary. The pilot sampled immediately. The follow-up forces a flush and polls every 650 ms for three equal [docs, bytes, segments, merging] rows with one segment and no active merge. The 6.9 B/doc pilot observation remains unresolved. The new run did not change watermarks.

### Rancher · 인증, 알림, 수집 / Secured stack

```bash
export PYTHONPATH=../field-validation
python3 ../field-validation/lab.py start
python3 ../field-validation/kibana.py
python3 controls.py access custom security
python3 objects.py
python3 siem.py
python3 udp.py setup
python3 notify.py
python3 ../field-validation/lab.py stop
```

Repeat the start and Kibana steps with fresh containers for `python3 timing.py` and `python3 hands.py`, then run the same stop command. The [launcher](../field-validation/lab.py) uses ES 9.6.0 Trial on 19600 and [Kibana](../field-validation/kibana.py) on 15601. On the second startup Fleet setup returned 503 while licensing initialized. Wait for Kibana to be ready before running the probes. Fleet enrollment is unnecessary. Sample installation and ML saved-object initialization use version-specific internal calls. The sample API required the Kibana internal-origin header here. The sample timestamps shift on a new install. Freeze one installation for both runs.

- UDP sends sequence 0 through N−1 in 256-byte datagrams, paced ten at a time. The stop request targets one Logstash after two polling intervals. `samples` stores elapsed seconds, visible document count and input/output counters. The receiver is stopped before the final refresh. `ids` is a sorted JSON array including duplicates, compressed with zlib and encoded in Base64. Unpack with `json.loads(zlib.decompress(base64.b64decode(row["ids"])))`. Missing IDs = N − unique. Extra copies = stored − unique. On interruption, inspect and remove only this test's `enfv18rx`, `enfv18u1`, `enfv18u2` and `enfv18send` before running stop.
- Classic latency starts at the first high input and ends at the first new-instance event. ML latency starts at the earliest qualifying bucket's event.ingested. A missing alert is censored, never zero seconds. The two input periods used 153 s high and 160 s normal with roughly ten-second pacing. The second high period contained 14 samples versus 16 in the first. Capture of [local Workflow](../detection/universal-alerting/) receipts continued after recovery. Eight receipts versus four expected for one open and one recovery per group is an aggregate difference of four. The receipt schema lacks an evaluation ID, so it cannot identify a specific retry.
- [ML scenarios](signals.py) use the same deterministic 504-hour input per round. Other flagged hours are a noise proxy. Scenario 11 has no injected capacity event. Scenario 12 compares three separate jobs on the same mixed input with one combined job. [Verdict query](../anomaly-detection/operating-loop/operating-loop.console) uses one verdict per UUID and excludes missing and unknown from completed decisions.

### Rancher · 복원 / Restore

```bash
python3 major.py
```

Uses ports 19288 and 15784. Fresh 8.19.10 → 9.6.0, 640 MiB ES heap, Kibana Node limit 1300 MiB, security off. The pilot capture ends at startup because PUT fixture timed out after 45 s during competing workloads. Both full runs used a 120 s request timeout after stopping the other stack. Restore elapsed time is just the restore request. Container startup includes readiness polling. This does not time production cutover.

### macOS · 로컬 검색 및 ML / Native trials

Use a fresh macOS ARM Elasticsearch 9.6.0 distribution with the matching analysis-nori plugin. Use an empty private data directory. The previous ML, recovery and local model runs did not need Nori. We installed it in a separate distribution for the language tests. Ollama 0.40.21 ran on 11434 with the exact three digests above. Check model revisions before comparing outputs.

```bash
# In a separate terminal, set ES_HOME to the disposable installation.
"$ES_HOME/bin/elasticsearch-plugin" install --batch analysis-nori
export ES_JAVA_OPTS="-Xms1g -Xmx1g -XX:ActiveProcessorCount=4"
"$ES_HOME/bin/elasticsearch" -Ediscovery.type=single-node -Ehttp.port=19292 \
  -Etransport.port=19392 -Enetwork.host=127.0.0.1 -Expack.security.enabled=false \
  -Expack.license.self_generated.type=trial -Eingest.geoip.downloader.enabled=false \
  -Ecluster.name=replay-ad
```

```bash
# From labs/replay, after the node starts
python3 signals.py
python3 failure.py
python3 retrieval.py
python3 language.py syn ko load query
python3 verdict.py
```

Stop the dedicated process in its terminal afterward. [Catalog](../search/catalog.py) and [logs](../_datagen/loggen.py) use seed 42. The seven expressions run twice against one million indexed events with stable sequence IDs. Synonym totals include 20 individual PUT round trips and any explicit reload, excluding analysis probes. [Retrieval](../search/retrieval-layer/corpus.json) uses the first 36 questions for Hit@3, then eight [context questions](../search/context-assembly/results/ech-9.5.5.json) for fresh generations. The latter file supplies prompts and expected phrases only. RRF adds 1/(60 + one-based rank) over two top-ten lists. Ties preserve lexical-first insertion order. Median uses the average of the middle two values for even samples. Token and duration fields come from Ollama. Matching ignores spaces and is not a factuality judgment.

공식 문서 / Official references · [Upgrade](https://www.elastic.co/docs/deploy-manage/upgrade) · [Snapshot and restore](https://www.elastic.co/docs/deploy-manage/tools/snapshot-and-restore) · [Saved objects](https://www.elastic.co/docs/explore-analyze/find-and-organize/saved-objects) · [ML](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection) · [UDP](https://www.elastic.co/docs/reference/beats/filebeat/filebeat-input-udp) · [Custom query rules](https://www.elastic.co/docs/solutions/security/detect-and-alert/custom-query)
