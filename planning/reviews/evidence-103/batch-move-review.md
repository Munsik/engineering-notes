# 변경 관리 10 · 이관 뒤 읽기를 언제 바꿀까

2026-12-21 · cfb9d62 · [한국어](../../../src/content/docs/change/10-data-migration.md) · [영어](../../../src/content/docs/en/change/10-data-migration.md)

- V02 change/10-data-migration.md 이관 담당자는 문서 수가 같은데 매출이 다르면 무엇을 먼저 볼까? 충돌한 거래는 덮어써도 될까? 기존 쓰기는 언제 멈출까? [변경 08](../../../src/content/docs/change/08-major-upgrade.md)의 복구 가능 범위와 [수집 05](../../../src/content/docs/ingest/05-count-reconciliation.md)의 누락·중복 판정에 원장 대비 거래별 값과 취소 대사를 추가했다. 조회 전환을 보류할 조건을 기존 글에 보강했다. 회선 성능과 실제 OpenSearch 조합의 호환성은 범위 밖이다.
- V03 change/10-data-migration.md [한국어](../../../src/content/docs/change/index.md)와 [영어](../../../src/content/docs/en/change/index.md)에서 변경 대상별 원본을 찾고 복귀 가능 여부를 확인하는 경로를 대조했다. 플랫폼 이관 방법 표와 질문 목록은 각각 10 한 곳으로 이어진다. 08에서 정한 복구 기준을 적용하고, 거래별 차이와 마지막 처리 위치, 새 쓰기 검증 결과를 남긴다. 11은 버전을 올린 뒤 첫 쓰기 등에서 달라질 동작을 별도로 확인한다.
- V06 change/10-data-migration.md 업무 기준은 같은 마감 시점에 원장이 승인한 거래 내역이다. 시스템은 생성·충돌·갱신과 합계를 보여 준다. 41건의 합계가 219로 돌아왔다는 사실만으로 99를 덮어써도 됐다고 판정할 수 없다. 합성 순번에 실제 매출이나 승인 원장은 없다. 지연 도착, 취소와 삭제의 최종 반영 및 업무 재개는 미확인이다.
- V10 change/10-data-migration.md 책임자가 이중 쓰기 비용을 줄이자고 해도 새 경로에서 거래를 확인하기 전에 기존 쓰기를 끄면 유일한 기록을 잃을 수 있다. 실무자가 거래 시각 하나로 기간을 나누자고 해도 10월 31일 거래가 복사 종료 뒤 11월 1일에 도착하면 두 경로에서 빠질 수 있다. 복사 전 변경 기록의 위치를 남기고 마지막 지연분까지 대사해야 한다. 조회를 되돌릴 때도 원본이 최신인지 확인한다. 두 반례는 조건을 빼 본 논리 검토이며 실제 장애 시험과 외부 심사는 미실시다.

## 원본 재검산

세 자료의 두 회차를 각각 다시 계산했다. 같은 파일을 두 번 읽은 검산 결과는 같았다. [이전 Hosted 9.5.5 요약](../../../labs/change/README.md)은 원격 연결을 생략한 네 요청의 결과만 남아 있다. 현재 원고의 날짜 조건과 [예전 Console 명령](../../../labs/change/data-migration.console)을 분리했다.

| 대조 대상 | 확인한 범위 |
| --- | --- |
| [원격 복사 코드](../../../labs/repeat-96/remote.py)와 [두 회차](../../../labs/repeat-96/local-remote.json) | 9.6.0 두 클러스터의 일반 인덱스. 5,000건 중 4,500건 대상, 배치 크기 2,000건, 요청마다 3배치다. 두 번 모두 최초 생성 4,500건과 충돌 0건, 재시도 생성 0건과 충돌 4,500건이다. 매 요청 뒤 4,500건, 순번 합계 10,127,250을 확인했다. 첫 복사의 응답 took은 276/179 ms, 재시도는 71/45 ms로 각각 97 ms와 26 ms 차이다. |
| [Hosted 입력](../../../labs/repeat-96/console.py)의 reconcile과 [응답](../../../labs/repeat-96/ech-migration.json) 0~7·8~15 | 각 회차의 원래 순번 합 219에서 ID 0의 값 1을 빼고 99를 더하면 317이다. 두 번 다 첫 복사, 충돌을 계속 처리한 재시도, 덮어쓰기 직후의 합은 219, 317, 219였다. 건수는 모두 41이고, 재시도 충돌은 41건이었다. 마지막 요청도 충돌 처리 옵션은 유지했다. 바꾼 것은 목적지 쓰기 방식이다. |
| [일부 ID 충돌](../../../labs/editorial-103/boundaries/cases.py)과 [1회](../../../labs/editorial-103/boundaries/run1.ndjson)·[2회](../../../labs/editorial-103/boundaries/run2.ndjson) 21~28행 | 두 번 모두 create는 생성 2건, 갱신 0건, 충돌 1건, ID 1의 값 99다. 기본 쓰기는 각각 2건, 1건, 0건, 값 1이다. 대상 전체를 다시 센 기록이 없어 응답 total을 최종 저장 수로 쓰지 않았다. |

## 기획과 근거

C05 · [기획 4-10](../../collections/04-change-management.md)이 지정한 본문의 참고 문서 다섯 개를 대조했다. [원격 복사](https://www.elastic.co/docs/reference/elasticsearch/rest-apis/reindex-indices)의 원본 쿼리 전달, PIT와 scroll 조건, slicing 제한 및 버퍼 크기를 확인했다. [Hosted 사설 CA](https://www.elastic.co/docs/manage-data/migrate/migrate-from-a-self-managed-cluster-with-a-self-signed-certificate-using-remote-reindex) 2~4단계의 번들과 신뢰 설정을 구분했다. [복원 호환성](https://www.elastic.co/docs/deploy-manage/tools/snapshot-and-restore)의 9.0.0~9.6.0 열과 각주 1·2에서 5·6과 7의 생성 버전을 나누고 [구버전 읽기](https://www.elastic.co/docs/deploy-manage/upgrade/deployment-or-cluster/reading-indices-from-older-elasticsearch-versions)의 조회 제약과 [searchable snapshots](https://www.elastic.co/docs/deploy-manage/tools/snapshot-and-restore/searchable-snapshots)의 구독을 확인했다.

C07 · [자체 관리형 구독표](https://www.elastic.co/pdf/subscriptions-2026-12-07.pdf) 1쪽 열과 3쪽 Data management의 Searchable snapshots 및 Snapshot as simple archives 두 행에서 Enterprise에만 표시가 있다. 일반 복원과 구분했다. Hosted 구독 등급이나 다른 플러그인의 연동 권한으로 확대하지 않는다.

[Reindex API](https://www.elastic.co/docs/api/elasticsearch/operation/operation-reindex)의 권한과 기본 충돌 중단, [9.5 릴리스](https://www.elastic.co/docs/release-notes/elasticsearch)의 전용 관리 API, [작업 상태](https://www.elastic.co/docs/api/elasticsearch/operation/operation-get-reindex)의 조회 권한·404, [별칭 변경](https://www.elastic.co/docs/manage-data/data-store/aliases)의 부분 실패와 remove 조건을 대조했다. [조회 범위](https://www.elastic.co/docs/reference/query-languages/query-dsl/query-dsl-range-query)와 [집계 시간대](https://www.elastic.co/docs/reference/aggregations/search-aggregations-bucket-datehistogram-aggregation)를 맞췄다. 두 언어에서 복사와 검증 요청의 시작·끝은 UTC 2026년 9월 30일 15시 이상, 10월 31일 15시 미만이다. 날짜 변환은 로컬 계산이다.

C47 · 도입에서 매출 차이를 먼저 제시하고, 읽기 전환과 기존 쓰기 중지를 구분했다. 양쪽의 예외·행동 순서와 첫 조치를 대조했다. 양쪽 모두 em dash가 없고 초안 외부 주소 27개가 일치했다. 통합 시 새 실험 링크 한 개를 양쪽에 추가했다.

기능 상태, 모든 기본값과 인용의 세부 근거, 플러그인 조합, 9.5.5의 원본 응답과 수치 전수 재심은 남는다. 원본 재계산을 신규 제품 실행으로 세지 않는다.

## 통합 재심 · 2026-12-21

[실행 기준과 원본](../../../labs/editorial-103/udp-and-cutover/README.ko.md) · [편별 출처와 해시](batch-move-sources.tsv) · 한국어 [ea73d33](https://github.com/Munsik/engineering-notes/commit/ea73d3350584e8010d918499ae0b8fd7056bea82) · 영어 [e1fb197](https://github.com/Munsik/engineering-notes/commit/e1fb1972a027800a650c11a946d1d52448d0ccc3)

서울과 UTC의 10월 범위가 두 건씩 골랐지만 각각 ID 1·2와 2·3이었다. 두 번 모두 합계는 6과 12였다. 서울 기준 조회만 적용하면 첫 주문이 UTC 9월로 집계됐다. 조회와 집계가 모두 서울 기준일 때만 10월 1일과 31일에 기대값 2와 4가 나왔다. 원고는 명시한 UTC 오프셋을, 시험은 range의 time_zone을 사용했다. 시험은 일반 인덱스에서 create 재시도 기본값으로 HTTP 409, proceed로 HTTP 200과 충돌 4건을 두 번 확인했다. 원격 데이터 스트림이나 OpenSearch 연동 성공으로 확대하지 않는다.

C26 · 매출이 다를 때 문서 수를 믿고 전환해도 되는지 묻는 모델 단답과 이유 포함 답은 모두 N이었다. 두 언어 자유 응답은 거래 원장과 대사하도록 했다. 한국어는 보류를 명시하지 않아 실제 독자의 첫 조치 확인이 남는다. 본문의 보류 조건과 원장 확인 순서가 일치해 기존 C26의 근거를 유지한다.

[발췌 질문](section-questions.tsv)의 [최종 응답](batch-move-reader.jsonl)에서 기대 기호와 일치한 답은 6/6건이다.

[자유 응답](../../../labs/editorial-103/reader/after.jsonl), [단답](../../../labs/editorial-103/reader/transfer/responses.jsonl), [근거 포함](../../../labs/editorial-103/reader/transfer/explain.jsonl)을 분리했다. 질문과 본문 발췌의 해시가 같을 때 기존 응답을 재사용했다. 실제 초독자 시험은 미확인이다. 로컬 빌드에서 한영 본문 진입, 표 너비, 핵심 판단 링크와 언어 전환을 320px와 1,280px에서 확인했다. 본문에 별도 예측·초기화 위젯은 없다. 외부 실습과 실사이트는 미확인이다. 추가 기준 V02·03·06·10의 명시한 범위만 기록하고 최종 승인을 보류한다.
