# 103편 재검토 실험 · Review runs

2026-12-19 KST · [편별 판단과 적용 범위](../../planning/reviews/review-103.md) · [실행할 입력과 판정식](cases.py) · [첫 회차](run1.ndjson) · [두 번째 회차](run2.ndjson)

## 2026-12-20 · 추가 실험과 재검산 / Follow-up experiments

[운영 지침 14개 대조](../../planning/reviews/production-guidance-103.md) · [ECH 성능](ech/README.ko.md) / [ECH performance](ech/) · [수집 원장](delivery/README.ko.md) / [Delivery ledgers](delivery/) · [작업 배치](distribution/README.ko.md) / [Placement](distribution/) · [요청별 대조](correlation/README.ko.md) / [Request correlation](correlation/)

[ES|QL 행 수와 집계 검산](esql-limits/README.ko.md) / [ES|QL result limits](esql-limits/README.md) · [저장 정밀도](rounding/README.ko.md) / [Rounding](rounding/README.md)

[동의어 변경 후 캐시 대조](synonym-cache/README.ko.md) / [Synonym cache controls](synonym-cache/) · [알림 분 단위 집계와 반례 / Notification summary and counterexamples](notifications.py)

아래 명령은 저장소 최상위에서 실행하며 운영 환경에 접속하지 않는다. Run these offline checks from the repository root.

```sh
python3 -B labs/editorial-103/coverage.py
python3 -B labs/editorial-103/notifications.py
python3 -B labs/editorial-103/synonym-cache/trial.py
python3 -B labs/editorial-103/quantities.py
python3 -B labs/editorial-103/segments.py
python3 -B labs/editorial-103/esql-limits/trial.py
python3 -B labs/editorial-103/rounding/trial.py
python3 -B labs/editorial-103/ech/check.py
python3 -B labs/editorial-103/delivery/check.py
python3 -B labs/editorial-103/distribution/check.py
python3 -B labs/editorial-103/correlation/trial.py
python3 -B labs/editorial-103/outcomes.py
```

### 검토 위치 찾기 / Locating the evidence

전체 Git 이력이 있는 저장소에서 `python3 -B labs/editorial-103/references.py 8261b4abce6278db30227b168e53723195e7247f`를 실행하면 글의 `main` 경로는 이 PR의 기준 커밋에서, 고정 경로는 명시된 커밋에서 파일과 디렉터리 유형까지 확인한다. 기준 브랜치가 바뀌면 마지막 인자를 새 커밋 ID로 바꾼다. 링크 안의 절이나 주장의 타당성은 별도로 읽어야 한다.

In a full clone, run the command above to check each `main` path at the supplied base commit and each pinned path at its own revision. Replace the argument when the base changes. It checks object types. Review section anchors and claims separately.

`coverage.py --rows`는 글별로 한영 목차와 질문, 원전, 반론, 핵심 판단, 보안 검토표의 행 번호와 원고 해시를 CSV로 출력한다. 보안 검토 열은 보안 36편에만 적용한다. `--passages`는 표와 예제까지 포함해 비어 있지 않은 각 줄의 위치, 유형, 해시, 직접 링크를 JSONL로 출력한다. 코드 블록의 시작과 끝 표시는 제외한다. 출처와 문장이 함께 조회돼도 사실 확인이 끝났다는 뜻은 아니다.

Use `coverage.py --rows` for CSV line references into the two collection indexes and the question, source, challenge, takeaway and security review sheets, plus the manuscript hashes. The security column applies to the 36 security articles. Use `--passages` for JSONL locations, types, hashes and direct links for each nonblank line including tables and examples, excluding fence delimiters. These are review locations. A matching link alone does not establish the claim.

## Elasticsearch 9.6.0

새 단일 노드 두 대를 **한 번에 한 대씩** 만들었습니다. 회차마다 격리된 새 데이터 디렉터리에서 같은 순서로 70개 HTTP 요청을 실행했습니다. 한 회차 안의 요청은 앞선 설정에 의존합니다. 독립 표본 140개로 계산하지 않습니다. 비교 전 기대 조건은 각 요청 옆의 assertion에 있습니다. 두 회차 모두 아래 판정과 일치했습니다. 소요 시간, 임의 ID, 시스템 시각과 전체 응답 바이트의 일치는 판정 조건이 아닙니다. 부하, p99, 운영 비용, 외부 전달 성공률은 추정하지 않습니다.

Each run started from an empty single-node cluster. The 70 requests within each run include setup, checks and intentional failures. The unit of replication is one cluster run. We compare the outputs below and preserve timings without interpreting them as a benchmark. These synthetic fixtures do not use customer data or remote production services.

| NDJSON 행 / Lines | 바꾼 조건 / Contrast | 1회 / Run 1 | 2회 / Run 2 |
|---|---|---|---|
| 1–3 | Version, license, node count | 9.6.0, trial, 1 | 9.6.0, trial, 1 |
| 4–10 | Realtime GET, search before and after explicit refresh | found, 0 → 2 | found, 0 → 2 |
| 11–16 | Restricted role, then add a broad read role. Documents × fields | 1 × 1 → 2 × 2 | 1 × 1 → 2 × 2 |
| 17–20 | should, add exists filter, require one match, ES\|QL equality | a → a,b → a → a | a → a,b → a → a |
| 21–23 | 가곡역 · none, discard, mixed. Token counts | 1, 2, 3 | 1, 2, 3 |
| 24–32 | laptop synonym replacement. Hits for notebook / portable | 1/0 → 0/1 | 1/0 → 0/1 |
| 33–39 | One mapped field. Reject an extra field or keep it only in source | 400 → 201, exists 0 | 400 → 201, exists 0 |
| 40–49 | Old long field, changed pipeline, rollover to keyword | 201 → 400 → 201 | 201 → 400 → 201 |
| 50–62 | Expected IDs 1–10. Stored count / distinct count. Missing and repeated IDs | 10/8, −1 −10, 4 × 3 | 10/8, −1 −10, 4 × 3 |
| 63–70 | One node. Replicas 1 → 0. Window 1, request sizes 1 and 2 | yellow → green, 200/400 | yellow → green, 200/400 |

The three expected HTTP 400 responses on lines 34, 46 and 67 are negative controls. The role comparison uses two synthetic native users via run-as. It tests effective read privileges, not a sign-in flow or a Kibana space. Only the Nori tokenizer is used for the compound. The synonym test uses an English word and the standard tokenizer. Missing sequence numbers are intentional inputs. Removing a replica request does not create redundancy.

### 재현 / Reproduction

Rancher Desktop, Darwin arm64, Python 3.15.0, Docker image `docker.elastic.co/elasticsearch/elasticsearch:9.6.0` (local image ID `sha256:af6b869f3145a0f58406a780a6a212e50f54ab52f7eee94b402790d45858cb17`), 2 CPUs, 2700 MiB container, 1 GiB JVM heap. The node has no external network, published port or host data mount. The runner generates disposable credentials, omits passwords and authentication headers from the captures, and removes only the container and anonymous volumes it created. Each NDJSON row holds method, route, input, run-as identity, status and decoded response. Use a trusted local Docker context. Review code before running.

```sh
cd labs/editorial-103
python3 -B verify.py
# For fresh measurements, start in a clean temporary directory.
work=$(mktemp -d)
cp cluster.py cases.py "$work"
cd "$work"
docker pull docker.elastic.co/elasticsearch/elasticsearch:9.6.0
file=analysis-nori-9.6.0.zip
url=https://artifacts.elastic.co/downloads/elasticsearch-plugins/analysis-nori
curl -fSLO "$url/$file"
echo "42da7d07eff67f4e0d7c76baf5063d321a78274f6433b1dff6ce427aa666a5e8905d084aa8816e610c50a029fc5b8e44a6b68e49adfb445c0041b4f950608f76  $file" | shasum -a 512 -c -
python3 -B cluster.py fresh
```

최종 두 회차 전에 별도 환경에서 Linux tar 실행을 시도했지만 커널에 `/proc/self/coredump_filter`가 없어 기동하지 못했습니다. Rancher Desktop의 첫 준비 실행에서는 라이선스 초기화 전 HTTP 404를 받았습니다. 첫 비교는 동의어 생성이 HTTP 201인데 200을 기대해 24행에서, 다음 비교는 ES\|QL이 집계 열을 먼저 반환해 62행에서 중단했습니다. 대기 시간을 추가하고 생성과 수정 코드를 구분했으며 `KEEP seq, n`으로 순서를 고정하고 열 이름도 확인했습니다. 중단된 실행은 두 회차에 포함하지 않았습니다. 초기화가 늦으면 준비 단계에서 실패할 수 있습니다.

The initial Linux bootstrap lacked a kernel entry. Preliminary Docker attempts stopped on license readiness, synonym creation status and aggregation column order. The final runner waits after startup, distinguishes creation from update and checks column names before comparing counts. Only the two completed runs are recorded.

## Security

```sh
# From the repository root
python3 -B labs/editorial-103/security.py
node labs/security-detection/test.mjs
```

[실행 기록 / Transcript](security.txt) · [01](../security-detection/) · [02](../security/architecture/01-control-placement/) · [03–36](../security/decisions/) · [추가 실습 / Counterchecks](../security/rechecks/)

01의 합성 사례 20개는 두 번 새로 계산해 CSV와 요약을 비교했습니다. 02는 새 수신 프로세스와 SQLite 저장소에서 매회 전송 시도 77건, 저장 48건을 확인했습니다. 03~36의 입력은 248개이고 두 번의 규칙 판정은 총 1,478건입니다. 별도 복원 시험과 추가 대조 13편도 두 번 실행했습니다. 같은 결과가 나왔다는 뜻은 관측값이 보존된 원본과 일치한다는 뜻입니다. 추가 21·28에서는 업무 기준과 판정이 다릅니다. 사례 ID는 첫 실습과 추가 대조에서 각각 새로 시작합니다.

The runner creates temporary state for every comparison. The [original archives](../security/decisions/) contain the paired CSVs verified byte for byte. Reproducible disagreements with the reference labels are retained. These cases test synthetic policies, local queues, receivers and restoration. They do not establish production efficacy or represent fresh scheduled SIEM executions.

## Offline checks

`verify.py` replays assertions on the two response logs and checks archived RAG scores, token counts and alert state. It sends no requests. From the repository root, run `node labs/search/context-metrics/test.mjs` to validate recorded rankings. With the built site served at `http://127.0.0.1:4719/engineering-notes/`, make playwright-core available and run `node labs/editorial-103/browser.cjs`. Set CHROME_PATH if Chrome is outside the default channel. The checks cover predictions, changed input scope, reset and language-specific navigation.

<a id="repeat"></a>

## 2026-12-19 · 추가 검증 / Additional checks

[입력과 검색 경계](boundaries/) · [페이지 이동과 모의 실행](contracts/) · [ML 할당](lazy/) · [보안 실습 정책 대조](policy.py)

Rancher Desktop의 같은 9.6.0 이미지와 위의 CPU·메모리·네트워크 조건을 사용했습니다. 이번 실행은 Darwin arm64, Python 3.14.2입니다. 매 회차 고유한 새 컨테이너를 생성해 trial, 노드 수와 버전을 확인했습니다. 크기가 작은 합성 입력을 사용했습니다. 이전 70개 요청과는 별도로 매 회차 각각 49개, 26개, 20개 요청을 보냈습니다. 총 190개 응답은 독립 표본 190개가 아닙니다. 기록한 두 회차 사이에 표의 판정 차이는 없었습니다. 생성 ID, 시각 및 소요 시간은 달라집니다.

The first two suites use the parent cluster runner. The last sets node roles to master, data, ingest and remote_cluster_client, omitting ml. Each suite ran twice on fresh storage. Success means the specified outputs were reproduced. The verifiers check both captures, including per-document errors, partial results and assignment status. Timing and throughput are outside the comparisons.

Run these offline from this directory. The policy script independently implements the stated decisions for 230 cases across 32 primary exercises. It checks the 18 provided labels in exercises 10 and 28 for transcription only. It compares both language pages with both captured rule outputs. It does not validate external control effectiveness.

```sh
python3 -B policy.py
python3 -B boundaries/verify.py
python3 -B contracts/verify.py
python3 -B lazy/verify.py
```

The same check compares all 101 rule rows in each language with each of two CSV captures. It checks the three decision counts and the exact case IDs that differ from the reference. The 13 follow-ups restart their case IDs. Each of the 89 follow-up rows is checked against its own target and both outputs in each language and each run. These comparisons test transcription. They do not turn the repeated observations into additional test cases or validate a production policy.

For fresh runs, use the image and verified Nori archive specified above on a trusted local Docker context. Put the ZIP in the current directory. Each output directory must be new. The wrapper stages the same scripts in a temporary working copy, verifies the archive and checks the new captures.

```sh
work=$(mktemp -d)
python3 -B fresh.py boundaries "$work/boundaries"
python3 -B fresh.py contracts "$work/contracts"
python3 -B fresh.py lazy "$work/lazy"
```

## Counting and independent scoring

[Counting](counting/) adds two clean 9.6.0 clusters with the same settings as the boundaries study. The queries test expansion, duplicate lookup keys and missing sequence blocks. For an offline check run `python3 -B counting/verify.py`. To capture again with the archive above, use `python3 -B fresh.py counting "$work/counting"` with a new destination.

For Search 12 the input is the two stored ranking lists and the original 36 sets of binary relevance judgments. Use [NIST trec_eval](https://github.com/usnistgov/trec_eval/tree/5a3423cf19024371c2ca8c666ac70d83b4a36b71) to check the four methods at ranks 1, 3, 5 and 10. The 128 macro averages cover precision, recall, truncated average precision and normalized discounted cumulative gain. All agreed within 0.000051 at four displayed decimals. MAP@3 was 0.8333, 0.8356, 0.9167 and 0.9097 for BM25, dense, RRF and reranking respectively in both lists. Equal rankings do not establish that another live retrieval run would give the same result. This check does not assess the judgments themselves.

```sh
work=$(mktemp -d)
git clone https://github.com/usnistgov/trec_eval.git "$work/trec_eval"
git -C "$work/trec_eval" checkout --detach 5a3423cf19024371c2ca8c666ac70d83b4a36b71
make -C "$work/trec_eval" trec_eval
python3 -B ranking.py "$work/trec_eval/trec_eval"
```

## Deleted documents and snapshot files

[Deleted counts](deletes/) compare two delete responses with the counts on a refreshed shard. [Incremental snapshots](snapshots/) compare two consecutive requests to merge to a single segment. Each study used two new isolated clusters. The first adds 21 requests per run and the second adds 24. Check the archives with `python3 -B deletes/verify.py` and `python3 -B snapshots/verify.py`. Each study includes the fresh capture command and explains what the measurements cannot establish.

## Missing correlation IDs

[Audit grouping](grouping/) uses 24 requests on each of two further isolated nodes. Check the captures with `python3 -B grouping/verify.py`. Together, the seven additional studies use 392 requests across 14 fresh single-node runs. The earlier pair of 70-request captures is separate.

[UDP loopback](udp/) uses Linux sockets and records two pairs of 64-datagram bursts separately from the Elasticsearch HTTP captures. Verify with `python3 -B udp/check.py`.

## Audit exclusions and reconciliation · 2026-12-19 KST

For each study, two isolated Elasticsearch 9.6.0 trial nodes ran on Rancher Desktop (Darwin arm64, Python 3.14.2, Docker image ID `sha256:af6b869f3145a0f58406a780a6a212e50f54ab52f7eee94b402790d45858cb17`). Each node started empty, with a 1 GiB heap and a two-CPU limit. The studies use synthetic inputs, no network or host mounts. Run from this directory with the pinned image and Nori archive described above. Pick unused output directories.

```sh
python3 -B fresh.py audit audit-new
python3 -B fresh.py reconciliation reconciliation-new
```

| Check against saved responses | Source of the expected result | What can change the decision |
| --- | --- | --- |
| `python3 -B audit/verify.py` | Each of 12 tagged operations per run must succeed, including a read of each new value. Match the request number in X-Opaque-Id to the synthetic user's access_granted events captured from Docker output. | Rows 9–12 have no exclusion. After excluding by user and index, read 15 leaves no matching grant while control 17 does. With a write action filter, both reads 20 and 22 have grants. Each of writes 14 and 19 still has a bulk grant with no indices attribute. Do not use event count as request count. |
| `python3 -B reconciliation/verify.py` | A sender manifest defines the range independently of the index. Bulk records contain line count and SHA-256 of the exact generated NDJSON, including the final newline. The verifier regenerates each payload. | Rows 14–17 cover a missing block and a duplicate. Rows 23–26 distinguish zero matches in nonempty input from an empty input. Rows 54–55 reconstruct the separate 20,000-ID example. Index names differ from the article to avoid the built-in logs data stream template. |
| `python3 -B labels.py` | Compare both stored runs with the supplied labels for Security 10 and 28. Count conflicts within each group of identical input tuples. | Change only A in 10 or G in 28 in memory. The script reports both confusion matrices in TP, FP, FN, TN order. These alternate labels illustrate sensitivity and are not new incident observations. |

The two HTTP studies add 44 and 110 responses including setup. The 68 selected audit events are separate from these counts. The audit capture retains six allowlisted fields at most. It tests local Elasticsearch, not Kibana or ECH delivery. An absent grant means none was seen in this capture. The raw output of the old ECH run cannot be reconstructed from it.

## Index defaults and archived timings

Run `python3 -B fresh.py defaults defaults-new` to reproduce the 9.6.0 trial comparison with the same image and limits. Use `python3 -B defaults/verify.py` on the captures. Each run has 17 requests including setup. The two indices have explicit keyword and integer mappings. Only the mode changes. Both receive timestamped synthetic documents. The 8,192-character ASCII keyword remains searchable in standard mode and is ignored in logsdb. The invalid integer produces HTTP 400 in standard mode and a stored document with an ignored field in logsdb. A template, explicit field override, or different character encoding changes the scope of this comparison.

Run `python3 -B timings.py` to compare the published tables with the saved latency rows. Data 05 uses the local client timer for one table and the ECH server clock for the other. Their difference cannot measure repository overhead. Search 03 uses medians per run and Search 09 compares two different permission contexts.

Run `python3 -B storage.py` for the byte conversions and merge denominators in Data 01, 02, 04, 06 and 07. This also checks the two language-specific number formats against the same refresh, update, per-copy, merge policy and snapshot CSV files. A matching calculation only verifies the displayed values and the stated denominator.

## Collection and time series checks

Run `python3 -B check_collections.py` here to compare the article sets, direct entries, internal destination counts and overview structure in both languages. Page anchors are checked separately by the site build. Navigation coverage does not establish the meaning of a translated answer.

For Data 04, `storage.py` checks both the CSV and JSONL for the per-tenant and shared layouts. It calculates the throughput, storage and aggregation ratios separately for each run. For Data 07, first run `python3 -B tsds/check.py` to validate the [six bulk actions and search results](tsds/). Then `storage.py` checks both language tables against each capture.

## 2026-12-20 · 원본 대조와 재실측 / Rechecks

저장소 루트에서 실행한다. 네트워크 없이 보관 자료와 양쪽 원고를 대조한다. 마지막 명령은 전체 Git 이력이 필요하다. [수치별 검토 범위](../../planning/reviews/numeric-688.md)와 [그림별 이력](../../planning/reviews/asset-sources.md)은 편집 기록이다.

Run from the repository root. These commands read saved observations only. The last command needs full Git history. See [isolated bulk trials](bulk/) and [ECH analysis requests](nori/) for separate instructions to repeat the measurements. The [ML job check](../anomaly-detection/operating-loop/results/agent-recheck.json) records a negative lookup, not the original job statistics.

```sh
python3 -B labs/editorial-103/recompute.py
python3 -B labs/editorial-103/bulk/replay.py
python3 -B labs/editorial-103/outcomes.py
python3 -B labs/editorial-103/nori/verify.py
python3 -B labs/editorial-103/check_pairs.py
python3 -B labs/editorial-103/review_lines.py
```
