# 데이터 설계 07 · 재처리 목록을 결정하는 근거

2026-12-22 07:37:11 KST 착수. 기준 be98225ce83e2cbc9b341de05d9e19541caa45b9. 이번 개정 전 계획이다.

수집 장애를 넘겨받은 운영자는 디스크별 값 하나가 빠진 상황에서 재처리 목록을 정한다. 같은 문서 ID가 두 번 보이면 두 번째 항목을 버려도 되는가? 같은 시각의 다른 측정값이 실제로 저장됐는가? 생산자 기록이 없으면 어디까지 결정할 수 있는가? 데이터 06은 필드를 검색할 수 있는지, 수집 05는 송신과 저장의 차이를 확인한다. 여기서는 매핑에 빠진 차원이 다른 기기를 같은 ID로 만든 경우를 기존 원본에서 대조한다. 지연 데이터의 시각 경계와 저장 크기 설명도 양쪽에서 확인한다. 실제 생산자의 수정 정책, 새 스트림으로의 복원 성공, 성능 우열은 이 근거로 결정하지 않는다.

## 수정과 재심

- V01 data/07-time-series.md [컬렉션 1-7](../../collections/01-data-design.md), 양 언어 목차와 FAQ, 용어·영어 문체 지침, [기존 검토](batch-time-review.md)를 대조했다. C47은 모호한 재처리 주체와 외래어를 줄이고 한영 양쪽에 담당자가 대조할 기록과 보류 조건을 명시해 다시 확인했다. 절 제목과 링크는 유지했다.
- V02 data/07-time-series.md 데이터 설계 06의 필드 검색과 수집 05의 송신·저장 대조를 거친 운영자도 두 기기의 값이 같은 문서로 취급됐는지는 따로 판단해야 한다. 이 글의 산출물은 원본과 저장값을 대조해 작성한 재처리 목록이다. 복원 경로와 수정 정책은 별도 결정이다.
- V06 data/07-time-series.md [9.5.5 원본](../../../labs/data/time-series/results/exp_b_duplicates.json)의 상태열은 201/409/201/400이다. [9.6.0 비교](../../../labs/editorial-103/tsds/) 두 회는 201/409/409/201/201/400이다. 두 번째는 동일 재전송이고 세 번째는 a의 값을 25로 바꿨지만 둘 다 409다. [기기 차원 비교](../../../labs/editorial-103/series-and-filters/)에서 라우팅은 host로 고정했다. host만 차원으로 두면 201/409/409로 a의 10만 남았다. device도 포함하면 201/201/409로 b의 25까지 남았다. 기존 두 회의 상태와 저장 내역은 일치했다. 이 수치는 보관된 원본 재확인이다.
- V10 data/07-time-series.md 운영 책임자가 중복을 일괄 폐기하자고 하면 b의 누락을 지적할 수 있다. 실무자가 모두 원래 경로로 재시도하자고 하면 같은 차원과 시각에서 값만 바꿔도 충돌한 결과가 반례다. 생산자 기록을 빼면 충돌만으로 재전송 여부를 판정할 수 없어 폐기를 보류한다. 기기별 원본이 복원되면 저장값과 다시 대조한다. C26은 종전 한영 답변 불일치가 있어 ‘중복과 문서 ID’ 한 절만으로 세 번째 상태, a의 저장값, 운영 수집기의 자동 재시도 여부를 묻는 대리 독해 문항을 분리했다. 실제 독자 시험과 복구 성공은 미확인이다.

## 문서와 수치 대조 · 2026-12-22

[TSDS Duplicates](https://www.elastic.co/docs/manage-data/data-store/data-streams/time-series-data-stream-tsds)와 [Bulk API](https://www.elastic.co/docs/api/elasticsearch/operation/operation-bulk)의 create 동작을 대조했다. 차원과 시각이 같으면 값이 달라도 같은 ID가 되므로 항목별 결과를 읽어야 한다. [시간 경계](https://www.elastic.co/docs/manage-data/data-store/data-streams/time-bound-tsds)는 쓰기 가능한 구간의 시작을 포함하고 끝을 제외한다. 읽기 전용 상태와 보존 조건, 9.5 이후 과거 인덱스 생성 설정에 따라 달라진다. [9.5.5 시각 원본](../../../labs/data/time-series/results/exp_a_time_range.json)의 UTC 01:59:15 이상 04:08:15 미만 구간 밖 +1시간과 −3시간은 각각 400이었다. [실패 저장소](https://www.elastic.co/docs/manage-data/data-store/data-streams/failure-store)를 쓴 경우 201과 failure_store 사용 표시가 나왔다. 버전 충돌은 공식 문서상 실패 저장소의 수집 대상에서 빠진다.

[구독표 주 15](https://www.elastic.co/subscriptions)의 8.17 이후 synthetic _source 조건과 Trial 관측을 분리했다. 기존 Basic 4,218,208/7,219,494와 Trial 2,004,410/7,153,001은 각각 약 58%와 28%가 남은 크기다. [다운샘플링](https://www.elastic.co/docs/manage-data/data-store/data-streams/downsampling-concepts)과 [원본](../../../labs/data/time-series/results/exp_e_downsample.json)에서 72,000→2,600문서, 990,344→175,144바이트, host-0001의 20개 합 9.632, 평균 0.4816, 최댓값 0.997을 대조했다. 새 실행과 화면·독해 판정은 이 분담에 포함하지 않았다.
07:47:29 KST 분담 검토 종료.

## 합본에서 다시 확인한 범위


검토 시작은 2026-12-22 07:34:39 KST다. main 8261b4a와 열린 Draft #100의 be98225를 대조했다. #101·102와 기존 작업 트리의 변경 경로를 분리했다. 공통 49개에 PR 기준 다섯 개가 추가된다. 출처, 한영 문체와 용어, LICENSE의 글 CC BY 4.0과 코드 MIT 구분을 확인했다. 이번에 새 자산을 가져오지 않았다. 공개 시점의 권리 확인은 남는다. 한국어 17d564e877bbe10d46ad1cbc438155fe7d180c2a, 영어 1f969dd1268b0409b8fb3da57389bbc9bb0dc051 기준이다. 편별 해시는 [54개 기준](matrix.tsv)과 [추가 기준](project-v1.tsv)에 남겼다.

[출처 ID와 확인한 객체](batch-gauges-sources.tsv) · [개정 전후 근거](decisions.tsv) · [절별 질문](section-questions.tsv) · [응답](batch-gauges-reader.jsonl)

[이번 두 비교](../../../labs/editorial-103/means-and-scores/)에서 [사전 조건](../../../labs/editorial-103/means-and-scores/plan.ko.md)을 먼저 정했다. 7b2adcb9a6f998980b738313f8a55545158ee3b6의 check.py, run1.json, run2.json은 같은 합성 입력으로 격리 노드를 교체한 두 번의 신규 실행이다. 07:38~07:39에 차례로 실행했다. historical.py는 보관한 응답만 다시 읽는다. 9.6.0의 [Elasticsearch](https://www.elastic.co/docs/release-notes/elasticsearch)와 [Kibana](https://www.elastic.co/docs/release-notes/kibana) 릴리스 범위를 확인했고 이후 세부 버전까지 결과를 일반화하지 않았다.

자체 관리형과 Hosted 구독표의 Time series indices for metrics 및 Downsampling 행은 각 표의 전 등급, Synthetic _source for time series indices 행은 Enterprise에 표시된다. [Hosted 구독표](https://www.elastic.co/subscriptions/cloud)와 Trial에서 측정한 크기는 구분했다. 과거 시계열과 중복 상태열을 보관 응답으로 재검산했다. 기존 저장량 측정에서 수렴하지 않았던 회차와 과거 인덱스 생성을 끈 30일 전 대조군을 새 시험으로 보완했다고 보지 않았다.

두 구간 평균의 평균은 (20+100)/2 또는 60%, 전체 측정값의 평균은 160/4 또는 40%였다. 두 회차의 차이는 각각 0%p였다. null까지 문서 다섯 개로 나누면 32%라는 잘못된 값을 얻는다. 구간에 같은 비중을 주려면 60%가 맞다. 수집 공백의 실제 값과 시간 가중 평균은 미확인이다. 최근 3년의 불규칙 표본 연구 검색에서 이 제품의 동일 조건 비교를 입증하는 독립 연구는 확보하지 못했다.

C47을 확인했다. 절 문항은 6/6, 요점의 전이 설명은 2/2였다. 단답은 한국어 Y와 영어 N으로 기대 Y와 한 건만 맞았다. 자유 응답도 바뀐 측정값이 왜 ID를 바꾸지 않는지 설명하지 못했다. C26은 보류한다. C06·08·13·21·42·43·44는 과거 측정의 실행 조건과 제약, 배포별 차이, 본문 전체의 문장별 출처와 링크 재심이 남았다. V01·02·06·10을 다시 확인했다. V03·04·05·07·08·09·11은 미확인이다.

07:44:03~07:46:19에 [자유 응답](../../../labs/editorial-103/reader/after.jsonl), [전이 단답](../../../labs/editorial-103/reader/transfer/responses.jsonl), [설명](../../../labs/editorial-103/reader/transfer/explain.jsonl)과 절 문항을 직렬로 시험했다. 모델 대리 결과다. 실제 초독자 검증은 하지 않았다. 07:49:11까지 320px와 1280px에서 두 언어의 표, 도입과 결과에서 요점 이동, 언어 전환 및 요점 직접 진입을 확인했다. 390px에서는 한영 요점의 줄바꿈과 조치 문장을 다시 읽었다. 본문의 이번 비교는 고정된 표와 코드로 제시한다. 예측과 초기화가 필요한 별도 실습 전체를 검증하지 않았다. 발행 보류.

## 2026-12-23 · 최고치가 찍힌 시각

- V08 data/07-time-series.md · 한국어 cb450f5, 영어 e809e49. 수집 복구 뒤 디스크 측정이 한 건만 보이는 상황과 재처리 조건을 각각 읽었다. 기기를 가르는 차원과 쓰기 결과를 먼저 다룬다. 보관 결정을 내리는 Downsample 절에서는 다시 요약할 때의 간격과 이미 요약한 값을 조회할 때의 간격을 서로 다른 질문으로 나눴다. 두 언어 모두 먼저 급증한 호스트를 예측한 뒤 원본과 요약의 시각을 대조한다.

C08 · [1-7](../../collections/01-data-design.md)과 [출처별 기록](batch-gauges-sources.tsv)을 대조했다. 333의 쓰기 종료 시각은 제외한다. 327의 failure_store가 used인 사례는 201이어도 원래 목적지에 도착한 것이 아니다. 326에서 재요약 간격은 직전 간격의 배수다. 5분에서 15분과 12분을 구분한 것은 문서 대조다. 1460의 ILM 원본 교체와 원본을 유지한 API 실험을 분리한다. 자체 관리형 구독표의 Downsampling과 시계열 synthetic _source는 다른 행이다. 후자는 Enterprise 표시다. Trial의 저장량을 Basic의 예상치로 옮기지 않는다.

[비교 계획과 원본 1635](../../../labs/editorial-103/sample-boundaries/README.ko.md). 첫 시도의 요약 필드 stats 호출은 [400](../../../labs/editorial-103/sample-boundaries/rejected.json)이었다. 기존 일반 인덱스의 stats 계산을 이 필드에 그대로 적용하지 않는다. 지표별로 요청을 나눠 새 노드에서 두 번 다시 시작했다. 매번 a와 b는 최소 10, 최대 90, 합 100, 값 2개, 평균 50이다. 보관 담당자가 최대치만 필요하다면 이 예의 요약으로 충분하다. 원인 조사자가 더 작은 간격으로 다시 조회하면 순서도 복원된다고 가정해도, 두 호스트 모두 0분만 남았다. 원본을 다시 읽으면 b의 최고치는 1분 뒤다. 원본이 없으면 어느 호스트가 먼저였는지 보류한다.

series-and-filters의 201·409·409와 차원 추가 후 201·201·409, means-and-scores의 값 4개 합 160과 그룹 평균의 평균 60을 원본에서 재검산했다. [절별 모델 응답](section48-gauges-reader.jsonl) 6개 선택과 근거가 맞았다. 실제 초독자 확인과 전체 판단 독해는 별개다. C06·13·21·26·42~44, 장기 용량과 counter 초기화는 보류한다.

최종 한영 원고를 Chrome 320·1280px에서 일반 진입, 언어 전환, 표 끝까지 이동, 핵심 판단 직접 진입 순서로 확인했다. 페이지 가로 넘침은 없었다. 390px의 판단 문단을 별도로 읽었다. 새 비교는 본문 예제와 원본 링크로 제공했다. 별도 조작형 웹 실습의 초기화는 시험하지 않았다.

## 2026-12-24 · 개별 항목 확인과 독해 재시험

- V11 data/07-time-series.md 한영의 두 충돌과 빠진 값 하나, 원장 부재와 쓰기 시간 예외를 확인했다.
- V03 data/07-time-series.md 색인의 저장량 질문부터 06의 필드 확인, 07의 재처리 목록과 05의 보관 기한까지 한영 대표 주소와 실제 경로를 대조했다.

[한영 화면, 변경 이유와 미결](batch71-review.md). 조작형 웹 실습은 없다. 실제 독자는 미확인이다.

## 2026-12-25 · 409와 재처리 결정 재심

- data/07-time-series.md 기존 V11 범위 재확인. 100µs 차이의 두 값과 세 요청, 9분과 4분, 단수·복수 설정, 필드별 두 점의 예외와 구독을 대조했다. V09는 영어 모델이 측정값과 시각을 혼동했고 요점 단독 판정도 남아 미결이다. 320·1280px 일반 진입·언어 전환·요점 링크와 직행·표를 확인했다. 별도 조작형 웹 실습은 없다. V04·05·07 및 실제 독자와 최종 승인은 미확인이다. [공식 근거·실험과 반론](batch89-review.md).
