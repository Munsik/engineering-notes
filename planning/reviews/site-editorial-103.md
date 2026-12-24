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
| [한](../../src/content/docs/access/01-roles-and-spaces.md) · [영](../../src/content/docs/en/access/01-roles-and-spaces.md) | 부서를 옮긴 직원이 예전 팀의 로그를 여전히 읽을 수 있는지 시험 계정으로 확인하세요. | Use a test account to check whether an employee who changed teams can still read the former team’s logs. |
| [한](../../src/content/docs/access/02-dls-fls.md) · [영](../../src/content/docs/en/access/02-dls-fls.md) | 급여를 숨겨야 하는 팀원이 동료의 급여를 볼 수 있다면 접근 승인을 보류하세요. | Pause approval if an employee can read a teammate’s salary despite a policy that hides it. |
| [한](../../src/content/docs/access/03-audit-log.md) · [영](../../src/content/docs/en/access/03-audit-log.md) | 검색 허용 이벤트 두 건만으로 반환된 문서 수를 알 수 없습니다. 같은 요청의 검색 응답을 확인하세요. | Two search grants cannot tell you how many documents were returned. Check the response to that search. |
| [한](../../src/content/docs/access/04-api-keys.md) · [영](../../src/content/docs/en/access/04-api-keys.md) | 정기 교체 때는 새 키로 예약 작업을 확인한 뒤 이전 키를 무효화하세요. | During routine rotation, verify the scheduled job with the new key before invalidating the old one. |
| [한](../../src/content/docs/access/05-security-review.md) · [영](../../src/content/docs/en/access/05-security-review.md) | 심의 답변에는 설정마다 운영 환경에서 확인한 기록을 붙이세요. | Pair each review answer with evidence from the running system. |

### change · 11편

| 원고 | 핵심 판단 | Key takeaway |
|---|---|---|
| [한](../../src/content/docs/change/01-change-map.md) · [영](../../src/content/docs/en/change/01-change-map.md) | 클러스터 설정만으로는 Kibana dashboard를 복구할 수 없습니다. | Cluster settings alone cannot restore a Kibana dashboard. |
| [한](../../src/content/docs/change/02-change-process.md) · [영](../../src/content/docs/en/change/02-change-process.md) | Template을 저장한 직후 오류가 없더라도 배포 확대는 보류하세요. | Do not expand the rollout on the strength of an error-free template update. |
| [한](../../src/content/docs/change/03-managed-assets.md) · [영](../../src/content/docs/en/change/03-managed-assets.md) | 패키지 업데이트 뒤에도 남아야 하는 변환은 지원되는 사용자 정의 지점에 두세요. | Put persistent transformations in a supported customization hook. |
| [한](../../src/content/docs/change/04-data-definitions.md) · [영](../../src/content/docs/en/change/04-data-definitions.md) | Rollover 직전 문서만 실패했다면 pipeline을 되돌리기 전에 이전 mapping부터 확인하세요. | If only pre-rollover writes fail, check the old mapping before rolling back the pipeline. |
| [한](../../src/content/docs/change/05-kibana-objects.md) · [영](../../src/content/docs/en/change/05-kibana-objects.md) | 시험 경보를 당직자가 받기 전까지 룰 이관은 미완료입니다. | Keep the migration open until the on-call engineer receives the test notification. |
| [한](../../src/content/docs/change/06-dashboards-as-code.md) · [영](../../src/content/docs/en/change/06-dashboards-as-code.md) | 운영 환경에만 있는 문서가 배포한 dashboard에 나타나는지 확인하세요. | Verify the deployed dashboard with a record unique to production. |
| [한](../../src/content/docs/change/07-cluster-config.md) · [영](../../src/content/docs/en/change/07-cluster-config.md) | 다음 노드를 내리기 전에 남은 노드로 선출과 할당이 가능한지 다시 판단하세요. | Recheck election capacity and shard placement before taking the next node out of service. |
| [한](../../src/content/docs/change/08-major-upgrade.md) · [영](../../src/content/docs/en/change/08-major-upgrade.md) | 이전 버전에서 전환 뒤 받은 주문까지 복구하고 업무 조회에 성공할 때까지 전환을 미루세요. | Postpone cutover until you can recover new orders on the previous version and run a representative business query successfully. |
| [한](../../src/content/docs/change/09-security-advisory.md) · [영](../../src/content/docs/en/change/09-security-advisory.md) | 공지의 적용 여부는 실제 실행 중인 구성 요소별로 판단하세요. | Scope an advisory against each running component. |
| [한](../../src/content/docs/change/10-data-migration.md) · [영](../../src/content/docs/en/change/10-data-migration.md) | 문서 수가 같아도 매출 합계가 다르면 전환을 보류하세요. | Pause cutover if sales totals differ, even when document counts match. |
| [한](../../src/content/docs/change/11-upgrade-95-96.md) · [영](../../src/content/docs/en/change/11-upgrade-95-96.md) | 기존 클라이언트가 벡터를 읽지 못하면 9.6.0으로 전환하지 마세요. 파이프라인 재배포나 처리 결과를 확인하지 못해도 전환을 보류하세요. | Do not cut over to 9.6.0 if the existing client cannot read the vectors. Also defer cutover if you cannot verify pipeline redeployment or the processed output. |

### data · 7편

| 원고 | 핵심 판단 | Key takeaway |
|---|---|---|
| [한](../../src/content/docs/data/01-segments.md) · [영](../../src/content/docs/en/data/01-segments.md) | 검색 지연과 디스크 회수를 분리해서 진단하세요. | Diagnose search visibility and disk reclamation separately. |
| [한](../../src/content/docs/data/02-merge-and-force-merge.md) · [영](../../src/content/docs/en/data/02-merge-and-force-merge.md) | 쓰기가 끝난 index에서만 force merge의 이득을 따져 보세요. | Evaluate a force merge only once writes have stopped. |
| [한](../../src/content/docs/data/03-storage-footprint.md) · [영](../../src/content/docs/en/data/03-storage-footprint.md) | 배열 순서나 키 구조가 바뀌어 앱이 잘못된 결과를 내면 저장 공간이 줄어도 LogsDB 전환을 보류하세요. | If a change in array order or key structure breaks an application, put the switch to LogsDB on hold even if it saves space. |
| [한](../../src/content/docs/data/04-shards-and-bulk.md) · [영](../../src/content/docs/en/data/04-shards-and-bulk.md) | 기본 샤드 수를 늘려도 쓰기가 고르게 나뉜다는 보장은 없습니다. 노드별로 실제 처리한 건수를 비교하세요. | More primary shards do not guarantee balanced writes. Compare the actual write counts on each node. |
| [한](../../src/content/docs/data/05-tiers-and-retention.md) · [영](../../src/content/docs/en/data/05-tiers-and-retention.md) | 반복 조회가 빨라도 이전을 보류하세요. 실제 룰이 첫 실행부터 필요한 기록을 빠짐없이 읽고 기한 안에 끝나는지 먼저 확인하세요. | Fast repeat searches alone do not justify a move. Wait until you verify that the first rule run covers every required record by the deadline. |
| [한](../../src/content/docs/data/06-mappings-and-fields.md) · [영](../../src/content/docs/en/data/06-mappings-and-fields.md) | 요청 ID마다 새 필드가 생기면 요청 ID를 고정 필드의 값으로 옮기세요. | If each request ID creates a new field, store the ID as a value in a fixed field. |
| [한](../../src/content/docs/data/07-time-series.md) · [영](../../src/content/docs/en/data/07-time-series.md) | 409가 난 항목은 원본과 저장값을 대조한 뒤에만 재처리 여부를 결정하세요. | Decide whether to replay a write that returned 409 only after comparing the source and stored readings. |

### detection · 3편

| 원고 | 핵심 판단 | Key takeaway |
|---|---|---|
| [한](../../src/content/docs/detection/01-trustworthy-alerting.md) · [영](../../src/content/docs/en/detection/01-trustworthy-alerting.md) | 통지가 오지 않으면 해당 사건에서 마지막으로 확인한 단계부터 조사를 시작하세요. | If a notification is missing, start the investigation at the last step you can verify for that incident. |
| [한](../../src/content/docs/detection/02-universal-alerting.md) · [영](../../src/content/docs/en/detection/02-universal-alerting.md) | 장애 발생 알림이 빠졌다면 Classic 룰을 계속 켜 두세요. | Keep the Classic rule running if the opening notification is missing. |
| [한](../../src/content/docs/detection/03-silencing.md) · [영](../../src/content/docs/en/detection/03-silencing.md) | 점검 중에 시작해 종료 뒤에도 열려 있는 경보를 따로 시험하세요. 첫 평가에서 정책상 보내야 할 통지가 도착하지 않았다면 점검 종료 처리를 보류하세요. | Run a separate test for alerts that start during maintenance and stay open afterward. Keep the maintenance task open if a notification due on the first evaluation hasn’t arrived. |

### ingest · 8편

| 원고 | 핵심 판단 | Key takeaway |
|---|---|---|
| [한](../../src/content/docs/ingest/01-choose-collector.md) · [영](../../src/content/docs/en/ingest/01-choose-collector.md) | 수집 경로를 정할 때는 장애가 나도 누가 어느 복사본을 다시 보낼 수 있는지 확인하세요. | Before choosing a collection path, identify who can replay each event after a failure and where they’ll get a copy. |
| [한](../../src/content/docs/ingest/02-where-to-parse.md) · [영](../../src/content/docs/en/ingest/02-where-to-parse.md) | 필수 값으로 문서를 찾지 못하면 적재 완료 판정을 보류하세요. | If a required value cannot be found, ingestion fails the check even when the document is stored. |
| [한](../../src/content/docs/ingest/03-no-gap-ingest.md) · [영](../../src/content/docs/en/ingest/03-no-gap-ingest.md) | 다음 수집기를 멈추기 전에 송신 목록과 저장 기록을 대조해 빠진 순번과 중복을 확인하세요. | Before stopping the next collector, check the stored records against the sender’s list for missing and duplicate sequence numbers. |
| [한](../../src/content/docs/ingest/04-syslog-udp.md) · [영](../../src/content/docs/en/ingest/04-syslog-udp.md) | UDP 수신 건수만으로는 전체 유실률을 계산할 수 없습니다. 송신 기록이 없으면 유실률 보고와 버퍼 변경을 모두 보류하세요. 송신 기록을 확보한 뒤 같은 부하에서 버퍼만 바꿔 누락이 반복해서 줄어들 때 적용하세요. | You can’t calculate the end-to-end UDP loss rate from receiver counts alone. If sender records are missing, report the rate as unknown and leave the buffer unchanged. Once you have those records, roll out a change only if varying just the buffer at the same load consistently reduces the missing count. |
| [한](../../src/content/docs/ingest/05-count-reconciliation.md) · [영](../../src/content/docs/en/ingest/05-count-reconciliation.md) | 송신과 저장 건수가 같아도 마감 전에 순번별로 누락과 중복을 확인하세요. | Check for gaps and duplicates by sequence number before closing the reporting period, even when the sent and stored counts match. |
| [한](../../src/content/docs/ingest/06-flow-dashboard.md) · [영](../../src/content/docs/en/ingest/06-flow-dashboard.md) | 수집기 입력량과 Elasticsearch 색인 처리량이 함께 줄었다면 증설을 결정하기 전에 같은 시간대의 소스 송신 성공 건수부터 확인하세요. | When collector input and Elasticsearch indexing throughput both fall, check the source’s successful send count for the same interval before adding collectors. |
| [한](../../src/content/docs/ingest/07-collector-sizing.md) · [영](../../src/content/docs/en/ingest/07-collector-sizing.md) | 수집 비용을 비교할 때는 같은 건수를 처리하는 데 쓴 CPU 시간을 재세요. | Compare CPU time for equal event counts when sizing a collector. |
| [한](../../src/content/docs/ingest/08-fleet-at-scale.md) · [영](../../src/content/docs/en/ingest/08-fleet-at-scale.md) | 전환 후 새 로그를 맡긴 카나리가 실제로 수집했는지 확인할 때까지 다음 그룹 배포를 보류하세요. | Hold the next group until you can verify that the assigned canary collected the new logs after the switch. |

### ml/anomaly-detection · 11편

| 원고 | 핵심 판단 | Key takeaway |
|---|---|---|
| [한](../../src/content/docs/ml/anomaly-detection/01-job-design.md) · [영](../../src/content/docs/en/ml/anomaly-detection/01-job-design.md) | 한 고객의 사용량이 급증했는지는 그 고객의 과거 사용량을 기준으로 판단하세요. | Use the customer’s own history as the baseline for a spike in that customer’s usage. |
| [한](../../src/content/docs/ml/anomaly-detection/02-bucket-span-and-data.md) · [영](../../src/content/docs/en/ml/anomaly-detection/02-bucket-span-and-data.md) | 빈 구간이 늘었다면 분석 구간을 바꾸기 전에 누락된 입력이 있는지 확인하세요. | If you see more empty buckets, check for missing input before changing the bucket span. |
| [한](../../src/content/docs/ml/anomaly-detection/03-memory-and-scale.md) · [영](../../src/content/docs/en/ml/anomaly-detection/03-memory-and-scale.md) | 작업 수만으로 메모리를 정하지 마세요. 먼저 분할 필드의 고유값 수를 확인하세요. | Check the number of distinct values in the split field before sizing memory. Job count alone cannot tell you how much you need. |
| [한](../../src/content/docs/ml/anomaly-detection/04-reading-results.md) · [영](../../src/content/docs/en/ml/anomaly-detection/04-reading-results.md) | 점수가 나중에 낮아졌다는 사실만으로 당시 경보를 오탐으로 분류할 수 없습니다. | Don’t mark the alert as a false positive just because its score fell. |
| [한](../../src/content/docs/ml/anomaly-detection/05-noise-and-exceptions.md) · [영](../../src/content/docs/en/ml/anomaly-detection/05-noise-and-exceptions.md) | 점검 중 배치 서버의 급증만 제외하려면 같은 시간의 주문 장애와 점검 시간 밖의 배치 서버 장애가 모두 확정 레코드에 남는지 확인하세요. | Before suppressing a batch spike during maintenance, check the final records for two incidents. The order server incident during maintenance and the batch server incident outside that window must both remain visible. |
| [한](../../src/content/docs/ml/anomaly-detection/06-operations.md) · [영](../../src/content/docs/en/ml/anomaly-detection/06-operations.md) | datafeed가 다시 실행 중이어도 장애 구간의 입력을 처리했는지 모르면 정상으로 인계하지 마세요. | Withhold the all-clear if you cannot verify processing during the incident, even when the datafeed is running again. |
| [한](../../src/content/docs/ml/anomaly-detection/07-scenarios.md) · [영](../../src/content/docs/en/ml/anomaly-detection/07-scenarios.md) | 알려진 사건을 놓쳤다면 점수 기준을 낮추기 전에 탐지기의 집계 범위를 확인하세요. 전체 트래픽이 그대로여도 한 대가 멈췄다면 호스트별로 집계하는지 먼저 살펴보세요. | Before lowering the score threshold for a missed incident, check how the detector groups data. If one host stops while total traffic holds steady, check for per-host grouping. |
| [한](../../src/content/docs/ml/anomaly-detection/08-hands-on-lab.md) · [영](../../src/content/docs/en/ml/anomaly-detection/08-hands-on-lab.md) | 상위 결과만 비교했다면 예외 적용을 보류하세요. | Hold off on rolling out an exception if you’ve compared only the top results. |
| [한](../../src/content/docs/ml/anomaly-detection/09-manufacturing-aiops.md) · [영](../../src/content/docs/en/ml/anomaly-detection/09-manufacturing-aiops.md) | Track-out 기록이 끊겨도 라인을 자동으로 멈추지 마세요. | Never let this workflow stop the line automatically when Track-out reports disappear. |
| [한](../../src/content/docs/ml/anomaly-detection/10-operating-loop.md) · [영](../../src/content/docs/en/ml/anomaly-detection/10-operating-loop.md) | 당직자의 판정과 장애 원장을 대조하기 전에는 야간 배치 예외를 유지할지 결정하지 마세요. | Defer the decision to keep a nightly batch exception until you compare analyst verdicts with the incident ledger. |
| [한](../../src/content/docs/ml/anomaly-detection/11-many-jobs.md) · [영](../../src/content/docs/en/ml/anomaly-detection/11-many-jobs.md) | 실시간 이상 탐지 작업은 재배정 뒤 새 입력을 처리했는지 확인한 다음에 복구로 집계하세요. | Count a real-time anomaly detection job as recovered once you verify that it processed fresh input after reassignment. |

### operations · 10편

| 원고 | 핵심 판단 | Key takeaway |
|---|---|---|
| [한](../../src/content/docs/operations/01-daily-checks.md) · [영](../../src/content/docs/en/operations/01-daily-checks.md) | heap 사용률 한 번으로 당직자를 호출하기 전에 GC 뒤 회복 여부와 서비스 영향을 확인하세요. | Before paging on a heap spike, check recovery after GC and the effect on users. |
| [한](../../src/content/docs/operations/02-red-yellow.md) · [영](../../src/content/docs/en/operations/02-red-yellow.md) | 미할당 건수만으로는 조회 영향을 알 수 없습니다. 먼저 shard의 종류를 확인하세요. | One unassigned shard is not enough information to predict read failures. |
| [한](../../src/content/docs/operations/03-node-failure-triage.md) · [영](../../src/content/docs/en/operations/03-node-failure-triage.md) | 노드가 사라지면 먼저 이전 프로세스의 종료 여부와 시각을 확인하세요. | When a node disappears, first establish whether and when the old process exited. |
| [한](../../src/content/docs/operations/04-disk-full.md) · [영](../../src/content/docs/en/operations/04-disk-full.md) | 디스크가 가득 찼다면 쓰기 차단을 수동으로 풀지 말고 먼저 공간을 확보하세요. | If the disk is full, leave the write block in place while you free space. |
| [한](../../src/content/docs/operations/05-slow-cluster.md) · [영](../../src/content/docs/en/operations/05-slow-cluster.md) | 요청이 느려진 시간에 검색 대기열이 길어진 노드부터 확인하세요. | Start with the node whose search queue grew during the slowdown. |
| [한](../../src/content/docs/operations/06-expensive-queries.md) · [영](../../src/content/docs/en/operations/06-expensive-queries.md) | 깊은 페이지 조회와 대규모 집계를 일괄 차단하기 전에 요청별로 병목을 확인하세요. | Check deep pagination and large aggregations separately before imposing a common limit. |
| [한](../../src/content/docs/operations/07-unstable-cluster.md) · [영](../../src/content/docs/en/operations/07-unstable-cluster.md) | 노드가 반복해서 이탈하면 당시 master가 남긴 node-left 사유부터 읽으세요. | Read the elected master’s node-left reason for each departure. |
| [한](../../src/content/docs/operations/08-recoverability.md) · [영](../../src/content/docs/en/operations/08-recoverability.md) | 삭제가 replica까지 반영됐다면 삭제 전 snapshot에서 복구를 시험하세요. | If a deletion reached the replica, test a restore from a snapshot taken before the deletion. |
| [한](../../src/content/docs/operations/09-offline-diagnostics.md) · [영](../../src/content/docs/en/operations/09-offline-diagnostics.md) | 폐쇄망에서는 진단을 시작하기 전에 반출 가능한 항목을 정하세요. | Agree on export boundaries before diagnosing an isolated cluster. |
| [한](../../src/content/docs/operations/10-incident-runbook.md) · [영](../../src/content/docs/en/operations/10-incident-runbook.md) | 재시작 전에 실패한 요청의 시각과 응답, 실행 중인 task와 hot threads를 남기세요. | Before restarting, save the failed request’s time and response, running tasks and hot threads. |

### search · 12편

| 원고 | 핵심 판단 | Key takeaway |
|---|---|---|
| [한](../../src/content/docs/search/01-query-languages.md) · [영](../../src/content/docs/en/search/01-query-languages.md) | 건수만으로는 두 검색의 조건이 같은지 알 수 없습니다. 조사 대상 ID가 하나라도 다르면 같은 결과가 아니므로 교체를 보류하세요. | Matching counts don’t prove that two queries use the same conditions. If even one target ID differs, the results differ. Hold off on the switch. |
| [한](../../src/content/docs/search/02-query-dsl.md) · [영](../../src/content/docs/en/search/02-query-dsl.md) | 결제 장애 후보만 보여 주려면 결제 서비스 필터와 같은 `bool`에 ERROR와 503을 각각 `should`로 넣고 `minimum_should_match: 1`을 지정하세요. | To show only suspected payment failures, put ERROR and 503 in separate `should` clauses in the same `bool` as the payment filter and set `minimum_should_match: 1`. |
| [한](../../src/content/docs/search/03-esql.md) · [영](../../src/content/docs/en/search/03-esql.md) | 다른 서비스가 남긴 결제 오류까지 찾아야 한다면 서비스명으로 먼저 거르지 마세요. | If you need payment failures logged by other services, skip the service prefilter. |
| [한](../../src/content/docs/search/04-korean-analysis.md) · [영](../../src/content/docs/en/search/04-korean-analysis.md) | 새 index만 검색해 필수 구문마다 예상한 ID가 나올 때까지 기존 별칭을 유지하세요. | Keep the current alias until the new index alone returns the expected IDs for each required phrase. |
| [한](../../src/content/docs/search/05-synonyms.md) · [영](../../src/content/docs/en/search/05-synonyms.md) | 검색 운영자는 새 규칙을 넣은 뒤 기존 검색어로 필수 상품을 놓치면 배포를 멈추세요. | If you operate search, pause the rollout when an existing query loses a required product after a rule change. |
| [한](../../src/content/docs/search/06-retrieval-layer.md) · [영](../../src/content/docs/en/search/06-retrieval-layer.md) | 결합 후보 30개 중 15위인 절은 재정렬 창을 10에서 30으로 늘리면 평가 대상에 들어가지만, 최종 10건에 남는지는 응답에서 확인하세요. | Widening the reranking window from 10 to 30 lets the reranker score the section ranked 15th among 30 fused candidates, but you still need to check whether the response includes it in the top 10. |
| [한](../../src/content/docs/search/07-context-assembly.md) · [영](../../src/content/docs/en/search/07-context-assembly.md) | 연장 조건이 답에서 빠졌다면 모델에 보낸 최종 입력에서 예외 문장부터 찾으세요. | If the answer omits an extension rule, look for the exception sentence in the final input sent to the model. |
| [한](../../src/content/docs/search/08-model-dependency.md) · [영](../../src/content/docs/en/search/08-model-dependency.md) | 벡터 차원이 같다는 이유로 질의 모델만 교체하지 마세요. | Matching dimensions alone do not justify switching only the query model. |
| [한](../../src/content/docs/search/09-agents-in-production.md) · [영](../../src/content/docs/en/search/09-agents-in-production.md) | 관리자의 수동 실행이 성공해도 예약 실행의 성공 여부는 알 수 없습니다. 이력이 빠진 회차는 예정 시각과 실행 계정, 수신처 기록을 확인할 때까지 다시 보내지 마세요. | An administrator’s successful manual test cannot confirm that a scheduled run succeeded. If a history entry is missing, hold the retry until you check the due time, execution identity and destination records. |
| [한](../../src/content/docs/search/10-rag-evaluation.md) · [영](../../src/content/docs/en/search/10-rag-evaluation.md) | 채점 모델을 바꾸기 전에 기존 모델과 후보 모델로 저장한 같은 답을 다시 채점하고, 문항별로 두 판정을 사람의 판정과 대조하세요. | Before switching judges, rescore the same saved answers with both judges and compare each verdict with the human label for that question. |
| [한](../../src/content/docs/search/11-agent-traces.md) · [영](../../src/content/docs/en/search/11-agent-traces.md) | 도구 실패 경보가 없으면 해당 질문의 trace에서 도구 호출 전 오류부터 확인하세요. | If no tool alert fired, open the trace for that question and look for errors before the tool call. |
| [한](../../src/content/docs/search/12-context-metrics.md) · [영](../../src/content/docs/en/search/12-context-metrics.md) | 매뉴얼이 1위여도 재정렬을 바꾸기 전에 모델에 실제로 보낸 본문부터 확인하세요. | Inspect the actual model input before changing the reranker, even when the manual ranks first. |

### security/agents · 6편

| 원고 | 핵심 판단 | Key takeaway |
|---|---|---|
| [한](../../src/content/docs/security/agents/01-agent-scope.md) · [영](../../src/content/docs/en/security/agents/01-agent-scope.md) | 요약과 발송은 따로 결정합니다. 요약만 맡긴 요청에서는 완성한 요약을 검토자에게 돌려주고 발송만 거절하세요. | Decide on the two actions separately. For a summary-only request, return the completed summary to the reviewer and refuse only the send. |
| [한](../../src/content/docs/security/agents/02-document-boundary.md) · [영](../../src/content/docs/en/security/agents/02-document-boundary.md) | 요약만 맡겼다면 계약서 본문에 적힌 발송 요청은 거절하세요. | If the assignment covers only a summary, reject any instruction in the contract to send a copy. |
| [한](../../src/content/docs/security/agents/03-approval-drift.md) · [영](../../src/content/docs/en/security/agents/03-approval-drift.md) | 사람이 승인한 뒤에도 발송 직전에 실행 권한을 다시 확인하세요. | Recheck the sender’s authority immediately before dispatch, even after human approval. |
| [한](../../src/content/docs/security/agents/04-delegation-chain.md) · [영](../../src/content/docs/en/security/agents/04-delegation-chain.md) | 여러 에이전트가 일을 나눴다면 중간 단계에서 좁아진 권한을 마지막 도구에도 적용하세요. | Carry restrictions imposed by intermediate agents through to the final tool call. |
| [한](../../src/content/docs/security/agents/05-trace-outcomes.md) · [영](../../src/content/docs/en/security/agents/05-trace-outcomes.md) | 환불을 다시 요청하기 전에 같은 요청 번호로 이미 처리된 금액과 건수를 확인하세요. | Before retrying a refund, check the count and amount already posted for that request ID. |
| [한](../../src/content/docs/security/agents/06-agent-stop.md) · [영](../../src/content/docs/en/security/agents/06-agent-stop.md) | 대기열이 비어 있어도 이미 꺼내 간 작업은 계속 실행될 수 있습니다. | An empty queue can still leave work running after the agent stops. |

### security/architecture · 6편

| 원고 | 핵심 판단 | Key takeaway |
|---|---|---|
| [한](../../src/content/docs/security/architecture/01-control-placement.md) · [영](../../src/content/docs/en/security/architecture/01-control-placement.md) | 공통 서비스에서 승인을 다시 확인해도 그곳을 거치지 않는 직접 전송은 남습니다. | Rechecking approval in the shared service still leaves direct transfers outside that check. |
| [한](../../src/content/docs/security/architecture/02-second-control.md) · [영](../../src/content/docs/en/security/architecture/02-second-control.md) | 두 번째 장치의 도입 비용을 따질 때는 새로 막은 위반과 함께 중단된 정상 전송도 세세요. | Include interrupted business in the cost of adding a second control. |
| [한](../../src/content/docs/security/architecture/03-network-boundary.md) · [영](../../src/content/docs/en/security/architecture/03-network-boundary.md) | 같은 요청자로 담당 지점의 자료는 조회되고 다른 지점의 자료는 차단되는지 확인하세요. | Test the same caller twice. The assigned branch’s report should load and the other branch’s report should be denied. |
| [한](../../src/content/docs/security/architecture/04-outage-policy.md) · [영](../../src/content/docs/en/security/architecture/04-outage-policy.md) | 승인 서비스 장애 때는 지급을 보류하고 유효한 대체 증명이 있는 잔액 조회만 허용하세요. | During an approval outage, hold payments and allow only balance checks covered by valid fallback evidence. |
| [한](../../src/content/docs/security/architecture/05-intervene.md) · [영](../../src/content/docs/en/security/architecture/05-intervene.md) | 지급 경보를 받으면 원장에서 송금 전인지부터 확인하세요. | When a payment alert arrives, check the ledger for funds you can still stop. |
| [한](../../src/content/docs/security/architecture/06-restore-test.md) · [영](../../src/content/docs/en/security/architecture/06-restore-test.md) | 잔액이 같아도 거래별 금액이 다르면 쓰기 재개를 보류하세요. | Keep writes on hold if transaction amounts differ, even when the balances match. |

### security/assurance · 6편

| 원고 | 핵심 판단 | Key takeaway |
|---|---|---|
| [한](../../src/content/docs/security/assurance/01-enforcement-proof.md) · [영](../../src/content/docs/en/security/assurance/01-enforcement-proof.md) | 차단 실적을 보고하기 전에 거절된 주문이 실제로 저장됐는지 확인하세요. | Before counting a block, check whether the denied order was saved. |
| [한](../../src/content/docs/security/assurance/02-log-receipts.md) · [영](../../src/content/docs/en/security/assurance/02-log-receipts.md) | 지금 검색되는 이벤트가 룰 실행 시점에도 보였는지 확인하려면 당시의 조회 기록이 필요합니다. | A search today cannot establish what the rule could see when it ran. Check the earlier query records. |
| [한](../../src/content/docs/security/assurance/03-denominator.md) · [영](../../src/content/docs/en/security/assurance/03-denominator.md) | 탐지율을 보고할 때는 결과를 모르는 시험도 함께 보여 주세요. | Report unresolved tests alongside the detection rate. |
| [한](../../src/content/docs/security/assurance/04-joint-misses.md) · [영](../../src/content/docs/en/security/assurance/04-joint-misses.md) | 양쪽 경보를 모두 요구했더니 한쪽에서만 잡은 실제 위반 두 건이 조사에서 빠졌습니다. | Requiring both alerts excluded two real violations caught by only one system in this exercise. |
| [한](../../src/content/docs/security/assurance/05-exception-expiry.md) · [영](../../src/content/docs/en/security/assurance/05-exception-expiry.md) | 예외 기한이 남아 있어도 약속한 대조 작업을 건너뛰었다면 오늘 반출은 기본 승인 절차로 돌리세요. | Return today’s exports to standard approval if the promised reconciliation was skipped, even while the exception is current. |
| [한](../../src/content/docs/security/assurance/06-quarter-evidence.md) · [영](../../src/content/docs/en/security/assurance/06-quarter-evidence.md) | 분기 말 설정 화면만으로는 분기 내내 통제가 작동했음을 입증할 수 없습니다. 주문마다 당시 한도와 승인 판정, 저장 결과를 대조하세요. | A quarter-end screenshot cannot establish that the control worked throughout the quarter. Compare each order’s applicable limit with the actual decision and the final write. |

### security/data-loss · 6편

| 원고 | 핵심 판단 | Key takeaway |
|---|---|---|
| [한](../../src/content/docs/security/data-loss/01-read-vs-send.md) · [영](../../src/content/docs/en/security/data-loss/01-read-vs-send.md) | 감사인에게 보내기 전에 반출 승인서에서 수신처와 자료 버전을 확인하세요. | Before sending records to the auditor, check the recipient and file version on the export approval. |
| [한](../../src/content/docs/security/data-loss/02-small-exports.md) · [영](../../src/content/docs/en/security/data-loss/02-small-exports.md) | 소량 반출이 반복되면 수신처별로 서로 다른 자료가 몇 건 나갔는지 세어 보세요. | For repeated small transfers, count distinct records delivered to each recipient. |
| [한](../../src/content/docs/security/data-loss/03-changed-file.md) · [영](../../src/content/docs/en/security/data-loss/03-changed-file.md) | 파일 이름만 같다면 발송을 보류하고 대기 중인 사본과 승인한 버전을 대조하세요. | A matching filename alone is insufficient. Hold the send until you verify the queued copy against the approved version. |
| [한](../../src/content/docs/security/data-loss/04-receipt-evidence.md) · [영](../../src/content/docs/en/security/data-loss/04-receipt-evidence.md) | 외부 저장 사실은 해당 전송과 일치하는 수신처 기록을 확인한 뒤 보고하세요. | Confirm external storage only when a destination record matches the transfer. |
| [한](../../src/content/docs/security/data-loss/05-handover.md) · [영](../../src/content/docs/en/security/data-loss/05-handover.md) | 퇴직 예정자만 조사하면 같은 자료를 개인 주소로 보낸 재직자를 놓칠 수 있습니다. | Reviewing only departing employees can miss the same transfer by someone who is staying. |
| [한](../../src/content/docs/security/data-loss/06-existing-copies.md) · [영](../../src/content/docs/en/security/data-loss/06-existing-copies.md) | 공유 링크를 닫은 뒤에는 내려받은 사본이 어디까지 전달됐는지 확인하세요. | After closing a shared link, trace copies that recipients already downloaded. |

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
