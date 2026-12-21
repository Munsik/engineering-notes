# 이상 탐지 04 · 과거 점수와 당시 판단 대조

2026-12-21 10:38 KST. ML 04는 다음 날 낮아진 점수를 본 당직자가 어제 조치를 오판으로 바꿀지 결정한다. 같은 건인가? 임시 결과였나? 최초 점수와 경보 시점 점수는 같은가? 같은 임계값으로 다시 세면 몇 개인가? 02의 시간 단위 실험을 재사용하되 설정 대신 동일 record 대조를 다룬다. 03의 자원 문제와 05의 예외 조정, 09의 원인 추정은 제외한다. 두 회차 정렬 후 5분 첫 세 건의 detector·시각, 최초·현재 값, 임시 여부를 대조한다. 미일치나 전달 증거 누락이면 통지 여부 판단을 보류한다. 코드 버전 확인이 어려우면 구현 단정을 제거한다.

2026-12-21 KST 10:38:14 시작. 4279e59. 기존 04 개정. 양 언어 index, ROADMAP 205행, 00-site-structure 9행 대조. 시리즈의 탐지 설정에서 운영으로 넘어갈 때 당직자가 남길 결과물은 같은 결과의 점수와 실행 당시의 규칙 기록이다. ML 전용 별도 공식 목록은 발견하지 못했다.

당일 공식 원문 대조. Elastic anomaly-detection의 ml-ad-view-results 중 Bucket results, View results with ES|QL에서 구간 하한 75/50/25/3/0과 9.0 예외, GA 배지와 접근 제약 확인. ml-ad-explain에서 현재 포함 12개 구간 영향, 고분산·불완전 구간, 재정규화 기간 확인. ml-getting-started의 Top Influencers와 Anomalies는 원인 입증에 부족하다. Get records와 Get buckets API 응답 필드, ml-configuring-alerts 4~7단계를 맞춰 최초 점수로 보고하던 권고를 수정했다. 공식 self-managed 및 Cloud 구독표의 anomaly detection 행을 읽었다.

labs/repeat-96/console.py 151~192행과 README, ech-ml.json의 각 회차 두 번째 원소 records를 시간순 정렬. 두 회차 각각 count=12, detector_index=0, is_interim=false, i=0..11에 timestamp=1797444000000+300000*i, actual=[50+7*(3960+i)%11+150*(i<3)] 확인. 두 응답 객체 전체 일치. 첫 세 건 200/207/203ms, 최초 약 90.65에서 94.89/94.89/85.03. 항상 감소한다는 반론은 두 상승으로 기각. 책임자 관점에서 90 이상은 3→2건이나 75 이상은 3→3건이라 기준 제거 시 감소 결론 철회. 실무자 관점에서 실행 시각이나 발송 기록을 빼면 실제 통지를 판정할 수 없다. 기존 ECH 9.6.0 합성 실험 재집계만 수행했다. 회차 간 건수 차이 0, 성능·효과·발송 미확인.

coverage.py와 diff --check 통과. 원본 이미지 세부·권리, 최근 연구 검토, 실제 독자 및 최종 화면·합본 검증은 별도 보류.
2026-12-21 10:43:41 KST 담당 종료

[한국어](../../../src/content/docs/ml/anomaly-detection/04-reading-results.md) · [영어](../../../src/content/docs/en/ml/anomaly-detection/04-reading-results.md). 원문은 [결과 보기](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-ad-view-results), [경보 설정](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-configuring-alerts), [점수 해석](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-ad-explain), [record](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-get-records), [bucket](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-get-buckets)을 대조했다. 측정 파일은 [기존 합성 실험](../../../labs/repeat-96/ech-ml.json)이다.

## 통합 검토와 판정

[한국어 기준](https://github.com/Munsik/engineering-notes/commit/55ace696f0151353da0f17aea6f47b8286cfbc03) · [영어 번역](https://github.com/Munsik/engineering-notes/commit/5072b8dbbd5930e095a7a5b0bee4abb6e357e784) · [원전 대조 목록](batch-ml-sources.tsv) · [미결과 결정 사유](decisions.tsv) · [원고 해시](project-v1.tsv) · [모델 원문](batch-ml-reader.jsonl) · [문항](section-questions.tsv)

2026년 12월 21일에 개정 계획을 먼저 기록했다. 과거 실험의 사전 설계까지 입증하지 않는다. [탐지와 알림 기획](../../collections/05-detection-alerting.md)에는 두 경로가 있다. main 8261b4a와 검토 시작 4279e59의 출처·양 언어 문체와 용어 기준을 대조했다. 54개 기준은 PR 기준이다. 권리 고지의 차이는 [공통 대조표](project-v1.md)를 따른다. 보안 전용 실습을 다루는 원고는 아니다.

[신규 실험 계획](../../../labs/editorial-103/handoff/plan.ko.md)과 [실행 기록](../../../labs/editorial-103/handoff/README.ko.md)은 기존 제품 실험과 구분한다. 10:40:36에 실행 전 계획을 기록했다. 초기 정렬 열 오류를 고쳐 10:41~10:42에 격리한 두 노드에서 차례로 실행했다. ES|QL의 [ROUND](https://www.elastic.co/docs/reference/query-languages/esql/functions-operators/math-functions/round)와 [조건별 집계](https://www.elastic.co/docs/reference/query-languages/esql/commands/stats-by)를 사용했다.

- V02 ml/anomaly-detection/04-reading-results.md 개정 전 질문 네 개는 첫 단락에 있다. 02의 bucket 폭을 재설계하지 않고 04에서 동일 record의 시간과 임계값을 맞추는 결정을 다뤘다. 05의 예외 처리로 넘어가기 전에 오탐 판정을 보류할 조건이 추가됐다.
- V03 ml/anomaly-detection/04-reading-results.md [한국어 색인](../../../src/content/docs/ml/anomaly-detection/index.md)과 [영어 색인](../../../src/content/docs/en/ml/anomaly-detection/index.md)에서 대응할 이상을 고르는 질문부터 조사 기록과 규칙 유지·변경 조건까지 이었다. 두 언어에서 점수 FAQ는 각각 기존 04 한 곳을 가리킨다. 직접 진입 시에도 시각과 job, 대상, detector를 맞춘 뒤 예외를 검토하도록 했다.
- V06 ml/anomaly-detection/04-reading-results.md 이전 두 회차의 12건에서 기준 90을 75로 바꾸면 건수 감소가 사라진다. 별도 합성 자료에서 현재 값이 없거나 잠정인 두 건을 따로 두었다. 나머지 두 건 중 실제 비교는 한 건이고 반올림을 먼저 하면 두 건이다. 불필요한 호출 비용이 생길 수 있으나 실제 발송과 업무 피해는 미확인이다.
- V10 ml/anomaly-detection/04-reading-results.md 수정 뒤 별도 검토에서 책임자가 최초 점수만으로 당시 대응을 평가하자는 주장과 시니어 운영자가 화면 값으로 재집계하자는 주장을 대조했다. 실행 당시 기록을 빼면 통지 증명이 불가능하다. 반올림을 빼자 89.996은 경계 아래로 돌아갔다. 원래 5분 결과를 시간순으로 맞추니 3건 중 두 건은 상승했다. 공식 설명의 감점 가능성을 확인해 고분산이면 항상 낮아진다는 표현을 양 언어에서 고쳤다. 그림과 일부 수치의 전수 대조는 미결이다.

모델에 Renormalization 절만 제공한 결과 90점 기준 감소, 75점 기준 감소, 실제 두 번 전달 여부에 양쪽 모두 Y·N·U였다.
이 결과는 실제 독자 검증에 포함하지 않았다. 두 언어 각각 320px와 1280px에서 끝열, 도입과 결과의 핵심 판단 링크, 언어 전환을 확인했다. 첫 화면 시험 후 표현을 다듬어 해당 절의 입력 해시를 다시 확인했다. 별도 실습 직접 진입·초기화 적용 범위, 권리와 문헌, 미확인인 다른 항목은 승인하지 않는다.
