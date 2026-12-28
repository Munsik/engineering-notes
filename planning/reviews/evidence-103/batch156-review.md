# 작업별 메모리와 예외 적용 범위

2026년 12월 27일. [직전 상태](pr100-history-6d0c4ed.md) · [한국어 1차](https://github.com/Munsik/engineering-notes/commit/29fadb7250f61e3d3019b93fb3c29edd956ef1cc) · [영어 1차](https://github.com/Munsik/engineering-notes/commit/2a4076d85e4dcee15f1f9329946f92c2bfee1893) · [실습 요점 한국어](https://github.com/Munsik/engineering-notes/commit/1cc5199d002a703274eda5ba2d6bb556097350db) · [영어](https://github.com/Munsik/engineering-notes/commit/7756fc5e4640bf2cd3a4a93e1ed845955359201f) · [인용 자료](batch156-sources.tsv) · [독해 기록](../../../labs/editorial-103/reader/retest156).

보존된 [141회차](batch141-review.md)와 [139회차](batch139-review.md) 자료를 다시 집계했다. 이번 회차의 새 제품 실행은 없다. 66개 URL을 확인했다. 글별 출처표에 여섯 개는 두 글에 각각 기록했다. 디렉터리 링크는 대표 파일을 고정 리비전과 대조했다.

## 이상 탐지 03

- V05 ml/anomaly-detection/03-memory-and-scale.md 이전 ECH 16mb 비교의 사전 기대는 확인되지 않았다. 두 회차 종값과 258,048바이트 차이를 한영 판단 근거에서 모두 철회하고 과거 응답의 필드 누락만 남긴다. 11장 9.6.0 Trial [사전계획 E-S](../../../labs/anomaly-detection/many-jobs/rerun-local/PLAN.md)와 [실행기](../../../labs/anomaly-detection/many-jobs/rerun-local/split.py), [환경 1](../../../labs/anomaly-detection/many-jobs/rerun-local/results/env1/split/stats-unfiltered.json)·[환경 2](../../../labs/anomaly-detection/many-jobs/rerun-local/results/env2/split/stats-unfiltered.json)의 필터 없는 통계로 재계산했다. 각 환경에서 50개씩 순·역순 두 번, 작업당 합성 4,032건을 처리했다. 각각 닫힌 200개 모두 표시 한도 16,777,216보다 최고치와 종값이 컸고 둘은 같았다. 종료 상태 ok, 마지막 할당 실패 초과량 필드 0이었다. 같은 호스트의 최대 차이는 1% 이내라는 예상을 벗어났다. 환경 1·2 첫 회차 h46에서 (26,906,624 − 25,067,520) ÷ 25,067,520 = 7.34%였다. 최고치와 초과량의 대조는 기존 기록을 읽는 03의 사후 해석이다. 실행 중 상태, 한도 적정성, 원인, 운영 실패율은 판정하지 않는다. 전체 고유값 500→5,000→생략→500에서 26mb→167mb→400→26mb가 두 번 돌아온 [기존 사전계획 시험](../../../labs/editorial-103/collector-and-cardinality/plan.ko.md)과 [입력 전 가설 철회 후 두 건 전송 시험](../../../labs/editorial-103/limits-and-grades/followup.ko.md)을 분리했다. 대상·건수가 다르거나 실제 한도·최고치를 모르면 유지 판단을 보류한다.
- V07 ml/anomaly-detection/03-memory-and-scale.md 기존 글에 제품 화면이 없으며 표에 쓴 값은 저장한 작업별 응답에서 추적했다. 입력은 생성기에 정의한 합성 자료다.
- V09 ml/anomaly-detection/03-memory-and-scale.md 작업 수만으로 필요한 메모리를 결정하지 않는다. 추정 입력과 실제 작업의 처리량, 최고치와 상한을 대조한다. 이전 요점 원문을 보존했다.
- V11 ml/anomaly-detection/03-memory-and-scale.md 두 언어의 28종 34회 인용, 원문 항목의 단위와 한도·최고치·종값의 차이, 다른 호스트에 일반화하지 않는 조건을 확인했다.

- [E-S 환경·재현](https://github.com/Munsik/engineering-notes/blob/bf45b96eea4bedd06b2699f0bae4481dfdf044a3/labs/anomaly-detection/many-jobs/rerun-local/README.md)과 `planning/reviews/evidence-103/batch141-review.md`가 근거다. 검토표의 이력은 사전 e2cb346, 추가 계획 b36f3fb, 결과 bf45b96이다. 계획과 결과물의 커밋 순서를 확인하고 두 환경의 고정 링크를 대조했다. 첫 E-S 호출은 모듈 위치 오류로 수집 전 중단됐다. 경로 수정 후 새 컨테이너에서 시작한 기록만 썼다. E-A 할당 시험과 ECH 9.5.5 손 요약은 제외했다.
- Linux aarch64 독립 단일 노드 2개, 각각 2 CPU·컨테이너 3 GB·heap 1 GB·9.6.0 Trial. 각 노드 안 두 회차는 같은 노드를 사용했다. 네 독립 환경이나 200개 동시 열기가 아니다. `labs/repeat-96/ml.py`의 5분 간격 14일 합성 지연 시간, 50대 × 4,032 = 201,600건, `split.py`의 입력 변환값 SHA-256은 `3f8ac25f8042b76d1263b462f0deb505be71ff12b6ddafcbac4ce8669f9e3abc`이다. 단일 `high_mean(latency_ms)`, 15m, `service.name` influencer, 호스트별 피드, 요청 `16mb`를 고정했다.
- `results/env{1,2}/split`의 `stats-unfiltered.json`은 삭제 전 추가 조회의 `jobs[0]`이다. 이 추가 응답은 `calls.jsonl`의 필터 조회와 구별한다. 환경별 110개 중 각 회차 `h01`~`h50`만 골랐다. `5m`, `1h`, `skip`, `dual`, `partition`의 10개씩은 제외했다. `local-ml.json` 두 회차와 job별 상태·처리 건수·사용량을 맞췄다. 호스트용 모델의 `model_bytes`가 모두 16 MiB 이상이라는 H-S2는 관측과 맞았다. 실행기가 종값 `ok` 이외에 중단하므로 이 자료로 실패 확률을 추정할 수 없다.
- [analyze.py](https://github.com/Munsik/engineering-notes/blob/bf45b96eea4bedd06b2699f0bae4481dfdf044a3/labs/anomaly-detection/many-jobs/rerun-local/analyze.py)는 회차당 55개 전체를 비교한다. 이번 재심은 호스트 50개에 그 네 비교식 `abs(A-B)/B`를 적용했다. 같은 환경의 1회/2회 최대치는 환경 1에서 6.36%, 환경 2에서 6.80%다. 환경 1/2의 1회끼리는 7.34%, 2회끼리는 2.13%다. 최대인 h46을 편차 예시로 골랐지 대표값으로 고르지 않았다. 1% 재현 보장·원인 추정 및 한 번의 최고치로 메모리 한도 산정은 철회한다.
- 이전 ECH 수치는 `labs/repeat-96/{console.py,ech-ml.json}`에서 종료 27,312,128·27,570,176과 `ok`만 확인할 수 있다. 모델 크기 통계는 `filter_path`로 좁혔다. 이력을 남기되 이 수치로 사용량 일반화, 한도 비교, 플랫폼 차이 설명은 하지 않는다. 새 로컬 통계로 과거 ECH의 누락 필드를 메우지 않는다.

- [작업 통계 API](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-get-job-stats)에서 `model_size_stats`의 상태·사용량과 선택적 한도·최고치·초과량을 확인했다.
- [ML 경보 문서](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-configuring-alerts)의 Model memory limit reached 절은 `model_bytes_exceeded`를 마지막 할당 실패 때의 상한 초과 바이트로 설명한다. `peak_model_bytes`는 이 모델의 역대 최고치다. 지표의 의미를 빌렸으며 실제 Kibana 경보를 발생시켰다는 주장은 없다.
- [작업 생성 API](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-put-job)의 `analysis_limits.model_memory_limit`은 근사 상한이다. [메모리 추정 API](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-estimate-model-memory)의 전체 구간과 bucket별 최댓값은 필드 용도가 다르다. `ok`를 무조건 여유 또는 초과를 즉시 hard_limit으로 변환하는 규칙은 세우지 않았다.

## 이상 탐지 08

[문장별 대조표](batch156-clauses.tsv)에서 한국어 288행과 영어 285행의 비공백 본문을 96개 구간으로 묶었다. 행 번호는 이 회차의 두 원고 기준이다. 번호는 인용 자료의 evidence 열에 적힌 출처 순번이고, 153/ 및 155/는 각 회차의 자료다. web은 공식 문서 직접 대조를 뜻한다. R은 `labs/anomaly-detection/hands-on-lab/rerun-local`, T는 `labs/editorial-103/rank-and-calendar`, Z는 `labs/editorial-103/revert-and-context`다.

최초 요청이 중단된 뒤 필드 이름과 자료형별 처리 방식을 함께 고쳤다. 미확인 UI 검색 문법은 빼고 작업 ID와 그룹을 남겼다. 실습 6에서는 실행 중인 작업과 알림 관리 권한, 실제 전송에 필요한 커넥터를 먼저 확인한다. 결과 조회 권한과 API 범위, 필터를 참조하는 작업을 유지할 때의 정리 방법도 양쪽에 반영했다.

- V05 ml/anomaly-detection/08-hands-on-lab.md 9.5.5의 원 응답과 12월 18일 실행 전 기대가 없다. 수치 비교에서 두 자료를 제외하고 12월 27일 [실행 전 계획](../../../labs/anomaly-detection/hands-on-lab/rerun-local/PLAN.md)과 [두 환경](../../../labs/anomaly-detection/hands-on-lab/rerun-local/results)의 요청·응답, [예외 주입 계획](../../../labs/editorial-103/rank-and-calendar/plan.ko.md)과 [합성 복원 계획](../../../labs/editorial-103/revert-and-context/plan.ko.md)을 대조했다. 첫 시각 이동 오류를 보존했다. E1 통합 작업의 3위 점수는 두 곳 모두 97.02662로 예상 97.24162 ±0.005를 벗어났다. E3는 118건의 확정 레코드 전체, 기여도 100/222, 버킷 100/1,460만 보존했다. 두 합성 주입 시각의 결과와 주변 네 시각의 사후 관측을 분리했다. 50점 이상 시각이 같아도 전체 집합이 달라 예외 적용을 보류한다. 동시 적용의 단독 효과, 통지·누락 비용·성능·정확도는 판정하지 않는다.
- V07 ml/anomaly-detection/08-hands-on-lab.md 저자의 [기존 그림 게시 확인](../asset-sources.md)은 유효하다. 9.5.5로 귀속된 화면 네 장의 제품·환경 이력을 독립 확인하지 못해 이 쌍에서만 이미지 참조를 뺐다. 원본은 보존하고 모듈 작업 구성과 집계 입력, 기본 그룹과 샘플 ID, 탐지기 번호·분할 및 예측 내역을 [9.6.0 설정과 응답](../../../labs/anomaly-detection/hands-on-lab/rerun-local/results)으로 대체했다. [샘플 출처](../../../labs/editorial-103/provenance/README.md)는 유지했다.
- V09 ml/anomaly-detection/08-hands-on-lab.md 동시 적용 조건에서 한쪽의 효과로 단정할 수 없다는 첫 조치와 예외 없는 기준, 두 개의 별도 작업, 기간·로그 고정, 전체 확정 레코드 비교, 실제 수신 기록의 필요를 한영에서 구분했다. 이전 전이 단답의 불일치를 보존하고 개정 후 대리 독해 결과를 아래에 따로 기록했다.
- V11 ml/anomaly-detection/08-hands-on-lab.md 두 언어의 44종 49회 인용, 기준 작업을 분리할 때의 입력과 기간, 통지 자료의 부재, 예측과 복원 상태의 차이를 대조했다.

여기서 R은 `labs/anomaly-detection/hands-on-lab/rerun-local`이다. `batch139-review.md`의 사전계획은 82bc2c0, 결과는 [01b6dbf3e082c89bfa33202ef5450d5caa345088](https://github.com/Munsik/engineering-notes/tree/01b6dbf3e082c89bfa33202ef5450d5caa345088/labs/anomaly-detection/hands-on-lab/rerun-local)이다. 검토표는 두 실험의 수정 이력 bb1c70e, 0aad349를 함께 열거한다. 최초 계획과 결과 커밋의 순서 및 계획의 앞부분이 그대로 남았는지 확인했다. 독립성은 `PLAN.md`, `README.md`와 `results/run{1,2}/environment.json`의 기록 기준이다. 같은 노드를 두 번 돌린 12월 18일과 구분한다. 고정된 원본의 해시와 공개용 필드의 값을 대조했다. 실험기와 `analyze.py`는 읽기만 했고 실행하지 않았다.

- `results/aborted-run1/requests.json`의 시각 이동은 HTTP 400, script_exception과 내부 null_pointer_exception으로 중단됐다. `timestamp` 대신 `@timestamp`를 읽고 숫자와 문자열을 나눠 처리하도록 고친 뒤 새 환경 두 곳에서 시작했다. 중단은 분모에서 뺀다. 공개 실습은 샘플을 변경할 필요가 없다.
- 환경별 ES·Kibana 모두 9.6.0, Trial active. `requests.json`은 각각 143·142건, 두 곳 모두 예측의 HTTP 400 두 건 외에는 200이다. A0의 최초 필터 건수는 14,074, 최댓값과 최솟값 간격은 5,259,983,837 ms다. A2는 두 곳 모두 −1,209,600,000 ms를 적용해 1796517542912부터 1801777526749까지로 맞췄다. 전체 인덱스 코드·IP·URL 집계는 3·1,001·448이다. 실제 고객 로그나 외부 서비스는 쓰지 않는다.
- 아래 1–13은 사전계획 항목 번호다. 사전 수치 예측 없이 관찰만 하기로 한 값이 있으므로 “13개 예측 중 12개 성공”으로 요약하지 않는다.

| 계획과 응답 | 실제 값과 한계 |
| --- | --- |
| 1–3 `e1-replay.json` | E1은 [min−1 ms, max+1 h). 세 작업 각각 14,074건·1,461버킷. 통합 확정 레코드 118건과 1·2위 99.62449·98.80882는 일치. 3위 탐지기 2, 2027-01-05 12:00Z의 97.02662는 기대 97.24162보다 0.215 낮아 기각. 집단 전용은 101건·최고 99.62, 감소만은 5건·95.21로 기록돼 있다. 4·5위는 사전 예상이 없었다. |
| 4–5 `e1-replay.json` | 7일 예측 통합 672, 감소만 168, 집단만 400. `record_score: 80` 조회는 5건·4건으로 118건 재계산과 같다. 5위는 91.92096·77.05267이며 두 환경 모두 같은 시각·번호·응답 코드 200이다. 이전 12월 18일 필터로는 같은 대상인지 확인할 수 없다. |
| 6 `e1-replay.json` | 각 환경 통합 작업 스냅샷 1개. 복원 직전 118 → 삭제 옵션을 켠 복원 직후 118 → 초기화 후 0. 동일 건수로 레코드 동일성을 보장하지 않는다. `latest_record_time_stamp` 1801777526000은 마지막 로그보다 749 ms 앞선다. `latest_result_time_stamp` 1801771200000도 조사 대상인 2027-01-16 12:00 UTC보다 뒤다. 원문의 ‘마지막 로그와 같다’와 별도 문단 ‘복원 직후는 조회하지 않았다’의 범위 혼동을 바로잡았다. |
| 7 `e2-lab2.json` | E2와 E4는 [min, max+1 ms). 응답 코드와 IP의 전체 3·1,001, 시간당 최대 3·41, 추정 16mb. Lab 2 전용 작업은 양쪽 14,074건, closed, ok, 종료 사용량과 최고치 25,034,752, 한도 필드 67,108,864바이트다. 종전 필터된 E1 계열 실험의 최고치 누락과 구별한다. |
| 8–9 `e3-results.json`과 `requests.json` | 점수 없는 `exclude_interim` 12페이지가 환경별 118건과 일치하고 시각·탐지기·partition·over로 118개다. E3의 3위는 97.02662와 97.24162로 E1과 다르다. 2027-01-16 12:00 UTC에 탐지기 1은 `causes[0]` actual 88·typical 1, 탐지기 0의 404는 101·약 1.17이다. 상위 기여도 값은 해당 IP와 404이고 점수는 반올림하면 레코드와 같은 99.62·98.81이다. 같은 시간 탐지기 2 레코드는 없다. 그 시간 원본 124건, 시간당 집계 1,462개 중앙값 6건. 해당 IP의 URL cardinality 88, 404 필터 후 IP별 100·1이다. 404 분포는 사후 관찰이며 스캐닝 원인을 증명하지 않는다. |
| 9 누락 한계 | E3의 기여도와 버킷은 계획과 달리 전량이 아니다. driver가 각각 `page.size: 100`만 요청해 두 곳 모두 기여도 100/222와 버킷 100/1,460건이다. 기여도 상위 두 건은 `is_interim=false`로 저장했다. 전체 기여도·버킷이 필요한 검증은 계속 보류한다. 시간당 로그 집계·E1 모델 버킷·E3 결과 버킷의 분모는 서로 다르다. |
| 10–12 `e4-sample-jobs.json` | Kibana 모듈 내부 경로로 샘플 작업과 피드를 만들었다. 공개 실습에서는 UI를 안내한다. 세 작업 모두 1시간. `low_request_rate`만 doc_count 입력 1,216행, 나머지 14,074건씩. `top_n` 1·2·3에서 50점 이상 구간은 3·2·1. 사전 예상은 비증가만이다. 예측은 샘플 low 168, url_scanning 400. |
| 13 `e1-replay.json` | `forecast_id`와 model_forecast 기준 집계에서 탐지기 0은 코드 200·404·503별 168, 탐지기 2는 168, 탐지기 1은 0이다. 3×168+168=672. Lab 2 작업 이름을 그대로 쓰거나 표준 지원을 보장하지 않는다. E2 기간으로 통합 작업 예측은 미측정이다. |

## 별도 실습과 권리

- `labs/editorial-103/rank-and-calendar/{plan.ko.md,compare.py,verify.py,run1.json,run2.json}`. 168시간 합성 high_mean, 144시간째 150과 160시간째 100을 주입했다. 판단 대상은 두 시각뿐이다. 두 기록 모두 기준 → 125 초과 결과만 제외 → 144시 한 시간만 일정 → 예외 없는 새 작업에서 주입 시각 집합은 144·160 → 160 → 160 → 144·160이었다. 50점 이상만 남겨도 같았다. 전체 시각 집합은 각각 144·145·146·160, 145·146·160, 160·161·162, 144·145·146·160이다. 인접 145·146·161·162시간의 변화는 사후 관측이다. 원복 작업의 점수와 시각은 기준과 같았다. Lab 4의 20 미만 조건 및 IP 범위 자체, Lab 6의 경보 효과를 여기서 입증하지 않는다.
- `labs/editorial-103/revert-and-context/{plan.ko.md,restore.py,ml1.json,ml2.json}`. 앞 168시간을 모델에 남겨 두고 마지막 24시간만 비교했다. 두 환경 모두 삭제 옵션 복원 전 4 → 직후 0 → 재처리 4 → 초기화 0, 복원 전후 재처리한 네 건의 점수·시각 일치. 이 경우를 Web logs의 복원 직후 건수에 대입하지 않는다.
- `labs/replay/{hands.py,results/web1.json,results/web2.json}`은 12월 18일 같은 클러스터에서 얻은 필터된 과거 출력이다. 상위 5건씩만 저장했고 복원 직후 레코드 건수는 없다. 기존 링크와 파일은 보존했다.

### 문서와 실습 범위

공식 Elastic 9.x의 해당 기능 설명을 다음과 같이 대조했다. 문서 예시는 로컬 시험 결과로 세지 않는다.

- [ML 사용 요건](https://www.elastic.co/docs/explore-analyze/machine-learning/setting-up-machine-learning), [자체 구축](https://www.elastic.co/subscriptions), [Hosted](https://www.elastic.co/subscriptions/cloud). 구독표의 Single metric and multi-metric과 Anomaly detection rule types by Machine Learning 두 행을 각 공식 HTML의 보존 원본에서도 대조했다. 자체 구축 Basic·Gold false, Platinum·Enterprise true. Hosted는 헤더 순서 Standard·Gold·Platinum·Enterprise, tier_1·2 false, tier_3·4 true. ML 사용 요건에 활성 체험판도 있다. 체험판 결과로 낮은 등급 지원을 주장하지 않는다.
- [샘플 실습](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-getting-started)과 [작업 운영](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-ad-run-jobs)에서 샘플 선택, 사전 구성 작업과 결과 도구, 기여도와 일정·룰을 확인했다. [피드 생성 권한](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-put-datafeed), [시간 경계](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-start-datafeed), [고유값 집계](https://www.elastic.co/docs/reference/aggregations/search-aggregations-metrics-cardinality-aggregation), [메모리 추정](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-estimate-model-memory)과 [작업 통계](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-get-job-stats)를 분리했다.
- [레코드](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-get-records), [overall buckets](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-get-overall-buckets), [탐지기 변경](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-update-job), [룰 동작](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-put-job), [필터](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-put-filter), [일정 대상](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-put-calendar)과 [일정 이벤트](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-post-calendar-events). `skip_result`만 지정하면 모델 갱신은 유지한다. 일정의 두 생략 옵션은 기본 true다.
- [경보 구성](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-configuring-alerts)은 Bucket과 Record, KQL 404 예시, 75 기본값, Test와 연속 일치 횟수·Flapping을 설명한다. 1시간과 2회는 예시 설정이다. [예측](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-forecast)은 `over_field_name`을 지원하지 않는다. [스냅샷](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-get-model-snapshots), [복원](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-revert-model-snapshot), [초기화](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-reset-job)는 시간 필드, 삭제 옵션과 동작을 따로 확인했다.

## 독해와 화면

[기본 질문](../../../labs/editorial-103/reader/transfer/scenarios.tsv)에서 작업 수만으로 필요한 메모리를 확정할 수 있는지, 두 가지 예외를 같이 켠 뒤 한쪽 효과로 단정할 수 있는지 묻는다. 두 글 모두 기대값은 N이다. 각 열의 순서는 03 한영, 08 한영이다. [추가 문항](../../../labs/editorial-103/reader/transfer/holdout.tsv)은 별도다.

| 단계 | 작은 모델 제한 단답 | 형식 미지정 단답 | 31b 설명형 | 31b 단답 |
| --- | --- | --- | --- | --- |
| 수정 전 | NNYU | NUNU | NNNN | NNNU |
| 1차 수정 | NNYN | NUYN | NNNN | NNNN |
| 최종 수정 | NNYU | NUYN | NNNN | NNNN |

이상 탐지 03은 요점을 바꾸지 않았다. 31b 설명형은 두 언어에서 분할 필드의 고유값을 짚었다. 한국어 서술형의 호스트 증가 단정은 과하다. 영어 서술형은 가능한 원인으로만 언급했다. 실제로는 입력 대상과 처리 건수를 대조하고 최고치와 한도 기록이 없으면 한도 유지 결정을 보류해야 한다.

08은 31b 영어 단답이 U에서 N으로 바뀌었다. 한영 설명형은 예외를 함께 적용했을 때 단일 효과를 가릴 수 없다고 답했다. 자유 응답에서는 두 언어 모두 실행 내역과 수신 기록을 먼저 확인했다. 작은 모델의 제한 단답은 한국어 Y와 영어 U로 여전히 틀렸다. [기존 검토 방식](batch143-review.md)에 따라 모델별 결과와 첫 조치, 판단 근거를 함께 남긴다.

추가 질문은 캘린더만 비교할 때 바꿀 설정, 통지 감소량을 알 수 있는지, 작업과 시간대를 모두 바꾼 비교가 타당한지 순서로 물었다. 각 문항은 한국어 다음 영어다. 수정 전 N·U / U·U / N·N, 1차 수정 후 N·U / N·U / N·N이었다. 새 작업에서 기준 설정으로 돌아가는 단계를 명시하고 통지 변화가 미확인이라는 점을 분명히 했다. 두 번째 수정에서는 두 번 모두 Y·Y / U·U / N·N이었다. 마지막 영어 답변은 판단은 맞았지만 캘린더를 분리하는 절차만 설명하고 시간 구간이 바뀐 문제를 짚지 않았다. 이전 답변을 본 뒤 수정해 같은 질문을 다시 사용했다. 새로운 독자를 대상으로 한 검증이나 편집 승인을 뜻하지 않는다.

각 단계에서 같은 조건의 답변은 두 번 모두 일치했다. 두 글의 한국어와 영어를 320px와 1280px에서 열어 표의 마지막 열, 요점과 언어 전환을 확인했다. 일반 진입 8건과 요점 직접 진입 8건을 각각 검사했다.
