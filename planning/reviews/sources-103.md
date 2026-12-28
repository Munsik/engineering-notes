# 103편의 주요 주장과 원전 대조

> [최신 원고 재심](review-103.md)에서 데이터 01, 검색 01·03과 운영 06의 비교 기준과 측정값을 수정했다. 아래 주소 수와 실험 범위는 각 회차 기준이다.

> [12월 20일 운영 지침 대조 및 ECH 추가 시험](production-guidance-103.md)에서 단일 노드 비교의 범위를 좁혔다. 기존 500 EPS 중지 2회차는 전환 판단 근거에서 제외하고 확인 응답 지연 실험으로 대체했다.

> 12월 20일 후속 검토는 [수치 표기와 재실측](numeric-688.md) 및 [그림별 이력](asset-sources.md)에 기록했다. 아래 원고와 링크 수는 각 검토 시점 기준이다. 병합 보류를 유지한다.

[최신 재심과 숫자 대조 위치](evidence-recheck.md)에서 이번 수정분과 남은 확인 항목을 함께 확인할 수 있다.

2026년 12월 19일 · [병합 조건](../ARTICLE-CHECKLIST.md#병합-조건) · [기존 검토표](review-103.md) · [재현 절차와 입력](../../labs/editorial-103/)

**병합 보류.** 아래 표는 글마다 확인한 주장과 판단 범위를 찾기 위한 기록이다. 한 행에서 참조한 절은 그 행의 핵심 사실과 관련된다. 같은 행의 실무 권고와 추가 실험까지 모두 그 절에서 입증한 것으로 읽지 않는다. 본문 전체의 사실 문장별 근거와 한영 표현에 대한 최종 판정은 미완료다.

## 다시 측정한 부분

모두 합성 데이터다. Elasticsearch 9.6.0 단일 노드를 매 회차 새로 만들었다. 7개 실험을 두 번씩 실행해 준비·진단·예상한 실패를 포함한 HTTP 응답 392개를 보관했다. 두 회차의 표에 적은 판정은 일치했다. 이전 70개 요청 두 회차는 이 합계에서 뺐다. 운영 성능이나 전달 성공률을 측정하지 않았다.

| 원본과 판정식 | 회차당 요청 | 해석이 달라지는 사례 |
| --- | ---: | --- |
| [입력과 검색](../../labs/editorial-103/boundaries/) | 49 | 3개 문서에서 필드 값은 4개, 값이 있는 문서는 2개였다. 직접 지정한 처리 경로에서도 마지막 파이프라인이 실행됐다. |
| [모의 실행과 페이지 이동](../../labs/editorial-103/contracts/) | 26 | 시각이 같은 세 문서에서 첫 결과의 정렬값을 모두 넘기면 두 번째 문서가 나왔다. 시각만 넘긴 요청은 HTTP 200이지만 빈 페이지였다. |
| [ML 작업 할당](../../labs/editorial-103/lazy/) | 20 | ML 노드가 없을 때 두 대기 설정 중 하나만 켜도 열린 것으로 응답했지만, 직후에 작업은 할당되지 않았다. 이후 할당 시간은 관측하지 않았다. |
| [집계 단위](../../labs/editorial-103/counting/) | 32 | 감사 이벤트 4건이 5행으로 늘고, 중복 판정 1건에 경보 3건이 4행으로 보였다. 순번 7~9가 전부 빠지자 해당 묶음 행도 없었다. |
| [삭제 표시](../../labs/editorial-103/deletes/) | 21 | 문서 10건에서 삭제 요청 2건이 성공했다. 새로 고친 샤드에 살아 있는 문서 8건과 삭제 표시 4건이 남았다. |
| [스냅샷 증분](../../labs/editorial-103/snapshots/) | 24 | 쓰기를 막고 세그먼트 4개를 1개로 합치자 스냅샷에 새 파일이 추가됐다. 같은 요청을 반복한 뒤 추가 전송량은 0바이트였다. |
| [감사 기록 연결](../../labs/editorial-103/grouping/) | 24 | 요청 ID가 없는 변경과 접근 기록이 잘못 연결됐다. ID를 확인하자 실제로 짝을 이룬 행만 남았다. 다른 비교에서 사용자 한 명의 이벤트 11건이 주소별로 6건과 5건으로 나뉘었다. |

Elasticsearch 실험과 별도로 [Linux 루프백 수신 시험](../../labs/editorial-103/udp/)을 두 번 실행했다. 각 회차에서 64건을 송신한 뒤 수신을 시작했다. 요청 버퍼 4 KiB에서는 55건, 128 KiB에서는 0건이 빠졌다. 과거 수집 경로 시험의 원본이 없어 수집 04·05에서 그 수치와 유실 지점에 대한 추정을 삭제했다. 새 시험으로 기존 전송 속도나 전체 경로를 재현했다고 보지 않는다.

## 기존 자료로 다시 계산한 부분

- [수집 05의 중단 시험 2회차](../../labs/controlled/results/path-2-stop-256.json)는 송신 64,000건, 저장 53,306건, 고유 ID 51,706개다. 초과 사본 1,600건을 제외하면 누락은 12,294건이다.

- [접근 제어 04의 API 키 기록](../../labs/access/results/ech-9.5.5.json)에서 만료 시각은 밀리초 단위, 이후 요청은 초 단위로 저장됐다. 따라서 정확히 3초 뒤 거절됐다는 설명을 두 시각으로 바꿨다. 무효화 후 27ms는 별도 키의 첫 관측이다.
- [데이터 02의 ECH 기록](../../labs/data/segments-and-merge/results/C_snapshot.csv)에서 세 번째 스냅샷의 추가 용량은 전체 161.7MB와 같았다. 매일 같은 양이 추가된다는 결론은 위의 별도 재실험과 맞지 않아 삭제했다.
- [검색 10·11](../../labs/editorial-103/verify.py)에서 정답 수의 변동과 알림 기록, 입력 토큰을 다시 계산했다. [저장된 집계](../../labs/search/agent-traces/results/ech-9.6.0.json)의 3일 조회 결과와 13시간 대시보드 수치는 개별 요청 ID로 연결할 수 없다. 두 값의 차이를 특정 모델이나 과금으로 설명하는 문장을 삭제했다. 통지 전송과 실제 청구액은 확인하지 않았다.
- [검색 12](../../labs/editorial-103/ranking.py)는 원래 정답 목록과 두 회차 순위를 NIST 구현으로 채점했다. 36개 질의의 평균을 방식 4개, K 4개, 지표 4개, 회차 2개로 비교한 128개 값이 허용 오차 0.000051 이내였다. 검색·재정렬·모델 추론을 새로 수행하거나 정답 목록을 재판정한 결과는 아니다.
- 각 글의 한영 외부 Markdown 링크 집합은 일치했다. GitHub 외 467개 기본 URL 중 461개는 직접 요청에서 HTTP 200이었다. 나머지 여섯 주소는 403을 반환해 별도 경로로 원문 공개 범위를 확인했다. 접근 제한을 우회하거나 구독자용 본문을 확인했다고 가정하지 않았다.
- 이 저장소의 파일과 디렉터리 링크 421개를 Git 객체와 대조했다. 커밋이 지정된 191개는 지정한 리비전에서 확인했다. main을 가리키는 230개는 이번 변경이 들어간 뒤의 경로를 검사했으므로 병합 전 공개 여부와 구분한다. Actions 링크 1개는 파일 경로 집계에서 제외했다.

### 직접 요청에서 열리지 않은 여섯 출처

| 글 | 공개 원문에서 확인한 부분 | 판단 한계 |
| --- | --- | --- |
| 운영 03 | [Red Hat 3726391](https://access.redhat.com/solutions/3726391)의 공개 Issue가 RHEL 7의 링크 유실과 TuneD 미사용 조건을 다룬다. | 해결 본문은 구독자용이다. RHEL의 실제 재부팅 결과에 대한 근거로 쓰지 않는다. |
| 보안 01 | [Mandiant](https://cloud.google.com/blog/topics/threat-intelligence/unc5537-snowflake-data-theft-extortion)는 탈취한 고객 인증 정보로 고객 인스턴스에 접근한 사례를 보고했다. | 최초 시도 성공은 글에서 가정한 반례다. 보고서가 모든 인증 시도 순서를 공개한 것은 아니다. |
| 보안 01 | [ASD 로그 수집 지침](https://www.cyber.gov.au/publication/priority-logs-for-siem-ingestion-practitioner-guidance)의 소개가 우선 수집할 로그 소스를 다룬다. | 실습의 우선순위 점수와 가중치는 이 지침에서 도출하지 않았다. |
| 보안 01 | [MITRE 2쪽](https://insiderthreat.mitre.org/wp-content/uploads/2024/06/MITREInTResearchSolutions-CyberUAM2023Analyses-24-1647_2024-05-24.pdf)의 후보 5,957,005개와 잠재적 단서 13개를 대조했다. | 행동 순서를 센 값이다. 사람별 탐지율은 계산할 수 없다. |
| 보안 01 | [Doodson 외](https://www.sciencedirect.com/science/article/abs/pii/S0167404826003561)의 초록에 참여 직원 154명, Highlights에 일상 도구 사용이 명시돼 있다. | 2027년 1월호의 공개 초록과 요약에 한정했다. 독립 재현으로 세지 않는다. |
| 보안 01 | [Practical Purple Teaming 3장](https://nostarch.com/download/PracticalPurpleTeaming_chapter3.pdf)의 첫 두 쪽에서 단일 행동 중심 시험의 목적을 확인했다. | 배경 자료다. 원고의 합성 사례를 검증한 결과는 아니다. |

## Elastic 67편

버전이나 배포 형태에 따라 기능 단계가 달라지면 해당 절의 적용 범위와 본문에 인용한 구독표를 함께 본다. 실험에서 trial로 실행된 기능이 실제 배포의 구독에 포함되는지는 별도 판단이다.

### 접근 제어

| 원고 | 원전의 해당 절 | 확인한 사실과 판단 범위 |
| --- | --- | --- |
| 01 [한](../../src/content/docs/access/01-roles-and-spaces.md) · [영](../../src/content/docs/en/access/01-roles-and-spaces.md) | [Multiple roles with document and field level security](https://www.elastic.co/docs/deploy-manage/users-roles/cluster-or-deployment-auth/controlling-access-at-document-field-level) | 같은 index의 여러 역할에서 DLS 조건은 OR로 합쳐진다. 공간 가시성과 읽기 권한은 별개로 본다. |
| 02 [한](../../src/content/docs/access/02-dls-fls.md) · [영](../../src/content/docs/en/access/02-dls-fls.md) | [Multiple roles with document and field level security](https://www.elastic.co/docs/deploy-manage/users-roles/cluster-or-deployment-auth/controlling-access-at-document-field-level) | 같은 index에 제한 없는 읽기 권한을 추가하면 한 역할의 제한만으로 결과를 예측할 수 없다. 두 필드와 두 문서의 원본도 대조했다. |
| 03 [한](../../src/content/docs/access/03-audit-log.md) · [영](../../src/content/docs/en/access/03-audit-log.md) | [Parameters](https://www.elastic.co/docs/reference/query-languages/esql/functions-operators/aggregation-functions/count_distinct) | [허용 이벤트](https://www.elastic.co/docs/reference/elasticsearch/elasticsearch-audit-events)는 작업 권한을 나타낸다. [두 회차 모두](../../labs/editorial-103/audit/verify.py) 20번째 요청에서 ID 하나에 허용 두 건, 응답 문서 한 건을 확인했다. COUNT_DISTINCT 기본 정밀도 기준 3,000은 정확성 보장이 아니다. 요청 ID가 비어 있는 행은 변경자 대조에서 분리했다. 과거 ECH 감사 로그 원문이 없어 계정별 비중과 횟수를 삭제했다. |
| 04 [한](../../src/content/docs/access/04-api-keys.md) · [영](../../src/content/docs/en/access/04-api-keys.md) | [Simple API key creation](https://www.elastic.co/docs/deploy-manage/api-keys/elasticsearch-api-keys) | Connection details에서 만든 개인 key의 기본 90일과 직접 생성 경로를 구분했다. 보존 기한과 삭제 작업 주기는 별도로 확인했다. |
| 05 [한](../../src/content/docs/access/05-security-review.md) · [영](../../src/content/docs/en/access/05-security-review.md) | [Use a customer-managed encryption key](https://www.elastic.co/docs/deploy-manage/security/encrypt-deployment-with-customer-managed-encryption-key) | ECH 고객 관리 키 적용의 Enterprise 전제를 확인했다. 이 기능만으로 조회 권한을 제한할 수는 없다. |

### 변경 관리

| 원고 | 원전의 해당 절 | 확인한 사실과 판단 범위 |
| --- | --- | --- |
| 01 [한](../../src/content/docs/change/01-change-map.md) · [영](../../src/content/docs/en/change/01-change-map.md) | [Roll back an Elastic Agent integration](https://www.elastic.co/docs/reference/fleet/roll-back-integration) | integration의 이전 버전 복귀 범위와 전체 배포 복구 범위를 나눴다. |
| 02 [한](../../src/content/docs/change/02-change-process.md) · [영](../../src/content/docs/en/change/02-change-process.md) | [Maintenance windows](https://www.elastic.co/docs/explore-analyze/alerting/alerts/maintenance-windows) | 점검 시간의 통지 억제와 rule 비활성화의 차이를 확인하고 구독표를 연결했다. |
| 03 [한](../../src/content/docs/change/03-managed-assets.md) · [영](../../src/content/docs/en/change/03-managed-assets.md) | [Editing assets managed by Fleet](https://www.elastic.co/docs/reference/fleet/integrations-assets-best-practices) | integration 갱신 시 관리 대상 자산이 덮어써질 수 있다. 수정본 보존과 호출 경로 유지를 별개로 판단했다. |
| 04 [한](../../src/content/docs/change/04-data-definitions.md) · [영](../../src/content/docs/en/change/04-data-definitions.md) | [Ingest settings](https://www.elastic.co/docs/reference/elasticsearch/configuration-reference/ingest-settings) | pipeline 수 기본 한도 10,000은 생성 시 적용한다. 별도 노드의 설정과 모의 실행의 문서별 오류를 확인했다. |
| 05 [한](../../src/content/docs/change/05-kibana-objects.md) · [영](../../src/content/docs/en/change/05-kibana-objects.md) | [Query parameters](https://www.elastic.co/docs/api/kibana/operation/operation-post-saved-objects-import) | 가져오기의 overwrite 기본값은 false다. 가져오기와 충돌 처리 옵션을 분리했다. |
| 06 [한](../../src/content/docs/change/06-dashboards-as-code.md) · [영](../../src/content/docs/en/change/06-dashboards-as-code.md) | [Assign matching IDs to referenced objects](https://www.elastic.co/docs/explore-analyze/dashboards/manage-dashboards-as-code) | 여러 환경에서 참조하는 저장 객체의 ID를 맞춰야 한다. 제목 일치만으로 대체하지 않는다. |
| 07 [한](../../src/content/docs/change/07-cluster-config.md) · [영](../../src/content/docs/en/change/07-cluster-config.md) | [Apply updated certificates](https://www.elastic.co/docs/deploy-manage/security/updating-certificates) | 인증서 파일 자동 갱신과 인증 기관까지 바꾸는 배포를 나누었다. 재연결 성공은 별도 관측 대상이다. |
| 08 [한](../../src/content/docs/change/08-major-upgrade.md) · [영](../../src/content/docs/en/change/08-major-upgrade.md) | [Check your Kibana instance size](https://www.elastic.co/docs/deploy-manage/upgrade/prepare-to-upgrade) | 업그레이드 전 Kibana 인스턴스별 2GB 권고와 9.6.0 tokenizer 알려진 문제를 확인했다. 성공한 두 패턴의 범위로 설명을 줄였다. |
| 09 [한](../../src/content/docs/change/09-security-advisory.md) · [영](../../src/content/docs/en/change/09-security-advisory.md) | [Security Advisories](https://www.elastic.co/product-security) | 공지 원문과 설치 파일의 실제 버전을 따로 확인한다. 버전 목록만으로 실행 중인 런타임을 확정하지 않는다. |
| 10 [한](../../src/content/docs/change/10-data-migration.md) · [영](../../src/content/docs/en/change/10-data-migration.md) | [Reindex documents](https://www.elastic.co/docs/api/elasticsearch/operation/operation-reindex) | create는 기존 ID를 덮어쓰지 않는다. 같은 3건을 재색인해 충돌 1건과 값 보존을 대조했다. |
| 11 [한](../../src/content/docs/change/11-upgrade-95-96.md) · [영](../../src/content/docs/en/change/11-upgrade-95-96.md) | [9.6.0](https://www.elastic.co/docs/release-notes/elasticsearch/breaking-changes) | 최소 수명 주기 변경을 확인했다. 설정 키 수용과 기존 데이터 보존은 같은 판정이 아니다. |

### 데이터 설계

| 원고 | 원전의 해당 절 | 확인한 사실과 판단 범위 |
| --- | --- | --- |
| 01 [한](../../src/content/docs/data/01-segments.md) · [영](../../src/content/docs/en/data/01-segments.md) | [Near real-time search](https://www.elastic.co/docs/manage-data/data-store/near-real-time-search) | 최근 30초 검색 조건이 붙은 기본 refresh 설명을 확인했다. 삭제 요청과 내부 삭제 표시 수, 병합 시 사용하는 분모를 구분했다. |
| 02 [한](../../src/content/docs/data/02-merge-and-force-merge.md) · [영](../../src/content/docs/en/data/02-merge-and-force-merge.md) | [Force a merge](https://www.elastic.co/docs/api/elasticsearch/operation/operation-indices-forcemerge) | force merge는 쓰기가 끝난 index가 권장 대상이다. 실험 F의 설정과 스냅샷 증분을 재검토했다. |
| 03 [한](../../src/content/docs/data/03-storage-footprint.md) · [영](../../src/content/docs/en/data/03-storage-footprint.md) | [Synthetic source](https://www.elastic.co/docs/manage-data/data-store/data-streams/logs-data-stream-configure) | logsdb에서 배열을 보존하는 설정과 저장 공간의 관계를 확인하고 실제 절 주소로 고쳤다. |
| 04 [한](../../src/content/docs/data/04-shards-and-bulk.md) · [영](../../src/content/docs/en/data/04-shards-and-bulk.md) | [General sizing guidelines](https://www.elastic.co/docs/deploy-manage/production-guidance/optimize-performance/size-shards) | 10~50GB는 shard 크기의 출발점이다. 고정 성능 보장으로 취급하지 않았다. |
| 05 [한](../../src/content/docs/data/05-tiers-and-retention.md) · [영](../../src/content/docs/en/data/05-tiers-and-retention.md) | [Searchable snapshots](https://www.elastic.co/docs/deploy-manage/tools/snapshot-and-restore/searchable-snapshots) | searchable snapshot의 replica 전제와 장애 시 복구 비용을 구분했다. |
| 06 [한](../../src/content/docs/data/06-mappings-and-fields.md) · [영](../../src/content/docs/en/data/06-mappings-and-fields.md) | [Mapping limit settings](https://www.elastic.co/docs/reference/elasticsearch/index-settings/mapping-limit) | field alias와 매핑된 runtime field도 필드 수에 포함된다. 길이 제한과 null을 분리해 exists와 _ignored를 대조했다. |
| 07 [한](../../src/content/docs/data/07-time-series.md) · [영](../../src/content/docs/en/data/07-time-series.md) | [Dimensions](https://www.elastic.co/docs/manage-data/data-store/data-streams/time-series-data-stream-tsds) | 같은 차원·시각의 TSDS 중복은 409다. 측정값이 달라지는 경우도 기존 실험과 연결했다. |

### 알림

| 원고 | 원전의 해당 절 | 확인한 사실과 판단 범위 |
| --- | --- | --- |
| 01 [한](../../src/content/docs/detection/01-trustworthy-alerting.md) · [영](../../src/content/docs/en/detection/01-trustworthy-alerting.md) | [Example event log queries](https://www.elastic.co/docs/explore-analyze/alerting/alerts/event-log-index) | rule 실행 기록에서 action 실행 이벤트를 구분했다. 외부 수신 증거는 별도로 필요하다. |
| 02 [한](../../src/content/docs/detection/02-universal-alerting.md) · [영](../../src/content/docs/en/detection/02-universal-alerting.md) | [Before you begin](https://www.elastic.co/docs/explore-analyze/alerting/esql/setup) | Stack에서 Universal Alerting의 통지에는 Enterprise가 필요하다. [실행 이력](https://www.elastic.co/docs/explore-analyze/alerting/esql/action-policies/review-action-policy-execution-history)의 단위와 [수신 집계의 한계](../../labs/editorial-103/notifications.py)를 구분했다. |
| 03 [한](../../src/content/docs/detection/03-silencing.md) · [영](../../src/content/docs/en/detection/03-silencing.md) | [Maintenance windows](https://www.elastic.co/docs/explore-analyze/alerting/alerts/maintenance-windows) | 점검 시간은 일시적으로 통지를 제한한다. 구독 조건과 실제 수신 기록을 나눴다. |

### 수집

| 원고 | 원전의 해당 절 | 확인한 사실과 판단 범위 |
| --- | --- | --- |
| 01 [한](../../src/content/docs/ingest/01-choose-collector.md) · [영](../../src/content/docs/en/ingest/01-choose-collector.md) | [Limitations of persistent queues](https://www.elastic.co/docs/reference/logstash/persistent-queues) | 입력 확인 응답이 없는 UDP 앞 구간의 손실은 Logstash 영속 큐로 보장하지 않는다. |
| 02 [한](../../src/content/docs/ingest/02-where-to-parse.md) · [영](../../src/content/docs/en/ingest/02-where-to-parse.md) | [Set up for new data streams](https://www.elastic.co/docs/manage-data/data-store/data-streams/failure-store) | 기본 logs template과 failure store 적용 조건을 확인했다. 요청 pipeline이 기본 단계를 바꿔도 마지막 처리 단계가 남는 점을 재현했다. |
| 03 [한](../../src/content/docs/ingest/03-no-gap-ingest.md) · [영](../../src/content/docs/en/ingest/03-no-gap-ingest.md) | [Deduplicate data](https://www.elastic.co/docs/reference/beats/filebeat/filebeat-deduplication) | 확인 응답 기반 재전송의 중복 가능성을 확인했다. 전체 전송 경로의 무손실로 확대하지 않았다. |
| 04 [한](../../src/content/docs/ingest/04-syslog-udp.md) · [영](../../src/content/docs/en/ingest/04-syslog-udp.md) | [Metrics](https://www.elastic.co/docs/reference/beats/filebeat/filebeat-input-udp) | 수신 소켓의 버퍼 지표와 송신 측 순번 대조를 구별했다. |
| 05 [한](../../src/content/docs/ingest/05-count-reconciliation.md) · [영](../../src/content/docs/en/ingest/05-count-reconciliation.md) | [How the dead letter queue works](https://www.elastic.co/docs/reference/logstash/dead-letter-queues) | 개별 event의 400·404와 재시도 가능한 전송 오류를 구분했다. DLQ를 전체 손실 건수로 해석하지 않았다. |
| 06 [한](../../src/content/docs/ingest/06-flow-dashboard.md) · [영](../../src/content/docs/en/ingest/06-flow-dashboard.md) | [Worker utilization](https://www.elastic.co/docs/reference/logstash/tuning-logstash) | worker_utilization은 worker가 바쁜 정도다. 송신량과 실제 색인 성공률을 대신하지 않는다. |
| 07 [한](../../src/content/docs/ingest/07-collector-sizing.md) · [영](../../src/content/docs/en/ingest/07-collector-sizing.md) | [Elasticsearch output settings](https://www.elastic.co/docs/reference/fleet/es-output-settings) | 성능 preset과 개별 값의 적용 우선순위를 대조했다. 처리량은 실험 입력과 환경에 한정한다. |
| 08 [한](../../src/content/docs/ingest/08-fleet-at-scale.md) · [영](../../src/content/docs/en/ingest/08-fleet-at-scale.md) | [How does Elastic Agent connect to the Fleet to report its availability and health, and receive policy updates?](https://www.elastic.co/docs/reference/fleet/agent-health-status) | Agent의 HTTP long polling과 check-in 주기를 확인했다. 연결 상태와 최신 데이터 도착은 분리했다. |

### 이상 탐지

| 원고 | 원전의 해당 절 | 확인한 사실과 판단 범위 |
| --- | --- | --- |
| 01 [한](../../src/content/docs/ml/anomaly-detection/01-job-design.md) · [영](../../src/content/docs/en/ml/anomaly-detection/01-job-design.md) | [Performing population analysis](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-configuring-populations) | population 분석은 집단 안에서 비교한다. 개별 시계열의 과거 대비와 구분했다. |
| 02 [한](../../src/content/docs/ml/anomaly-detection/02-bucket-span-and-data.md) · [영](../../src/content/docs/en/ml/anomaly-detection/02-bucket-span-and-data.md) | [Handling delayed data](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-delayed-data-detection) | query_delay의 대기 의미를 확인했다. bucket span을 늘리는 조치로 일괄 대체하지 않는다. |
| 03 [한](../../src/content/docs/ml/anomaly-detection/03-memory-and-scale.md) · [영](../../src/content/docs/en/ml/anomaly-detection/03-memory-and-scale.md) | [Model memory limit reached](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-configuring-alerts) | soft_limit의 60% 설명을 경보 문서에서 확인했다. 메모리 추정과 실제 할당은 별도 실험으로 구분했다. |
| 04 [한](../../src/content/docs/ml/anomaly-detection/04-reading-results.md) · [영](../../src/content/docs/en/ml/anomaly-detection/04-reading-results.md) | [Responses](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-get-records) | 최초 record 점수와 정규화 이후 점수를 구분했다. |
| 05 [한](../../src/content/docs/ml/anomaly-detection/05-noise-and-exceptions.md) · [영](../../src/content/docs/en/ml/anomaly-detection/05-noise-and-exceptions.md) | [Request body](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-put-job) | skip_result만으로 모델 갱신을 중단하지 않는다. skip_model_update가 별도 동작이다. |
| 06 [한](../../src/content/docs/ml/anomaly-detection/06-operations.md) · [영](../../src/content/docs/en/ml/anomaly-detection/06-operations.md) | [Anomaly detection alert rules](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-configuring-alerts) | event.ingested가 있는 결과에서 인덱싱 시점 기준을 확인했다. 과거 결과와 운영 경보를 구분한다. |
| 07 [한](../../src/content/docs/ml/anomaly-detection/07-scenarios.md) · [영](../../src/content/docs/en/ml/anomaly-detection/07-scenarios.md) | [Rare functions](https://www.elastic.co/docs/reference/machine-learning/ml-rare-functions) | rare 함수의 일반적인 학습 기간 20개 bucket과 forecast 제약을 확인하고 단정적 표현을 줄였다. |
| 08 [한](../../src/content/docs/ml/anomaly-detection/08-hands-on-lab.md) · [영](../../src/content/docs/en/ml/anomaly-detection/08-hands-on-lab.md) | [Tutorial: Getting started with anomaly detection](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-getting-started) | 샘플 job의 데이터셋과 구성 경로를 대조했다. 샘플 조회와 ML 구독 조건을 분리했다. |
| 09 [한](../../src/content/docs/ml/anomaly-detection/09-manufacturing-aiops.md) · [영](../../src/content/docs/en/ml/anomaly-detection/09-manufacturing-aiops.md) | [Metric functions](https://www.elastic.co/docs/reference/machine-learning/ml-metric-functions) | metric 함수는 bucket 단위로 값을 집계한다. 예시 설비의 경보를 실제 설비 관측으로 확대하지 않았다. |
| 10 [한](../../src/content/docs/ml/anomaly-detection/10-operating-loop.md) · [영](../../src/content/docs/en/ml/anomaly-detection/10-operating-loop.md) | [Description](https://www.elastic.co/docs/reference/query-languages/esql/commands/lookup-join) | LOOKUP JOIN에서 한 행에 여러 문서가 일치하면 결과 행이 늘어난다. 경보 ID 중복을 분리한다. |
| 11 [한](../../src/content/docs/ml/anomaly-detection/11-many-jobs.md) · [영](../../src/content/docs/en/ml/anomaly-detection/11-many-jobs.md) | [General machine learning settings](https://www.elastic.co/docs/reference/elasticsearch/configuration-reference/machine-learning-settings) | 노드별 max_open_jobs 상한과 기본값 512를 확인했다. 동시 기동 수와 메모리 한계는 별개다. [업그레이드 모드](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-set-upgrade-mode)의 기본 30초와 호출 도구의 45초를 구분했다. [동기화](https://www.elastic.co/docs/api/kibana/operation/operation-mlsync)는 자동으로도 실행된다. simulate=true는 미리보기다. |

### 운영

| 원고 | 원전의 해당 절 | 확인한 사실과 판단 범위 |
| --- | --- | --- |
| 01 [한](../../src/content/docs/operations/01-daily-checks.md) · [영](../../src/content/docs/en/operations/01-daily-checks.md) | [High JVM memory pressure](https://www.elastic.co/docs/troubleshoot/elasticsearch/high-jvm-memory-pressure) | 지속적으로 높은 JVM 메모리 압박의 85% 기준을 확인했다. 단일 최고점으로 장애를 단정하지 않는다. |
| 02 [한](../../src/content/docs/operations/02-red-yellow.md) · [영](../../src/content/docs/en/operations/02-red-yellow.md) | [Red or yellow cluster health status](https://www.elastic.co/docs/troubleshoot/elasticsearch/red-yellow-cluster-status) | yellow는 primary 미할당 없이 replica 미할당이 있는 상태다. 조회 성공과 여유 사본을 분리했다. |
| 03 [한](../../src/content/docs/operations/03-node-failure-triage.md) · [영](../../src/content/docs/en/operations/03-node-failure-triage.md) | [Increase virtual memory](https://www.elastic.co/docs/deploy-manage/deploy/self-managed/vm-max-map-count) | vm.max_map_count 1048576 권고와 배포판별 재부팅 적용 조건을 구분했다. |
| 04 [한](../../src/content/docs/operations/04-disk-full.md) · [영](../../src/content/docs/en/operations/04-disk-full.md) | [Watermark errors](https://www.elastic.co/docs/troubleshoot/elasticsearch/fix-watermark-errors) | high watermark 초과에 따른 재배치와 쓰기 차단 해제 시점을 나눴다. |
| 05 [한](../../src/content/docs/operations/05-slow-cluster.md) · [영](../../src/content/docs/en/operations/05-slow-cluster.md) | [Thread pool settings](https://www.elastic.co/docs/reference/elasticsearch/configuration-reference/thread-pool-settings) | 검색 스레드 크기 계산의 정수 처리와 queue 배수를 확인했다. 프로세서 2개 노드의 실제 설정도 대조했다. |
| 06 [한](../../src/content/docs/operations/06-expensive-queries.md) · [영](../../src/content/docs/en/operations/06-expensive-queries.md) | [Search settings](https://www.elastic.co/docs/reference/elasticsearch/configuration-reference/search-settings) | search.max_buckets 기본 65,536과 사용자 설정 2를 구분했다. PIT의 동률 구분값 누락도 따로 재현했다. |
| 07 [한](../../src/content/docs/operations/07-unstable-cluster.md) · [영](../../src/content/docs/en/operations/07-unstable-cluster.md) | [Troubleshoot an unstable cluster](https://www.elastic.co/docs/troubleshoot/elasticsearch/troubleshooting-unstable-cluster) | lagging은 게시된 상태를 제시간에 적용하지 못한 경우다. 연결 단절과 구분했다. |
| 08 [한](../../src/content/docs/operations/08-recoverability.md) · [영](../../src/content/docs/en/operations/08-recoverability.md) | [Snapshot start and stop times](https://www.elastic.co/docs/deploy-manage/tools/snapshot-and-restore) | snapshot은 전체 클러스터의 한 시점을 고정하지 않는다. shard별 반영 시점과 복구 목표를 구별했다. |
| 09 [한](../../src/content/docs/operations/09-offline-diagnostics.md) · [영](../../src/content/docs/en/operations/09-offline-diagnostics.md) | [Capture Elasticsearch diagnostics](https://www.elastic.co/docs/troubleshoot/elasticsearch/diagnostic) | 진단 도구는 수집 시점의 일부 상태와 설정을 제공한다. 전체 장애 이력으로 취급하지 않았다. |
| 10 [한](../../src/content/docs/operations/10-incident-runbook.md) · [영](../../src/content/docs/en/operations/10-incident-runbook.md) | [Troubleshoot an unstable cluster](https://www.elastic.co/docs/troubleshoot/elasticsearch/troubleshooting-unstable-cluster) | 선출된 master의 로그와 시간대별 변화를 우선한다. 재시작 전 확보해야 할 기록을 따로 본다. |

### 검색과 AI

| 원고 | 원전의 해당 절 | 확인한 사실과 판단 범위 |
| --- | --- | --- |
| 01 [한](../../src/content/docs/search/01-query-languages.md) · [영](../../src/content/docs/en/search/01-query-languages.md) | [Kibana Query Language (KQL) overview](https://www.elastic.co/docs/explore-analyze/query-filter/languages/kql) | KQL의 필터 역할을 확인했다. 집계나 점수 계산과 혼동하지 않는다. |
| 02 [한](../../src/content/docs/search/02-query-dsl.md) · [영](../../src/content/docs/en/search/02-query-dsl.md) | [Using minimum_should_match](https://www.elastic.co/docs/reference/query-languages/query-dsl/query-dsl-bool-query) | 필수 조건이나 filter가 추가되면 should의 최소 일치 기본값이 달라진다. 저장 실험에서 ID를 확인했다. |
| 03 [한](../../src/content/docs/search/03-esql.md) · [영](../../src/content/docs/en/search/03-esql.md) | [Parameters](https://www.elastic.co/docs/reference/query-languages/esql/functions-operators/aggregation-functions/count) | COUNT(*)의 행 수와 필드를 지정했을 때 값 수를 실험해 문서 수와 구분했다. |
| 04 [한](../../src/content/docs/search/04-korean-analysis.md) · [영](../../src/content/docs/en/search/04-korean-analysis.md) | [nori_tokenizer](https://www.elastic.co/docs/reference/elasticsearch/plugins/analysis-nori-tokenizer) | Nori의 discard는 분해 후 원형을 제외한다. 토큰화와 후속 필터를 분리했다. |
| 05 [한](../../src/content/docs/search/05-synonyms.md) · [영](../../src/content/docs/en/search/05-synonyms.md) | [Create or update a synonym set](https://www.elastic.co/docs/api/elasticsearch/operation/operation-synonyms-put-synonym) | 관련 검색 분석기의 갱신을 확인했다. 갱신 직후 같은 질의에 남은 값은 [캐시 정책](https://www.elastic.co/docs/deploy-manage/distributed-architecture/shard-request-cache)과 [우회 및 삭제 대조](../../labs/editorial-103/synonym-cache/README.ko.md)로 확인했다. |
| 06 [한](../../src/content/docs/search/06-retrieval-layer.md) · [영](../../src/content/docs/en/search/06-retrieval-layer.md) | [Jina v5 omni embedding models](https://www.elastic.co/docs/explore-analyze/elastic-inference/eis) | semantic_text와 semantic의 입력 범위를 버전별로 구분했다. EIS의 실제 두 절로 링크를 교체했다. |
| 07 [한](../../src/content/docs/search/07-context-assembly.md) · [영](../../src/content/docs/en/search/07-context-assembly.md) | [Retrieve indexed chunks](https://www.elastic.co/docs/reference/elasticsearch/mapping-reference/semantic-text-search-retrieval) | fields로 색인한 chunk를 가져오는 절차와 실제 모델에 전달한 단위를 분리했다. |
| 08 [한](../../src/content/docs/search/08-model-dependency.md) · [영](../../src/content/docs/en/search/08-model-dependency.md) | [Use default endpoints](https://www.elastic.co/docs/reference/elasticsearch/mapping-reference/semantic-text-setup-configuration) | inference_id를 지정하지 않은 매핑의 의존성을 확인했다. 같은 차원만으로 검색 품질을 판단하지 않는다. |
| 09 [한](../../src/content/docs/search/09-agents-in-production.md) · [영](../../src/content/docs/en/search/09-agents-in-production.md) | [Run a workflow as a service account](https://www.elastic.co/docs/explore-analyze/workflows/authoring-techniques/run-workflow-as-service-account) | 사용자 관리 서비스 계정과 workflow 실행 주체를 구분하고 구독 조건을 연결했다. |
| 10 [한](../../src/content/docs/search/10-rag-evaluation.md) · [영](../../src/content/docs/en/search/10-rag-evaluation.md) | [AI steps](https://www.elastic.co/docs/explore-analyze/workflows/steps/ai-steps) | AI 단계의 connector-id와 agent의 endpoint 선택을 구분했다. 기존 응답의 점수 재집계를 새 추론으로 세지 않았다. |
| 11 [한](../../src/content/docs/search/11-agent-traces.md) · [영](../../src/content/docs/en/search/11-agent-traces.md) | [A specific tool fails repeatedly](https://www.elastic.co/docs/explore-analyze/ai-features/agent-builder/create-alerts) | 인자 검증 오류에 대한 공식 예제와 저장된 9.6.0 관측의 차이를 유지했다. [ECH 재집계](../../labs/search/agent-traces/results/recheck-9.6.0.json)로 경보 수와 복구 시각은 확인했다. 통지 전달과 원본 trace별 토큰은 재확인할 수 없다. |
| 12 [한](../../src/content/docs/search/12-context-metrics.md) · [영](../../src/content/docs/en/search/12-context-metrics.md) | [Parameters](https://www.elastic.co/docs/reference/elasticsearch/rest-apis/retrievers/rrf-retriever) | rank_window_size의 후보 제한과 평가 K를 분리했다. NIST 구현으로 두 회차의 지표를 독립 재집계했다. |

## 보안 36편

[재실행 코드](../../labs/editorial-103/security.py)와 [두 회차 결과](../../labs/editorial-103/security.txt)는 합성 실습의 재현 여부를 확인한다. 실제 사고의 발생 확률, 통제의 효과나 인증 적합성을 보여 주지는 않는다.

- 01 [한](../../src/content/docs/security-detection/01-what-to-detect.md) · [영](../../src/content/docs/en/security-detection/01-what-to-detect.md) · [Yang 외 표 4](https://www.usenix.org/system/files/usenixsecurity24-yang-limin.pdf)의 경보 14,429,534건 중 23.72%는 원인 미상이다. [MITRE 2쪽](https://insiderthreat.mitre.org/wp-content/uploads/2024/06/MITREInTResearchSolutions-CyberUAM2023Analyses-24-1647_2024-05-24.pdf)의 13개는 행동 순서 후보 5,957,005개에서 선별한 단서다. [Doodson 외 초록](https://www.sciencedirect.com/science/article/abs/pii/S0167404826003561)의 직원 154명과 단위가 다르다. [실습](../../labs/security-detection/)에서는 선행 열람을 필수로 두면 발견한 피해가 7건에서 3건으로 줄었다.
- 02 [한](../../src/content/docs/security/architecture/01-control-placement.md) · [영](../../src/content/docs/en/security/architecture/01-control-placement.md) · [경로별 수신 기록](../../labs/security/architecture/01-control-placement/)에서 매 회차 송신 기록 77행과 수신 기록 48행을 대조했다. 재시도, 보류와 거절이 포함되므로 차이 29행을 곧바로 유실로 셀 수 없다.

### 보안 03~36의 판정 기준

[NIST SP 800-53 Rev. 5](https://csrc.nist.gov/pubs/sp/800/53/r5/upd1/final)의 [OSCAL 카탈로그 5.2.0](https://github.com/usnistgov/oscal-content/blob/main/nist.gov/SP800-53/rev5/json/NIST_SP-800-53_rev5_catalog.json)에서 참조 84건의 고유 식별자 37개와 제목을 확인했다. 아래 조치는 각 글의 합성 정책에서 정했다. NIST가 그 정책의 숫자나 판정 규칙을 요구한다는 뜻은 아니다.

[정책 검산](../../labs/editorial-103/policy.py)은 32편의 230개 입력을 SQL과 별도 로직으로 판정했다. 10·28편의 18개 입력은 주어진 정답이 양쪽에 그대로 옮겨졌는지만 확인했다. 두 언어와 두 회차를 합한 규칙 출력 대조 2,956건에는 같은 사례가 반복된다. 아래 숫자는 첫 실습의 기대 판정이며 추가 실습과 합산하지 않았다. 물음표는 증거 부족으로 결론을 내릴 수 없다는 뜻이다.

| 원고 | 입력과 정책 | 통제 식별자 | 두 선택지와 미확인 건수 | 검산 범위 |
| --- | --- | --- | --- | --- |
| 03 [한](../../src/content/docs/security-detection/02-path-length.md) · [영](../../src/content/docs/en/security-detection/02-path-length.md) | [공격 경로가 길수록 더 위험할까?](../../labs/security/decisions/03-path-length/plan.json) | RA-3, AU-6 | 즉시 조사 3 · 별도 분류 4 · ? 1 | 별도 판정식 |
| 04 [한](../../src/content/docs/security/identity/01-account-cutoff.md) · [영](../../src/content/docs/en/security/identity/01-account-cutoff.md) | [계정을 비활성화하면 접근도 즉시 차단될까?](../../labs/security/decisions/04-account-cutoff/plan.json) | AC-2.3, AC-12, AC-3.8 | 허용 2 · 거절 5 · ? 1 | 별도 판정식 |
| 05 [한](../../src/content/docs/security/data-loss/01-read-vs-send.md) · [영](../../src/content/docs/en/security/data-loss/01-read-vs-send.md) | [조회할 수 있는 정보는 외부로 보내도 될까?](../../labs/security/decisions/05-read-vs-send/plan.json) | AC-3, AC-4, AC-21 | 허용 4 · 거절 3 · ? 1 | 별도 판정식 |
| 06 [한](../../src/content/docs/security/assurance/01-enforcement-proof.md) · [영](../../src/content/docs/en/security/assurance/01-enforcement-proof.md) | [보안 정책이 설정되어 있으면 통제도 작동하고 있을까?](../../labs/security/decisions/06-enforcement-proof/plan.json) | CA-2, AU-3, AU-6 | 입증 3 · 불일치 3 · ? 2 | 별도 판정식 |
| 07 [한](../../src/content/docs/security/agents/01-agent-scope.md) · [영](../../src/content/docs/en/security/agents/01-agent-scope.md) | [사용자가 할 수 있는 일은 AI 에이전트도 해도 될까?](../../labs/security/decisions/07-agent-scope/plan.json) | AC-6, AC-3 | 실행 2 · 거절 5 · ? 1 | 별도 판정식 |
| 08 [한](../../src/content/docs/security-detection/04-event-link.md) · [영](../../src/content/docs/en/security-detection/04-event-link.md) | [단일 이벤트와 상관분석, 언제 어떤 것을 써야 할까?](../../labs/security/decisions/08-event-link/plan.json) | AU-6, AU-8, SI-4 | 조사 5 · 대기열 제외 3 · ? 1 | 별도 판정식 |
| 09 [한](../../src/content/docs/security-detection/03-after-sign-in.md) · [영](../../src/content/docs/en/security-detection/03-after-sign-in.md) | [정상 로그인인데 어떻게 계정 탈취를 의심할 수 있을까?](../../labs/security/decisions/09-after-sign-in/plan.json) | AC-2.12, AU-6.3 | 우선 확인 1 · 일반 검토 5 · ? 1 | 별도 판정식 |
| 10 [한](../../src/content/docs/security-detection/05-alert-exceptions.md) · [영](../../src/content/docs/en/security-detection/05-alert-exceptions.md) | [오탐을 줄이면 좋은 탐지 룰이 될까?](../../labs/security/decisions/10-alert-exceptions/plan.json) | SI-4.5, AU-6 | 경보 5 · 제외 5 · ? 0 | 정답 전사 |
| 11 [한](../../src/content/docs/security/data-loss/02-small-exports.md) · [영](../../src/content/docs/en/security/data-loss/02-small-exports.md) | [대량 다운로드만 감시하면 충분할까?](../../labs/security/decisions/11-small-exports/plan.json) | SI-4, AU-6.3 | 우선 조사 3 · 일반 검토 3 · ? 1 | 별도 판정식 |
| 12 [한](../../src/content/docs/security/assurance/02-log-receipts.md) · [영](../../src/content/docs/en/security/assurance/02-log-receipts.md) | [보안 로그가 수집되고 있다는 것을 어떻게 검증할까?](../../labs/security/decisions/12-log-receipts/plan.json) | AU-5, AU-12, AU-8 | 통과 3 · 조치 필요 4 · ? 1 | 별도 판정식 |
| 13 [한](../../src/content/docs/security/architecture/04-outage-policy.md) · [영](../../src/content/docs/en/security/architecture/04-outage-policy.md) | [보안 시스템이 장애를 일으키면 업무를 멈춰야 할까?](../../labs/security/decisions/13-outage-policy/plan.json) | SC-24, CP-2 | 진행 3 · 거절 1 · ? 3 | 별도 판정식 |
| 14 [한](../../src/content/docs/security/data-loss/03-changed-file.md) · [영](../../src/content/docs/en/security/data-loss/03-changed-file.md) | [승인받은 파일인데 왜 반출을 차단해야 할까?](../../labs/security/decisions/14-changed-file/plan.json) | AC-4, SI-10 | 전송 3 · 거절 3 · ? 1 | 별도 판정식 |
| 15 [한](../../src/content/docs/security/identity/02-needed-rights.md) · [영](../../src/content/docs/en/security/identity/02-needed-rights.md) | [최소 권한은 어떻게 검증할 수 있을까?](../../labs/security/decisions/15-needed-rights/plan.json) | AC-6, AC-6.7 | 유지 3 · 회수 검토 3 · ? 1 | 별도 판정식 |
| 16 [한](../../src/content/docs/security-detection/06-technique-evidence.md) · [영](../../src/content/docs/en/security-detection/06-technique-evidence.md) | [MITRE ATT&CK 매핑이 많으면 탐지 범위도 넓을까?](../../labs/security/decisions/16-technique-evidence/plan.json) | CA-2, SI-4 | 검증됨 2 · 검증 실패 2 · ? 2 | 별도 판정식 |
| 17 [한](../../src/content/docs/security/assurance/03-denominator.md) · [영](../../src/content/docs/en/security/assurance/03-denominator.md) | [탐지율 95%라는 수치를 믿어도 될까?](../../labs/security/decisions/17-denominator/plan.json) | CA-2, CA-7 | 입증 2 · 미탐지 또는 제외 2 · ? 1 | 별도 판정식 |
| 18 [한](../../src/content/docs/security/agents/02-document-boundary.md) · [영](../../src/content/docs/en/security/agents/02-document-boundary.md) | [AI 에이전트가 읽은 문서를 어디까지 신뢰해야 할까?](../../labs/security/decisions/18-document-boundary/plan.json) | AC-3, SI-10 | 실행 2 · 거절 4 · ? 1 | 별도 판정식 |
| 19 [한](../../src/content/docs/security/agents/03-approval-drift.md) · [영](../../src/content/docs/en/security/agents/03-approval-drift.md) | [사람이 승인하면 AI 에이전트의 실행을 신뢰할 수 있을까?](../../labs/security/decisions/19-approval-drift/plan.json) | AC-3, CM-3 | 실행 2 · 재승인 필요 4 · ? 1 | 별도 판정식 |
| 20 [한](../../src/content/docs/security/architecture/05-intervene.md) · [영](../../src/content/docs/en/security/architecture/05-intervene.md) | [차단해야 할까, 탐지하고 조사해야 할까?](../../labs/security/decisions/20-intervene/plan.json) | IR-4, RA-3 | 즉시 거절 3 · 현재 요청 차단 안 함 3 · ? 1 | 별도 판정식 |
| 21 [한](../../src/content/docs/security/architecture/02-second-control.md) · [영](../../src/content/docs/en/security/architecture/02-second-control.md) | [보안 장비를 하나 더 추가하면 얼마나 안전해질까?](../../labs/security/decisions/21-second-control/plan.json) | SC-7, CA-2 | 차단 4 · 통과 3 · ? 1 | 별도 판정식 |
| 22 [한](../../src/content/docs/security/architecture/03-network-boundary.md) · [영](../../src/content/docs/en/security/architecture/03-network-boundary.md) | [네트워크를 분리하면 어디까지 보호할 수 있을까?](../../labs/security/decisions/22-network-boundary/plan.json) | SC-7, AC-3, AC-4 | 조회 허용 2 · 거절 4 · ? 1 | 별도 판정식 |
| 23 [한](../../src/content/docs/security/identity/03-combined-roles.md) · [영](../../src/content/docs/en/security/identity/03-combined-roles.md) | [권한이 각각 적절해도 합쳐지면 문제가 될까?](../../labs/security/decisions/23-combined-roles/plan.json) | AC-5, AC-6 | 충돌 3 · 충돌 없음 3 · ? 1 | 별도 판정식 |
| 24 [한](../../src/content/docs/security/identity/04-service-owner.md) · [영](../../src/content/docs/en/security/identity/04-service-owner.md) | [서비스 계정은 누가 책임져야 할까?](../../labs/security/decisions/24-service-owner/plan.json) | AC-2, IA-5, PS-5 | 갱신 2 · 시정 필요 4 · ? 1 | 별도 판정식 |
| 25 [한](../../src/content/docs/security/identity/05-temporary-admin.md) · [영](../../src/content/docs/en/security/identity/05-temporary-admin.md) | [임시로 부여한 관리자 권한은 정말 임시일까?](../../labs/security/decisions/25-temporary-admin/plan.json) | AC-2.2, AC-2.7, AC-12 | 실행 3 · 거절 4 · ? 1 | 별도 판정식 |
| 26 [한](../../src/content/docs/security/data-loss/04-receipt-evidence.md) · [영](../../src/content/docs/en/security/data-loss/04-receipt-evidence.md) | [파일 전송에 성공했다면 정보 유출이 발생한 것일까?](../../labs/security/decisions/26-receipt-evidence/plan.json) | AU-3, IR-4, AC-21 | 범위 밖 저장 확인 4 · 해당 없음 2 · ? 1 | 별도 판정식 |
| 27 [한](../../src/content/docs/security/data-loss/05-handover.md) · [영](../../src/content/docs/en/security/data-loss/05-handover.md) | [퇴직 예정자의 정보 반출은 어떻게 조사해야 할까?](../../labs/security/decisions/27-handover/plan.json) | AC-21, PS-4, IR-4 | 조사 3 · 범위 내 3 · ? 1 | 별도 판정식 |
| 28 [한](../../src/content/docs/security/assurance/04-joint-misses.md) · [영](../../src/content/docs/en/security/assurance/04-joint-misses.md) | [보안 시스템 두 개가 같은 위협을 탐지하면 더 안전할까?](../../labs/security/decisions/28-joint-misses/plan.json) | SI-4, CA-2 | 경보 6 · 제외 2 · ? 0 | 정답 전사 |
| 29 [한](../../src/content/docs/security/agents/04-delegation-chain.md) · [영](../../src/content/docs/en/security/agents/04-delegation-chain.md) | [여러 AI 에이전트가 협업하면 권한은 어떻게 전달해야 할까?](../../labs/security/decisions/29-delegation-chain/plan.json) | AC-6, AC-3 | 실행 1 · 거절 5 · ? 1 | 별도 판정식 |
| 30 [한](../../src/content/docs/security/agents/05-trace-outcomes.md) · [영](../../src/content/docs/en/security/agents/05-trace-outcomes.md) | [AI 에이전트가 실행한 작업은 어디까지 추적할 수 있을까?](../../labs/security/decisions/30-trace-outcomes/plan.json) | AU-3, AU-6.3, IR-5 | 단일 처리 입증 3 · 입증 조건 불충족 2 · ? 2 | 별도 판정식 |
| 31 [한](../../src/content/docs/security-detection/07-rule-lifetime.md) · [영](../../src/content/docs/en/security-detection/07-rule-lifetime.md) | [탐지 룰에도 수명이 있을까?](../../labs/security/decisions/31-rule-lifetime/plan.json) | CA-7, SI-4, CM-3 | 유지 2 · 수정 후 재시험 4 · ? 1 | 별도 판정식 |
| 32 [한](../../src/content/docs/security/assurance/05-exception-expiry.md) · [영](../../src/content/docs/en/security/assurance/05-exception-expiry.md) | [보안 예외는 언제부터 위험해질까?](../../labs/security/decisions/32-exception-expiry/plan.json) | CA-5, CA-7, AC-2.2 | 예외 적용 3 · 기본 통제 적용 4 · ? 1 | 별도 판정식 |
| 33 [한](../../src/content/docs/security/data-loss/06-existing-copies.md) · [영](../../src/content/docs/en/security/data-loss/06-existing-copies.md) | [유출된 파일의 접근 권한을 회수하면 대응이 끝날까?](../../labs/security/decisions/33-existing-copies/plan.json) | AC-3.8, AC-21, IR-4 | 범위 내 종결 2 · 조치 계속 3 · ? 2 | 별도 판정식 |
| 34 [한](../../src/content/docs/security/agents/06-agent-stop.md) · [영](../../src/content/docs/en/security/agents/06-agent-stop.md) | [AI 에이전트를 중지하면 이미 시작된 작업도 멈출까?](../../labs/security/decisions/34-agent-stop/plan.json) | IR-4, AC-3.8, AU-6 | 종결 2 · 대응 계속 4 · ? 1 | 별도 판정식 |
| 35 [한](../../src/content/docs/security/architecture/06-restore-test.md) · [영](../../src/content/docs/en/security/architecture/06-restore-test.md) | [백업에 성공했다면 복구도 가능할까?](../../labs/security/decisions/35-restore-test/plan.json) | CP-9.1, CP-10.2 | 재개 2 · 재개 보류 4 · ? 0 | 별도 판정식 |
| 36 [한](../../src/content/docs/security/assurance/06-quarter-evidence.md) · [영](../../src/content/docs/en/security/assurance/06-quarter-evidence.md) | [지난 분기 동안 보안 통제가 정상적으로 작동했다고 어떻게 입증할까?](../../labs/security/decisions/36-quarter-evidence/plan.json) | CA-7, AU-6, CA-2 | 입증 3 · 불일치 2 · ? 1 | 별도 판정식 |

## 병합 전에 남은 확인

1. 두 언어에서 위 표의 대표 판단 외에 남은 각 사실, 표의 숫자, 코드 설명을 원전 문단·버전·구독 조건 또는 원본 결과에 연결한다. 같은 단어나 숫자가 있다는 이유로 일치 판정을 내리지 않는다.
2. 실험 요약만으로 분모·비교 조건·예외가 확인되지 않는 문장은 해당 조건으로 다시 실행하거나 결론을 확인 가능한 범위로 좁힌다. 관측 기록과 설명을 함께 수정한 뒤 재심한다.
3. 편별로 공통·컬렉션별 지침의 적용 여부와 근거를 확인한다. 한영 원고의 권고 강도와 반례, 실습 동선, 초독자 이해도까지 검토해 미결 항목이 없을 때만 병합 조건을 충족한다.
