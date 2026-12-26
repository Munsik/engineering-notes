# 이상 탐지 05 예외 범위 검토

## 원고 수정 전 계획 · 2026-12-22

매주 배치 점검 중에도 주문 서버 장애에 대응해야 하는 당직 ML 운영자를 독자로 둔다.

1. 배치 서버만 조용히 하려면 점검 시간 전체를 빼도 될까?
2. 결과를 숨겨도 다음 구간의 모델이 그 값을 배울까?
3. 급증 한 건이 없어지면 같은 시간에 검토할 건수도 줄까?
4. 새 규칙을 적용하기 전에 어느 기록을 대조하고 언제 철회할까?

04에서 확인한 확정 레코드와 당시 기준을 받아 05에서 호스트별 규칙과 시간대 예외의 범위를 결정한다. 06의 경보 검증, 알림 03의 발송 제어, 10의 장기 판정 집계는 해당 글에 맡긴다. Elastic Stack 9.x 자체 구축과 Hosted에서 공식 API의 기본값과 범위를 확인하고 기존 Hosted 9.6.0의 15분 기준 작업과 결과 억제 작업의 같은 한 시간을 두 회차별로 재집계한다. 급증만 억제돼도 이후 구간이 기준을 넘는 경우와 함께 남겨야 할 장애까지 사라지는 경우를 구분한다. 현장 산출물은 작업·탐지기·호스트·구간별 예외 전후 기록과 채택 또는 철회 사유다. 대조할 장애 기록이 없으면 보류한다. Serverless, 실제 수신 건수와 탐지율 추정, 운영 환경 변경은 다루지 않는다.

## 근거와 적용 범위 · 2026-12-22

- V02 ml/anomaly-detection/05-noise-and-exceptions.md [질문표](../reader-decisions-103.md)와 대조했다. 발송 중단이면 알림 03으로 보낸다. 다른 호스트의 장애를 계속 잡을 때와 모든 작업의 학습까지 멈출 때의 선택이 다르다.
- V03 대조 중 · ml/anomaly-detection/05-noise-and-exceptions.md [한국어](../../../src/content/docs/ml/anomaly-detection/index.md)와 [영어](../../../src/content/docs/en/ml/anomaly-detection/index.md) 목차, [기획](../../collections/05-detection-alerting.md)을 대조했다. 04의 확정 점수에서 출발해 05에서 예외별 누락 기록을 만들고 06에서 실행 이력과 대조한다. 05 전용 기획 출처 목록은 찾지 못했다.
- V06 ml/anomaly-detection/05-noise-and-exceptions.md 0점인 구간 요약과 개별 이상 레코드 부재, 장애 부재와 미발송을 분리했다. 급증 하나가 빠져도 다음 두 구간이 검토 대상이 됐다. 같은 시각 다른 호스트에 대한 시험은 제안이다.
- V10 ml/anomaly-detection/05-noise-and-exceptions.md 시니어의 반론은 90점 기준이면 양쪽이 한 건으로 같다는 것이다. 시각이 다르고 원인 분리가 없어 같은 장애를 잡았다고 결론 내리지 않는다. 운영 책임자의 반론은 점검 중 일괄 제외가 간편하다는 것이다. 주문 장애를 놓칠 비용을 고려해 연결한 모든 작업의 학습과 결과를 생략해도 되는 경우에만 기본 일정을 선택한다. 기준선부터 장애가 빠졌다면 보류한다.

### 수치 반증과 재검산 · 2026-12-22

[ML 입력과 판정](../../../labs/repeat-96/README.md), [입력과 요청](../../../labs/repeat-96/console.py), [저장 응답](../../../labs/repeat-96/ech-ml.json)을 대조했다. 2026-12-18 Hosted 9.6.0 기존 두 회차의 15m와 skip을 각각 재집계했다. 이 과거 실험을 새로 실행하지 않았다. 모두 closed, 각각 4,032건이다. 2026-12-16 18:00 이상 19:00 미만 UTC, i=3960~3971의 5분 표본을 세 개씩 묶으면 평균은 203.33·56·55·54ms다. 15분 high_mean에서 actual > 120일 때 skip_result만 추가했다. 두 번 모두 is_interim=false인 점수가 94.89·25.21·13.12·5.38에서 없음·94.85·76.02·32.00으로 바뀌었다. 원점수 기준 75점 이상은 1→2, 90점 이상은 1→1이다. 120과 같은 값은 연산자 해석이며 실측 경계 사례는 없다. 원인과 오탐률을 추정하지 않는다.

### Elastic 원 발행처와 확인 절 · 2026-12-22

- [v9 작업 생성](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-put-job)의 custom_rules.actions, conditions, scope와 [작업 변경](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-update-job)의 detectors, [필터 생성](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-put-filter)의 items를 대조했다. [rare 함수 제약](https://www.elastic.co/docs/reference/machine-learning/ml-rare-functions)과 API의 time 조건 표현이 달라 범위만 권한다. [경보 설정](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-configuring-alerts)의 Alert delay는 연속 충족 횟수다.
- [작업 실행](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-ad-run-jobs)의 Scheduled events에서 0점과 소급 불가, [이벤트 추가](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-post-calendar-events)에서 두 기본값, [작업 연결](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-put-calendar-job)에서 그룹 명칭을 확인했다. [DST](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-ad-dst-calendars)의 Managing multiple time zones는 지역별 분리를 선택지로 둔다. [복귀](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-revert-model-snapshot)의 delete_intervening_results와 [초기화](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-reset-job)의 닫힌 작업 요건을 구분했다.
- [자체 구축](https://www.elastic.co/subscriptions)과 [Hosted](https://www.elastic.co/subscriptions/cloud)의 Single metric and multi-metric 행 HTML을 확인했다. 두 표에서 Platinum과 Enterprise에 표시되며 자체 구축 각주 18의 신규 판매 제한을 분리했다. 본문 링크의 Kibana v9.6.0 원본 JSON에서 iowait와 DNS의 actual lt 0.25와 350, skip_result를 각각 확인했다.

### 한영 재독과 남은 범위

두 언어에서 결과만 숨긴 시험과 두 호스트를 쓰는 제안을 분리했다. 범위를 빼면 주문 서버도 억제되고 조건을 빼면 배치 서버의 작은 값도 적용 대상이다. 반복 점검이 이미 학습됐다는 단정과 근거 없는 점수 변화 해석을 뺐다. 호스트별 동시 장애, calendar 비교 실행, 실제 수신, 버전별 기능 단계, 공개본 권리와 렌더링, 모델 및 실제 독자 시험은 이 검토로 확인하지 않았다.

## 독립 재검토 · 2026-12-22

- V01 ml/anomaly-detection/05-noise-and-exceptions.md main 8261b4a와 Draft a2463a1, 다른 열린 PR 두 건의 변경 경로와 한영 색인·본문을 대조했다. 출처, 양쪽 문체, 용어집, 보안 기준은 두 리비전에서 동일하다. main 49개에 PR의 54개를 우선하고 추가 기준을 별도 기록한다. 본문 CC BY 4.0, 별도 코드 MIT, 제3자 자료의 범위는 [대조 기록](project-v1.md)을 따르고 공개 시 재확인한다. 보안 전용 실습 기준을 이 원고에 확대하지 않았다.
기존 ECH와 입력이 다른 [로컬 결과](../../../labs/repeat-96/local-ml.json)의 runs 두 개 모두 skip.window.count가 0이다. h12의 55분 상승을 15분 사례와 합치지 않았다. [NeurIPS 2024의 평가 연구](https://papers.neurips.cc/paper_files/paper/2024/hash/c3f3c690b7a99fba16d0efd35cb83b2c-Abstract-Datasets_and_Benchmarks_Track.html)는 지표 편향을 다룬다. 이 네 구간의 점수에서 장애 탐지율을 추정하지 않는다.

두 노드에서 입력 네 건 중 점검 요청 A만 빼야 했다. 경로를 제외하면 C와 D만 남아 일반 요청 B를 잃었다. 발신자 표시로 제외하면 B·C와 표시 없는 D가 남았고 조건을 풀면 네 건이 돌아왔다. D의 신원은 미확인이다. 재요청한 C는 같은 ID다. 검색 조건의 결과만 관측했다. 점검 중 주문 장애를 잡았다는 근거로 쓰지 않는다.

첫 한국어 설명은 다른 호스트를 대조할 근거가 없다며 U를 골랐다. 영어 예문이 실제 두 호스트 실행으로 읽히는 부분을 제안으로 한정하고 양쪽 요점에 같은 구간의 대조 대상을 명시했다. 설명은 한영 U/Y에서 Y/Y, 단답은 N/Y에서 Y/N으로 바뀌었다. C26은 재심한다. 판단 기준 절의 여섯 질문은 지문이 바뀌어 같은 모델로 다시 물었다. C05·06·08·21·42~45는 rare 조건의 문서 차이와 버전별 기능 가용성, 사례별 인용과 수치를 전수 대조하기 전까지 보류한다.

[출처와 해시](batch-noise-sources.tsv) · [격리 시험](../../../labs/editorial-103/vector-and-exclusions/README.ko.md) · [첫 요점 문답](batch-noise-first.jsonl) · [최종 절 문답](batch-noise-reader.jsonl) · [문항과 기준](section-questions.tsv) · [개별 결정](decisions.tsv)

첫 한영본 4dd4fd9·3137804, 재심 후 7fa7968·7f28453. 두 회차의 상태 코드와 비교 대상 값·ID 집합은 일치했다. 성능이나 실서비스의 효과를 추정하지 않았다. 절 문답은 6/6이지만 요점의 전이 문답과 구별한다. 모델 대리 시험이며 실제 초독자와 외부 실무자의 승인은 없다. V03~05·07~09·11은 전체 시리즈의 종료 과제, 문장별 근거, 반례·반복 범위, 권리·문체, 전이 문답과 독자 검토가 더 필요하다. 발행 보류.

## 최종 원고 화면 확인

7f28453의 빌드에서 [Chrome 검사](../../../labs/editorial-103/article_tables.cjs)로 한국어와 영어 각각 320px·1280px의 표 마지막 셀, 문서 가로 넘침, 두 요점 링크와 언어 전환을 확인했다. 네 경우 모두 가로 넘침은 0px였다. 해당 글 안의 실험은 코드와 기록으로 제공하며 예측·초기화 버튼이 있는 별도 대화형 실습은 없다. 실서비스와 실제 독자 시험은 미확인이다.
