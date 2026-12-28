# 데이터 설계 04 · 쓰기 분산을 확인할 때

2026-12-21 · 기준 7f1a678 · [한국어](../../../src/content/docs/data/04-shards-and-bulk.md) · [영어](../../../src/content/docs/en/data/04-shards-and-bulk.md)

## 판단과 검토 범위

- V02 data/04-shards-and-bulk.md 한 노드에 쓰기가 몰린 운영자는 요청을 더 키울지, 다른 노드로 primary를 나눌지, 공용 stream이 테넌트별 권한을 지킬 수 있을지 판단해야 한다. 03의 문서당 크기 추정 뒤에 실제 쓰기 분포가 추가된다. 배치 전후의 노드별 색인 건수와 거절 증가분을 남기고 05에서 보관 기한과 저장 위치를 고른다. 이번 개정에서 장비 대수와 한계 부하는 정하지 않는다.
- V06 data/04-shards-and-bulk.md [단일 노드 원본](../../../labs/data/shards-and-bulk/results/C_skew.json)의 shard 3은 문서 148,993/200,000건, 누적 색인 시간 5,299/7,119 ms다. 각각 74.5%, 74.4%다. 생성 코드 exp_c는 70% 확률로 값을 덮어쓰며 원래 tenant도 같은 값일 수 있다. 한 번의 관측이므로 다른 노드의 CPU와 대기열을 예측하는 문장을 삭제했다. 접근 권한과 삭제 기한 검증도 이 시험에는 없다.
- V10 data/04-shards-and-bulk.md 책임자가 처리량 중앙값 7.1% 상승을 증설 근거로 쓰려 할 때, 세 노드를 고정한 채 primary 수만 바꿨고 먼저 실행한 조건이 네 쌍 모두 빨랐다는 점을 확인했다. 실무자가 순서만 바꿔도 이득이 남는다고 가정하면 [10만 건 여섯 쌍](../../../labs/editorial-103/ech/crossover.json) 중 단일 primary 위치가 C일 때 두 번 모두 결론이 뒤집힌다. 목표 지연이나 오류 예산을 지키지 못하면 증설 효과 판단을 보류한다. 원고와 분리한 모델 검토이며 외부 심사와 실제 독자 평가는 미확인이다.

## 증거와 수정 사유

C05의 컬렉션 1-4 공식 출처를 대조했다. [크기](https://www.elastic.co/docs/deploy-manage/production-guidance/optimize-performance/size-shards)의 10~50GB와 2억 건 미만은 초기 기준이다. [쓰기 성능](https://www.elastic.co/docs/deploy-manage/production-guidance/optimize-performance/indexing-speed)의 단일 shard에서 100건부터 두 배씩 늘리는 단계와 [대기열](https://www.elastic.co/docs/troubleshoot/elasticsearch/hotspotting)의 현재값·누적값을 분리했다. [노드별 배치 한도](https://www.elastic.co/docs/troubleshoot/elasticsearch/increase-shard-limit)를 넘겨 미할당된 shard도 열린 index라면 클러스터 한도에 들어간다.

[필터가 있는 별칭](https://www.elastic.co/docs/deploy-manage/security/limitations)은 문서 권한을 격리하지 못한다. [문서 수준 보안](https://www.elastic.co/docs/deploy-manage/users-roles/cluster-or-deployment-auth/controlling-access-at-document-field-level)의 읽기 전용 조건을 양쪽에 명시했다. [자체 관리형](https://www.elastic.co/pricing/self-managed)의 Platinum과 Enterprise 포함을 확인했다. ECH 실제 구독은 미확인이다. [routing 필수 조건](https://www.elastic.co/docs/reference/elasticsearch/mapping-reference/mapping-routing-field)을 대조해 기존 요청에서 routing을 빼자는 권고도 삭제했다.

[실험 코드](../../../labs/data/shards-and-bulk/run.py)에서 A의 write 거절은 조정 단계와 별개다. B의 실행 순서는 항상 분리 후 공용이다. 공용 처리량 비율은 14,285/4,285와 16,961/4,853으로 3.33배와 3.49배다. `labs/editorial-103`의 `bulk/replay.py`, `distribution/check.py`, `ech/check.py`를 각각 두 번 실행해 같은 출력임을 확인했다. 해당 성능 시험을 다시 실행하지 않았다.

원래 ILM 정책 응답과 9.5.5 구현 원문을 확인하지 못해 날짜 기본값과 메서드 단정을 삭제했다. [data stream lifecycle 설정](https://www.elastic.co/docs/reference/elasticsearch/configuration-reference/data-stream-lifecycle-settings)의 현재 기본값은 변경될 수 있다. API 예시 실행, 전체 권리와 등급별 조건, 장기 성능 비교, 나머지 근거와 최종 승인은 보류한다.

## 별도 검증

같은 관리자의 인덱스 조회 A 2건과 B 2건, 별칭 조회 A 2건을 두 번 확인했다. 고객별 권한 판정과는 별개다. [실행 전 계획](../../../labs/editorial-103/visibility/plan.ko.md) · [두 회차](../../../labs/editorial-103/visibility/README.ko.md) · [출처 목록](batch-bulk-sources.tsv)

[모델 응답](batch-bulk-reader.jsonl)은 한국어와 영어 각 세 문항의 단답이 예상과 일치했다. 발췌문과 질문만 제공했다. 동일 계정, 별칭 권한, 감사 일자를 물었다. 실제 초독자와 외부 심사는 미확인이다. 실습 화면은 별도 판정한다.

공통 시험과 별개로 두 언어의 320px·1280px 화면에서 표 끝 열, 본문 이동, 요점 링크 두 곳과 언어 전환을 확인했다. 새로 연결한 실험은 코드와 응답 파일을 제공한다. 웹 실습의 예측과 초기화 확인으로 세지 않았다.

## 2026-12-22 · 데이터 설계 04 재검토

[한국어 및 번역 기준](https://github.com/Munsik/engineering-notes/commit/a0630de0d24d3c713fb7eb4d32c6c3457c8fcafe) · [영어](https://github.com/Munsik/engineering-notes/commit/c4ef265d7449dacf0437edb778891cfc9735e48a) · [출처 ID와 해시](batch-bulk-sources.tsv) · [비교 전 계획](../../../labs/editorial-103/routing-and-restore/plan.ko.md) · [새 실행과 원본](../../../labs/editorial-103/routing-and-restore/README.ko.md)

- V01 data/04-shards-and-bulk.md main 8261b4a와 착수본 1bcd54f의 기준, 열린 PR 100·101·102와 작업 경로, 한영 색인과 본문, 관련 실험을 확인했다. 01의 세그먼트와 04의 쓰기 분산의 결정을 구분했다. [차이 기록](project-v1.md)대로 주 브랜치 49개와 PR의 추가 5개, 출처·문체·용어집과 권리 고지를 대조했다. 본문 CC BY 4.0, 코드 MIT와 상표·제3자 예외를 구분하며 공개 시점에 다시 본다. 보안 전용 시리즈의 경로는 변경하지 않았다.

새 실험은 368e4b1의 자체 관리형 Elasticsearch 9.6.0 Trial, 독립된 단일 노드 두 회차다. 데이터는 합성했고 각 단계에서 refresh 후 ID와 값을 확인했다. 시간과 노드 식별자는 일치 대상이 아니다. 인계 원안과 이후 개정은 7f1a678과 1bcd54f를 대조해 이미 고친 부분을 유지했다. 아래 검토는 기존 실험의 사전 설계가 아니다.

### 공용 구성과 재시도

C07 · 2026-12-22 기준 출처 566의 Index lifecycle management와 Data stream lifecycle은 Basic부터다. 1367·566과 567의 Field- and document-level security, 1619의 적용 단위와 1620의 Billing Overview를 대조했다. DLS는 자체 관리형 클러스터와 Hosted 조직 각각 Platinum·Enterprise에 포함된다. 자체 관리형 Platinum은 기존 고객 갱신·확장에 한한다. 실제 과거 조직의 구독 등급을 역으로 추정하지 않았다. 1045의 별칭 제한, 234의 읽기 전용 조건과 역할을 합칠 때의 OR를 반영했다. 관리자 한 명으로 확인한 1366의 필터 효과는 계정별 권한 증거로 쓰지 않았다.

운영 책임자의 반론은 건수가 일치해도 고객이 뒤바뀔 수 있다는 점이다. 1621의 access1·2에서 같은 전체 검색으로 A는 a1·a2, B는 b1·b2만 조회했다. A에 전체 읽기를 허용한 동안에는 네 건이 보여 금지한 B 문서가 두 건씩 노출됐다. 해당 역할을 제거해 원래 허용 목록을 회복했다. 두 회차 ID 차이는 없다. 쓰기와 삭제 기한은 따로 시험해야 한다.

적재 담당자의 반론은 같은 ID를 다시 쓰면 덮어쓴다는 것이다. run1·2에서 routing을 생략하자 선택 설정은 샤드 3과 2에 각각 ID 42가 남았고 정상 재시도 뒤에도 두 건이었다. 필수 설정은 HTTP 400으로 거절해 재시도 뒤 한 건이었다. 샤드가 같으면 첫 반례가 성립하지 않는다. 필수 설정이 잘못된 값을 검출하는지는 시험하지 않았다.

C47 · 한영 도입에서 한 샤드의 쏠림과 여러 샤드의 노드 집중을 구분했다. 영어 표의 모호한 단위를 요청당 샤드 작업 수로 바꾸고, 네 쌍 모두 먼저 실행한 쪽이 빨랐다는 조건을 중앙값 7.1% 앞에 두었다. 604·962의 후속 여섯 쌍은 세 쌍만 3개가 앞서고 중앙값은 1개 111,984건/초, 3개 110,134건/초다. 809의 분리/공용 저장량 64,059,920/38,528,172와 64,025,069/38,539,826은 둘 다 반올림해 1.66배다. 두 언어에서 중복 비율과 판정표 표현을 손봤고 em dash가 없다. bulk, distribution, ech의 보관값을 검산했다. 새 처리량 측정은 없다.

[문항](section-questions.tsv)과 [모델 응답](coverage37-bulk-reader.jsonl)에서 누락 거절, 사본 정리 여부, 처리량 정보 부족의 답과 이유가 양 언어 6/6 일치했다. 기존 요점과 다른 본문 발췌 시험이다. 실제 독자 미확인. C06·08·13·21·42·43·44는 기능 단계와 기본값, 과거 ILM 원본, 문장별 근거와 링크의 전체 대응 확인이 남았다. V02·06·10의 기존 범위 외 추가 항목과 승인은 보류한다.

### 이번 개정의 화면과 재검산

한국 시각 21:40:19~21:43:31에 두 편의 최종 원고를 함께 빌드하고 내부 링크 251쪽, SEO 250쪽, 한영 번역과 저장된 원본 검사를 마쳤다. 이 글은 한영 각 320px와 1280px에서 일반 진입, 표 12개의 마지막 셀, 언어 전환, 요점 링크 두 곳과 직접 진입, 도식 2개 표시를 확인했다. 페이지 가로 넘침은 0px다. 390px로도 요점 문장과 수치를 확인했다. 별도 대화형 웹 실습이 없는 글이다. 코드 재현과 모델 시험을 실제 독자나 발행 사이트 확인으로 세지 않았다.

### 2026-12-23 · 같은 409 뒤에 남은 값

[한국어와 번역 기준](https://github.com/Munsik/engineering-notes/commit/f993d1c8b39e55a2308f36b020df2275c43a7d42) · [영어](https://github.com/Munsik/engineering-notes/commit/95e1f8dfcedfd8288f48e8baae7187698ad8d330) · [실행 계획](../../../labs/editorial-103/bulk-and-deletes/plan.ko.md) · [원본 1629](../../../labs/editorial-103/bulk-and-deletes/README.ko.md)

두 차례 모두 자체 관리형 Elasticsearch 9.6.0 Trial 단일 노드를 새로 띄웠다. 합성 입력, 기본 샤드 하나와 복제본 0개를 고정했다. run1.json과 run2.json을 check.py로 다시 읽어 요청 순서, 응답과 최종 문서를 대조했다. 시간과 조회 순서는 비교 대상에서 뺐다. Trial 사용은 기능별 최소 구독의 근거로 쓰지 않았다.

- C08 · [1-4](../../collections/01-data-design.md)의 다섯 질문을 [출처표](batch-bulk-sources.tsv)와 대조했다. 211의 General sizing guidelines는 샤드당 10~50GB와 2억 건 미만을 권한다. 373의 Cluster shard limits는 열린 인덱스의 기본·복제 샤드를 센다. 일반·동결 노드당 각각 1,000·3,000을 곱한 생성 한도와 1070의 배치 한도를 구분한다. 1365의 cluster.lifecycle.default.rollover는 max_age=auto, max_primary_shard_size=50gb, min_docs=1, max_primary_shard_docs=200000000이다. 당시 logs ILM 응답은 확인 필요로 유지하고 현장 조회 명령만 제시했다. 209는 100·200·400건처럼 늘려 정체점을 찾는다. 173의 Serverless에서는 샤드와 라우팅을 직접 정할 수 없다. 1045의 alias 제한과 234의 문서 접근 통제, 566·567의 배포별 구독 범위는 기존 문단을 유지했다.
- 121의 items 순서와 errors, 1628의 기존 ID 충돌을 1629의 same·other와 대조했다. 기존 문단은 429 재시도만 다뤘다. 항목별 201·409·201, 최종 3건이 같아도 B의 입력 20에 대해 저장 20·90으로 갈렸다. 두 회차 사이 값과 상태 차이는 0이다. 429를 유발하거나 처리량을 비교하지 않았다. 1621의 기존 routing 사례는 저장 응답을 다시 검산했다. routing을 빼고 재시도하면 선택 설정에서 같은 ID 두 건, 필수 설정에서는 한 건이었다.
- 책임자는 세 건이면 완료하자고 할 수 있다. B의 원문을 빼면 90을 놓친다. 실무자는 20이면 중복이라고 할 수 있다. 금액이 같은 별개 거래를 배제할 수 없어 ID와 원문 대조를 남겼다. 대상이나 라우팅이 바뀌면 먼저 실제 저장 위치와 사본 수를 다시 확인한다.
- V08 data/04-shards-and-bulk.md · 한 노드에서만 대기열이 늘어난 도입부터 양 언어로 읽었다. 요청량과 샤드 분포를 구별하고 크기 기준, 실측, 운영 진단을 나눈 절 제목을 유지했다. Bulk와 shard의 관계에서 실패 항목을 요청 순서로 찾게 했다. 두 언어에서 같은 ID, 금액, 재전송 보류와 429 재시도 조건을 분리했다.
- [본문 독해](section43-bulk-reader.jsonl)와 [문항](section-questions.tsv)의 section43-bulk에서 409만으로 동일성 확정 N, 90 유지 Y, 두 번째 실행 속도 U의 답과 근거가 한영 6/6 일치했다. 모델 대리 시험이다. 기존 요점은 그대로다. 실제 독자 미확인. V03·04·05·07·09·11과 C06·13·21·42·43·44는 전체 주장별 출처·기능 상태와 과거 원본 등을 더 확인해야 한다. 승인 보류.

03:37:52~03:41:14 최종 원고를 합쳐 빌드하고 링크 251쪽, SEO 250쪽, 번역과 저장된 응답 검사를 마쳤다. 로컬에서 한영 각 320·1280px 일반 진입과 언어 전환, 요점 링크와 직접 진입, 도식 2개와 표 12개의 마지막 셀을 확인했다. 페이지 가로 넘침은 0px였다. 390px 요점 화면도 직접 읽었다. 별도 조작형 웹 실습은 없으며 실사이트는 미확인이다.

## 2026-12-24 후속 대조

- V11 data/04-shards-and-bulk.md 한영 본문의 7일, 9+2와 10+1, 빈 인덱스와 문서 수 예외를 비교하고 표 12개와 도식 2개, 도입·결과 링크와 요점 직행, 언어 전환을 확인했다.
- V03 data/04-shards-and-bulk.md 설계 색인의 저장과 배치 질문, 01의 segment 전제, 03의 용량과 07의 재처리 판단을 확인했다. 04에서 남기는 최대 샤드 크기와 전환 시점을 05의 보관 결정으로 연결하고 두 언어의 색인과 04·05 대표 주소를 대조했다.

[시험과 한계](batch70-review.md). 두 글에 조작형 웹 실습은 없다. 실제 독자는 미확인이다.

## 2026-12-24 · 식별자 재심

- V09 data/04-shards-and-bulk.md 도입과 부하 시험의 링크가 언어별 한 곳에 닿는다. 요점만 읽힌 두 번의 한영 답에서 같은 구간의 증가량과 기본 샤드 위치를 대조해 편중 때 배치·라우팅을, 분산 때 CPU·디스크 대기를 확인했다. 아래 재심 기록과 reading1·2의 첫 두 행을 확인했다. 조작형 실습은 없다.
- V11 data/04-shards-and-bulk.md 재시도 409·400·409·201, 사본 삭제 뒤 건수, 현재와 다음 쓰기 인덱스의 관리 주체, 미할당 샤드 계산을 두 언어에서 대조했다. 320·1280px 일반 진입과 요점 직행, 표와 도식, 언어 전환을 확인했다. 실제 독자는 미확인이다. [근거와 한계](batch86-review.md).

## 108회차 후속

- V07 data/04-shards-and-bulk.md 입력은 합성 데이터와 저자 실험(labs, MIT)이고 그림은 본문 Mermaid 두 개다. 외부 화면·데이터를 쓰지 않았다. [108회차 검토](batch108-review.md)

## 2026-12-26 · 효과 주장과 출처 계보 재심

- V04 data/04-shards-and-bulk.md · 2026-12-26 Elastic 원문을 다시 받아 정의·의무(Serverless의 sharding 관리와 custom routing·ILM 미지원, DSL 기본 rollover, write queue 식과 9.1 이전 10,000, write_coordination 9.1 GA, indexing_pressure 10%, DLS 구독)를 9.5.5·9.6.0·ECH 9.6.0 관측과 나눴다. 효과 주장(primary 분산, 10–50GB·2억 건, bulk 두 배 증가·수십 MB, replica 효과의 'not always', 한도 상향은 임시)은 Size your shards·Indexing speed·Search speed에 귀속되고 실측 수치(36.7~105.4배, 3.33·3.49배, 1.66배, 74.5%)는 회차·설정에 한정된다. 2023–2026 동료 심사 연구는 찾지 못했다. Stairwell 블로그의 고객별 index 지연 개선(GET 403)은 반대 사례로만 기록했다. 20 shards/GB 폐기(8.3)와 구판 5–15MB 기준의 개정을 확인했다. 문헌 탐색은 일반 웹 검색 기준이며 학술 데이터베이스를 직접 조회하지 않았다. [127회차](batch127-review.md)
