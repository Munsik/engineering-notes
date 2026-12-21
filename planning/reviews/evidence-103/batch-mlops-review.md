## ML 06 운영 체크리스트 편집 전 계획

2026-12-22. 기준 e932bf6095f7e7afb3c74ebe8ff19652f5d87623. 한영 색인과 06, planning/collections/05-detection-alerting.md의 5-1, 공통 체크리스트와 project-v1을 먼저 대조했다.

- 독자는 실시간 Elasticsearch ML job의 새 경보가 끊겨 인수인계를 앞둔 당직자 한 명이다. “지금 입력이 처리되고 있나?”, “점수가 기준을 넘었는데 왜 새 경보가 없나?”, “연속 조건을 바꿀까, 먼저 입력을 복구할까?”에 답한다.
- 02의 시간 설계, 03의 메모리 산정, 04의 점수 재해석, 05의 예외 변경과 달리 이 글에서는 처리가 끝난 구간인지 확인하고 규칙 실행을 조사할지 정한다. 조사 후 조치 이력은 10으로 넘긴다. 두 색인의 06 진입점과 검증 절을 유지한다.
- 9.x 자체 구축과 ECH에서 job과 datafeed 통계, 원본과 확정 버킷, 규칙 이력을 대조한다. ECH와 로컬 9.6.0 합성 실습으로 서로 다른 버킷 수와 연속 실행 수를 구분한다. 과거 분석이 예정대로 끝난 정지는 실시간 중단과 다르다.
- 산출물은 구간과 시간대, 처리 여부, 규칙 실행, 새 경보와 통지 증거, 보류 사유와 다음 조치를 적은 인계 기록이다. 실제 서비스 복구, 실시간 통지 지연 보장, ECE·ECK·Serverless 적용성은 범위 밖이다.

## 원전과 수치 대조

2026-12-22 KST. [한국어](../../../src/content/docs/ml/anomaly-detection/06-operations.md)와 [영어](../../../src/content/docs/en/ml/anomaly-detection/06-operations.md) 기준이다. 기존 실험 재계산과 새 운영 권고를 구별했다.

- [경보 설정](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-configuring-alerts) Anomaly detection alert rules 5~8단계, Alert delay, jobs health와 memory_status 설명을 대조했다. 기본 severity 75, 임시 결과 소멸 가능성, event.ingested 유무, 연속 일치, hard_limit의 불완전 처리를 구별했다. [자체 구축](https://www.elastic.co/subscriptions) 주 5와 [Cloud](https://www.elastic.co/subscriptions/cloud) 주 4가 명시한 Platinum·Enterprise는 이상 탐지 기반 경보에 적용했다. 커넥터별 제공 범위와 세부 버전의 GA 최초 시점은 단정하지 않았다.
- [job 통계](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-get-job-stats)의 data_counts와 model_size_stats, [datafeed 통계](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-get-datafeed-stats)의 state, [버킷 API](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-get-buckets)의 exclude_interim, desc, event_count를 대조했다. 12개 × 5분은 연속성 확인용 예시다. 최신 기록 하나로 중간 누락을 배제하지 않는다.
- [시작](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-start-datafeed)의 start 포함·end 제외, [생성](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-put-datafeed)의 query_delay 60~120초, check_window 계산, max_empty_searches 미설정, chunking_config 권고, [미리보기](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-preview-datafeed)의 호출자와 실행 역할 차이, [reset](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-reset-job)의 종료 전제와 결과 삭제를 확인했다. [복구 절차](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-ad-troubleshooting)는 failed 기준이다. [전체 버킷](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-get-overall-buckets)의 top_n 평균과 개별 점수 기준은 다르다. 90과 10은 설명용 예시다.
- [ECH 9.6.0 기록](../../../labs/anomaly-detection/alert-ingested/results/ech-9.6.0.json)의 UTC 12:05:30에서 rule1의 12:05:43까지 13초다. 12:20과 12:25 버킷의 56.2점과 35.7점, rule3과 rule4의 실행 시각과 신규 경보를 대조했다. rule3의 12:10:55 신규 경보가 짧은 간격의 실패를 일반화할 수 없게 한다. 서로 다른 시작 시각의 단일 사례다.
- [로컬 실험 코드](../../../labs/replay/timing.py)와 [기본 규칙](../../../labs/anomaly-detection/alert-ingested/03-rules.console)을 대조했다. actions는 빈 배열이다. [입력](../../../labs/replay/results/spike.json) 1,440개 중 900ms 15개를 셌다. [결과](../../../labs/replay/results/timing.json)에서 job_id별 25점 이상 버킷 3개씩, 최고 53.98588048634285다. job별 최소 event.ingested를 해당 rule.id의 첫 new-instance 시각에서 뺀 차는 41.226초와 47.260초다. 각 규칙에서 첫 기록 뒤 execute 세 번을 확인했다. 연속 조건 1과 2에서 새 경보가 열린 job 수는 각 2/2와 0/2다. 같은 시계와 입력을 공유한 두 job으로 독립 환경 두 번의 실험은 아니다.

## 반례와 보류

- V02 ml/anomaly-detection/06-operations.md 착수 질문 세 개와 인접 글의 경계는 첫 절에 남겼다. 이 글에서 바뀌는 결정은 경보가 없을 때 입력을 조사할지 규칙 실행을 조사할지다.
- V03 추가 검토 중 · ml/anomaly-detection/06-operations.md 한영 색인의 기존 06과 검증 절을 유지했다. 직접 진입자는 실시간 운용 여부와 구간을 지정하고 조사 결과와 미확인 사항을 적는다. 권한과 job 동기화 문제는 11로 연결했다.
- V06 ml/anomaly-detection/06-operations.md 확정 버킷을 센 수치로 경보량 상한을 추정하던 설명을 양쪽에서 고쳤다. 연속 조건 하나만 바꿔도 같은 입력의 경보 유무가 달라졌다. 수신 시각과 실시간 대응 비용은 추정하지 않았다.
- V10 ml/anomaly-detection/06-operations.md 시니어 운영자의 반론은 미리보기 성공이면 입력 장애를 배제할 수 있다는 것이다. 호출자와 실행 역할이 다르면 성립하지 않는다. 책임자의 반론은 47.26초 내 경보가 열렸으니 1분 통지를 약속해도 된다는 것이다. 시작점이 원래 장애가 아니며 통지 작업도 없다. 입력 공백이면 규칙 조정을 보류하고 정상 처리와 기준 충족이 확인되면 규칙을 점검하도록 두 언어의 핵심 판단을 재독했다.

보안 전용 인터랙티브 실습은 이 글에 없다. ML 작업 재실행, 새 ML 조회문의 환경별 실행, 이미지 권리·UI 전체, 인접 실습의 모든 수치, 버전별 제약 전체와 최신 문헌 전수 검토는 미결이다. 합본 빌드와 화면·실제 독자 검토, 편집·발행 승인은 별도다.

## 독립 재검토 · 2026-12-22

- V01 ml/anomaly-detection/06-operations.md main 8261b4a와 Draft e932bf6, PR 101·102의 변경 경로와 한영 색인·본문을 확인했다. 출처·양쪽 문체·용어집·보안 기준은 두 리비전에서 동일하다. main 49개와 PR의 54개 차이 및 본문 CC BY 4.0, 별도 코드 MIT, 제3자 자료의 범위는 [대조 기록](project-v1.md)을 따랐다. 공개 시 권리 범위를 다시 확인한다. 보안 전용 실습은 이 글에 없다.

[동일 입력 검색 시험](../../../labs/editorial-103/arrival-and-delivery/README.ko.md)에서 시각 필드만 바꿨다. 300,000ms 경계 직전의 B는 발생 기준으로 A와, 도착 기준으로 C와 함께 조회됐다. 두 노드에서 ID 차이는 없었다. 도착 기준 첫 구간만 보고 입력이 사라졌다고 결론내리면 불필요한 재처리가 생긴다. datafeed의 실제 지연 탐지를 시험한 결과로 해석하지 않는다.

[이전 결과 재집계](../../../labs/editorial-103/arrival-and-delivery/historical.py)에서 연속 1회 조건의 두 경보 지연 차이는 6.034초다. ECH 요약에는 12:25:55와 12:30:56 사이 개별 실행 시각이 없다. 중간 실행 네 번이라는 문구는 양쪽에서 철회했다. [규칙 고급 설정](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-configuring-alerts)은 결과 기록 시각과 버킷 시각을 구분한다. [NeurIPS 2024 평가 연구](https://papers.neurips.cc/paper_files/paper/2024/hash/c3f3c690b7a99fba16d0efd35cb83b2c-Abstract-Datasets_and_Benchmarks_Track.html)의 지표 편향 논의를 참고했고 이 실습으로 장애 탐지율을 추정하지 않았다.

첫 영어 자유 응답이 원본 대조보다 규칙 이력을 먼저 확인한다고 답해 두 언어에서 원본과 확정 버킷 대조를 첫 문장에 넣었다. 영어 자유 답변은 여전히 순서를 바꿨다. 처리 미확인 상황을 정상으로 볼 수 있느냐는 질문의 기대값은 N이다. 첫 설명은 한영 N/N, 단답은 Y/N이었고, 수정 후 설명 N/U, 단답 Y/Y로 악화됐다. C26을 다시 열었다. 실제 독해 재검토 전까지 승인하지 않는다.

첫 빌드의 홈 버전 표시는 한국어에서 빠졌다. 기준 블록 이름을 복원하고 재생 실험의 표준 경로를 유지했다. 원본 응답이 확인되지 않은 top_n별 3·2·1 구간 수를 삭제하고 세 작업에서 동일한 구간과 개별 점수를 확인하는 절차로 바꿨다. 예측 제약은 forecast API의 over_field_name 기준을 명시했다.

[출처와 해시](batch-mlops-sources.tsv) · [첫 요점 문답](batch-mlops-first.jsonl) · [절 문답](batch-mlops-reader.jsonl) · [문항과 기준](section-questions.tsv) · [개별 결정](decisions.tsv)

초안 당시 보류 사항과 아래 재심 결과를 구분한다. 첫 원고 513e2cb·8a7528a, 재심 후 6dfeb2e·7eeb3eb. 요점과 별도로 절 문항은 양쪽 언어 각 3개가 기대값에 맞았다. 재심 후 지문과 질문 해시가 같아 재사용했다. 모델 대리 시험으로 실제 초독자와 외부 실무자의 승인은 없다. C05·06·08·21·42~45는 모든 사실과 수치의 근거 및 버전별 제약·링크 전수 대조가 남았다. C12·13은 기존 제품 조합과 외부 전달까지 독립적으로 재현한 원본이 부족하다. V03~05·07~09·11은 시리즈 종료 과제, 전체 출처·반례, 공개 범위, 문체와 독자 확인을 계속한다. 발행 보류.
