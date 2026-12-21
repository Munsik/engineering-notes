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
