# 이상 탐지 01 · 누구의 평소 값과 비교할까

2026-12-21 · bb48be6 · [한국어](../../../src/content/docs/ml/anomaly-detection/01-job-design.md) · [영어](../../../src/content/docs/en/ml/anomaly-detection/01-job-design.md)

- V02 ml/anomaly-detection/01-job-design.md 사용량 급증을 조사하는 운영자가 묻는다. 평소보다 많이 받은 사용자를 찾는가? 동료와 비교해 많이 받은 사용자를 찾는가? 용량 계획에 필요한 시계열까지 한 작업에서 예측해도 될까? 개정 전에 비교 대상과 예측 제약을 검토 범위로 정했다. 경보 절차와 예측 정확도 평가는 제외했다.
- V03 ml/anomaly-detection/01-job-design.md [한국어 목차](../../../src/content/docs/ml/anomaly-detection/index.md)와 [영어 목차](../../../src/content/docs/en/ml/anomaly-detection/index.md)의 01과 FAQ, [독자의 질문](../reader-decisions-103.md)의 이상 탐지 01을 대조했다. 집단과 비교할 때 한 구간의 순위로 읽힐 수 있어 그림 설명에 학습 기간의 의미를 보탰다. 02에서는 관측 간격을 정하고 08에서는 같은 입력으로 작업별 결과를 대조한다.
- V06 ml/anomaly-detection/01-job-design.md 한 고객의 다운로드가 20건 늘고 다른 고객이 20건 줄면 총량은 같다. 개별 급증을 놓치면 안 되는 조사에는 사용자별 과거를 쓴다. 동료보다 많이 받는 사람을 찾을 때는 유사한 업무 집단의 패턴과 비교한다. 전자는 고객별 모델 비용이 들고 후자는 서로 다른 업무량을 이상으로 오인할 수 있다. 숫자는 가정이다.
- V10 ml/anomaly-detection/01-job-design.md 용량 계획 담당자가 완료 상태와 총량으로 결과를 인수할 수 있는지 따져 봤다. 4 × 168과 167 + 169 + 168 + 168은 모두 672다. 실제 누락을 관찰한 사례가 아니다. 운영자가 detector 번호로 확인할 수 있다는 반론도 검토했다. 두 기록 모두 번호는 top.records의 이상 탐지 결과에만 있고 예측 응답에는 없다. 한영 모두 예측할 지표를 분리하고 시계열과 시간 구간별로 대조하도록 했다.

## 원본과 재검산

C45 · [실행 환경](../../../labs/replay/README.md)과 [요청](../../../labs/replay/hands.py), [첫 회](../../../labs/replay/results/web1.json), [둘째 회](../../../labs/replay/results/web2.json)를 대조했다. 로컬 Elasticsearch 9.6.0 Trial의 동일 Web logs 설치에서 각 작업이 14,074건을 처리했다. 입력 1,461개 구간, 1시간 단위, 예측 기간 7일이다. Python으로 다시 읽은 두 회차 모두 혼합 672건, low_count 단독 168건, population 단독 HTTP 400이었다. 성공한 작업마다 finished 1건, 실패 shard 0개, 통계와 forecast_id 및 result_type으로 센 문서 수의 차이 0건이다. 설정의 detector 0·1·2 순서는 응답 코드별 count, clientip 기준 high_distinct_count, 전체 low_count다. [08](../../../src/content/docs/ml/anomaly-detection/08-hands-on-lab.md)의 ECH 9.5.5 혼합 예측 내역은 당시 원본이 없어 검증하지 못했다.

[ECH 9.6.0 합성 입력](../../../labs/repeat-96/README.md), [설정](../../../labs/repeat-96/console.py), [결과](../../../labs/repeat-96/ech-ml.json)의 두 회차에서 15m와 dual을 대조했다. 14일 × 하루 288개 표본이다. 2026-12-16 18시 UTC부터 한 시간 동안 확정 record는 매번 4건과 5건이다. 첫 15분은 1건과 2건이다. 표본 3960~3962의 평균 지연은 203.33 ms이고 추가 detector의 평균 오류는 26건이다. 기존 자료를 재계산했으며 제품을 다시 실행하지 않았다.

## 출처와 적용 범위

C05·06 · [기획](../../collections/05-detection-alerting.md)의 기존 글 범위를 확인했다. 01의 독립된 조사 목록은 없다. [Elasticsearch](https://www.elastic.co/docs/release-notes/elasticsearch)와 [Kibana](https://www.elastic.co/docs/release-notes/kibana) 9.6.0 절을 확인했다. [예측 API](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-forecast) 개요와 [제약](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-limitations)의 Unsupported forecast configurations는 over_field_name이 있는 작업을 지원 범위에서 제외한다. 혼합 작업의 관찰을 지원 근거로 쓰지 않는다. Serverless 동작이나 마법사 내부 구현은 이번 대조 범위 밖이다.

C08·21 · [작업 유형](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-anomaly-detection-job-types)의 Multi-metric과 [집단 분석](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-configuring-populations) 도입부에서 독립 기준선과 집단의 학습 기간을 대조했다. [이상 기록](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-get-records)의 detector_index와 [여러 작업의 점수](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-get-overall-buckets)의 overall_score를 구분했다.

C42·43 · [생성](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-put-job)의 analysis_config에서 기본 5m, 날짜 히스토그램 간격의 정수배, use_null 기본 false, summary_count_field_name과 metric의 제약을 확인했다. [수정](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-update-job)의 detectors는 설명과 예외 규칙을 바꾼다. [datafeed](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-put-datafeed)는 작업당 최대 하나다. [작업 실행](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-ad-run-jobs)의 Cardinality에서 1,000 초과와 10 미만은 마법사 안내다. [규모 관리](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/anomaly-detection-scale)의 hard_limit은 새 대상의 모델 생성을 막는다.

C44·47 · 두 언어의 외부 링크 37곳은 순서가 같고 서로 다른 주소는 20개다. [시작하기](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-getting-started)의 Multi-metric에서 influencer 세 개 이내라는 권고와 [결과 읽기](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-ad-view-results)의 Influencer results를 확인했다. [9.6.0 설정 대조표](../../../labs/editorial-103/provenance/upstream.tsv)에서 Linux와 Windows의 rare process 필드 차이를 확인했다. 한영 모두 90% 경계값을 포함하고 합성 사례와 반례를 구분했다. em dash는 없다. 화면별 링크 동작과 독자 이해도는 별도 검증 대상이다.

## 통합 재심 · 2026-12-21

[출처와 해시](batch-forecast-sources.tsv) · [새 실행과 실패 기록](../../../labs/editorial-103/forecast-and-limits/README.ko.md) [7f87c7f](https://github.com/Munsik/engineering-notes/commit/7f87c7f4f926fbdfa737292faea6613674696ec4) · 한국어 [9f881d2](https://github.com/Munsik/engineering-notes/commit/9f881d21d3df9de6a2dc61b1cad4e414a6340392) · 영어 [625feff](https://github.com/Munsik/engineering-notes/commit/625feff0ba6c2055bfb10977e7a61168123b6dd1) · 재심 [4f94002](https://github.com/Munsik/engineering-notes/commit/4f94002876d2036dafed133e565baa35b91b50fe) / [34a8c1e](https://github.com/Munsik/engineering-notes/commit/34a8c1e6a43350d0d7d92d59a62d39bf041b6b62)

보관본 재집계와 별개로 자체 관리형 9.6.0 Trial 노드 두 개를 하나씩 실행했다. 매번 합성 입력 336건을 사용했다. [자체 구축](https://www.elastic.co/subscriptions)과 [Hosted](https://www.elastic.co/subscriptions/cloud)의 Machine learning anomaly detection 행에서 Platinum·Enterprise 표시를 다시 확인했다. Trial 성공으로 운영 환경의 권한이나 가용 용량을 보장할 수 없다.

두 회차 모두 예측이 끝난 뒤 detector 0의 문서 24건, detector 1의 문서 0건이다. 2026-01-07 23시부터 다음 날 22시까지 UTC 24개로, 마지막 입력 시간대를 포함했다. 이 실험에서 번호를 지우면 전체 평균과 집단의 결과를 구별할 수 없다. 과거 672건의 구성이나 정확도로 확대하지 않는다. [TSB-AD](https://proceedings.neurips.cc/paper_files/paper/2024/file/c3f3c690b7a99fba16d0efd35cb83b2c-Paper-Datasets_and_Benchmarks_Track.pdf)의 벤치마크와 지표 문제도 고려했다. 여기서 확인한 것은 응답 범위다.

첫 영어 자유 응답이 합계를 기준으로 삼았다. 고객 자신의 과거 기록을 첫 문장과 조치 양쪽에 명시한 뒤 한영 모두 그 기준을 골랐다. 첫 발췌는 하위 제목에서 끊겨 예측 건수가 없었다. 첫 여섯 U는 문항 설계 오류로 따로 보존했다. 질문과 기대값을 고정하고 ‘두 방식 비교’와 ‘Comparing the two approaches’를 발췌해 다시 시험했다.

모델 대리 시험의 [첫 응답](batch-forecast-first.jsonl)과 [재시험 발췌 응답](batch-forecast-reader.jsonl)을 구분한다. 재시험 기호 일치는 6/6이다. [문항과 기대값](section-questions.tsv), [자유 응답](../../../labs/editorial-103/reader/after.jsonl), [단답](../../../labs/editorial-103/reader/transfer/responses.jsonl), [설명](../../../labs/editorial-103/reader/transfer/explain.jsonl)을 별도로 남겼다. 실독자 시험은 미확인이다.

로컬 빌드의 320px와 1,280px에서 한영 본문, 표 끝 열, 판단으로 가는 첫 링크와 마지막 링크, 언어 전환을 확인했다. 이 글에는 자체 대화형 실습이 없다. 외부 링크별 전수 대조와 실사이트는 미확인이다. V02·03·06·10의 이번 개정 근거만 확인했다. [미결](decisions.tsv)이 남아 발행은 보류한다.

## 2026-12-22 개정 · a68926e 이후

[출처와 해시](batch-forecast-sources.tsv) · [독립 시험](../../../labs/editorial-103/window-and-forecast/) · [절별 응답](coverage33-forecast-reader.jsonl) · [문항](section-questions.tsv)

- V01 ml/anomaly-detection/01-job-design.md main 8261b4a와 개정 전 a68926e의 출처·문체·영어 용어·보안 기준은 같다. PR 추가 5개 기준과 저자·제3자 권리 고지 차이를 확인했다. 한영 색인과 인접 글을 확인하고 열린 PR 101·102 및 공유 트리 변경은 건드리지 않았다. 공개 때 권리를 다시 확인한다.
- V02 ml/anomaly-detection/01-job-design.md 운영자가 비교 집단과 예측 업무를 나눠 정한다. 사용자별 과거와 동료 중 어느 쪽이 필요한가? 예측 기간은 충분한가? 시간 구간 설계는 02로 넘긴다.
- V03 ml/anomaly-detection/01-job-design.md 작업 설계에서 운영 판단까지의 첫 단계로 비교 기준과 필수 시간표를 정한다. 08의 절차를 반복하지 않는다.

### 원고 담당 검산 기록

## 독자의 선택

한영 목차의 01·FAQ가 묻는 비교 기준과 작업 분리를 본문 첫 예시와 예측 검증에 연결했다. 평소 10건과 70건이 각각 40건이 되는 가정에서 총량은 80건이고 현재 순위는 동률이다. 한 사용자의 증가를 조사하려면 사용자별 과거가 필요하다. 한 문서가 한 다운로드일 때 [high_count](https://www.elastic.co/docs/reference/machine-learning/ml-count-functions)와 [독립 기준선](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-put-job)을 예로 들었다. 규모 때문에 집단 분석으로 대체하자는 반론은 조사 질문을 바꾼다. [집단 분석](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-configuring-populations)은 비슷한 일을 하는 동료와 비교할 때 쓴다. 이 가정은 실제 점수나 탐지 성공을 예고하지 않는다.

## C45 재검산

- [Web logs 첫 회](https://github.com/Munsik/engineering-notes/blob/main/labs/replay/results/web1.json)와 [둘째 회](https://github.com/Munsik/engineering-notes/blob/main/labs/replay/results/web2.json)의 각 작업은 14,074건과 1,461개 구간을 처리했다. [요청](https://github.com/Munsik/engineering-notes/blob/main/labs/replay/hands.py)은 7일, 분석 구간은 1시간이다. 두 번 모두 집단 단독 HTTP 400, low_count 168건, 혼합 672건이다. 성공한 작업은 finished 1건, 실패 shard 0개, 통계와 문서 수가 같았다. 08의 설명대로 응답 코드 셋과 전체 한 계열이면 4 × 168이지만 167 + 169 + 168 + 168도 같다. 예측 원문이 없어 이상 기록의 detector 번호로 내역을 확정할 수 없다.
- [독립 실험](https://github.com/Munsik/engineering-notes/tree/7f87c7f4f926fbdfa737292faea6613674696ec4/labs/editorial-103/forecast-and-limits)의 run1과 run2에서 입력 336건의 마지막 시각과 예측 문서별 번호·시각을 비교했다. 혼합은 매회 HTTP 200, 전체 평균 24건, 집단 0건이다. 집단 단독은 HTTP 400이다. 혼합과 평균 단독 두 설정 모두 2026년 1월 7일 23시부터 8일 22시까지 UTC 24개 연속 시각이다. 8일에 속하는 시각은 23개다. 시간대 차이를 집단 분석 탓으로 단정할 수 없다. [예측 API](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-forecast)와 [제약](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-limitations)은 over_field_name이 있는 작업을 지원하지 않는다. 완료 사례로 지원을 추정하지 말고 별도 작업에서도 시계열별로 필요한 시각을 대조한다.
- [합성 입력](https://github.com/Munsik/engineering-notes/blob/main/labs/repeat-96/console.py) 표본 3960~3962의 지연은 200, 207, 203ms로 평균 203.33ms다. 오류 26건은 표본당 평균이다. [ECH 원본](https://github.com/Munsik/engineering-notes/blob/main/labs/repeat-96/ech-ml.json)의 두 회차 모두 각 4,032건을 처리했다. 2026년 12월 16일 18시 UTC부터 1시간 동안 15m와 dual의 확정 기록은 각각 4건과 5건, 첫 구간은 1건과 2건이다. 같은 급증에서 나온 두 기록을 별개 장애로 세지 않는다.

## 남은 한계

이전 Hosted 9.5.5의 원문과 로컬 672건의 세부 구성, 예측 정확도, 운영 환경별 시작 시각은 미확인이다. 보관 자료만 재집계했다. 새 실행, 사이트 빌드와 독자 시험은 하지 않았다. 한영 각각 기존 링크 52개 순서와 제목, 안내 상자, 핵심 판단 이하가 원본과 같고 count 함수 링크만 하나씩 추가했다. 번역 기준 커밋은 통합 시 갱신 대상이다.

### 조정자 재심

2026-12-22 [자체 관리형](https://www.elastic.co/subscriptions)과 [Hosted](https://www.elastic.co/subscriptions/cloud), [Elasticsearch](https://www.elastic.co/docs/release-notes/elasticsearch)와 [Kibana](https://www.elastic.co/docs/release-notes/kibana) 9.6.0 릴리스 항목을 대조했다. 설치별 권한과 기능 상태 전수 확인은 보류한다. 글의 핵심 판단과 전이 시험 입력 해시는 두 언어 모두 같았다. 실제 독자와 편집 승인, 발행은 미확인이다.

- V06 ml/anomaly-detection/01-job-design.md 평균만 학습한 두 작업의 24h·25h 결과를 다음 날 필수 시각 집합과 비교했다. 두 번 모두 24건 중 23건과 25건 중 24건이 대상이었다. 25h의 추가 한 건으로 마지막 시각이 채워졌다. 시각 일치로 예측 정확도나 실제 용량 확보를 판단하지 않는다.
- V10 ml/anomaly-detection/01-job-design.md 책임자가 다음 날 전체를 요구하면 24건이라는 합계로 승인할 수 없다. 엔지니어가 항상 한 시간 늘리자는 경우에도 마지막 처리 시각과 필요 시각 차이가 다르면 재산정한다. API duration의 시작점, 생성 API의 기본 5m, 마법사 Cardinality의 1000 초과와 10 미만, 그림의 마법사 7개, Influencers의 일반적 권고 3개 이내를 확인했다. 양쪽 구독표의 Machine learning anomaly detection 행은 Platinum과 Enterprise다. 위 수치와 합성 예시를 구분해 C45를 확인했다. 기존 V06의 20건은 가정이며 이번 도입은 30건씩 증감한 별도 가정이다. 절별 대리 시험은 5/6 일치했다. 영문은 25시간 요청이 두 번 모두 23시를 포함했다고 설명하고 N을 골라 오답 처리했다. 전이 단답과 설명형은 각각 2/2다. C26의 기존 요점 판단은 유지하고 절 전체의 독해는 보류한다.

Chrome에서 한영 각각 320px·1280px의 일반 진입, 표 마지막 열, 언어 전환과 핵심 판단 직접 진입을 확인했다. 이미지 세 장이 표시됐고 문서 가로 넘침이 없었다. 390px에서도 요점을 읽었다. 이 원고에는 예측·초기화 버튼을 누르는 실습이 없다. 별도 실습 및 실제 초독자 확인으로 확대하지 않는다.

## 2026-12-23 · 결과 검토일

[한국어](https://github.com/Munsik/engineering-notes/commit/c6a2f870f670717728cf9b3b50e84f3d3493769c) · [영어](https://github.com/Munsik/engineering-notes/commit/a8e8634d4a0dd947fa2aae780886f0ece3167876) · [원본 1627](../../../labs/editorial-103/payload-and-expiry/README.ko.md) · [출처](batch-forecast-sources.tsv)

- C08. [이상 탐지 01 개정](../../collections/05-detection-alerting.md)의 기준선과 시간표를 대조했다. 466·147에서 high_count와 사용자별 partition, 293에서 집단의 과거 행동을 확인했다. 10+70과 40+40은 같은 합계인 가정이다. 139의 duration은 마지막 처리 기록부터다. [기존 시간표](../../../labs/editorial-103/window-and-forecast/compare.py)를 검산하면 두 번 모두 24시간 요청에서 시작 기준 191번째 경과 시각이 빠지고 25시간에는 포함된다. 300의 집단 작업 제약은 유지한다. 과거 혼합 작업 672건의 detector별 내역과 예측 오차는 확인 필요다. 566·567에서 자체 구축과 Hosted 이상 탐지의 Platinum·Enterprise 표시를 대조했다. 이번에는 자체 구축 단일 노드 9.6.0 Trial만 썼다.
- V08 ml/anomaly-detection/01-job-design.md 한영 도입에서 사용자별 과거와 동료 비교를 나누고, 작업 유형과 detector 수, 판단 기준을 순서대로 읽었다. 예측 범위를 정하는 문단 뒤에 용량 담당자가 나중에 결과를 다시 볼 날짜를 추가했다. 두 언어에서 duration과 expires_in의 의미와 요청 ID를 맞췄다. 제목과 요점은 유지했다.
- 책임자가 24개 값으로 3주 뒤 검토도 가능하다고 가정하면 기본 14일 만료를 놓친다. 실무자가 예측 범위를 늘리자고 해도 범위를 고정한 두 회차 모두 결과의 예정 보관 기간은 14일과 30일로 갈렸다. 검토일이 14일 이내라면 이 비교만으로 연장할 이유가 없다. 예정일은 실제 삭제나 접근 가능성을 보장하지 않는다. [발췌 응답](section42-forecast-reader.jsonl)은 한영 각 N·Y·U가 근거와 맞았다. 이전의 25시간 질문에 대한 오답은 별개다.

최종 한영 원고에서 320·1280px 일반 진입, 언어 전환, 요점 직접 진입과 표 8개와 이미지 세 장을 확인했다. 문서 가로 넘침은 0px다. 390px에서 요점 두 언어가 잘리지 않았다. 본문에 별도 조작형 실습은 없다. 실제 독자 시험과 연결된 다른 글의 실습은 미확인이다. C06·21·42·43·44는 모든 기능 상태와 문장별 인용을 재심할 때까지 보류한다.

## 2026-12-24 입력 범위 재심

- V11 ml/anomaly-detection/01-job-design.md 두 언어의 15분·5분 경계, 지연 측정 누락과 공통 건수 필드의 제약, 원본을 함께 쓸 때의 예외를 확인했다. 표와 이미지 세 장, 양쪽 도입과 결과 링크, 요점 직행과 언어 전환을 확인했다. [PC·모바일 시험과 한계](batch69-review.md). 직접 조작할 내장 실습은 없다. 실제 독자 검증은 별도다.

## 2026-12-24 · 합성 입력과 관측 시각 재심

- V11 ml/anomaly-detection/01-job-design.md 26,960건과 27,040건, 급증 시각 확정 버킷과 A의 실제 값·평소 값, rare와 freq_rare의 구분, 08 실습 직행을 한영 대조했다. 320·1280px 일반 진입과 요점 직행, 표와 이미지, 언어 전환을 확인했다. 실제 독자는 미확인이다. [수정과 재시험, V09 보류 사유](batch85-review.md).

## 2026-12-25 · 조건과 관측 시점 재심

- V11 ml/anomaly-detection/01-job-design.md · 5분 구간에서 actual 조건 거절과 time 조건 수락, 고객별 40건과 평소 10.01건 및 집단 비교의 차이를 양 언어에서 확인했다. 기존 영어 추가 응답의 모순으로 V09를 보류한다. 320·1280px 일반 진입·언어 전환·요점 링크와 직행·표를 확인했다. 별도 조작형 웹 실습은 없다. V04·05·07 및 실제 독자와 최종 승인은 미확인이다. [공식 근거·실험과 반론](batch103-review.md).

## 106회차 후속

- V09 ml/anomaly-detection/01-job-design.md 103회차 보류 사유였던 영어 추가 응답의 모순이 이번 두 회차에서는 없었다. 한영 모두 고객별 job의 이상 기록에서 actual과 typical을 비교하라고 답했고 네 형식이 기대 Y다. 320·1280px 일반 진입과 직접 진입을 확인했다. 모델 대리 독해이며 실제 독자는 미확인이다. [106회차 검토](batch106-review.md)

## 2026-12-26 · 효과 주장과 출처 계보 재심

- V04 ml/anomaly-detection/01-job-design.md · 2026-12-26 Elastic 문서 16개와 Hosted 구독표를 다시 받았다. 모두 HTTP 200이고 해시가 기록과 같았다(v9 latest, preview·beta 표기 없음). 자체 관리형 구독표는 해시가 바뀌었지만 이상 탐지·예측 행은 Platinum·Enterprise로 같았고, 각주에서 Platinum의 신규 고객 판매 종료를 확인했다. 실험 자료 9개의 git id가 batch103 기록과 같았다. 정의·의무(analysis_config 불변과 갱신 API의 설명·custom_rules, 예측·rare 제약, use_null), 구현 동작(partition·by·over, 마법사 경고, influencer 재평가), 효과 주장 16개를 나눴다. 집단 분석 동질성 지침은 6.8 'not useful'에서 현행 'less useful'로 표현이 약해졌고, influencer 3개 이내·rare 20 bucket·예측 제약은 7.17·8.19·현행이 같았다. 개인 이력 대 동료 비교는 Bowie 등(Computers 15(10):701, 2026)이 자기 이력 이탈의 정보 우위와 낮은 정밀도·역할 이질성을 보고해 본문의 한정과 충돌하지 않는다. 집계 유지를 보고한 SSRN 프리프린트(2026)는 설정이 달라 반증으로 쓰지 않았다. 임계값 설명 가능성·burn rate에 관한 최근 동료 심사 연구는 찾지 못했다. 설명문의 'detector 구성/the detectors'가 본문의 함수·분할 필드 한정보다 넓고, partition 예의 '규모가 크게 다를 때'에 근거가 없으며, 구독 문장에 신규 판매 종료 한계가 없음을 확인했다. 130회차에 세 가지를 한영 모두 고쳤다(설명문을 분석 함수·분할 필드·bucket span으로 좁힘, 근거 없는 partition 예시 조건 삭제, 자체 구축 Platinum 신규 판매 종료와 확인일 2026-12-26 추가). 문헌 탐색은 일반 웹 검색과 Crossref·arXiv 조회 기준이며 학술 데이터베이스를 직접 조회하지 않았다. [130회차](batch130-review.md)
