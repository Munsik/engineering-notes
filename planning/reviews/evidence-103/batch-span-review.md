# 이상 탐지 02의 분석 구간과 조회 지연 검토

## 편집 전 계획 · 2026-12-22

대상은 짧은 응답 지연 급증을 놓쳤다는 보고를 받은 당직 엔지니어 한 명이다. Elasticsearch와 Kibana 9.x 자체 구축과 Elastic Cloud Hosted(ECH)에 한정한다.

- 장애가 15분이면 1시간 구간은 버려야 하나?
- 조회 뒤에 문서가 검색됐다면 어느 설정부터 시험하나?
- 지연 경고가 없을 때도 원본과 대조해야 하나?
- 재생 점수만으로 경보 시한을 지켰다고 판단할 수 있나?

01에서 정한 비교 대상과 함수를 고정한다. 02에서는 동일한 대상과 시간 경계의 원본 건수와 확정 입력 건수, 검색 가능 시각을 대조해 분석 구간과 조회 지연 중 어느 것을 먼저 시험할지 결정한다. 같은 입력에서 구간만 바꾼 기존 ECH 두 회차와 제공 작업 정의를 확인한다. 집계로 건수가 달라지거나 검색 시점 근거가 없으면 원인 판단을 보류한다. 후보별 누락 건수, 점수, 실시간 경보 시각과 채택 여부를 남겨 03의 자원 검토와 06의 운영 검증에 넘긴다. 04의 점수 재산정, 알림 정책 설계, Serverless, 실제 서비스 성능 추정은 제외한다.

## 근거와 적용 범위 · 2026-12-22

- V02 ml/anomaly-detection/02-bucket-span-and-data.md 위 질문 네 가지와 [질문표](../reader-decisions-103.md)의 빈 구간 사례를 대조했다. 01에서 비교 대상을 정한 뒤 이 글에서 관측 간격과 조회 지연을 따로 정한다.
- V03 ml/anomaly-detection/02-bucket-span-and-data.md [한국어](../../../src/content/docs/ml/anomaly-detection/index.md)와 [영어](../../../src/content/docs/en/ml/anomaly-detection/index.md) 목차, [기획](../../collections/05-detection-alerting.md)의 기존 글 범위를 대조했다. 02의 독립된 출처 목록은 없다. 선행 지식 없이 들어와도 조회 주기와 지연의 차이를 먼저 읽고 시험 기록을 03과 06에 넘길 수 있게 했다.
- V06 ml/anomaly-detection/02-bucket-span-and-data.md 구간별 확정 입력과 원본 차이를 비교할 때 한 문서가 한 입력인 조건을 명시했다. 120건과 100건의 차이는 가정이다. 검색 시각 기록이 없으면 조회 지연을 원인으로 확정하지 않는다. 누락 개선과 늦은 경보의 비용을 따로 확인한다.
- V10 ml/anomaly-detection/02-bucket-span-and-data.md 시니어 운영자의 반론은 확정 결과 12건이면 1건보다 더 잘 찾았다는 것이다. 같은 한 시간에 같은 급증 하나를 넣었고 분석 단위가 달랐다. 한영 모두 사건 수 비교를 배제했다. 책임자의 반론은 지연을 늘려 한 건이라도 더 읽으면 된다는 것이다. 경보 시한을 넘기면 변경을 보류하고 수집 경로를 점검하도록 했다.

### 수치 반증과 재검산

[재현 조건](../../../labs/repeat-96/README.md)의 ML 입력과 판정, [입력과 요청](../../../labs/repeat-96/console.py), [저장 응답](../../../labs/repeat-96/ech-ml.json)을 대조했다. 2026-12-18 ECH 9.6.0 합성 실험의 기존 두 회차를 재집계했다. 새 실행은 없다. 각 회차의 5m, 15m, 1h 작업은 모두 종료됐고 각 4,032건을 처리했다. 2026-12-16 18시 이상 19시 미만 UTC의 표본 3960~3971을 생성식으로 계산했다. 각 구간의 시각과 평균을 결과의 timestamp와 actual에 대조했고 is_interim은 모두 false다. 두 번 모두 12·4·1건, 첫 평균 200·203.33·92.08ms, 최고점 94.88883·94.88883·92.4944987이다. 합은 1,105ms다. 90점 이상인 레코드는 2·1·1건으로 한 시간 구간도 급증을 놓친다고 단정할 수 없다. 93점 이상이면 1시간만 탈락한다. 두 임계값은 사후 비교 예시다. 경계에 걸친 급증, 오탐률, 실시간 지연, 고객 환경에 대한 효과는 미확인이다.

### Elastic 원 발행처와 확인 절 · 2026-12-22

- C05·06·42·43 [작업 생성](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-put-job)의 analysis_config와 bucket_span, [작업 실행](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-ad-run-jobs)의 Bucket span, [데이터 피드 생성](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-put-datafeed)의 frequency, query_delay, delayed_data_check_config, chunking_config를 대조했다. v9 API의 생성 후 제약, 5m 기본값, 60~120초와 검사 범위를 구분했다. [지연 검사](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-delayed-data-detection)의 Important에서 집계 시 다른 요약 필드를 쓰면 검사 비활성화가 의무임을 확인했다.
- C07 [자체 구축](https://www.elastic.co/subscriptions)과 [Hosted](https://www.elastic.co/subscriptions/cloud)의 Machine learning에서 Anomaly detection과 경보 규칙 각주를 분리했다. 일반 텍스트에 등급 기호가 빠져 통합 시점에 두 표의 HTML을 다시 대조했다. [태그별 설정](../../../labs/editorial-103/provenance/upstream.tsv)에서 두 버전의 Linux 45m, Windows 2h를 확인했다.
- C08·21 [집계 요건과 권장값](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-configuring-aggregation), [함수 제약](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-functions), [FAQ의 최소 데이터](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-ad-troubleshooting), [rare의 학습 조건](https://www.elastic.co/docs/reference/machine-learning/ml-rare-functions)을 구분했다. [확정 입력](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-get-buckets)의 event_count, [레코드](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-get-records)의 record_score, [ECS](https://www.elastic.co/docs/reference/ecs/ecs-event)의 event.ingested, [경보](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-configuring-alerts)의 Include interim results를 각각 확인했다.

### 한영 재독과 남은 범위

도입에서 같은 무경보 사례로 시작한다. 성능 보장처럼 읽혔던 필터 설명을 정확 일치 조건과 제외 위험으로 고쳤다. 같은 합성 입력과 임계값, 경계, 시한을 넘길 때의 보류 조건을 두 언어에서 확인했다. 화면별 이동과 실습, 모델 독해, 실제 독자 검증, 발행 승인은 이 대조에 포함하지 않았다.

## 통합 재심 · 2026-12-22

- V01 ml/anomaly-detection/02-bucket-span-and-data.md 주 브랜치 8261b4a와 Draft 3a88d56, 열린 #101·102 및 변경 경로, 두 언어의 색인과 원고를 확인했다. [기준 차이](project-v1.md)에서 설명한 49개와 추가 5개를 함께 적용한다. 출처·문체·용어·보안 기준은 두 판에서 같았다. LICENSE의 제3자 자료 예외와 공개 시점 권리는 발행 전에 재확인한다.
- 자체 구축과 Hosted 구독표의 Single metric and multi-metric 행에서 Platinum, Enterprise를 HTML로 확인했다. 기존 두 작업 정의와 점수 계산을 재확인했다. 02 전용 기획 출처 목록이 없으므로 C05를 보류한다. [새 합성 집계](../../../labs/editorial-103/receipt-windows/)에서는 15분 폭을 고정해도 UTC 기준 시작점을 10분 옮기면 최대 평균이 70에서 100ms로 바뀌었다. 이 결과를 ML 점수나 탐지율로 바꾸지 않는다. 두 회차 간 상태와 값 차이는 없었다.
- C47 조회 지연을 늘렸다가 경보 시한을 넘기면 채택하지 않는 조건을 두 언어로 정리했다. 구간을 짧게 할 조건도 첫 문장에 넣었다. [절 독해](batch-span-reader.jsonl) 5/6. 백분위수가 없다고 설명하고도 영어 답은 N이었다. 전이 설명은 두 판 모두 한영 Y로 맞았지만 단답은 N/N에서 Y/U로 바뀌었다. 영어 자유 응답도 빈 구간이 늘었다는 정보만으로 더 짧은 구간을 먼저 제안했다. C26 재개. 기능 상태, 모든 사실과 수치, 링크·예외 대조는 미완료다.
- [출처와 지문](batch-span-sources.tsv) · [첫 응답](batch-span-first.jsonl) · [재독](../../../labs/editorial-103/reader/after.jsonl) · [단답](../../../labs/editorial-103/reader/transfer/responses.jsonl) · [설명](../../../labs/editorial-103/reader/transfer/explain.jsonl). 첫 판 2d138cf·c8bcab9에서 e6d857f·2c19b01로 바꾸고 다시 물었다. 실험 절은 발췌문과 질문 해시가 일치했다. 모델 시험에 실제 독자는 참여하지 않았다.
