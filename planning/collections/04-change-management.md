# 4. 바꿀 때 (변경 관리)

한 번 하면 몇 년간 다시 하지 않는 일이 많아 조직 안에 경험이 잘 쌓이지 않습니다.
2026-11-28에 범위를 넓혔습니다. 처음 계획한 3편(업그레이드, 보안 공지, 이관)에 managed 자산, 데이터 정의 변경, Kibana 객체와 설정, dashboard CI/CD, 클러스터 구성 변경, 변경 절차를 더해 10편으로 발행했습니다.

- 폴더: `src/content/docs/change/`
- labs: `labs/change/`
- 초판은 Elasticsearch, Kibana 9.5.x 기준이다. 4-1은 2026년 12월 21일에 자체 관리형 9.6.0으로 [재심](../reviews/evidence-103/definition-drift-review.md)했다. 다른 글은 각 본문의 버전과 검토표를 따른다.

## 구조

변경 대상을 네 층(플랫폼, 클러스터 구성, 데이터 정의, Kibana 객체와 설정)으로 나누고, Elastic이 설치하고 갱신하는 managed 자산을 별도 축으로 둡니다.

| 번호 | 파일 | 답하는 질문 |
| --- | --- | --- |
| 4-1 | `01-change-map.md` | 무엇이 바뀌고 원본은 어디인가. 되돌릴 수 있는 것과 없는 것. 도구 선택, drift, audit, CI 계정 |
| 4-2 | `02-change-process.md` | 변경 하나를 어떤 순서로 하고 언제 되돌리나 |
| 4-3 | `03-managed-assets.md` | 업그레이드 뒤 직접 고친 template, pipeline, ILM, dashboard, prebuilt rule이 왜 사라지고 어디에 고쳐야 하나 |
| 4-4 | `04-data-definitions.md` | 데이터 정의 변경은 언제 반영되고 무엇이 깨지나 |
| 4-5 | `05-kibana-objects.md` | Kibana 객체를 어떻게 코드로 두고 옮기나. rule과 API key, encryption key |
| 4-6 | `06-dashboards-as-code.md` | dashboard를 Git과 CI/CD로 어떻게 배포하나 |
| 4-7 | `07-cluster-config.md` | 노드, 인증서, 라이선스, JDK, plugin, settings, 보안 구성, 저장소를 바꿀 때 |
| 4-8 | `08-major-upgrade.md` | 되돌릴 수 없는 업그레이드의 롤백 대안과 절차 |
| 4-9 | `09-security-advisory.md` | 보안 공지의 해당 여부 판단과 버전 선택, 보고 |
| 4-10 | `10-data-migration.md` | 다른 플랫폼, 구버전 데이터를 옮기고 검증하는 방법 |
| 4-11 | `11-upgrade-95-96.md` | 경고가 없어도 첫 세대 교체·재배포·벡터 조회에서 무엇이 실패하면 전환을 미루나 |

## 근거

4-11은 기존 글을 뒤늦게 목록에 연결했다. [재심](../reviews/evidence-103/batch-upgrade96-review.md)에서 입력 필드와 처리 결과, 권한 부족으로 중단된 점검과 대상 부재를 구분한다.

4-10의 [개정 검토](../reviews/evidence-103/batch-move-review.md)는 거래 원장과 이관 후 조회를 대조한다. 시간 범위와 일별 집계 기준을 함께 맞추고 재시도의 충돌 목록을 남긴다. 이전 Hosted의 개별 응답과 실제 OpenSearch 조합은 확인이 필요하다.

2026-12-23 개정. 전환 담당자가 같은 기간을 재복사하면 삭제도 반영되는가? 결과에서 사라진 거래는 지워도 되는가? 대상에만 남은 취소와 달리 원본의 삭제와 날짜 정정을 [두 조건](../../labs/editorial-103/bulk-and-deletes/README.ko.md)으로 나눴다. 거래별 최종 상태와 날짜, 변경 위치, 대상 조치와 재대조 결과를 남기고 차이가 남으면 전환을 보류한다. 동시 쓰기 중의 복구 시간과 실제 OpenSearch 조합은 확인 필요.

2026-12-22. 이관 담당자는 과거 자료를 다시 읽을 때 대상에만 있는 취소가 살아남는지, rollover 뒤 이미 복사한 ID를 다시 쓰면 어떻게 되는지 확인한다. [재시도 실험](../../labs/editorial-103/retries-and-revisions/README.ko.md)처럼 같은 거래의 원장 상태와 검색된 인덱스별 사본 수를 전환 기록에 남긴다.

4-8의 [개정 검토](../reviews/evidence-103/batch-upgrade-review.md)에서는 복원 이후에도 빠질 수 있는 쓰기를 다룬다. 변경 책임자가 샤드 복사 전부터 재생 가능한 범위, 주문별 최신 상태와 업무 조회 결과를 남긴다. 호환성 확인과 실제 업무 복구는 따로 검증한다.

2026-12-23 개정. 변경 책임자는 복구 클러스터에도 저장소 쓰기 권한이 필요한가? 주문 ID가 같아도 읽기를 보류할 때는 언제인가? 삭제 여부를 확인한 뒤에는 같은 ID의 순번과 상태를 원장에 대조한다. [두 사본의 재생 순서](../../labs/editorial-103/recovery-and-arrays/README.ko.md)와 최종 상태를 복구표에 남긴다. 과거 Hosted 요청 원본과 실제 전환 뒤의 쓰기 복구는 확인 필요.

2026-12-22 개정. 변경 관리 08에서는 같은 버전으로 복원해도 주문 수만으로 누락을 가릴 수 없음을 확인한다. 전환 담당자는 복구 환경의 기능별 구독과 권한을 먼저 확인하고 마감 원장의 삭제와 추가가 모두 반영된 근거를 남긴다.

- 공식 문서와 API reference: 각 글의 참고 문서
- 소스 코드: built-in template 구성과 덮어쓰기 조건(`x-pack/plugin/core/template-resources`, `IndexTemplateRegistry.java`), REST API spec의 stability와 visibility(`_ingest/_simulate` experimental, node shutdown API private)
- Terraform provider 리소스 목록: `elastic/terraform-provider-elasticstack`의 `docs/resources`
- 사내 자료에서 얻은 현장 사례는 업종 수준으로만 썼고, 사실 문장은 공개 출처로 다시 확인한 것만 남김. 발표 전 기능과 내부 계획은 넣지 않음

## 남은 작업

- [x] 화면 캡처 17장 반영
- [x] [9.5.5 실행 요약](../../labs/change/README.md)에 완료한 요청과 생략한 작업을 구분했다. 4-1의 6건은 요약만 남았다. [9.6.0 두 회차](../../labs/change/definition-drift/README.ko.md)는 별개로 진행했다.
- [x] 4-2는 2026년 12월 21일 [변경 절차 재심](../reviews/evidence-103/restore-gate-review.md)에서 과거 Hosted 9.5.5 점검 13건의 요약과 [새 9.6.0 격리 시험](../../labs/change/restore-gate/README.ko.md)을 구분했다. 이름을 바꿔 복원한 뒤에는 기존 주문 검색, 새 세대 생성과 첫 쓰기를 모두 확인한다. ILM 단계와 파이프라인 변경은 각기 다른 시점에 검사한다.
- [x] 4-4는 2026년 12월 21일 [데이터 정의 재심](../reviews/evidence-103/write-generation-review.md)에서 템플릿 미리 보기, 파이프라인 출력, 문서 오류와 실제 쓰기 결과를 [일반 데이터 스트림 두 회차](../../labs/change/write-generation/README.ko.md)에서 대조했다. 기존 Hosted 다중 필드 결과와 별칭 재시도는 따로 검산했다.
- [x] 4-5는 2026년 12월 21일 [Kibana 이관 재심](../reviews/evidence-103/import-identity-review.md)에서 원본 ID, 덮어쓴 대상 ID, 룰 실행 키를 구분했다. [동일 파일로 진행한 두 회차](../../labs/change/import-identity/README.ko.md)는 데이터 뷰만 검증했다. 실제 당직자 수신은 이관 시 확인할 조건이다.
- [ ] 확인 필요로 남긴 항목 재확인
  - [x] 4-1 통합 롤백의 지원 범위와 제약을 [공식 문서](https://www.elastic.co/docs/reference/fleet/roll-back-integration)와 [9.6.0 버튼 조건](https://github.com/elastic/kibana/blob/v9.6.0/x-pack/platform/plugins/shared/fleet/public/applications/integrations/sections/epm/screens/detail/settings/rollback_button.tsx)에서 확인했다. 자체 관리형 Enterprise, 기본 7일, 전체 관련 공간 접근과 수동 재업그레이드 조건을 반영했다. 유료 환경에서의 실행 결과는 주장하지 않는다.
  - [x] 4-3은 [관리형 자산 재심](../reviews/evidence-103/custom-boundary-review.md)에서 Fleet 자산 재설치와 내장 구성 요소의 복구를 구분했다. [격리한 9.6.0 두 회차](../../labs/change/custom-boundary/README.ko.md)에서 logs@settings의 기준값을 다시 적용해 대조했다. 기준본이 없으면 작업을 보류한다. 버전 생략을 자동 복구 절차로 제시하지 않는다.
  - [x] 4-6은 2026년 12월 21일 [대시보드 배포 재심](../reviews/evidence-103/dashboard-time-review.md)에서 전체 PUT에 time_range를 생략하면 저장된 시간이 사라짐을 [두 차례](../../labs/change/dashboard-time/README.ko.md) 확인했다. 브라우저가 선택할 시간과 별개다.
  - [x] 4-9는 2026년 12월 21일 [보안 공지 재심](../reviews/evidence-103/inventory-scope-review.md)에서 실행 JVM 미확인과 영향 없음을 구분했다. [동일한 합성 입력으로 실행한 두 회차](../../labs/change/inventory-scope/README.ko.md)에서 버전별 대수가 같아도 패치할 Agent ID가 달라질 수 있음을 확인했다.
  - [x] 4-7은 2026년 12월 21일 [클러스터 구성 재심](../reviews/evidence-103/allocation-reset-review.md)에서 API 키의 생성 시점과 갱신 시점에 적용하는 소유자 권한을 구분했다. [자체 관리형 9.6.0 두 회차](../../labs/change/allocation-reset/README.ko.md)에서 노드 재합류와 설정 해제 뒤에도 미할당이 남아 작업 전 값을 복원해야 했다.
- [x] 4-6에서 Stack 9.6의 대시보드 JSON 가져오기 UI와 Export JSON 정식 지원 범위, 개별 패널 내보내기의 예외를 대조했다.
- [ ] 9.6 항목별 갱신: Data views v2 API, Discover sessions API

## 4-11 개정의 공식 출처 · 2026-12-22

9.5.7에서 9.6.0으로 전환할 담당자가 03에서 파악한 관리형 자산과 08의 복구 조건을 바탕으로 전환 여부를 결정한다. 경고 없이도 누락되는 대상은 무엇인가? 시뮬레이션이 성공하면 같은 정의를 배포할 수 있나? 실험은 기존 세대와 다음 세대의 관리자, 재등록 응답과 실제 처리 필드, 클라이언트가 읽은 좌표까지 대조한다. 미확인은 02의 변경 기록에 남긴다. [대조 기록](../reviews/evidence-103/batch-putcheck-review.md)은 이번 개정 범위다.

- [9.6.0 호환성 변경](https://www.elastic.co/docs/release-notes/elasticsearch/breaking-changes)에서 lookup 인덱스의 수명주기 제외, 수집 한도, 벡터 응답과 TSDS 변경 두 가지를 구분한다. [알려진 문제](https://www.elastic.co/docs/release-notes/elasticsearch/known-issues)에 따라 S3와 완전히 호환되지 않는 저장소는 스냅샷 생성 및 복원 경로를 별도로 검증한다.
- [수명주기 기본값](https://www.elastic.co/docs/reference/elasticsearch/configuration-reference/data-stream-lifecycle-settings)은 최소 수명주기와 기본 metrics 정책의 적용 조건이 다르다. [스트림 변경](https://www.elastic.co/docs/manage-data/data-store/data-streams/modify-data-stream)에서 기존 세대와 템플릿을 구별한다. [템플릿 시뮬레이션](https://www.elastic.co/docs/api/elasticsearch/operation/operation-indices-simulate-template)에는 manage_index_templates 권한이 필요하다.
- [파이프라인 한도](https://www.elastic.co/docs/reference/elasticsearch/configuration-reference/ingest-settings)는 생성 시 개수, 요청 및 정의 크기, 합계 증가 여부를 따로 본다. [응답 필터](https://www.elastic.co/docs/reference/elasticsearch/rest-apis/common-options)를 설명에만 적용하면 설명 없는 항목이 빠질 수 있다. [벡터 필드](https://www.elastic.co/docs/reference/elasticsearch/mapping-reference/dense-vector)는 기본 배열과 binary 형식에서 클라이언트가 같은 좌표를 읽는지 확인한다.

### 2026-12-24 개정 범위

11에서 전환 전에 좌표 복원 결과와 파이프라인 배포·처리 기록을 함께 남긴다. [대조 근거](../reviews/evidence-103/batch65-review.md)

### 2026-12-24 후속 점검

10에서 조회 구간의 시작과 끝을 확인하고 양쪽 응답을 원장의 전체 달력에 맞춘다. 인덱스마다 ID를 다시 썼다면 거래 식별 규칙도 남긴다. [근거와 반례](../reviews/evidence-103/batch70-review.md)

### 2026-12-24 후속 점검

11에서 첫 세대 교체와 관리 주체, lookup 정책, 파이프라인 등록과 출력, 벡터 응답을 구분해 02의 변경 기록에 남긴다. 확인 필요 · 과거 구독과 필터 밖 처리 결과, 정확한 만료 삭제 시각, 실제 클라이언트와 복원 경로, 다중 노드 전환. [근거와 반례](../reviews/evidence-103/batch72-review.md)

### 2026-12-24 · 10 후속 검토

08에서 버전 전환 경로를 정한 뒤 원천을 합칠 때는 거래 키의 유효 범위를 먼저 적는다. 대상끼리 건수와 합계가 일치해도 거래가 다르면 조회 전환을 보류한다. 원천별 ID와 최신 판본 중 어느 기준으로 원장에 대조했는지 전환 기록에 남긴다. [두 회차와 적용 한계](../reviews/evidence-103/batch86-review.md)

### 2026-12-25 · 08 복구 후 전환 조건

07에서 정한 노드 순서에 더해 전환 담당자는 복원한 주문과 마감 원장의 순번·상태를 남긴다. 같은 순번의 잘못된 상태는 재전송으로 정정되지 않는다. 10에서 여러 원천을 대사하기 전에 주문별 정정 근거를 확보한다. [두 번의 재생과 예외](../reviews/evidence-103/batch89-review.md)

### 2026-12-25 · 11 등록 응답과 저장값

03·04의 자산과 한도, 08의 복구 절차를 확인한 배포 담당자가 전환 여부를 정한다. 같은 정의의 두 전송 크기와 PUT 응답을 나란히 기록하고, 거절 뒤 GET에 남은 정의를 새 배포와 구분한다. 마지막에는 실제 처리 필드와 보관 조건까지 확인한다. [근거](../reviews/evidence-103/batch99-review.md)
