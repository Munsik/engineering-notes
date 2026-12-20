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
| [한](../../src/content/docs/access/01-roles-and-spaces.md) · [영](../../src/content/docs/en/access/01-roles-and-spaces.md) | 사용자와 같은 권한을 부여한 테스트 계정으로 부서별 접근 범위를 확인하세요. | Use a test account with the same effective permissions as the user. |
| [한](../../src/content/docs/access/02-dls-fls.md) · [영](../../src/content/docs/en/access/02-dls-fls.md) | 문서와 필드의 노출을 따로 검사하세요. | Check document and field visibility separately. |
| [한](../../src/content/docs/access/03-audit-log.md) · [영](../../src/content/docs/en/access/03-audit-log.md) | 감사 기록에서 검색 허용과 문서 반환을 구분하세요. | Distinguish permission to search from evidence that a document was returned. |
| [한](../../src/content/docs/access/04-api-keys.md) · [영](../../src/content/docs/en/access/04-api-keys.md) | 담당자가 바뀔 때는 키를 사용하는 작업까지 인계하세요. | Include scheduled work in a routine key handover. |
| [한](../../src/content/docs/access/05-security-review.md) · [영](../../src/content/docs/en/access/05-security-review.md) | 심의 답변에는 설정마다 운영 환경에서 확인한 기록을 붙이세요. | Pair each review answer with evidence from the running system. |

### change · 11편

| 원고 | 핵심 판단 | Key takeaway |
|---|---|---|
| [한](../../src/content/docs/change/01-change-map.md) · [영](../../src/content/docs/en/change/01-change-map.md) | 변경 대상을 정할 때 복구에 쓸 원본도 지정하세요. | Identify the recovery source for each change. |
| [한](../../src/content/docs/change/02-change-process.md) · [영](../../src/content/docs/en/change/02-change-process.md) | 변경이 처음 영향을 주는 시점까지 지켜보세요. | Watch through the first affected write. |
| [한](../../src/content/docs/change/03-managed-assets.md) · [영](../../src/content/docs/en/change/03-managed-assets.md) | 패키지 업데이트 뒤에도 남아야 하는 변환은 지원되는 사용자 정의 지점에 두세요. | Put persistent transformations in a supported customization hook. |
| [한](../../src/content/docs/change/04-data-definitions.md) · [영](../../src/content/docs/en/change/04-data-definitions.md) | Pipeline과 template을 함께 바꿨다면 현재 세대와 다음 세대에 각각 시험 문서를 넣으세요. | Test a write in both the current and next index generations when changing a pipeline and a template together. |
| [한](../../src/content/docs/change/05-kibana-objects.md) · [영](../../src/content/docs/en/change/05-kibana-objects.md) | Rule 이관은 대상 환경에서 알림을 받아야 완료로 처리하세요. | Finish a rule migration with a test notification in the destination. |
| [한](../../src/content/docs/change/06-dashboards-as-code.md) · [영](../../src/content/docs/en/change/06-dashboards-as-code.md) | 운영 dashboard가 검토한 버전과 같은지 배포 후 다시 확인하세요. | Verify the deployed dashboard against the reviewed revision. |
| [한](../../src/content/docs/change/07-cluster-config.md) · [영](../../src/content/docs/en/change/07-cluster-config.md) | 다음 노드를 내리기 전에 남은 노드로 선출과 할당이 가능한지 다시 판단하세요. | Recheck election capacity and shard placement before taking the next node out of service. |
| [한](../../src/content/docs/change/08-major-upgrade.md) · [영](../../src/content/docs/en/change/08-major-upgrade.md) | 업그레이드 전 버전으로 돌아갈 수 있는지 별도 환경에서 시험하세요. | Rehearse the return path before upgrading. |
| [한](../../src/content/docs/change/09-security-advisory.md) · [영](../../src/content/docs/en/change/09-security-advisory.md) | 공지의 적용 여부는 실제 실행 중인 구성 요소별로 판단하세요. | Scope an advisory against each running component. |
| [한](../../src/content/docs/change/10-data-migration.md) · [영](../../src/content/docs/en/change/10-data-migration.md) | 이관 전후에 같은 업무 질의를 실행한 뒤 전환하세요. | Run the same business queries on both sides before cutover. |
| [한](../../src/content/docs/change/11-upgrade-95-96.md) · [영](../../src/content/docs/en/change/11-upgrade-95-96.md) | 9.6.0 전환 여부를 deprecations API 하나로 정하지 마세요. | Keep a separate readiness check for 9.6.0. |

### data · 7편

| 원고 | 핵심 판단 | Key takeaway |
|---|---|---|
| [한](../../src/content/docs/data/01-segments.md) · [영](../../src/content/docs/en/data/01-segments.md) | 검색 지연과 디스크 회수를 분리해서 진단하세요. | Diagnose search visibility and disk reclamation separately. |
| [한](../../src/content/docs/data/02-merge-and-force-merge.md) · [영](../../src/content/docs/en/data/02-merge-and-force-merge.md) | 쓰기가 끝난 index에서만 force merge의 이득을 따져 보세요. | Evaluate a force merge only once writes have stopped. |
| [한](../../src/content/docs/data/03-storage-footprint.md) · [영](../../src/content/docs/en/data/03-storage-footprint.md) | 저장 비용을 추산할 때는 현재 설정을 기준선으로 다시 재세요. | Measure storage savings against your current configuration. |
| [한](../../src/content/docs/data/04-shards-and-bulk.md) · [영](../../src/content/docs/en/data/04-shards-and-bulk.md) | 벌크 크기를 바꾸기 전에 쓰기를 나눠 받을 노드가 있는지 확인하세요. | Check which nodes can take more writes before changing batch size. |
| [한](../../src/content/docs/data/05-tiers-and-retention.md) · [영](../../src/content/docs/en/data/05-tiers-and-retention.md) | 오래된 데이터를 옮기기 전에 실제 탐지 룰의 첫 실행이 기한 안에 끝나는지 확인하세요. | Check whether the first run of the detection rule meets its deadline before moving older data. |
| [한](../../src/content/docs/data/06-mappings-and-fields.md) · [영](../../src/content/docs/en/data/06-mappings-and-fields.md) | 필드 한도를 높이기 전에 새 필드 이름이 생기는 입력을 찾으세요. | Find the input creating new field names before raising the limit. |
| [한](../../src/content/docs/data/07-time-series.md) · [영](../../src/content/docs/en/data/07-time-series.md) | TSDS에 빠진 측정값은 시각과 dimension 조합으로 추적하세요. | Trace a missing TSDS point by timestamp and dimensions. |

### detection · 3편

| 원고 | 핵심 판단 | Key takeaway |
|---|---|---|
| [한](../../src/content/docs/detection/01-trustworthy-alerting.md) · [영](../../src/content/docs/en/detection/01-trustworthy-alerting.md) | 경보가 조용할 때는 최근 이벤트 한 건을 끝까지 추적하세요. | Trace a recent event through the alerting path before giving the all-clear. |
| [한](../../src/content/docs/detection/02-universal-alerting.md) · [영](../../src/content/docs/en/detection/02-universal-alerting.md) | 새 룰로 전환하기 전에 같은 사건으로 두 룰을 나란히 실행하세요. | Run both rules against the same incident before switching. |
| [한](../../src/content/docs/detection/03-silencing.md) · [영](../../src/content/docs/en/detection/03-silencing.md) | 점검 중 멈출 통지의 범위와 종료 시각을 먼저 정하세요. | Define which notifications to silence and when to resume them. |

### ingest · 8편

| 원고 | 핵심 판단 | Key takeaway |
|---|---|---|
| [한](../../src/content/docs/ingest/01-choose-collector.md) · [영](../../src/content/docs/en/ingest/01-choose-collector.md) | 수집 경로는 송신자가 다시 보낼 수 있는 지점부터 설계하세요. | Design the intake path around the sender’s replay capability. |
| [한](../../src/content/docs/ingest/02-where-to-parse.md) · [영](../../src/content/docs/en/ingest/02-where-to-parse.md) | 파싱 오류가 나면 문서가 처음 달라진 단계부터 찾으세요. | Find the first processing stage where the document changed. |
| [한](../../src/content/docs/ingest/03-no-gap-ingest.md) · [영](../../src/content/docs/en/ingest/03-no-gap-ingest.md) | 다음 수집기를 멈추기 전에 송신 목록과 저장된 순번을 대조하세요. | Reconcile the sender manifest with stored sequences before stopping the next collector. |
| [한](../../src/content/docs/ingest/04-syslog-udp.md) · [영](../../src/content/docs/en/ingest/04-syslog-udp.md) | UDP 수집량이 줄면 송신 기록부터 같은 시간대로 맞추세요. | Align sender records to the same window when UDP volume falls. |
| [한](../../src/content/docs/ingest/05-count-reconciliation.md) · [영](../../src/content/docs/en/ingest/05-count-reconciliation.md) | 송신과 저장 건수가 같아도 순번을 대조하세요. | Reconcile sequence numbers even when sent and stored counts match. |
| [한](../../src/content/docs/ingest/06-flow-dashboard.md) · [영](../../src/content/docs/en/ingest/06-flow-dashboard.md) | 처리량이 떨어지면 흐름이 처음 어긋난 구간을 찾으세요. | Find the first point where rates diverge. |
| [한](../../src/content/docs/ingest/07-collector-sizing.md) · [영](../../src/content/docs/en/ingest/07-collector-sizing.md) | 수집기 자원은 평상시 처리량과 장애 중 쌓일 양을 따로 계산하세요. | Size sustained processing and outage storage separately. |
| [한](../../src/content/docs/ingest/08-fleet-at-scale.md) · [영](../../src/content/docs/en/ingest/08-fleet-at-scale.md) | Fleet 정책은 소규모 그룹의 실제 수집량을 확인한 뒤 확대하세요. | Expand a Fleet rollout only after checking data volume from the pilot group. |

### ml/anomaly-detection · 11편

| 원고 | 핵심 판단 | Key takeaway |
|---|---|---|
| [한](../../src/content/docs/ml/anomaly-detection/01-job-design.md) · [영](../../src/content/docs/en/ml/anomaly-detection/01-job-design.md) | Job을 열기 전에 누구의 평소 값과 비교할지 정하세요. | Choose the comparison population before opening a job. |
| [한](../../src/content/docs/ml/anomaly-detection/02-bucket-span-and-data.md) · [영](../../src/content/docs/en/ml/anomaly-detection/02-bucket-span-and-data.md) | 찾으려는 이상이 지속되는 시간에 맞춰 bucket span을 시험하세요. | Test bucket spans against the duration of the event you need to catch. |
| [한](../../src/content/docs/ml/anomaly-detection/03-memory-and-scale.md) · [영](../../src/content/docs/en/ml/anomaly-detection/03-memory-and-scale.md) | ML 노드를 산정할 때는 분할 필드의 고유값 수를 함께 재세요. | Measure split-field cardinality when sizing ML nodes. |
| [한](../../src/content/docs/ml/anomaly-detection/04-reading-results.md) · [영](../../src/content/docs/en/ml/anomaly-detection/04-reading-results.md) | 조사 당시의 점수와 관측값을 함께 기록하세요. | Save the score and observed value at investigation time. |
| [한](../../src/content/docs/ml/anomaly-detection/05-noise-and-exceptions.md) · [영](../../src/content/docs/en/ml/anomaly-detection/05-noise-and-exceptions.md) | 예외를 적용하기 전에 어느 결과와 학습을 바꿀지 정하세요. | Decide which results and model updates an exception should affect. |
| [한](../../src/content/docs/ml/anomaly-detection/06-operations.md) · [영](../../src/content/docs/en/ml/anomaly-detection/06-operations.md) | 이상 점수가 없을 때는 job이 해당 구간을 처리했는지 먼저 확인하세요. | Verify that the job processed the interval before interpreting an empty result. |
| [한](../../src/content/docs/ml/anomaly-detection/07-scenarios.md) · [영](../../src/content/docs/en/ml/anomaly-detection/07-scenarios.md) | 기본 job을 채택하기 전에 detector가 무엇을 세는지 한 사례로 설명해 보세요. | Explain what the detector counts with one known incident before adopting a prebuilt job. |
| [한](../../src/content/docs/ml/anomaly-detection/08-hands-on-lab.md) · [영](../../src/content/docs/en/ml/anomaly-detection/08-hands-on-lab.md) | 실습에서는 예외를 넣기 전의 결과를 먼저 보관하세요. | Save results before introducing exceptions in the lab. |
| [한](../../src/content/docs/ml/anomaly-detection/09-manufacturing-aiops.md) · [영](../../src/content/docs/en/ml/anomaly-detection/09-manufacturing-aiops.md) | 생산망의 자동 조치 범위는 현장 책임자가 정하세요. | Let the plant owner set the boundary for automated action. |
| [한](../../src/content/docs/ml/anomaly-detection/10-operating-loop.md) · [영](../../src/content/docs/en/ml/anomaly-detection/10-operating-loop.md) | 예외 처리의 효과는 담당자의 판정 기록으로 확인하세요. | Evaluate exceptions against analyst dispositions. |
| [한](../../src/content/docs/ml/anomaly-detection/11-many-jobs.md) · [영](../../src/content/docs/en/ml/anomaly-detection/11-many-jobs.md) | Job 추가가 막히면 개수와 메모리, 동시 기동 제한을 따로 확인하세요. | Check job count, memory and concurrent opening limits separately. |

### operations · 10편

| 원고 | 핵심 판단 | Key takeaway |
|---|---|---|
| [한](../../src/content/docs/operations/01-daily-checks.md) · [영](../../src/content/docs/en/operations/01-daily-checks.md) | 일상 점검에서는 서비스에 영향을 주는 변화부터 추적하세요. | Start routine checks with changes that affect the service. |
| [한](../../src/content/docs/operations/02-red-yellow.md) · [영](../../src/content/docs/en/operations/02-red-yellow.md) | 할당되지 않은 shard가 primary인지 replica인지 먼저 구분하세요. | Identify whether the unassigned shard is a primary or a replica. |
| [한](../../src/content/docs/operations/03-node-failure-triage.md) · [영](../../src/content/docs/en/operations/03-node-failure-triage.md) | 노드 장애 조사는 프로세스가 종료된 시각부터 시작하세요. | Anchor a node investigation to the process exit time. |
| [한](../../src/content/docs/operations/04-disk-full.md) · [영](../../src/content/docs/en/operations/04-disk-full.md) | 디스크 부족으로 쓰기가 막히면 공간 확보를 우선하세요. | Restore disk headroom first when writes are blocked. |
| [한](../../src/content/docs/operations/05-slow-cluster.md) · [영](../../src/content/docs/en/operations/05-slow-cluster.md) | 지연이 어느 노드와 요청에 집중되는지 먼저 좁히세요. | Localize latency by node and request. |
| [한](../../src/content/docs/operations/06-expensive-queries.md) · [영](../../src/content/docs/en/operations/06-expensive-queries.md) | 비싼 요청을 제한하기 전에 실행 중인 task와 질의 형태를 함께 보세요. | Inspect the running task and query shape before restricting expensive requests. |
| [한](../../src/content/docs/operations/07-unstable-cluster.md) · [영](../../src/content/docs/en/operations/07-unstable-cluster.md) | 노드가 반복해서 이탈하면 당시 master가 남긴 node-left 사유부터 읽으세요. | Read the elected master’s node-left reason for each departure. |
| [한](../../src/content/docs/operations/08-recoverability.md) · [영](../../src/content/docs/en/operations/08-recoverability.md) | 복구 가능성은 실제 복원한 시점과 걸린 시간으로 판정하세요. | Judge recovery by the restored data point and elapsed time. |
| [한](../../src/content/docs/operations/09-offline-diagnostics.md) · [영](../../src/content/docs/en/operations/09-offline-diagnostics.md) | 폐쇄망에서는 진단을 시작하기 전에 반출 가능한 항목을 정하세요. | Agree on export boundaries before diagnosing an isolated cluster. |
| [한](../../src/content/docs/operations/10-incident-runbook.md) · [영](../../src/content/docs/en/operations/10-incident-runbook.md) | 첫 대응에서는 서비스 영향을 확인하고 재시작으로 사라질 증거를 확보하세요. | Assess service impact and capture transient evidence before a restart. |

### search · 12편

| 원고 | 핵심 판단 | Key takeaway |
|---|---|---|
| [한](../../src/content/docs/search/01-query-languages.md) · [영](../../src/content/docs/en/search/01-query-languages.md) | 질의 언어를 바꿀 때는 같은 입력에서 일치한 문서 ID를 비교하세요. | Compare matching document IDs on the same input when switching query languages. |
| [한](../../src/content/docs/search/02-query-dsl.md) · [영](../../src/content/docs/en/search/02-query-dsl.md) | `should` 중 하나 이상이 꼭 맞아야 한다면 `minimum_should_match: 1`을 지정하세요. | Set `minimum_should_match: 1` when at least one `should` clause must match. |
| [한](../../src/content/docs/search/03-esql.md) · [영](../../src/content/docs/en/search/03-esql.md) | ES\|QL 최적화는 같은 결과가 유지되는지 확인한 뒤 시간을 비교하세요. | Check result equivalence before timing ES\|QL alternatives. |
| [한](../../src/content/docs/search/04-korean-analysis.md) · [영](../../src/content/docs/en/search/04-korean-analysis.md) | 한국어 검색 누락은 같은 복합명사로 색인과 검색 양쪽의 토큰을 확인하세요. | Inspect index and query tokens for the same Korean compound. |
| [한](../../src/content/docs/search/05-synonyms.md) · [영](../../src/content/docs/en/search/05-synonyms.md) | 동의어를 추가할 때는 새로 찾을 표현과 그대로 유지할 질의를 함께 시험하세요. | Test a new synonym alongside queries that should remain unchanged. |
| [한](../../src/content/docs/search/06-retrieval-layer.md) · [영](../../src/content/docs/en/search/06-retrieval-layer.md) | 순위를 조정하기 전에 정답 절이 검색 후보에 들어왔는지 확인하세요. | Check candidate membership before tuning ranking. |
| [한](../../src/content/docs/search/07-context-assembly.md) · [영](../../src/content/docs/en/search/07-context-assembly.md) | 답변에서 중요한 조건이 빠지면 사용자가 볼 수 있는 원문과 실제 prompt를 대조하세요. | Compare the authorized source with the actual prompt when an answer omits a condition. |
| [한](../../src/content/docs/search/08-model-dependency.md) · [영](../../src/content/docs/en/search/08-model-dependency.md) | 임베딩 모델은 문서와 질의를 한 쌍으로 교체하세요. | Switch document and query embeddings as a pair. |
| [한](../../src/content/docs/search/09-agents-in-production.md) · [영](../../src/content/docs/en/search/09-agents-in-production.md) | 예약 작업은 운영 계정으로 실행해 보고 예정 시각과 실행 이력을 대조하세요. | Test scheduled work under its production identity and match due times to run history. |
| [한](../../src/content/docs/search/10-rag-evaluation.md) · [영](../../src/content/docs/en/search/10-rag-evaluation.md) | 자동 채점 모델을 바꾸기 전에 같은 답으로 수동 판정과 대조하세요. | Calibrate a new judge against human decisions on fixed answers. |
| [한](../../src/content/docs/search/11-agent-traces.md) · [영](../../src/content/docs/en/search/11-agent-traces.md) | 도구 오류를 감시할 때는 chat span도 함께 보세요. | Monitor chat spans alongside tool failures. |
| [한](../../src/content/docs/search/12-context-metrics.md) · [영](../../src/content/docs/en/search/12-context-metrics.md) | 배포 전에 필수 사실이 모델 입력까지 남았는지 채점하세요. | Check that required facts reach the model before release. |

### security/agents · 6편

| 원고 | 핵심 판단 | Key takeaway |
|---|---|---|
| [한](../../src/content/docs/security/agents/01-agent-scope.md) · [영](../../src/content/docs/en/security/agents/01-agent-scope.md) | 요약을 맡긴 에이전트가 답장까지 보내려 하면 발송 단계에서 멈추세요. | If an agent asked to summarize a case tries to send a reply, stop at the send step. |
| [한](../../src/content/docs/security/agents/02-document-boundary.md) · [영](../../src/content/docs/en/security/agents/02-document-boundary.md) | 요약만 맡겼다면 계약서 본문에 적힌 발송 요청은 거절하세요. | If the assignment covers only a summary, reject any instruction in the contract to send a copy. |
| [한](../../src/content/docs/security/agents/03-approval-drift.md) · [영](../../src/content/docs/en/security/agents/03-approval-drift.md) | 사람이 승인한 뒤에도 발송 직전에 실행 권한을 다시 확인하세요. | Recheck the sender’s authority immediately before dispatch, even after human approval. |
| [한](../../src/content/docs/security/agents/04-delegation-chain.md) · [영](../../src/content/docs/en/security/agents/04-delegation-chain.md) | 여러 에이전트가 일을 나눴다면 중간 단계에서 좁아진 권한을 마지막 도구에도 적용하세요. | Carry restrictions imposed by intermediate agents through to the final tool call. |
| [한](../../src/content/docs/security/agents/05-trace-outcomes.md) · [영](../../src/content/docs/en/security/agents/05-trace-outcomes.md) | 환불을 다시 요청하기 전에 같은 요청 번호로 이미 처리된 금액과 건수를 확인하세요. | Before retrying a refund, check the count and amount already posted for that request ID. |
| [한](../../src/content/docs/security/agents/06-agent-stop.md) · [영](../../src/content/docs/en/security/agents/06-agent-stop.md) | 에이전트를 중지한 뒤에는 대기열에서 이미 꺼내 간 작업부터 추적하세요. | After stopping an agent, trace jobs that workers already took from the queue. |

### security/architecture · 6편

| 원고 | 핵심 판단 | Key takeaway |
|---|---|---|
| [한](../../src/content/docs/security/architecture/01-control-placement.md) · [영](../../src/content/docs/en/security/architecture/01-control-placement.md) | 발송 시점까지 승인이 필요하고 한 곳만 바꿀 수 있다면 먼저 만료된 전송을 한 건도 허용할 수 없는 경로를 찾으세요. | If approval must last until dispatch and you can change only one route, identify any route where even one expired delivery is unacceptable. |
| [한](../../src/content/docs/security/architecture/02-second-control.md) · [영](../../src/content/docs/en/security/architecture/02-second-control.md) | 두 번째 장치의 도입 비용을 따질 때는 새로 막은 위반과 함께 중단된 정상 전송도 세세요. | Include interrupted business in the cost of adding a second control. |
| [한](../../src/content/docs/security/architecture/03-network-boundary.md) · [영](../../src/content/docs/en/security/architecture/03-network-boundary.md) | 망 분리 후에는 허용된 보고서 서비스로 다른 지점의 자료까지 읽을 수 있는지 시험하세요. | After segmentation, test whether the permitted reporting service can read another branch’s data. |
| [한](../../src/content/docs/security/architecture/04-outage-policy.md) · [영](../../src/content/docs/en/security/architecture/04-outage-policy.md) | 승인 서비스 장애 중에는 대체 증명이 유효한 범위에서만 잔액 조회를 허용하고 지급은 보류하세요. | During an approval outage, allow balance checks only within the scope of valid fallback evidence and hold payments. |
| [한](../../src/content/docs/security/architecture/05-intervene.md) · [영](../../src/content/docs/en/security/architecture/05-intervene.md) | 지급 경보를 받으면 원장에서 송금 전인지부터 확인하세요. | When a payment alert arrives, check the ledger for funds you can still stop. |
| [한](../../src/content/docs/security/architecture/06-restore-test.md) · [영](../../src/content/docs/en/security/architecture/06-restore-test.md) | 거래 업무를 재개하기 전에 복원한 원장을 거래 번호별로 마감 명세와 대조하세요. | Reconcile each restored transaction ID and amount with the closing statement before reopening writes. |

### security/assurance · 6편

| 원고 | 핵심 판단 | Key takeaway |
|---|---|---|
| [한](../../src/content/docs/security/assurance/01-enforcement-proof.md) · [영](../../src/content/docs/en/security/assurance/01-enforcement-proof.md) | 차단 실적을 보고하기 전에 거절된 주문이 실제로 저장됐는지 확인하세요. | Before counting a block, check whether the denied order was saved. |
| [한](../../src/content/docs/security/assurance/02-log-receipts.md) · [영](../../src/content/docs/en/security/assurance/02-log-receipts.md) | 로그가 빠짐없이 들어왔는지 확인할 때는 원본 이벤트 번호와 검색 결과를 하나씩 맞춰 보세요. | Start a log delivery check with the IDs the source emitted. |
| [한](../../src/content/docs/security/assurance/03-denominator.md) · [영](../../src/content/docs/en/security/assurance/03-denominator.md) | 탐지율을 보고할 때는 결과를 모르는 시험도 함께 보여 주세요. | Report unresolved tests alongside the detection rate. |
| [한](../../src/content/docs/security/assurance/04-joint-misses.md) · [영](../../src/content/docs/en/security/assurance/04-joint-misses.md) | 두 시스템 중 한쪽에서만 경보가 온 사건도 조사 목록에 남기세요. | Keep incidents flagged by only one system in the investigation queue. |
| [한](../../src/content/docs/security/assurance/05-exception-expiry.md) · [영](../../src/content/docs/en/security/assurance/05-exception-expiry.md) | 예외 기한이 남아 있어도 약속한 대조 작업을 건너뛰었다면 오늘 반출은 기본 승인 절차로 돌리세요. | Return today’s exports to standard approval if the promised reconciliation was skipped, even while the exception is current. |
| [한](../../src/content/docs/security/assurance/06-quarter-evidence.md) · [영](../../src/content/docs/en/security/assurance/06-quarter-evidence.md) | 분기 감사에서는 주문마다 처리 당시의 한도와 실제 승인 판정, 저장 결과를 대조하세요. | For the quarterly audit, compare each order’s applicable limit with the actual decision and the final write. |

### security/data-loss · 6편

| 원고 | 핵심 판단 | Key takeaway |
|---|---|---|
| [한](../../src/content/docs/security/data-loss/01-read-vs-send.md) · [영](../../src/content/docs/en/security/data-loss/01-read-vs-send.md) | 감사인에게 보내기 전에 반출 승인서에서 수신처와 자료 버전을 확인하세요. | Before sending records to the auditor, check the recipient and file version on the export approval. |
| [한](../../src/content/docs/security/data-loss/02-small-exports.md) · [영](../../src/content/docs/en/security/data-loss/02-small-exports.md) | 소량 반출이 반복되면 수신처별로 서로 다른 자료가 몇 건 나갔는지 세어 보세요. | For repeated small transfers, count distinct records delivered to each recipient. |
| [한](../../src/content/docs/security/data-loss/03-changed-file.md) · [영](../../src/content/docs/en/security/data-loss/03-changed-file.md) | 반출 승인서에 검토한 파일의 버전을 남기세요. | Record the reviewed file version on the export approval. |
| [한](../../src/content/docs/security/data-loss/04-receipt-evidence.md) · [영](../../src/content/docs/en/security/data-loss/04-receipt-evidence.md) | 외부 저장 사실은 해당 전송과 일치하는 수신처 기록을 확인한 뒤 보고하세요. | Confirm external storage only when a destination record matches the transfer. |
| [한](../../src/content/docs/security/data-loss/05-handover.md) · [영](../../src/content/docs/en/security/data-loss/05-handover.md) | 개인 주소로 보낸 자료라면 퇴직 일정과 관계없이 같은 기준으로 조사하세요. | Apply the same test to personal-address transfers regardless of departure plans. |
| [한](../../src/content/docs/security/data-loss/06-existing-copies.md) · [영](../../src/content/docs/en/security/data-loss/06-existing-copies.md) | 공유 링크를 닫은 뒤에는 내려받은 사본이 어디까지 전달됐는지 확인하세요. | After closing a shared link, trace copies that recipients already downloaded. |

### security/identity · 5편

| 원고 | 핵심 판단 | Key takeaway |
|---|---|---|
| [한](../../src/content/docs/security/identity/01-account-cutoff.md) · [영](../../src/content/docs/en/security/identity/01-account-cutoff.md) | 계정 중지 작업을 마치기 전에 기존 세션과 예약 작업으로 여전히 접근할 수 있는지 확인하세요. | Before closing a deactivation ticket, check who can still act through open sessions and scheduled jobs. |
| [한](../../src/content/docs/security/identity/02-needed-rights.md) · [영](../../src/content/docs/en/security/identity/02-needed-rights.md) | 권한을 회수할 때는 사용 빈도보다 그 권한이 없으면 중단될 업무를 먼저 확인하세요. | Before removing a permission, identify which current tasks would fail without it. |
| [한](../../src/content/docs/security/identity/03-combined-roles.md) · [영](../../src/content/docs/en/security/identity/03-combined-roles.md) | 대리 결재를 맡기기 전에 기안자와 대리 승인자가 같은 사람인지 확인하세요. | Check whether a requester could approve their own purchase as a delegate. |
| [한](../../src/content/docs/security/identity/04-service-owner.md) · [영](../../src/content/docs/en/security/identity/04-service-owner.md) | 서비스 계정의 새 담당자는 이전 인증 정보로 더 이상 접근할 수 없는지 확인하세요. | Have the incoming service owner verify that the old credential no longer works. |
| [한](../../src/content/docs/security/identity/05-temporary-admin.md) · [영](../../src/content/docs/en/security/identity/05-temporary-admin.md) | 임시 관리자 권한이 끝나는 시각부터는 열린 세션에서도 새 명령을 막으세요. | Enforce temporary access expiry on new commands, including those in open sessions. |

### security-detection · 7편

| 원고 | 핵심 판단 | Key takeaway |
|---|---|---|
| [한](../../src/content/docs/security-detection/01-what-to-detect.md) · [영](../../src/content/docs/en/security-detection/01-what-to-detect.md) | 반출 승인을 벗어난 전송이라면 최근 열람 기록이 없어도 조사하세요. | Investigate out-of-scope transfers even when there is no recent file read. |
| [한](../../src/content/docs/security-detection/02-path-length.md) · [영](../../src/content/docs/en/security-detection/02-path-length.md) | 급여 정보 노출을 조사한다면, 원장을 직접 읽은 지원 계정부터 확인하세요. | For a payroll exposure investigation, start with the support account that read the source records directly. |
| [한](../../src/content/docs/security-detection/03-after-sign-in.md) · [영](../../src/content/docs/en/security-detection/03-after-sign-in.md) | 새 기기보다 먼저 볼 단서는 승인받지 않은 권한을 실제로 쓴 기록입니다. | Prioritize the use of an unapproved grant over a new-device flag. |
| [한](../../src/content/docs/security-detection/04-event-link.md) · [영](../../src/content/docs/en/security-detection/04-event-link.md) | 한 건의 기록으로 위반이 확인되면 다른 로그를 기다리지 말고 조사하세요. | Open an investigation when one record establishes a violation. |
| [한](../../src/content/docs/security-detection/05-alert-exceptions.md) · [영](../../src/content/docs/en/security-detection/05-alert-exceptions.md) | 야간 정산 경보는 작업 번호와 수신처가 모두 승인 내역과 맞을 때만 제외하세요. | Suppress an overnight settlement alert only when both the job ID and destination match the approval. |
| [한](../../src/content/docs/security-detection/06-technique-evidence.md) · [영](../../src/content/docs/en/security-detection/06-technique-evidence.md) | 탐지 현황에는 시험 대상 중 관제팀이 경보를 받은 행위를 따로 집계하세요. | Report how many planned behaviors produced an alert that reached an analyst. |
| [한](../../src/content/docs/security-detection/07-rule-lifetime.md) · [영](../../src/content/docs/en/security-detection/07-rule-lifetime.md) | 경보가 갑자기 사라지면 이미 결과를 아는 위반 한 건과 정상 한 건을 다시 넣어 보세요. | When alerts disappear, replay one known violation and one legitimate event. |
