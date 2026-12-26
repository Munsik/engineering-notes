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

## 2026-12-22 · 취소와 재시도

- V01 change/10-data-migration.md main 8261b4a와 PR 3050eb7의 문체·용어·출처·보안 기준을 대조했다. 49개에서 54개로 늘어난 PR 기준으로 검토했다. 한영 변경 색인의 플랫폼 행과 구버전 질문은 모두 10으로 이어진다. 04의 새 쓰기 세대와 08의 복귀 가능 시점에 이번 글의 거래별 대사를 연결했다. 열린 #101·102에 대상 경로 변경이 없었다. 본문 CC BY 4.0, 코드 MIT와 PR의 제3자 예외를 구분했다. 실제 공개 시점의 고지는 재확인할 사항이다.

[한국어](https://github.com/Munsik/engineering-notes/commit/c57e616e19cb4e9f8629efc9a29a21fe3fcf3c37) · [영어](https://github.com/Munsik/engineering-notes/commit/86ade02a37a1544aa8d2dec8767c9913c8612d4e) · [출처 32개](batch-move-sources.tsv) · [비교 계획](../../../labs/editorial-103/retries-and-revisions/plan.ko.md) · [실행과 재집계](../../../labs/editorial-103/retries-and-revisions/README.ko.md)

기존의 충돌 목록만으로는 취소를 되돌려도 되는지, 재시도가 중복을 만들었는지 알 수 없었다. 원장이 A 취소와 B 결제를 요구할 때 두 일반 인덱스 모두 2건이다. 기본 쓰기는 한 건을 잘못 되돌렸고 create는 취소를 보존했다. 책임자가 건수 일치로 전환을 요구해도 전자는 보류한다. 원장이 정정돼 A가 결제라면 선택이 뒤집힌다. 실무자가 같은 ID라서 안전하다고 해도 일반 스트림의 쓰기 대상이 바뀌면 충돌 없이 두 건이 남았다. 검색 반영 뒤 전체에서 거래별 인덱스와 ID를 남긴다. 동시 쓰기를 막거나 시계열 모드에 적용하는 시험은 하지 않았다.

### C45 수치별 재심

- [원격 복사](https://www.elastic.co/docs/reference/elasticsearch/rest-apis/reindex-indices)의 PIT 기준 7.10과 기본 버퍼 100mb, [작업 조회](https://www.elastic.co/docs/api/elasticsearch/operation/operation-get-reindex)의 Stack 9.5+, [복원 표](https://www.elastic.co/docs/deploy-manage/tools/snapshot-and-restore)의 9.6 대상 5.x·6.x·7.x 각주를 한영 본문과 대조했다. [자체 관리 구독표](https://www.elastic.co/pdf/subscriptions-2026-12-07.pdf) 3쪽 archive와 searchable snapshots의 Enterprise 표시를 확인했다. Trial 시험으로 다른 구독을 추정하지 않았다.
- 예시 호스트·포트 9200, size 2000, 검색 size 0, 서울 10월 1일 이상 11월 1일 미만, 10월 31일 거래의 다음 날 도착은 예시다. [경계 검산](../../../labs/editorial-103/udp-and-cutover/trial.py)의 주문 4개 중 두 건씩 선택해 UTC 12, 서울 6을 얻었다. 서울 범위에서 자정 주문이 UTC 기준 9월 30일로 묶였고 서울 집계는 1일 2, 31일 4였다.
- [원격 생성기](../../../labs/repeat-96/remote.py)의 순번 1~5000 중 4500건, 2000건 단위 3배치다. [응답 대사](../../../labs/editorial-103/retries-and-revisions/recount.py)에서 최초 생성 4500·충돌 0·276/179 ms, 재시도 생성 0·충돌 4500·71/45 ms, 네 번 모두 4500건과 합 10127250을 확인했다. Hosted 두 회차에서 ID 0을 1에서 99로 바꾼 뒤 41/41 충돌, 합계 219→317→219를 확인했다. 분모 0이나 미상일 때 비율은 보류한다. [부분 중첩](../../../labs/editorial-103/boundaries/verify.py)은 ID 3개 중 1개가 겹쳐 두 건 생성과 한 건 충돌 또는 갱신을 대조했다. 앞선 9.5.5는 요약만 인용했다.
- 새 일반 인덱스와 스트림 실험은 각각 별도 노드 두 회차로 대조했다. 양쪽 원고의 A와 B 상태, 충돌과 사본 수, 재시도 순서가 응답과 같았다. 회차 사이 건수와 상태 차이는 0이었다. 과거 응답을 복원했다는 주장이 없어 C45를 확인한다. C13은 과거 개별 응답이 없어 유지한다. C06·08·21·42~44는 OpenSearch 조합, 배포별 기능과 인용 전체를 확인할 때까지 보류한다.

[모델 응답](coverage36-move-reader.jsonl)과 [질문](section-questions.tsv)의 coverage36-move는 새 소절만 제시했다. 기본 쓰기의 결제 복귀 Y, rollover 후 한 건만 남음 N, 운영 원격 복사 시간 U의 선택과 설명이 두 언어에서 맞았다. 요점과 전환 조건은 변경 전과 동일해 C26의 기존 근거를 유지한다. 실제 독자·최종 승인 미확인.

### 로컬 화면 재심

한영 각 320px와 1280px에서 일반 진입, 표 4개의 마지막 셀, 언어 전환, 도입과 실험 결과의 요점 링크, 요점 직접 진입을 확인했다. 페이지 가로 넘침 0px, 도식 2개 렌더링, 본문 이미지 0개다. 390px 한영 요점 화면에서 문장과 수치가 잘리지 않았다. 이 글에는 예측과 초기화를 조작하는 별도 웹 실습이 없다. 링크한 실험 원본과 발행 사이트는 별도다. 빌드·링크·SEO·번역 검사를 통과했다. 최종 승인은 보류한다.

### 2026-12-23 · 삭제와 날짜 정정

[한국어와 번역 기준](https://github.com/Munsik/engineering-notes/commit/f993d1c8b39e55a2308f36b020df2275c43a7d42) · [영어](https://github.com/Munsik/engineering-notes/commit/95e1f8dfcedfd8288f48e8baae7187698ad8d330) · [실행 계획](../../../labs/editorial-103/bulk-and-deletes/plan.ko.md) · [원본 1629](../../../labs/editorial-103/bulk-and-deletes/README.ko.md)

두 차례 모두 자체 관리형 Elasticsearch 9.6.0 Trial 단일 노드를 새로 띄웠다. 합성 입력, 기본 샤드 하나와 복제본 0개를 고정했다. run1.json과 run2.json을 check.py로 다시 읽어 요청 순서, 응답과 최종 문서를 대조했다. 시간과 조회 순서는 비교 대상에서 뺐다. Trial 사용은 기능별 최소 구독의 근거로 쓰지 않았다.

- C08 · [4-10](../../collections/04-change-management.md)의 시간 범위, 원장, 충돌 목록과 재시도 기준을 [출처표](batch-move-sources.tsv)에 대조했다. 1296·1401의 범위와 일별 집계는 같은 시간대와 시작 포함·끝 제외 조건으로 비교한다. 새 실험의 경계는 UTC다. 153·411의 source.query가 선택한 문서만 복사하며 data stream에는 create가 필요하다. 원격 복사는 slicing을 지원하지 않으며 힙 버퍼 기본 상한은 100MB다. 1399의 작업 조회는 9.5 이상이며 monitor, monitor_reindex, manage_reindex 권한 중 하나가 필요하다. 1403은 필요한 remove 동작마다 must_exist를 둔다. 219의 생성 버전 호환성과 1380의 자체 관리형 구독표 3쪽에서 archive와 searchable snapshots의 Enterprise 조건을 구별했다. 과거 Hosted 9.5.5 개별 응답과 실제 OpenSearch 플러그인 조합은 확인 필요다.
- 기존 취소 사례는 대상에만 바뀐 값을 다뤘다. 1615의 저장 응답을 재검산해 기본 덮어쓰기와 create 충돌이 달랐음을 확인했다. 새 1629는 원본의 C를 삭제한 removed와 1월 2일로 옮긴 corrected를 비교했다. 각 회차에서 첫 복사 total/created/updated/deleted는 2/2/0/0, 재복사는 1/0/1/0으로 조건 간·회차 간 차이 0이다. 두 대상에는 A·C가 남았다. 삭제 기록을 확인한 경우만 대상에서 C를 지워 양쪽 모두 A 한 건이 됐다. 정정분의 실제 재처리와 원격 전환은 시험하지 않았다.
- 책임자가 재복사 성공으로 전환하자고 해도 원본 변경 기록을 빼면 오래된 C를 놓친다. 실무자가 조회에서 빠진 C를 일괄 삭제하자고 하면 날짜 정정 사례에서 유효 거래가 사라진다. 변경 위치와 새 날짜의 값까지 맞춰야 보류를 풀 수 있다.
- V08 change/10-data-migration.md · 건수와 일 매출이 엇갈린 도입, 검증과 전환 순서의 제목을 두 언어로 재독했다. 복사 API의 처리 범위와 전환 담당자가 결정할 삭제를 구별했다. 한국어의 삭제 확인 조건과 영어의 Only after, 1일·2일과 대상 상태가 대응한다.
- [본문 독해](section43-move-reader.jsonl)와 [문항](section-questions.tsv)의 section43-move에서 재복사로 자동 삭제 N, 정정 후 대상에 C 잔존 Y, 복사 시간 U의 답과 근거가 한영 6/6 일치했다. 모델 대리 시험이다. 기존 요점은 유지했다. 실제 독자 미확인. V04·05·07·09·11과 C06·13·21·42·43·44에는 지원 범위, 과거 원본과 모든 링크의 문장별 확인이 남았다. 승인 보류.

03:37:52~03:41:14 최종 원고를 합쳐 빌드하고 링크 251쪽, SEO 250쪽, 번역과 저장된 응답 검사를 마쳤다. 로컬에서 한영 각 320·1280px 일반 진입과 언어 전환, 요점 링크와 직접 진입, 도식 2개와 표 4개의 마지막 셀을 확인했다. 페이지 가로 넘침은 0px였다. 390px 요점 화면도 직접 읽었다. 별도 조작형 웹 실습은 없으며 실사이트는 미확인이다.

## 2026-12-24 후속 대조

- V11 change/10-data-migration.md 서울 10월의 시작 포함·끝 제외, 첫날 누락과 불완전 응답, ID가 거래별로 다를 때와 같은 거래의 판본일 때를 양쪽에서 확인했다. 표 4개와 도식 2개, 도입·결과 링크와 요점 직행, 언어 전환을 대조했다.

[시험과 한계](batch70-review.md). 두 글에 조작형 웹 실습은 없다. 실제 독자는 미확인이다.

## 2026-12-24 · 식별자 재심

- V11 change/10-data-migration.md PIT 7.10 경계, 15분 기본값, 일반 인덱스에서 두 원천을 순차 복사한 결과와 데이터 스트림 예시의 create를 구분했다. 320·1280px 일반 진입과 요점 직행, 표와 도식, 언어 전환을 확인했다. 실제 독자는 미확인이다. [근거와 한계](batch86-review.md).

## 104회차 후속

[104회차 검토](batch104-review.md)에서 개별 응답이 없는 9.5.5 점검을 기준 절에서 빼고 본문 수치를 저장 응답으로 두 번 재검산했다. 요점과 질문은 바꾸지 않았다. 위 V01·02·03·06·08·10·11의 범위는 이 수정과 겹치지 않으며 V11은 최종본 화면으로 다시 확인했다. V04·05·07·09와 C42는 미결이다.

## 107회차 후속

- V07 change/10-data-migration.md 입력과 코드는 저자 실험(labs, MIT)이고 그림은 본문 Mermaid 두 개다. 외부 화면·데이터를 쓰지 않았다. [107회차 검토](batch107-review.md)
- V09 change/10-data-migration.md 네 형식과 31b 진단이 한영 모두 기대 N이고 추가 응답이 원장 대조를 첫 확인으로 꼽았다. 320·1280px 일반 진입과 직접 진입을 확인했다. 모델 대리 독해이며 실제 독자는 미확인이다. [107회차 검토](batch107-review.md)

## 2026-12-26 · 효과 주장과 출처 계보 재심

- V04 change/10-data-migration.md · 2026-12-26 Elastic·OpenSearch 원문 18개를 다시 받아(모두 200, 12-25 기록 10개 해시 동일) 정의·의무(_source 필수, data stream의 op_type create, 설정 미복사, archive의 Get·쓰기 미지원, archive·searchable snapshot Enterprise, Hosted whitelist 기본값과 지정 시 대체, 조회 권한 3종)와 구현 동작(원격 7.10 이상 PIT·scroll 무시·keep_alive 15분은 Stack 9.5+ 경로, 원격 slicing 미지원·100mb 버퍼, get-reindex 9.5+ GA, 호환성 표 9.0.0–9.6.0 행, date_histogram 기본 범위)을 9.6.0 자체 관리형·Hosted·Trial 합성 실측과 나눴다. 효과 주장(archive의 가끔 조회 적합, pipeline 재변환, 대용량 분리·표본 시간 추정, 루프백 처리량 일반화 부정)은 공식 문구 귀속 또는 조건부 권고이고 실측 수치는 회차에 한정된다. 2023–2026 동료 심사 연구는 Elasticsearch 이관 대사와 직접 맞는 것을 찾지 못했고(IJACSA 2026 NoSQL 검증 이관은 같은 방향, Aion 2025는 무관) 반대 결과도 없었다. preprint는 근거로 쓰지 않았다. 문헌 탐색은 일반 웹 검색 기준이며 학술 데이터베이스를 직접 조회하지 않았다. 문헌 탐색은 일반 웹 검색 기준이며 학술 데이터베이스를 직접 조회하지 않았다. [128회차](batch128-review.md)
