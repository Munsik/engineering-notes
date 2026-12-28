# 기존 검색어가 사라지거나 장애 입력이 누락되는 경우

2026년 12월 27일. [직전 상태](pr100-history-8784312.md) · [한국어](https://github.com/Munsik/engineering-notes/commit/52488548b0005cf327bb77672d1fe83aedd07306) · [영어](https://github.com/Munsik/engineering-notes/commit/590bd0e2ac1a8ede691fabfd8037e211337d8caa) · [자료별 출처](batch155-sources.tsv) · [수정 전후 답변](../../../labs/editorial-103/reader/retest155).

이번에는 [141회차](batch141-review.md)와 [137회차](batch137-review.md)의 원본을 검산했다. 새 제품 실행은 없다. 외부 원전 49개와 저장소 자료 39개를 확인했다. 저장소는 원격 파일과 해당 Git 객체를 대조했고 디렉터리는 대표 파일을 비교했다. 공통 구독표 두 개와 재현 환경을 양쪽에서 인용해 출처표에는 91개 행이 있다.

## 검색 05

- V05 search/05-synonyms.md [실행 전 기준](https://github.com/Munsik/engineering-notes/commit/04bc10738c8a6f43458e73611809c58d31ab1be6)과 [두 환경의 원본](../../../labs/search/synonyms/rerun-local/results/)을 확인했다. 각 환경에서 233건 중 준비 5건, A–H 181건, 추가 대조 47건이다. 기존 검색어와 새 검색어로 각각 찾아야 하는 문서 ID를 비교한다. 이전 9.5.x 기록은 요약만 있어 독립 반복으로 세지 않았다. 캐시의 잔존 시간과 운영 부하에 대한 주장은 보류한다.
- V07 search/05-synonyms.md 화면 세 장을 제거하고 [실험 E](../../../labs/search/synonyms/results/exp_e.json)의 규칙 ID, [실험 F의 코드](../../../labs/search/synonyms/run.py)와 실험 H의 쿼리 설명을 대조했다. 검증 결과와 실제 상품 검색을 구분했다. 입력의 출처는 합성 상품명과 명시한 규칙이다. 화면의 게시 범위와 제품 권한을 새로 판단하지 않았다.
- V09 search/05-synonyms.md 기존 표현이 사라지면 새 표현이 맞아도 배포를 보류한다. 같은 총수에서 다른 표현만 남는 사례가 있다. 요점의 두 언어 해시와 질문을 유지했다.
- V11 search/05-synonyms.md 한영 링크는 각각 48종 65회로 같다. 색인을 여는 요청이 성공해도 검색이 불가능할 수 있어 영문 제목 한 곳을 고치고 기존 앵커를 유지했다. 코드와 나머지 절 제목은 유지했다.

### 비교의 분모와 시간 경계

| 근거 | 직접 본 내용 | 판단이 바뀌는 경우와 한계 |
| --- | --- | --- |
| `labs/search/synonyms/README.md`, `results/exp_a.json`부터 `exp_h.json`, `run.py` | A–G는 각각 로컬 9.5.7 1회, H는 2026-11-29 ECH 9.5.5 Kibana console proxy 1회였다. H는 `_env`가 있고 9.5.7 환경은 README에만 있다. | 옛 원본은 응답 일부다. 별도 `labs/search/console/05-synonyms.console` ECH 응답은 보존되지 않았다. 콘솔·화면·9.5.x 자체를 재현했다고 읽지 않는다. |
| `batch141-review.md`, `rerun-local/PLAN.md`, `drive.py`, `node.sh`, `results/env1`·`env2`의 `environment.json` | 선행 계획 04bc107, 원문 a04697ab63f219ea527d1c0ea99246befbf53a1f. 서로 다른 클러스터 식별자, 각 1노드·Basic active·analysis-nori·힙 1 GiB. vCPU 1개와 보안·ML 끔은 실행 설정이다. 각 환경의 코드 해시 3개가 현행 파일과 일치했다. | 원래 결과를 본 뒤 정한 반복 기준이다. A–H는 옛 관측의 재현 여부를, 추가 네 대조는 사전 예상과의 차이를 본다. `PLAN.md` 말미는 실행 후 기록이다. 수집 후 비교기의 tuple과 set 결합 오류를 고쳐 판정만 다시 했으며 독립 실행 수는 그대로 두 회차다. |
| `results/compare.json`, `compare.py` 및 두 원문 | 모든 판정 필드와 대조를 같다고 집계했다. 원문에서는 B의 ko_search 갱신·실패 0, C의 created·실패 1과 원인, F 갱신 실패 0, G 색인 시점 사용 거부 400, H hit·miss·evictions를 별도 확인했다. | 응답 전체·소요 시간·캐시 바이트·노드 식별자를 일치 조건으로 두지 않았다. 어느 환경이든 필수 항목이 다르면 해당 주장만 원래 한 번으로 줄이고 환경별 차이를 남긴다. C의 삭제 뒤 2초 상태는 편차 보고 대상이다. |
| `labs/editorial-103/keep-matches/plan.ko.md`, `run1.json`·`run2.json` | 2026-12-21 계획의 단일 제목 laptop, ID a, 매번 새 컨테이너와 `request_cache=false`. 두 회차의 `notebook`·`portable` 순으로 (a, 없음), (없음, a), (a, a), (a, 없음), (a, a). 해당 검색 응답 20개에 timeout·실패 샤드가 없다. | 두 번째 상태는 총 1건이면서 기존 검색이 깨진 반례다. 네 번째에서 새 표현이 빠지는 것은 정상 복구이며 배포는 보류한다. 다섯 번째와 일반 검색·제외 ID까지 맞아야 재개하라는 요점은 운영 권고다. 상품 a 한 건으로 일반 캐시·오탐까지 측정하지 않았다. |

## 실제 요청과 문장 대조

아래 번호는 `rerun-local/results/env1/calls.jsonl`과 `env2/calls.jsonl` 양쪽에 공통인 1부터 센 행이다. 환경 1–5, A–H 6–186, a1·c0·d1·h1 187–233이다. 판정 차이 0건은 시험 자체에 오류가 없었다는 의미가 아니다.

| 원문 | 확인한 반례와 조치 |
| --- | --- |
| A 10·17·20·24, a1 190–191 | 노트북의 discard와 none에는 랩탑이 있지만 mixed에는 없다. mixed에서도 갤럭시에는 galaxy가 있다. 별도 strict mixed 할당 실패 원인은 겹친 위치 got 0이다. 과거 9.5.7에는 원인 원문이 없다. |
| B 43, C 55–67, c0 202–207 | 저장 후 실패 0건과 1건을 구별한다. C에서 기존 표현 1건은 캐시 가능성이 있다. `_open?wait_for_active_shards=0`이 HTTP 200이고 acknowledged가 참이어도 3초 대기 뒤 red이고 활성 primary 0개, `_count`가 503이다. 문제 규칙 삭제 후 2초 대기해 한 번 확인한 상태가 red였고 두 번째 닫기·열기 뒤 green 및 1건이다. 자연 복구 시간이나 두 번째 동작이 반드시 필요하다는 주장은 하지 않는다. c0는 기본 lenient로 재개방까지 비교하며 새 규칙의 검색 성공을 주장할 수 없다. |
| D 74·81, d1 216·223, H 180·182, h1 230–231 | 각각 `그리고`와 `에서`의 토큰은 비었고 갱신 실패는 0이었다. `검증용규칙`에는 위치 0과 2가 남아 strict에서 got 2로 실패했다. h1의 갱신 실패 0과 green으로 검색 성공을 단정하지 않는다. |
| E 90–100 | r2·r4만 검증 후 실험용 lab-syn-prod에 추가했다. 최종 조회는 기존 r1까지 세 규칙이다. 운영 배포나 상품 ID 판정이라고 확대하지 않는다. |
| F 129–131, G 155 | 모델3의 reload 전후 토큰과 색인 시점 필터 거부를 확인했다. F는 마지막 reload를 뺀 시간이며 조건마다 서로 다른 규칙 묶음이다. 본문의 시간 비교에는 F를 사용하지 않았다. |
| H 164–175 | 동일 `_count` 두 번 0, 규칙 저장 뒤 0, size 10 검색 1, 캐시 삭제 후 1이다. hit는 1→2, miss 1과 eviction 0은 유지됐다. lab-syn-h-live의 galaxy와 겔럭시 쿼리 설명은 각각 `Synonym(title:galaxy title:갤럭시)`와 `title:갤럭시`다. 영문 제목만 들어간 상품의 ID가 실제로 나왔는지는 따로 시험해야 한다. |

### 별도 결과와 운영 권고

- `labs/replay/results/syn1.json`과 `syn2.json`에서 한 노드, 동일한 초기 세트, 조건마다 새 색인, 회차별 조건 순서 반전이다. 조건당 PUT 20건을 십진수로 합산하면 일괄 486.400 + 14.171 = 500.571 ms와 448.752 + 6.057 = 454.809 ms, 매번 갱신하면 582.975와 536.212 ms다. 단순 기록이며 절감률·유의성·사용자 지연의 근거로 사용할 수 없다. 재현 주소는 두 결과와 같은 19588ce0ab68f0f2a7700c61dfce04e1e1add90d에 고정했다.
- `labs/editorial-103/synonym-cache/runs.ndjson`은 요청별 선택 값이다. 두 줄 모두 이전 count와 size 0에서 각각 0건, 누적 적중 3과 4, 우회와 size 10에서 1건·적중 4, 삭제 후 두 요청 모두 1건이다. 요청 캐시의 잔존 시간을 알 수 없다.
- `labs/editorial-103/restore-and-scope/run1.json`과 `run2.json`은 원래 11쌍 중 첫 페이지만 복원하면 r10이 빠지며 두 페이지를 합치면 ID와 본문 모두 맞는다. `rule-check`의 두 회차 모두 cand-1은 201에 갱신 실패 1, cand-2 전·후·삭제 뒤는 없음, test-1, 없음이다. `tier-and-synonym`의 cases에서 기본 검색은 세 상태에 모두 a·b, AND는 없음, a, 없음이다. 이 세 실험의 각 2회는 해당 구분에만 쓴다.
- [동의어 세트 PUT](https://www.elastic.co/docs/api/elasticsearch/operation/operation-synonyms-put-synonym)의 append 기본 false와 refresh 기본 true, [synonym_graph](https://www.elastic.co/docs/reference/text-analysis/analysis-synonym-graph-tokenfilter)의 lenient 기본값과 규칙 해석, [분석기 다시 불러오기](https://www.elastic.co/docs/api/elasticsearch/operation/operation-indices-reload-search-analyzers)의 노드 단위 처리와 캐시 삭제를 대조했다. [질의 검증](https://www.elastic.co/docs/api/elasticsearch/operation/operation-indices-validate-query)은 검색을 실행하지 않는다. [색인 열기](https://www.elastic.co/docs/api/elasticsearch/operation/operation-indices-open)의 wait_for_active_shards와 [색인 상태](https://www.elastic.co/docs/api/elasticsearch/operation/operation-cluster-health)의 active_primary_shards를 구분했다. 새 운영 수치와 구독 등급 주장을 추가하지 않았다.

## 이상 탐지 06

[실행 전에 저장한 계획](https://github.com/Munsik/engineering-notes/commit/c36ead6e30c7eec645eb71f557637df036d9485a)의 A와 B를 두 환경에서 확인했다. 137회차에 미결이었던 경계와 재시도는 작업 인식 전 실패와 초기화 뒤 다음 평가, 임시 결과와 확정, 연속 평가의 차이에 한정한다. 과거 Hosted 응답은 복구되지 않았다. 별도의 재개 기록은 구간 해석을 보조한다. 강제 장애 복구, 외부 전송의 재시도나 누락률을 입증하지 않는다. 빈 결과를 근거로 업무가 정상이라고 결론 내리지 않는다.

- V01 ml/anomaly-detection/06-operations.md 122차의 문장별 대조·기본값·규칙 실행 요약, 137차의 로컬 반복, `batch-resumejob-review.md`, 최종 원고와 검토표 원본 해시를 대조했다. 공통 54항목과 추가 11항목을 독립적으로 본다. 실시간 PR 상태와 발행 승인 판단은 수행하지 않았다.
- V02 ml/anomaly-detection/06-operations.md 교대 직전 해당 요청을 처리했는가, 규칙 평가까지 도달했는가, 정상으로 인계할 수 있는가를 묻는다. 02의 시간 기준·05의 예외와 연결하고 10의 장기 품질 평가는 분리한다. 경보 복구 상태와 고객의 서비스 복구는 별도로 본다.
- V03 ml/anomaly-detection/06-operations.md 직접 들어오면 900ms 주문 요청과 버킷 건수 일치가 출발점이다. 구간·작업·처리 근거·점수·평가 시각·경보·수신 여부를 인계하고 원인 미상이면 원본을 보존한 별도 분석으로 넘긴다. Kibana에서 작업을 보지 못하면 11의 Space 확인으로 연결한다.
- V04 ml/anomaly-detection/06-operations.md [확정 버킷](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-get-buckets), [datafeed 시작](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-start-datafeed), [장애 대응](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-ad-troubleshooting), [Kibana 릴리스 노트](https://www.elastic.co/docs/release-notes/kibana) #279347과 [규칙 고급 설정](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-configuring-alerts)을 읽었다. 9.6.0의 `event.ingested`가 있는 새 결과와 이전 결과의 조회 범위, 성공 실행과 연속 일치를 구분한다. 자체 관리 9.6.0 Trial만 직접 측정 자료로 쓴다. 기존 구독 확인일과 프로젝트별 범위 및 커넥터 조건을 유지한다.
- V05 ml/anomaly-detection/06-operations.md `labs/anomaly-detection/alert-ingested/rerun-local`의 계획과 92e2d9a0088eba2840bdfd5abd73847b80dccad0 자료를 다시 계산했다. 각 회차의 ES·Kibana ID가 다르고 활성 Trial, 5분 버킷, 6시간 조회, 임시 제외, 규칙 8개 모두 외부 동작이 비었다. A는 합성 780+15건으로 초기 9회 실패 후 성공, 임시 점수 35.0→55.9 동안 각 규칙 4회 실행·무경보와 확정 뒤 신규 경보를 분리했다. B의 1,440건 중 15건이 900ms다. 작업 둘마다 25점 이상 확정 버킷 3개로 54.0·33.8·33.8점이다. 규칙별 4회 성공 중 첫 기록 이후 3회, 연속 1회 조건에서만 첫 새 경보가 보였다. 아래의 분모·실패·반증 범위까지만 검토했다.
- V06 ml/anomaly-detection/06-operations.md `restart-and-tools` 두 기록은 UTC 00:00 포함 01:00 제외에서 합계 12건씩이어도 00:15·00:20이 1/1과 0/2였다. `bucket-and-source`는 반환 개수 12→8→12로 바꾸자 0건 행이 가려졌다가 돌아왔다. `identity-and-restart`는 T−1ms에 재개를 요청해 종료 T+2ms 직전까지 누적 1→2, 마지막 시각 T+1ms였으나 특정 ID 처리는 미확인이다. A+B와 A+C의 평균 500ms와 100ms는 계산 예다. 실서비스 정상화나 수신 여부를 판정하지 않는다.
- V07 ml/anomaly-detection/06-operations.md 기존 `alert-rule.jpg`는 Record 75 설정 예시라 Bucket 25·50 실험을 입증하지 않는다. 호출을 빼고 정상적인 과거 분석 종료와 의도치 않은 감시 중단을 한영으로 설명했다. 원본과 이력은 유지한다. 현재 본문에서 해당 그림을 참조하지 않음을 확인했다.
- V08 ml/anomaly-detection/06-operations.md 한영 첫 답과 판단 박스에서 정상으로 보고할 수 없음을 명시하고 미확인은 처리 기록의 상태로 구분했다. 과거 Hosted 사례에서 출발하던 경보 단락은 두 환경의 실행과 반대 사례를 먼저 읽고 옛 수기 기록의 차이를 설명하도록 바꿨다.
- V09 ml/anomaly-detection/06-operations.md `reader/retest122/revision/responses1.jsonl` 및 2회차 한국어 U, `revision-31b-1.jsonl` 및 2회차 영어 U가 남는다. 다른 방식의 N은 별도로 보존한다. 이번 대리 독해는 아래에서 따로 판정한다.
- V10 ml/anomaly-detection/06-operations.md 1분 간격 rule3의 옛 Hosted 새 경보는 로컬 두 회차 모두 재현되지 않았다. 5분 간격 rule4는 각 1건의 새 경보 뒤 다음 실행에서 1회차는 복구, 2회차는 활성으로 갈렸다. 그 사이 2회차에만 35.7점 확정 결과가 추가됐다. 두 규칙의 생성 시점과 평가 시점도 달라 간격만으로 경보 발생 여부를 예측하지 않는다.
- V11 ml/anomaly-detection/06-operations.md 두 언어에서 미확인과 정상 판정 보류, 구간 경계, 점수, 실행·경보·수신 시각의 차이를 대조했다. 외부 링크 55회, 표 행 83개, 핵심 판단 진입 2회가 각각 같다. 표 폭, 새 경보 뒤 상태, 앵커, 언어 전환을 확인했다.

## 06의 수치 검산과 보완 한계

모든 간격은 UTC 밀리초 차이다. A는 spike2의 첫 확정 버킷, B는 각 작업의 기준 이상 확정 버킷 3개 중 첫 `event.ingested`를 사용했다. 종료 기준은 규칙 ID가 맞는 첫 후속 `new-instance`다. 2회차와 1회차 간격 차이는 각각 +493ms, −1,027ms, +7ms다.

| 실험 | 1회차 | 2회차 |
| --- | --- | --- |
| A rule1 | 13,746ms | 14,239ms |
| B timed-1 연속 1회 | 42,015ms | 40,988ms |
| B timed-2 연속 1회 | 45,029ms | 45,036ms |
| B 각 작업 연속 2회 | 새 경보 0건 | 새 경보 0건 |

- A의 `results/summary.json` 13.8·14.2초는 해당 경보가 있는 실행의 `execute` 시각으로 계산했다. 재정규화는 확정끼리 비교했다. 저장한 스냅샷에서 세 자리로 반올림한 점수가 변한 8개와 9개의 `event.ingested`는 그대로였다. 임시 결과를 섞은 첫 분석기의 오류와 수정 기록은 137차에 남아 있다.
- B의 원래 41.23·47.26초는 별도 한 클러스터의 두 작업이다. 새로 재집계한 시간과 합산하지 않는다. 기록은 `requests.json`의 설정과 Bulk 성공 요약, A의 `a-plan.json`·`a-bucket-snapshots.json`·`a-event-log.json`, B의 `b-spike.json`·`b-buckets.json`·`b-event-log.json`이다. 과거와 같은 입력 시각이나 네트워크 요청 원문 전체가 보존되었다고 쓰지 않는다. A 입력은 생성기와 기준 시각을 따르며 Bulk의 각 요청 본문·항목별 응답이 없다. 결과별 규칙 조회 목록이나 외부 수신도 없다.
- 137차 이전 Hosted 원본 유실은 남는다. 특정 실행이 어떤 버킷을 읽었는지, 1분 대 5분의 독립 효과, 실제 장애부터 최종 수신까지 걸린 시간, 강제 중단 뒤 재발송·중복률을 주장하려면 별도 자료가 필요하다. 원고는 그 주장을 하지 않는다.

## 독해와 화면

같은 [적용 질문](../../../labs/editorial-103/reader/transfer/scenarios.tsv)으로 88개의 모델 응답을 보존했다. 네 자리는 동의어 한국어·영어, 이상 탐지 한국어·영어 순서다. 기존 검색어의 누락을 무시해도 되는지, 처리 여부가 불분명한 구간의 빈 결과가 정상임을 증명하는지 모두 기대 답은 N이다. 같은 조건에서 두 번 받은 응답을 대조했다.

| 단계 | 작은 모델 제한 단답 | 형식 미지정 단답 | 31b 설명형 | 31b 단답 |
| --- | --- | --- | --- | --- |
| 수정 전 | NNUN | NNNN | NNNN | NNNU |
| 수정 후 | NNUN | NNNN | NNNN | NNNN |

동의어 글의 요점은 바뀌지 않았다. 31b의 한국어 서술형은 기존 표현과 새 표현이 모두 상품 a를 찾는지 확인하라고 답했다. 영어도 기존 표현 notebook이 상품 a를 놓치면 배포를 보류하라고 답했다. 작은 모델의 한국어 서술형은 기존 표현과 상품을 확인하라고 한 뒤에도 관련 지침이 명확하지 않다고 덧붙였다.

이상 탐지 06에서는 규칙의 평가 결과보다 먼저 확인해야 할 대상을 요점 앞에 뒀다. 수정 전 31b 영어 단답은 판단 유보였고 수정 후 두 번 모두 N이었다. 양쪽 서술형은 정상 보고를 보류하고 장애 구간별 원본 수와 확정 버킷의 이벤트 수를 비교한다고 답했다. 작은 모델의 제한 단답은 한국어에서 수정 전후 모두 U였다. 원자료가 없어 처리를 단정할 수 없는 상황에서 정상이라고 보고할 수 있는지는 별도의 질문이다. [기존 판정 근거](batch143-review.md)에 따라 실제 적용 판단과 첫 확인을 함께 읽었다. 사람의 이해도와 편집 승인을 확인한 것은 아니다.

각 언어에서 320px와 1280px 너비로 표의 마지막 열, 요점 링크와 언어 전환을 검사했다. 일반 진입 8건, 요점 직접 진입 8건을 확인했다. 영문 동의어 글의 이전 절 링크는 제목이 바뀐 자리의 앵커로 연결된다. 이전 사진 네 장의 출처와 최초 기록은 [자산 이력](../asset-sources.md)에 보존한다.

## 과거 기록의 출처

공통 환경 링크를 고정 링크로 바꾸면서 이전 자료 대조에 실패했다. 하위 셸 오류가 전체 종료 상태에 반영되지 않아 첫 커밋이 올라갔다. 이후 개별 검사 32개의 이름과 종료 코드를 대조해 하나라도 누락되거나 실패하면 푸시를 중단한다. [한국어](https://github.com/Munsik/engineering-notes/commit/050aff92d29f2174b0e79dda81c3a4d99ff9a657)와 [영어](https://github.com/Munsik/engineering-notes/commit/87fe16b46d4173bcb71656c45b600866f9e07c65)에서 공통 환경과 당시 버전의 코드를 나란히 연결했다. 기존 timing.json의 두 시각 차이를 복원하고 별도 두 환경의 결과와 구분했다. 질문과 요점은 그대로다.
