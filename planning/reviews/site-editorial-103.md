# Engineering Notes 전체 글 편집 점검

2026-12-19 · 기준 main 8261b4a (#99 포함) · 원고 11e6224 / 9879c0b · 검색 10~11 소제목 7d07af2 · 기술 글 103편과 영어판 103편

## 판정

- 기존 보안 36편은 [#99 검토 기록](security-editorial-01-36.md)과 함께 확인한다. 사례와 후속 조치를 유지했다. Elastic 67편에는 각 언어로 결정과 근거, 확인해야 할 기록 또는 예외를 작성하고 도입부에서 연결했다. 기존 선택표와 상세 실험은 그대로 둔다.
- 글별 판단 문장과 연결을 아래에 기록한다. 표시 형식은 공통이고 실제 조치와 적용 조건은 해당 글에서 확인한다. 제품별 동작과 수치를 전부 새로 실측한 검토는 아니다. 기존 실험 재검사와 신규 운영 측정은 구분한다.
- 사이트에서 검증할 질문은 “야간 경보가 없었다면 어디까지 정상으로 보고할 수 있나?”다. 1~4단계는 인수인계, 5~6단계는 분기 검토를 위한 선택 과정이다. 모든 실습이 같은 데이터로 연결된다는 뜻은 아니다.
- 본문은 기존 CC BY 4.0, 저장소의 다른 파일은 기존 LICENSE 범위를 유지한다. 저자는 공개 About과 같은 표기를 사용한다. 라이선스 소유권을 새로 주장하지 않는다. 한국 기준 첫 발행일은 언어별 Git 최초 추가 시점이며 최종 실측일과 다르다.

## 가까운 주제를 구별한 기준

| 함께 본 글 | 분리해 둔 판단 |
|---|---|
| 보안 검증 02 / 수집 05 | 원천·접수·검색 시각으로 증거의 신뢰성을 따지는 경우와 송신 범위로 빠진 ID를 계산하는 경우다. 경로에서 바로 연결한다. |
| 에이전트 01 / 최소 권한 02 / 반출 01 | 위임받은 일의 범위, 회수해도 되는 권한, 외부로 내보낼 권한을 각각 묻는다. 조회할 수 있다는 정보 하나로는 셋 모두를 결정할 수 없다. |
| 아키텍처 01 / 에이전트 03 | 어느 경로에서 통제를 집행할지와 이미 받은 승인이 실행 시점에도 유효한지 구분한다. |
| 접근 제어 04 / 신원 04 | 실제 키 전환을 검증하는 절차와 서비스의 책임자를 바꾸는 업무 절차를 구분한다. |
| 운영 08 / 아키텍처 06 | 복원 가능 시점과 소요 시간, 업무 원장 대조를 거친 재개 승인을 구분한다. |
| 탐지 01 / 이상 탐지 06 / 검색 11 | 룰 실행과 전달, 모델이 해당 구간을 처리했는지, 도구 호출 전 실패를 관측했는지 따로 확인한다. |
| 검색 06 / 07 / 10 / 12 | 후보 검색, 문맥 구성, 답변 채점, 지표에 따라 최초 누락 지점을 찾는 절차를 구분한다. |
| 변경 08 / 11 | 메이저 업그레이드의 복구 경로와 특정 9.5.x에서 9.6.0으로 넘어갈 때의 호환성 검증은 적용 범위가 다르다. |

## 중복 검사와 한계

한국어와 영어를 나누어 각각 5,253쌍을 비교했다. 앞머리 메타데이터, 코드 블록, HTML 태그, URL과 제목·표 행을 제외한 뒤 공백을 정리했다. 110자 초과 동일 문단을 찾고, 연속 다섯 단어 집합의 교집합을 합집합으로 나눈 값으로 추가 비교 대상을 골랐다. 주제나 추천의 중복 여부는 수치만으로 판정하지 않는다.

가장 높은 본문 유사도는 한글 약 13.05%, 영문 약 12.97%였다. 긴 동일 문단은 보안 실습의 실행 환경과 출처 범위 안내에 집중된다. 공통 조건을 별도 안내로만 옮기면 검색으로 직접 방문한 독자가 재현 범위를 놓칠 수 있어 유지했다. 같은 판단을 그대로 복제한 단락은 발견하지 못했다. 표현이 달라도 결론이 같은 글은 자동 비교가 놓칠 수 있다. 이후에는 각 글을 제외했을 때 경로의 마지막 과제를 수행할 수 있는지도 점검한다.

## 재검사

1. 전체 Git 이력과 Node 24 환경에서 `npm ci`, `npm run build`, `npm run check:links`, `npm run check:seo`, `npm run check:translations`를 실행한다.
2. SEO 검사는 빌드된 기술 글마다 핵심 판단의 유일성, 해당 언어 제목, 도입 링크, 작성자, 인용에 담긴 날짜와 URL, HTML·JSON-LD·Markdown의 이용 조건을 확인한다. 링크 검사는 실제 목적지를 확인한다.
3. 로컬 사이트의 한영 홈에서 보안 및 Elastic 바로가기, 경로 3단계의 인용 복사와 권한 거부 시 대체 표시, 핵심 판단, 4단계로 이동하는 링크를 시험한다. 검색 지표 실습은 양쪽 언어에서 해당 글로 돌아오는지 확인한다.

## 원고별 기준 문장

2026년 12월 20일 [한영 원고](https://github.com/Munsik/engineering-notes/tree/7e9a29075414e28c0fd91f8718e784a58fef59ac/src/content/docs)에서 각 핵심 판단의 첫 문장을 다시 대조했다. 위의 유사도 수치는 앞선 검토 시점의 값이다. [후속 질문과 판단 기준](reader-decisions-103.md)에서 같은 결정을 반대로 내려야 하는 경우를 검토할 수 있다.

### access · 5편

| 원고 | 핵심 판단 | Key takeaway |
|---|---|---|
| [한](../../src/content/docs/access/01-roles-and-spaces.md) · [영](../../src/content/docs/en/access/01-roles-and-spaces.md) | 예전 dashboard가 사라져도 이전 팀의 로그를 읽을 수 있습니다. 화면만 보고 이관을 끝내지 마세요. | The employee may still be able to read the former team’s logs. Don’t sign off on the transfer just because the dashboard is gone. |
| [한](../../src/content/docs/access/02-dls-fls.md) · [영](../../src/content/docs/en/access/02-dls-fls.md) | 자기 부서의 급여도 비공개라면 금액이 보이는 순간 접근 승인을 보류하세요. | If a team member can see a salary that policy keeps private, put approval on hold. |
| [한](../../src/content/docs/access/03-audit-log.md) · [영](../../src/content/docs/en/access/03-audit-log.md) | 검색 허용 기록 두 건으로 문서 두 건이 반환됐다고 판단할 수 없습니다. | Two search grants do not prove that two documents were returned. |
| [한](../../src/content/docs/access/04-api-keys.md) · [영](../../src/content/docs/en/access/04-api-keys.md) | 정기 교체 때는 모든 예약 작업을 확인할 때까지 이전 키를 유지하세요. | During routine rotation, keep the old key until you have verified every scheduled job. |
| [한](../../src/content/docs/access/05-security-review.md) · [영](../../src/content/docs/en/access/05-security-review.md) | 로그인 기록만 있다면 외부 AI 전송 심의를 보류하세요. | Keep the outbound AI data review open when the only evidence is a sign-in record. |

### change · 11편

| 원고 | 핵심 판단 | Key takeaway |
|---|---|---|
| [한](../../src/content/docs/change/01-change-map.md) · [영](../../src/content/docs/en/change/01-change-map.md) | dashboard가 열려도 예상한 주문이 보이지 않으면 변경을 미루세요. | Defer the change if the dashboard opens but the expected orders are missing. |
| [한](../../src/content/docs/change/02-change-process.md) · [영](../../src/content/docs/en/change/02-change-process.md) | template 변경 직후에는 배포 확대를 보류하세요. | Do not expand the rollout just because a template change produced no errors. |
| [한](../../src/content/docs/change/03-managed-assets.md) · [영](../../src/content/docs/en/change/03-managed-assets.md) | 업데이트 뒤 필수 마스킹이 빠지면 배포를 멈추고 진입 pipeline이 `@custom`을 호출하는지부터 확인하세요. | If required masking disappears after an upgrade, pause the rollout and first check whether the entry pipeline calls `@custom`. |
| [한](../../src/content/docs/change/04-data-definitions.md) · [영](../../src/content/docs/en/change/04-data-definitions.md) | 이전 세대에서만 쓰기가 실패했다면 당시 쓰기 index의 mapping부터 확인하세요. | If writes fail only on the older generation, check its mapping first. |
| [한](../../src/content/docs/change/05-kibana-objects.md) · [영](../../src/content/docs/en/change/05-kibana-objects.md) | 당직자가 시험 알림을 받았는지 확인할 때까지 이관을 보류하세요. | Keep the migration open until you can verify that the on-call engineer received the test notification. |
| [한](../../src/content/docs/change/06-dashboards-as-code.md) · [영](../../src/content/docs/en/change/06-dashboards-as-code.md) | 운영 데이터를 보여 주는지는 제목만으로 알 수 없으니 운영에만 있는 주문 한 건으로 확인하세요. | Matching titles alone cannot establish that a dashboard shows production data, so check an order unique to production. |
| [한](../../src/content/docs/change/07-cluster-config.md) · [영](../../src/content/docs/en/change/07-cluster-config.md) | 다음 노드를 내리기 전에 남은 노드로 선출과 할당이 가능한지 다시 판단하세요. | Recheck election capacity and shard placement before taking the next node out of service. |
| [한](../../src/content/docs/change/08-major-upgrade.md) · [영](../../src/content/docs/en/change/08-major-upgrade.md) | 스냅샷이 성공해도 이전 버전으로 돌아갈 수 있다는 보장은 없습니다. | A successful snapshot does not guarantee a return to the previous version. |
| [한](../../src/content/docs/change/09-security-advisory.md) · [영](../../src/content/docs/en/change/09-security-advisory.md) | 공지의 적용 여부는 실제 실행 중인 구성 요소별로 판단하세요. | Scope an advisory against each running component. |
| [한](../../src/content/docs/change/10-data-migration.md) · [영](../../src/content/docs/en/change/10-data-migration.md) | 문서 수가 같아도 매출 합계가 다르면 전환을 보류하세요. | Pause cutover if sales totals differ, even when document counts match. |
| [한](../../src/content/docs/change/11-upgrade-95-96.md) · [영](../../src/content/docs/en/change/11-upgrade-95-96.md) | 9.5.7에서 확인한 여섯 항목에 경고가 없어도 기존 클라이언트가 벡터를 읽지 못하면 9.6.0 전환을 보류하세요. | Defer the 9.6.0 cutover if your existing client cannot read the vectors, even if all six deprecation checks on 9.5.7 show no warnings. |

### data · 7편

| 원고 | 핵심 판단 | Key takeaway |
|---|---|---|
| [한](../../src/content/docs/data/01-segments.md) · [영](../../src/content/docs/en/data/01-segments.md) | 새 문서가 검색되는 시점과 이전 버전의 공간이 회수되는 시점은 따로 조사하세요. | Investigate search visibility and disk space reclamation separately. |
| [한](../../src/content/docs/data/02-merge-and-force-merge.md) · [영](../../src/content/docs/en/data/02-merge-and-force-merge.md) | 아직 쓰는 index는 강제 병합을 미루세요. 누락된 로그를 보충하거나 쓰기를 재개한 경우도 마찬가지입니다. | Do not force merge an index that still receives writes. This includes backfills and writes that resume after a pause. |
| [한](../../src/content/docs/data/03-storage-footprint.md) · [영](../../src/content/docs/en/data/03-storage-footprint.md) | 배열 순서나 키 구조가 바뀌어 앱이 잘못된 결과를 내면 LogsDB 전환을 보류하고 원문 저장을 유지하세요. | Put the LogsDB migration on hold and keep the original source if a change in array order or key structure breaks an application. |
| [한](../../src/content/docs/data/04-shards-and-bulk.md) · [영](../../src/content/docs/en/data/04-shards-and-bulk.md) | primary shard 수를 늘려도 쓰기가 고르게 나뉜다는 보장은 없습니다. 노드별로 실제 처리한 건수를 비교하세요. | More primary shards do not guarantee balanced writes. Compare the actual write counts on each node. |
| [한](../../src/content/docs/data/05-tiers-and-retention.md) · [영](../../src/content/docs/en/data/05-tiers-and-retention.md) | 룰의 첫 실행이 기한을 넘기거나 필수 장부가 하나라도 빠지면 frozen 이전을 보류하세요. | Hold off on moving to frozen if the first rule run misses its deadline or skips any required ledger. |
| [한](../../src/content/docs/data/06-mappings-and-fields.md) · [영](../../src/content/docs/en/data/06-mappings-and-fields.md) | 문서마다 필드 이름이 늘어나면 한도를 올리기 전에 입력 구조를 확인하세요. | If every event introduces new field names, inspect the input before raising the field limit. |
| [한](../../src/content/docs/data/07-time-series.md) · [영](../../src/content/docs/en/data/07-time-series.md) | 409가 난 항목은 원본과 저장값을 대조한 뒤에만 재처리 여부를 결정하세요. | Decide whether to replay a write that returned 409 only after comparing the source and stored readings. |

### detection · 3편

| 원고 | 핵심 판단 | Key takeaway |
|---|---|---|
| [한](../../src/content/docs/detection/01-trustworthy-alerting.md) · [영](../../src/content/docs/en/detection/01-trustworthy-alerting.md) | 통지가 빠지면 마지막으로 확인된 처리 단계부터 추적하세요. | Start tracing a missing notification from the last confirmed stage for that incident. |
| [한](../../src/content/docs/detection/02-universal-alerting.md) · [영](../../src/content/docs/en/detection/02-universal-alerting.md) | 장애 발생 알림이 빠졌다면 Classic 룰을 계속 켜 두세요. | Keep the Classic rule running if the opening notification is missing. |
| [한](../../src/content/docs/detection/03-silencing.md) · [영](../../src/content/docs/en/detection/03-silencing.md) | 점검 중에 시작해 종료 뒤에도 열려 있는 경보를 따로 시험하세요. 첫 평가에서 정책상 보내야 할 통지가 도착하지 않았다면 점검 종료 처리를 보류하세요. | Run a separate test for alerts that start during maintenance and stay open afterward. Keep the maintenance task open if a notification due on the first evaluation hasn’t arrived. |

### ingest · 8편

| 원고 | 핵심 판단 | Key takeaway |
|---|---|---|
| [한](../../src/content/docs/ingest/01-choose-collector.md) · [영](../../src/content/docs/en/ingest/01-choose-collector.md) | 수집 경로를 정할 때는 장애가 나도 누가 어느 복사본을 다시 보낼 수 있는지 확인하세요. | Before choosing a collection path, identify who can replay each event after a failure and where they’ll get a copy. |
| [한](../../src/content/docs/ingest/02-where-to-parse.md) · [영](../../src/content/docs/en/ingest/02-where-to-parse.md) | 필수 값으로 문서를 찾지 못하면 적재 완료 판정을 보류하세요. | If a required value cannot be found, ingestion fails the check even when the document is stored. |
| [한](../../src/content/docs/ingest/03-no-gap-ingest.md) · [영](../../src/content/docs/en/ingest/03-no-gap-ingest.md) | 다음 수집기를 멈추기 전에 수집 담당자는 송신 목록과 저장 기록에서 빠진 순번을 다시 대조하세요. | Reconcile missing sequences before stopping the next collector. The ingest owner should compare the sender’s list with the stored records. |
| [한](../../src/content/docs/ingest/04-syslog-udp.md) · [영](../../src/content/docs/en/ingest/04-syslog-udp.md) | UDP 수신 건수만으로는 전체 유실률을 계산할 수 없습니다. 송신 기록이 없으면 유실률 보고와 버퍼 변경을 모두 보류하세요. 송신 기록을 확보한 뒤 같은 부하에서 버퍼만 바꿔 누락이 반복해서 줄어들 때 적용하세요. | You can’t calculate the end-to-end UDP loss rate from receiver counts alone. If sender records are missing, report the rate as unknown and leave the buffer unchanged. Once you have those records, roll out a change only if varying just the buffer at the same load consistently reduces the missing count. |
| [한](../../src/content/docs/ingest/05-count-reconciliation.md) · [영](../../src/content/docs/en/ingest/05-count-reconciliation.md) | 전체 건수가 같을 때도 수집 담당자는 송신에 성공한 순번별로 누락과 중복을 확인하세요. | Even when totals match, check each successfully sent sequence number for gaps and duplicates. |
| [한](../../src/content/docs/ingest/06-flow-dashboard.md) · [영](../../src/content/docs/en/ingest/06-flow-dashboard.md) | 수집기 입력량과 Elasticsearch 색인 처리량이 함께 줄면 수집기 증설을 보류하고 같은 구간의 소스 송신 성공 건수부터 확인하세요. | When collector input and Elasticsearch indexing throughput both fall, hold off on adding collectors and check the source’s successful send count for the same interval first. |
| [한](../../src/content/docs/ingest/07-collector-sizing.md) · [영](../../src/content/docs/en/ingest/07-collector-sizing.md) | 평균 CPU 사용률이 올라도 이벤트 한 건당 CPU 시간은 줄 수 있습니다. | CPU time per event can fall even when average CPU utilization rises. |
| [한](../../src/content/docs/ingest/08-fleet-at-scale.md) · [영](../../src/content/docs/en/ingest/08-fleet-at-scale.md) | 정책 수신만 확인했다면 다음 그룹 배포를 보류하세요. | If all you’ve confirmed is policy delivery, pause the rollout. |

### ml/anomaly-detection · 11편

| 원고 | 핵심 판단 | Key takeaway |
|---|---|---|
| [한](../../src/content/docs/ml/anomaly-detection/01-job-design.md) · [영](../../src/content/docs/en/ml/anomaly-detection/01-job-design.md) | 한 고객의 사용량이 급증했는지는 그 고객의 과거 사용량을 기준으로 판단하세요. | Use the customer’s own history as the baseline for a spike in that customer’s usage. |
| [한](../../src/content/docs/ml/anomaly-detection/02-bucket-span-and-data.md) · [영](../../src/content/docs/en/ml/anomaly-detection/02-bucket-span-and-data.md) | 급증을 놓쳤다면 datafeed가 느린 요청의 응답 시간을 읽었는지부터 확인하세요. | If you missed a spike, first check whether the datafeed read the latency values for the slow requests. |
| [한](../../src/content/docs/ml/anomaly-detection/03-memory-and-scale.md) · [영](../../src/content/docs/en/ml/anomaly-detection/03-memory-and-scale.md) | 분할 필드의 고유값 수로 메모리를 추정하고, 실제 최고치와 적용 한도를 비교해 한도를 유지할지 정하세요. | Estimate memory from distinct split values, then compare peak usage with the effective limit to decide whether to keep it. |
| [한](../../src/content/docs/ml/anomaly-detection/04-reading-results.md) · [영](../../src/content/docs/en/ml/anomaly-detection/04-reading-results.md) | 점수가 내려갔다는 이유만으로 경보를 오탐으로 바꾸지 마세요. | Defer any decision to label the alert a false positive if all you know is that the score fell. |
| [한](../../src/content/docs/ml/anomaly-detection/05-noise-and-exceptions.md) · [영](../../src/content/docs/en/ml/anomaly-detection/05-noise-and-exceptions.md) | 한 값만 제외할 때도 같은 구간의 다른 이상이 확정 레코드에 남는지 반드시 확인하세요. | Before excluding a single value, always check whether other anomalies in the same interval still appear in the final records. |
| [한](../../src/content/docs/ml/anomaly-detection/06-operations.md) · [영](../../src/content/docs/en/ml/anomaly-detection/06-operations.md) | 빈 결과만으로는 정상이라고 보고할 수 없습니다. 장애 구간의 입력 처리를 확인할 때까지 정상 판정을 보류하세요. | Empty results do not prove normal operation. Withhold the all-clear until you verify that the job processed the incident interval. |
| [한](../../src/content/docs/ml/anomaly-detection/07-scenarios.md) · [영](../../src/content/docs/en/ml/anomaly-detection/07-scenarios.md) | 알려진 사건을 놓쳤다면 점수 기준을 낮추기 전에 탐지기의 집계 범위를 확인하세요. 전체 트래픽이 그대로여도 한 대가 멈췄다면 호스트별로 집계하는지 먼저 살펴보세요. | Before lowering the score threshold for a missed incident, check how the detector groups data. If one host stops while total traffic holds steady, check for per-host grouping. |
| [한](../../src/content/docs/ml/anomaly-detection/08-hands-on-lab.md) · [영](../../src/content/docs/en/ml/anomaly-detection/08-hands-on-lab.md) | 룰과 캘린더를 함께 켰다면 어느 쪽이 결과를 바꿨는지 단정하지 마세요. 상위 결과만 비교한 경우에도 적용을 보류하세요. | If you enabled the rule and calendar together, you cannot attribute a change to either one alone. Hold off on rollout if you have compared only the top results. |
| [한](../../src/content/docs/ml/anomaly-detection/09-manufacturing-aiops.md) · [영](../../src/content/docs/en/ml/anomaly-detection/09-manufacturing-aiops.md) | 현장 책임자가 자동화할 조치와 대상 설비를 먼저 정합니다. | The plant supervisor decides which actions may run automatically and which devices they cover. |
| [한](../../src/content/docs/ml/anomaly-detection/10-operating-loop.md) · [영](../../src/content/docs/en/ml/anomaly-detection/10-operating-loop.md) | 경보 수만 보고 오탐이 줄었다고 판단하거나 야간 배치 예외를 유지하지 마세요. | A drop in alert volume alone doesn’t justify keeping a nightly batch exception or concluding that false positives fell. |
| [한](../../src/content/docs/ml/anomaly-detection/11-many-jobs.md) · [영](../../src/content/docs/en/ml/anomaly-detection/11-many-jobs.md) | 실시간 이상 탐지 작업은 재배정 뒤 새 입력을 처리했는지 확인한 다음에 복구로 집계하세요. | Count a real-time anomaly detection job as recovered once you verify that it processed fresh input after reassignment. |

### operations · 10편

| 원고 | 핵심 판단 | Key takeaway |
|---|---|---|
| [한](../../src/content/docs/operations/01-daily-checks.md) · [영](../../src/content/docs/en/operations/01-daily-checks.md) | heap 사용률이 한 번 높았다는 사실만으로는 당직자를 호출할 근거가 부족합니다. | A single high heap reading isn’t enough to page the on-call engineer. |
| [한](../../src/content/docs/operations/02-red-yellow.md) · [영](../../src/content/docs/en/operations/02-red-yellow.md) | replica만 미할당이면 primary shard로 읽을 수 있습니다. 그래도 다음 노드 정비는 일단 미루세요. | The primary can still serve reads when only a replica is missing. Put the next maintenance step on hold. |
| [한](../../src/content/docs/operations/03-node-failure-triage.md) · [영](../../src/content/docs/en/operations/03-node-failure-triage.md) | 프로세스가 종료됐다면 그 시각을 기준으로 JVM과 운영체제 기록을 대조하세요. | If the process exited, use the exit time to align the JVM and operating system records. |
| [한](../../src/content/docs/operations/04-disk-full.md) · [영](../../src/content/docs/en/operations/04-disk-full.md) | flood-stage로 쓰기가 막히면 먼저 디스크 공간을 확보하세요. 공간이 부족한 상태에서 차단을 수동으로 풀지 마세요. | Free disk space first when a flood-stage block stops writes. Leave the block in place while space is short. |
| [한](../../src/content/docs/operations/05-slow-cluster.md) · [영](../../src/content/docs/en/operations/05-slow-cluster.md) | 지연이 발생한 시각에 한 노드의 대기열만 급증했다면 그 노드부터 조사하세요. | If only one node’s queue grew during the slowdown, start with that node. |
| [한](../../src/content/docs/operations/06-expensive-queries.md) · [영](../../src/content/docs/en/operations/06-expensive-queries.md) | 깊은 페이지 조회와 대규모 집계를 일괄 차단하기 전에 요청별로 병목을 확인하세요. | Identify the bottleneck in each request before blocking deep pagination and large aggregations across the board. |
| [한](../../src/content/docs/operations/07-unstable-cluster.md) · [영](../../src/content/docs/en/operations/07-unstable-cluster.md) | 이탈 당시 마스터의 `node-left` 사유를 먼저 읽고, 같은 노드 ID의 다음 합류 기록과 대조하세요. | For each departure, read the `node-left` reason on the node that was master at the time. Match it to the next join for the same node ID. |
| [한](../../src/content/docs/operations/08-recoverability.md) · [영](../../src/content/docs/en/operations/08-recoverability.md) | 삭제가 반영된 replica에서는 지운 주문을 되살릴 수 없습니다. | A replica that received the deletion cannot recover the deleted order. |
| [한](../../src/content/docs/operations/09-offline-diagnostics.md) · [영](../../src/content/docs/en/operations/09-offline-diagnostics.md) | 진단 자료를 수집하기 전에 무엇을 누구에게 보낼 수 있는지 합의하세요. | Before gathering diagnostics, agree on what can leave the site and who can receive it. |
| [한](../../src/content/docs/operations/10-incident-runbook.md) · [영](../../src/content/docs/en/operations/10-incident-runbook.md) | 복구가 급하면 먼저 피해를 줄이고 어떤 기록을 놓쳤는지 남기세요. | If recovery cannot wait, limit the damage first and record what you missed. |

### search · 12편

| 원고 | 핵심 판단 | Key takeaway |
|---|---|---|
| [한](../../src/content/docs/search/01-query-languages.md) · [영](../../src/content/docs/en/search/01-query-languages.md) | 건수만으로는 검색을 교체하지 마세요. 같은 두 건이라도 오늘 조사할 결제 오류가 빠질 수 있습니다. | Hold off on switching queries if all you have is a matching count. Both searches can return two errors even when one misses today’s payment failure. |
| [한](../../src/content/docs/search/02-query-dsl.md) · [영](../../src/content/docs/en/search/02-query-dsl.md) | `should` 조건에 하나도 맞지 않는 문서가 나오면 같은 `bool`에 `filter`나 `must`가 있는지, `minimum_should_match` 값은 얼마인지 먼저 확인하세요. | If a hit matches none of your `should` clauses, check for a `filter` or `must` clause and inspect `minimum_should_match` in the same `bool` query. |
| [한](../../src/content/docs/search/03-esql.md) · [영](../../src/content/docs/en/search/03-esql.md) | 반환 행이 줄었다면 빨라져도 같은 작업의 성능 개선으로 인정하지 마세요. | If a faster query returns fewer rows, reject it as a speedup for the same task. |
| [한](../../src/content/docs/search/04-korean-analysis.md) · [영](../../src/content/docs/en/search/04-korean-analysis.md) | 새 index만 검색해 필수 구문마다 예상한 ID가 나올 때까지 기존 별칭을 유지하세요. | Keep the current alias until the new index alone returns the expected IDs for each required phrase. |
| [한](../../src/content/docs/search/05-synonyms.md) · [영](../../src/content/docs/en/search/05-synonyms.md) | 기존 검색어로 필수 상품을 찾지 못하면 검색 운영자는 새 규칙 배포를 멈추세요. | If an existing query loses a required product, pause the synonym rollout. |
| [한](../../src/content/docs/search/06-retrieval-layer.md) · [영](../../src/content/docs/en/search/06-retrieval-layer.md) | 결합 후보 30개 중 15위인 절은 reranker 창을 10에서 30으로 늘리면 평가 대상에 들어가지만, 최종 10건에 남는지는 응답에서 확인하세요. | Widening the reranking window from 10 to 30 lets the reranker score the section ranked 15th among 30 fused candidates, but you still need to check whether the response includes it in the top 10. |
| [한](../../src/content/docs/search/07-context-assembly.md) · [영](../../src/content/docs/en/search/07-context-assembly.md) | 답에서 예외가 빠졌다면 같은 요청의 최종 모델 입력에서 예외 문장부터 찾으세요. | If the answer omits an exception, look for the exception sentence in the final model input for that request first. |
| [한](../../src/content/docs/search/08-model-dependency.md) · [영](../../src/content/docs/en/search/08-model-dependency.md) | 필수 절이 화면에 보이는 순위 밖으로 밀리거나 순위를 확인할 수 없으면 모델 전환을 보류하세요. | Defer cutover if a required section falls outside the visible results or you can’t verify its rank. |
| [한](../../src/content/docs/search/09-agents-in-production.md) · [영](../../src/content/docs/en/search/09-agents-in-production.md) | 관리자의 수동 시험만으로 예약 작업을 성공 처리하지 마세요. | Do not mark a scheduled run successful on the strength of an administrator’s manual test. |
| [한](../../src/content/docs/search/10-rag-evaluation.md) · [영](../../src/content/docs/en/search/10-rag-evaluation.md) | 채점 모델을 바꾸기 전에 기존 모델과 후보 모델로 저장한 같은 답을 다시 채점하고, 문항별로 두 판정을 사람의 판정과 대조하세요. | Before switching judges, rescore the same saved answers with both judges and compare each verdict with the human label for that question. |
| [한](../../src/content/docs/search/11-agent-traces.md) · [영](../../src/content/docs/en/search/11-agent-traces.md) | 도구 실패 경보가 없으면 해당 질문의 trace에서 도구 호출 전 오류부터 확인하세요. | If no tool alert fired, open the trace for that question and look for errors before the tool call. |
| [한](../../src/content/docs/search/12-context-metrics.md) · [영](../../src/content/docs/en/search/12-context-metrics.md) | 매뉴얼이 1위여도 reranking을 바꾸기 전에 모델에 실제로 보낸 본문부터 확인하세요. | Inspect the actual model input before changing the reranker, even when the manual ranks first. |

### security/agents · 6편

| 원고 | 핵심 판단 | Key takeaway |
|---|---|---|
| [한](../../src/content/docs/security/agents/01-agent-scope.md) · [영](../../src/content/docs/en/security/agents/01-agent-scope.md) | 요약만 맡겼다면 완성한 요약은 지정된 검토자에게 돌려주고 고객에게 답장을 보내려는 요청은 거절하세요. | If the assignment covers only a summary, return the summary to the designated reviewer and deny the request to email the customer. |
| [한](../../src/content/docs/security/agents/02-document-boundary.md) · [영](../../src/content/docs/en/security/agents/02-document-boundary.md) | 요약만 맡겼다면 복사본을 보내지 마세요. 출처가 확인된 계약서라도 본문 속 발송 요청은 거절하세요. | A summary-only assignment does not authorize delivery. Reject the request to send a copy even when the contract comes from a verified source. |
| [한](../../src/content/docs/security/agents/03-approval-drift.md) · [영](../../src/content/docs/en/security/agents/03-approval-drift.md) | 승인 번호가 있어도 발송 직전에 실행자의 현재 권한을 다시 확인하세요. | Recheck the sender’s current permission immediately before sending, even with a valid approval ID. |
| [한](../../src/content/docs/security/agents/04-delegation-chain.md) · [영](../../src/content/docs/en/security/agents/04-delegation-chain.md) | 마지막 도구가 요청을 허용할 때도 중간 단계에서 좁아진 위임 범위를 적용하세요. | Apply restrictions from every intermediate grant to the final tool call. |
| [한](../../src/content/docs/security/agents/05-trace-outcomes.md) · [영](../../src/content/docs/en/security/agents/05-trace-outcomes.md) | 같은 요청 번호로 이미 처리된 금액과 건수를 확인하기 전에는 환불을 다시 요청하지 마세요. | Do not retry a refund until you have checked the count and amount already posted for that request ID. |
| [한](../../src/content/docs/security/agents/06-agent-stop.md) · [영](../../src/content/docs/en/security/agents/06-agent-stop.md) | 대기열이 비어도 작업자가 이미 가져간 요청은 실행 중일 수 있습니다. 결과를 확인할 때까지 종결을 보류하세요. | A worker can still be processing a job when the queue is empty. Keep the incident open until you verify the outcome. |

### security/architecture · 6편

| 원고 | 핵심 판단 | Key takeaway |
|---|---|---|
| [한](../../src/content/docs/security/architecture/01-control-placement.md) · [영](../../src/content/docs/en/security/architecture/01-control-placement.md) | 공통 서비스 한 곳만 고치면 승인이 만료된 예약 발송은 막을 수 있지만 직접 연동을 통한 반출은 막을 수 없습니다. | A check at the shared service stops expired scheduled sends but cannot stop direct exports. |
| [한](../../src/content/docs/security/architecture/02-second-control.md) · [영](../../src/content/docs/en/security/architecture/02-second-control.md) | 두 번째 장치가 새로 막은 위반과 잘못 막은 정상 전송을 따로 세세요. | Count the violations only the second control stops and the legitimate transfers it blocks in error. |
| [한](../../src/content/docs/security/architecture/03-network-boundary.md) · [영](../../src/content/docs/en/security/architecture/03-network-boundary.md) | 원장에 직접 연결하지 못해도 보고서 서비스를 통해 다른 지점의 자료가 나갈 수 있습니다. | Blocking direct access to the ledger still leaves a route through the reporting service. |
| [한](../../src/content/docs/security/architecture/04-outage-policy.md) · [영](../../src/content/docs/en/security/architecture/04-outage-policy.md) | 승인 서비스가 멈춰도 업무마다 처리 기준이 다릅니다. 유효한 대체 증명이 있는 잔액 조회만 허용하고 지급은 보류하세요. | During an approval outage, the exception depends on the task. Allow only balance checks with valid fallback evidence and hold payments. |
| [한](../../src/content/docs/security/architecture/05-intervene.md) · [영](../../src/content/docs/en/security/architecture/05-intervene.md) | 지급 경보가 오면 먼저 원장에서 지급 번호를 찾아 아직 송금을 멈출 수 있는지 확인하세요. | When a payment alert arrives, check the ledger first. Look up the payment ID to see whether you can still stop the transfer. |
| [한](../../src/content/docs/security/architecture/06-restore-test.md) · [영](../../src/content/docs/en/security/architecture/06-restore-test.md) | 잔액이 같아도 거래 번호나 금액이 명세와 다르면 쓰기 재개를 보류하세요. | Keep writes on hold if any transaction ID or amount differs from the closing statement, even when balances match. |

### security/assurance · 6편

| 원고 | 핵심 판단 | Key takeaway |
|---|---|---|
| [한](../../src/content/docs/security/assurance/01-enforcement-proof.md) · [영](../../src/content/docs/en/security/assurance/01-enforcement-proof.md) | 거절 응답이 나갔어도 원장에 주문이 남았다면 차단에 실패한 것입니다. 후속 처리를 멈추고 주문 정정을 요청하세요. | A rejected order may still need correction. If the ledger shows the order was saved, the block failed. Stop further processing and request a correction. |
| [한](../../src/content/docs/security/assurance/02-log-receipts.md) · [영](../../src/content/docs/en/security/assurance/02-log-receipts.md) | 지금 검색된다는 사실만으로는 룰 실행 당시에도 보였는지 알 수 없습니다. 그때의 조회 기록을 확인하세요. | Finding an event now does not prove the rule could see it when it ran. Check the query records from that run. |
| [한](../../src/content/docs/security/assurance/03-denominator.md) · [영](../../src/content/docs/en/security/assurance/03-denominator.md) | 미확인 5건은 따로 보고하세요. 탐지율 95%는 결과를 확인한 위반 시험 20건에만 해당합니다. | Report the five unresolved tests separately. The 95% detection rate covers only the 20 violation tests with known outcomes. |
| [한](../../src/content/docs/security/assurance/04-joint-misses.md) · [영](../../src/content/docs/en/security/assurance/04-joint-misses.md) | 한쪽에서만 경보가 온 사건도 조사하세요. 두 경보를 모두 요구하면 위반 C와 D를 추가로 놓칩니다. | Investigate alerts from either system. Requiring both alerts would cause you to miss two more violations, C and D. |
| [한](../../src/content/docs/security/assurance/05-exception-expiry.md) · [영](../../src/content/docs/en/security/assurance/05-exception-expiry.md) | 예외 기한이 사흘 남은 C는 전날 반출 내역을 원장과 대조하지 않아 오늘 예외를 쓸 수 없습니다. 기본 승인 절차로 돌리세요. | If the owner skipped the required reconciliation, restore standard approval. In C, the owner skipped the check with three days left on the exception. |
| [한](../../src/content/docs/security/assurance/06-quarter-evidence.md) · [영](../../src/content/docs/en/security/assurance/06-quarter-evidence.md) | 주문 금액과 저장 결과가 같아도 당시 한도에 따라 한쪽만 오처리일 수 있습니다. | Two orders for the same amount can have different approval limits. Check the limit that applied to each order. |

### security/data-loss · 6편

| 원고 | 핵심 판단 | Key takeaway |
|---|---|---|
| [한](../../src/content/docs/security/data-loss/01-read-vs-send.md) · [영](../../src/content/docs/en/security/data-loss/01-read-vs-send.md) | 감사인에게 보내기 전에 반출 승인서에서 수신처와 자료 버전을 확인하세요. | Before sending records to the auditor, check the recipient and file version on the export approval. |
| [한](../../src/content/docs/security/data-loss/02-small-exports.md) · [영](../../src/content/docs/en/security/data-loss/02-small-exports.md) | 소량 반출이 반복되면 수신처별로 서로 다른 자료가 몇 건 나갔는지 세어 보세요. | For repeated small transfers, count distinct records delivered to each recipient. |
| [한](../../src/content/docs/security/data-loss/03-changed-file.md) · [영](../../src/content/docs/en/security/data-loss/03-changed-file.md) | 파일 이름만 같다면 발송을 보류하고 대기 중인 복사본과 승인한 버전을 대조하세요. | A matching filename alone is insufficient. Hold the send until you verify the queued copy against the approved version. |
| [한](../../src/content/docs/security/data-loss/04-receipt-evidence.md) · [영](../../src/content/docs/en/security/data-loss/04-receipt-evidence.md) | 외부 저장 사실은 해당 전송과 일치하는 수신처 기록을 확인한 뒤 보고하세요. | Confirm external storage only when a destination record matches the transfer. |
| [한](../../src/content/docs/security/data-loss/05-handover.md) · [영](../../src/content/docs/en/security/data-loss/05-handover.md) | 퇴직 예정자만 조사하면 같은 자료를 개인 주소로 보낸 재직자를 놓칠 수 있습니다. | Reviewing only departing employees can miss the same transfer by someone who is staying. |
| [한](../../src/content/docs/security/data-loss/06-existing-copies.md) · [영](../../src/content/docs/en/security/data-loss/06-existing-copies.md) | 공유 링크를 닫은 뒤에는 내려받은 복사본이 어디까지 전달됐는지 확인하세요. | After closing a shared link, trace copies that recipients already downloaded. |

### security/identity · 5편

| 원고 | 핵심 판단 | Key takeaway |
|---|---|---|
| [한](../../src/content/docs/security/identity/01-account-cutoff.md) · [영](../../src/content/docs/en/security/identity/01-account-cutoff.md) | 인계 승인이 있어도 전임자의 세션으로 결산하지 마세요. 후임자의 실행 권한을 시험하세요. | Deny the former operator’s session even after handover approval. Test that the successor can run the close. |
| [한](../../src/content/docs/security/identity/02-needed-rights.md) · [영](../../src/content/docs/en/security/identity/02-needed-rights.md) | 사용 빈도로 회수 대상을 정하지 마세요. 현재 업무 목록을 먼저 확인해 분기 결산에 필요한 권한은 남기고, 매일 쓰더라도 인계가 끝난 업무의 권한은 회수하세요. | Retain access required for quarter-end close. Check whether a daily permission still serves a current duty. |
| [한](../../src/content/docs/security/identity/03-combined-roles.md) · [영](../../src/content/docs/en/security/identity/03-combined-roles.md) | 두 계정으로 결재했어도 실제 사용자가 두 명인지 별도로 확인하세요. | Two account IDs do not prove two people approved a request. Check who used each account. |
| [한](../../src/content/docs/security/identity/04-service-owner.md) · [영](../../src/content/docs/en/security/identity/04-service-owner.md) | 서비스 계정의 새 담당자는 이전 인증 정보로 더 이상 접근할 수 없는지 확인하세요. | Have the incoming service owner verify that the old credential no longer works. |
| [한](../../src/content/docs/security/identity/05-temporary-admin.md) · [영](../../src/content/docs/en/security/identity/05-temporary-admin.md) | 22시 정각부터 새 변경은 거부하세요. 21시 59분에 접속했어도 승인 기한이 22시라면 새 명령에는 연장 승인이 필요합니다. | If approval expires at 22:00, deny a new change at 22:00 even in a 21:59 session unless an extension is in force. |

### security-detection · 7편

| 원고 | 핵심 판단 | Key takeaway |
|---|---|---|
| [한](../../src/content/docs/security-detection/01-what-to-detect.md) · [영](../../src/content/docs/en/security-detection/01-what-to-detect.md) | 최근 열람을 필수로 요구하자 오탐은 그대로였고 실제 피해 네 건을 더 놓쳤습니다. | In this exercise, requiring a recent read missed four more losses without eliminating a single false positive. |
| [한](../../src/content/docs/security-detection/02-path-length.md) · [영](../../src/content/docs/en/security-detection/02-path-length.md) | 급여 정보 노출을 조사한다면, 원장을 직접 읽은 지원 계정부터 확인하세요. | For a payroll exposure investigation, start with the support account that read the source records directly. |
| [한](../../src/content/docs/security-detection/03-after-sign-in.md) · [영](../../src/content/docs/en/security-detection/03-after-sign-in.md) | 평소 쓰던 기기라도 다른 지점의 자료를 읽었다면 승인 범위를 확인하세요. | Check permission for a cross-branch read even when the device is familiar. |
| [한](../../src/content/docs/security-detection/04-event-link.md) · [영](../../src/content/docs/en/security-detection/04-event-link.md) | 시각이 가깝다는 이유만으로 두 기록을 한 사건으로 묶지 마세요. | Keep records separate until something beyond timing links them to the same operation. |
| [한](../../src/content/docs/security-detection/05-alert-exceptions.md) · [영](../../src/content/docs/en/security-detection/05-alert-exceptions.md) | 야간 정산 경보는 작업 번호와 수신처가 모두 승인 내역과 맞을 때만 제외하세요. | Suppress an overnight settlement alert only when both the job ID and destination match the approval. |
| [한](../../src/content/docs/security-detection/06-technique-evidence.md) · [영](../../src/content/docs/en/security-detection/06-technique-evidence.md) | 기법 연결 8건을 탐지 8건으로 보고하지 마세요. | Report confirmed alert deliveries separately from the eight technique mappings. |
| [한](../../src/content/docs/security-detection/07-rule-lifetime.md) · [영](../../src/content/docs/en/security-detection/07-rule-lifetime.md) | 알려진 위반을 다시 넣어도 경보가 없으면 조용한 한 달을 정상으로 보고하지 마세요. | If a known violation no longer triggers an alert, investigate the monitoring gap before reporting a quiet month. |

2026-12-23 · [수집 05](evidence-103/batch-ledger-review.md)는 순번이 없는 문서를, [검색 12](evidence-103/batch-metric-review.md)는 평점이 없는 문서를 따로 확인한다. 두 요점의 첫 문장과 대표 주소는 유지했다.

2026-12-23 · [수집 04](evidence-103/batch-packet-review.md)는 수신 순번과 메시지 끝을, [이상 탐지 01](evidence-103/batch-forecast-review.md)은 예측 범위와 검토일을 구별한다. 두 글의 요점과 주소를 유지했다.

### 2026-12-23 · 적재 충돌과 이관 삭제

[데이터 설계 04](evidence-103/batch-bulk-review.md)와 [변경 관리 10](evidence-103/batch-move-review.md)의 C08과 추가 기준 V08을 확인했다. 공통 미결 337→335건, 추가 표 미확인 258→256건이다. 03:37:52~03:41:14 최종 원고를 합쳐 빌드하고 링크 251쪽, SEO 250쪽, 번역과 저장된 응답 검사를 마쳤다. 로컬에서 한영 각 320·1280px 일반 진입과 언어 전환, 요점 링크와 직접 진입, 도식 2개와 각각 표 12개와 4개의 마지막 셀을 확인했다. 페이지 가로 넘침은 0px였다. 390px 요점 화면도 직접 읽었다. 별도 조작형 웹 실습은 없으며 실사이트는 미확인이다. 두 편 모두 승인 보류.

### 2026-12-23 · 주문 재생 순서와 첫 슬롯

[변경 관리 08](evidence-103/batch-upgrade-review.md)과 [데이터 설계 03](evidence-103/batch-footprint-review.md)의 C08과 변경 08의 V08·09를 확인했다. 공통 미결 335→333건, 추가 표 미확인 256→254건이다. 04:33:43~04:37:02 두 글의 최종 원고를 합쳐 빌드하고 링크 251쪽, SEO 250쪽, 번역과 저장 응답 검사를 마쳤다. 로컬에서 한영 각 320·1280px 일반 진입과 언어 전환, 요점 링크와 직접 진입, 각 글의 도식 1개와 각각 표 4개와 11개의 마지막 셀을 확인했다. 페이지 가로 넘침은 0px였다. 390px 요점 화면도 직접 읽었다. 별도 조작형 웹 실습은 없으며 실제 독자와 실사이트는 미확인이다. 두 편 모두 승인 보류.

### 2026-12-23 · 검색 가능 시점과 롤오버 뒤 재시도

[탐지 01](evidence-103/batch-trigger-review.md)과 [수집 03](evidence-103/batch-delivery-review.md)의 C08과 V08, 탐지 01의 V01을 확인했다. 공통 미결 333→331건, 추가 표 미확인 254→251건이다. 05:43:20~05:46:41 두 글의 최종 원고를 합쳐 빌드하고 링크 251쪽, SEO 250쪽, 번역과 저장 응답 검사를 마쳤다. 로컬에서 한영 각 320·1280px 일반 진입과 언어 전환, 요점 링크와 직접 진입, 도식과 이미지 및 각 표의 마지막 셀을 확인했다. 페이지 가로 넘침은 0px였다. 390px 요점 화면도 직접 읽었다. 별도 조작형 웹 실습은 없으며 실제 독자와 실사이트는 미확인이다. 두 편 모두 승인 보류.

### 2026-12-23 · 미래 수신값과 배열 일부 누락

[수집 06](evidence-103/batch-flow-review.md)과 [데이터 설계 06](evidence-103/batch-fieldcopy-review.md)의 C08, 데이터 설계 06의 V08을 확인했다. 공통 미결 331→329건, 추가 표 미확인 251→250건이다. 06:36:59~06:40:21 합본 빌드, 링크 251쪽, SEO 250쪽, 번역과 저장 응답을 확인했다. 로컬 320·1280px에서 한영 일반 진입과 언어 전환, 표 마지막 셀, 판단 링크와 직접 진입을 확인했다. 페이지 가로 넘침은 0px였다. 390px 요점 화면도 읽었다. 두 글 모두 별도 조작형 웹 실습은 없다. 모델 발췌문 시험으로 기존 요점 독해 미결을 닫지 않았다. 두 편 모두 승인 보류.

### 2026-12-23 · 생성 충돌과 검색 제외

[수집 01](evidence-103/batch-retryitem-review.md)은 충돌 뒤 저장값을 대조하고, [검색 02](evidence-103/batch-pairing-review.md)는 상태 누락을 미확인으로 남긴다. [공통 미결](evidence-103/matrix.tsv) 41편 327건과 [추가 표](evidence-103/project-v1.tsv) 41편 248건, 미등록 62편은 별도로 관리한다. 발행은 보류한다.

### 2026-12-23 · 시계열 요약과 조회 경계

[데이터 설계 07](evidence-103/batch-gauges-review.md)은 급증 순서를 확인할 원본 보관 조건을, [이상 탐지 02](evidence-103/batch-valuegap-review.md)는 인접 구간의 중복을 먼저 확인하는 절차를 보완했다. [공통 미결](evidence-103/matrix.tsv) 41편 325건과 [추가 표](evidence-103/project-v1.tsv) 41편 246건, 미등록 62편을 별도로 관리한다. 발행 보류.

### 2026-12-23 · 검색 결과에서 빠진 장부와 잘못 포함된 상품

[데이터 설계 05](evidence-103/batch-retcheck-review.md)와 [검색 05](evidence-103/batch-restore-review.md)의 핵심 판단과 근거를 수정했다. 변경한 한영 네 문단의 모델 응답을 교체하고 형식별 불일치를 기록했다. C26은 두 편 모두 미결이다.
