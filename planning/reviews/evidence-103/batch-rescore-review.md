# 이상 탐지 04 · 실행 시점의 점수와 당직 기록

2026-12-22 07:37:25 KST 착수. 기준 be98225ce83e2cbc9b341de05d9e19541caa45b9. 이번 개정 전 계획.

당직 엔지니어가 기존 대응 기록을 다시 판정할지 결정한다. 현재 점수가 낮아졌을 때 최초 점수로 규칙 판단을 복원할 수 있을까? 구간별 최댓값이 같으면 개별 이상도 같은가? 실제 통지를 판정하려면 무슨 기록이 필요한가? 02의 5분 폭과 03의 자원 판단을 가져오되 04에서는 같은 결과를 규칙 실행 시각에 대조한다. 합성 기록의 90점 경계와 75점 반례를 다시 보고, 경보가 발송됐다고 가정하지 않는다. 독자가 남길 것은 당시 비교와 재심 근거다. 예외 처리는 05에 맡기며 모델 정확도나 사람의 대응 품질은 평가하지 않는다.

## 검토 근거

- V02 ml/anomaly-detection/04-reading-results.md 첫 문단에 개정 전에 적은 질문으로 범위를 좁혔다. 구간 폭 재설계는 02, 예외 정책 변경은 05에서 다룬다. 이번 결정은 야간 당직 기록의 재판정이다.
- V03 ml/anomaly-detection/04-reading-results.md 두 언어 색인의 질문과 04 대표 주소를 유지한다. 조사할 이상을 고른 다음 원인과 조치 근거를 남기는 과정에서 구간 시작과 규칙 실행을 분리했다. 같은 절에서 대응 기록을 채운 뒤 예외로 이동한다.
- V06 ml/anomaly-detection/04-reading-results.md labs/repeat-96/ech-ml.json 두 회차의 1797444600000(2026-12-16 18:10 UTC), detector_index 0, 확정 결과를 재확인했다. 실제 203ms, 평소 56.29473285762014ms, 최초 90.64813256029979, 종료 뒤 85.03297. 기준이 90이면 판정이 달라지고 75면 유지된다. 이는 옛 원본에서 읽은 값이다. 규칙 실행 당시의 값과 통지 전송·수신은 미확인이다.
- V10 ml/anomaly-detection/04-reading-results.md 개정 뒤 책임자 관점에서 최초 점수로 발송을 인정할지, 시니어 당직자 관점에서 오늘의 점수로 어제 판단을 뒤집을지 반문했다. 당시 실행 기록을 빼면 어느 쪽도 입증할 수 없다. 구간과 실행의 시각을 분리하고 임시 결과 소멸 가능성을 추가했다. 요청과 장애 내역이 다른 원인을 입증하면 재심한다.
- C47 양 언어에서 점수 하락을 처음 접한 당직자의 질문으로 시작한다. 개별 이상의 최초 점수와 이후 감점 요인을 나눴다. 다중 구간 영향이 존재하면 무조건 +가 나온다는 오해를 줄이고 탐지기 표시 이름은 해당 화면으로 한정했다. 18:10 경계 사례와 당직자의 다음 조치를 같은 강도로 적었다.

### C05 · 2026-12-22 공식 자료 재대조

- [설명](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-ad-explain) Single bucket impact, Multi-bucket impact, Anomaly characteristics impact, Renormalization. 현재와 앞선 11개 구간, 단일 구간보다 영향이 뚜렷할 때만 + 표시. 고분산·표본 부족은 감점 가능성으로 표현했다.
- [Records](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-get-records) records의 initial_record_score, record_score, detector_index, anomaly_score_explanation. [Buckets](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-get-buckets) buckets의 timestamp는 구간 시작이다.
- [경보](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-configuring-alerts) 이상 탐지 규칙 설정 4~8단계의 결과 유형, 임계값, 임시 결과와 실행 시각. 기본 75와 비교용 90의 구분을 유지했다.
- [결과 읽기](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-ad-view-results) 점수 등급 경계 75·50·25·3·0 및 ES|QL 결과 접근 권한. [시작하기](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-getting-started) Anomalies 표의 탐지기와 대상.

## 합본에서 다시 확인한 범위

- V01 ml/anomaly-detection/04-reading-results.md [컬렉션 5](../../collections/05-detection-alerting.md), ROADMAP, 04와 두 색인, [앞선 판정](batch-ml-review.md)의 적용 범위를 다시 확인했다.

검토 시작은 2026-12-22 07:34:39 KST다. main 8261b4a와 열린 Draft #100의 be98225를 대조했다. #101·102와 기존 작업 트리의 변경 경로를 분리했다. 공통 49개에 PR 기준 다섯 개가 추가된다. 출처, 한영 문체와 용어, LICENSE의 글 CC BY 4.0과 코드 MIT 구분을 확인했다. 이번에 새 자산을 가져오지 않았다. 공개 시점의 권리 확인은 남는다. 한국어 17d564e877bbe10d46ad1cbc438155fe7d180c2a, 영어 1f969dd1268b0409b8fb3da57389bbc9bb0dc051 기준이다. 편별 해시는 [54개 기준](matrix.tsv)과 [추가 기준](project-v1.tsv)에 남겼다.

[출처 ID와 확인한 객체](batch-rescore-sources.tsv) · [개정 전후 근거](decisions.tsv) · [절별 질문](section-questions.tsv) · [응답](batch-rescore-reader.jsonl)

[이번 두 비교](../../../labs/editorial-103/means-and-scores/)에서 [사전 조건](../../../labs/editorial-103/means-and-scores/plan.ko.md)을 먼저 정했다. 7b2adcb9a6f998980b738313f8a55545158ee3b6의 check.py, run1.json, run2.json은 같은 합성 입력으로 격리 노드를 교체한 두 번의 신규 실행이다. 07:38~07:39에 차례로 실행했다. historical.py는 보관한 응답만 다시 읽는다. 9.6.0의 [Elasticsearch](https://www.elastic.co/docs/release-notes/elasticsearch)와 [Kibana](https://www.elastic.co/docs/release-notes/kibana) 릴리스 범위를 확인했고 이후 세부 버전까지 결과를 일반화하지 않았다.

[자체 관리형](https://www.elastic.co/subscriptions)과 [Hosted](https://www.elastic.co/subscriptions/cloud)에서 Machine learning anomaly detection 및 Anomaly detection rule types by Machine Learning 행은 Platinum과 Enterprise에 표시된다. 새 Basic 시험은 저장 기록을 조회했다. 5번 컬렉션의 공식 링크 16곳을 열고 적용 범위를 구분했다. 5-1-10의 탐지·사용자 규칙·경보·시작 예제·작업 생성 중 결과 표시와 규칙 설정을 직접 대조했다. 규모와 업그레이드의 네 문서로 과거 점수를 복원할 수 없다. Classic 규칙 생성, 이벤트 로그, 규칙 조사, 유지보수 창, 시스템 비교와 Universal 문서에서는 규칙 평가와 통지 경로를 구분했다. 특히 [유지보수 창](https://www.elastic.co/docs/explore-analyze/alerting/alerts/maintenance-windows)은 평가된 이상을 곧바로 수신 증거로 쓸 수 없는 반례다.

한영 본문이 가리키는 [원본 이미지](../../../src/assets/ml-ad/) 여섯 개를 대조했다. explorer-overview는 IP 99, 404는 98이다. explorer-anomalies의 세 탐지기와 anomaly-explanation의 404 실제 101, 평소 1.17, record 98.808, High variance Yes를 확인했다. smv-forecast는 다른 작업의 예측 영역, spike-vs-sustained는 개념도다. esql-ml-anomalies-view는 response_code_rates 작업에서 확정된 record의 600초별 최댓값을 내림차순으로 정렬했다. 첫 값 98.8088…은 표시 자릿수에서 98.8이다. lab-weblogs-advanced 화면과 수치가 비슷해도 동일 사건으로 연결하지 않았다. API의 신뢰구간 95%, 현재를 포함한 12개 구간, 심각도 하한과 9.0 예외, 기본 임계값 75와 사례의 90을 구분했다.

과거 console.py의 4,032개 중 3960~3962번에 150ms를 더했다. 5분씩 15분이다. UTC 18시부터 19시 직전까지 12건에서 첫 세 값은 200·207·203ms였다. 두 회차 모두 90 이상이 3→2건, 75 이상은 3→3건이다. 반올림을 먼저 하면 89.996도 90이 되는 기존 합성 대조를 재검산했다. 새 검색은 현재 값 누락 한 건, 잠정 한 건을 따로 두고 세 건을 비교했다. 두 회차 모두 90 이상은 최초 a·c와 현재 b·c, 대칭차 두 건으로 편차가 없었다. 실제 발송과 수신은 미확인이다. [Wagner 등, AISTATS 2026](https://proceedings.mlr.press/v300/wagner26a.html)은 평가 지표가 보존하는 성질을 다룬다. 이 사례의 탐지 효과나 통지 성능을 입증하는 자료로 쓰지 않았다.

C05·45·47을 확인했다. 요점 전이 설명과 단답은 각각 2/2였다. 한국어 자유 응답은 판단 기준이 명시되지 않았다고 답했다. 절 독해 5/6 중 영어 마지막 답은 전송 증거 부족을 설명하면서도 U 대신 N을 골랐다. 수신 여부를 모르는 상태에서 미수신으로 결론지을 수 없다. 재판정에 쓸 증거와 통지 여부를 한영 독자가 구분하는지 확인하기 위해 C26을 다시 열었다. C08·21·42·44는 전체 사실 목록과 문장별 원문 및 링크 대조를 끝내지 못했다. V01을 추가하고 V02·03·06·10을 재심했다. V04·05·07·08·09·11은 미확인이다.

07:44:03~07:46:19에 [자유 응답](../../../labs/editorial-103/reader/after.jsonl), [전이 단답](../../../labs/editorial-103/reader/transfer/responses.jsonl), [설명](../../../labs/editorial-103/reader/transfer/explain.jsonl)과 절 문항을 직렬로 시험했다. 모델 대리 결과다. 실제 초독자 검증은 하지 않았다. 07:49:11까지 320px와 1280px에서 두 언어의 표, 도입과 결과에서 요점 이동, 언어 전환 및 요점 직접 진입을 확인했다. 390px에서는 한영 요점의 줄바꿈과 조치 문장을 다시 읽었다. 본문의 이번 비교는 고정된 표와 코드로 제시한다. 예측과 초기화가 필요한 별도 실습 전체를 검증하지 않았다. 발행 보류.

## 2026-12-23 · 평가 시점과 수신 기록

- V08 ml/anomaly-detection/04-reading-results.md 당직자가 현재 85점을 보고 당시 통지를 판단할 수 있는지 묻는 상황으로 시작한다. 한영에서 최초·현재·규칙 평가 시점 점수를 구별하고 기록이 없을 때는 수신 여부를 미확인으로 쓴다. 앞선 독자·선행 글·결과 단위와 반론을 다시 대조했다.
- C08. [컬렉션 5](../../collections/05-detection-alerting.md)의 12월 21·22일 보완과 두 색인을 대조했다. 결과 유형과 ID, 버킷 시작 시각, 중간 결과, 재정규화, 평가 경계와 전달 증거까지를 04에서 다룬다. 5-1-10·5-1-11·5-2에 명시된 확인 목록 중 관련된 부분만 대조했다. 예약 데이터 뷰의 score와 Records API의 record_score를 구분했다. 주석이나 작업 일정만으로 규칙 실행이나 수신을 추정하지 않는다. Classic의 레코드·인플루언서 필터를 Universal 전체로 넓히지 않았다.
- 운영 책임자의 반론은 최초 90.648점이면 통지됐다는 것이다. ECH 9.6.0 high_mean 원본의 합성 지연값 4,032개를 5분 단위로 분석했다. 12월 16일 18:00 이상 19:00 미만 UTC의 확정 결과 중 18:10의 값은 actual 203 ms, typical 약 56.295 ms다. 이후 약 85.033점이다. 12개 레코드에서 90 이상은 3→2, 75 이상은 3→3이다. 실제 규칙 평가값·전달 기록은 없다. 실행 기록과 수신 기록을 각각 같은 사건에 연결할 때만 해당 판단을 바꾼다.
- 시니어 반론은 당시 점수를 복원하면 된다는 것이다. 최초 91과 현재 85를 고정해도 평가값 90·89·누락이면 90 이상·미만·미확인으로 갈린다. 두 번 모두 같았다. ES|QL CASE로 합성 자료를 분류했다. ML이나 알림 규칙을 재실행하지 않았다. 값이 높아도 Classic의 404 필터는 500을 제외할 수 있다.
- C44. 한영 각 39개 참조를 대조했다. 최종 HTML의 언어별 내부 경로와 절 12개에서 요점, ES|QL, 02의 15분 사례, 05 예외, 06 전체 버킷, 08 예제 작업과 데이터 뷰, 09 trace.id 등의 목적지를 확인했다. 표 6개와 그림 6개를 확인하고 그림 파일은 7b2adcb와 대조했다.
- [출처표](batch-rescore-sources.tsv)의 공식 문서 8곳에서 응답과 관련 절을 확인했다. 566·567은 배포별 ML 구독 범위, 1363은 버킷 시작, 284는 재정규화, 142는 탐지기 번호와 점수·관측·기대값, 290은 Classic 필터와 중간 결과, 287은 심각도 경계와 9.0 예외·결과 조회 권한, 298은 전체 표시와 95% 범위를 대조했다. 고정 Git 경로 중 1575~1577의 repeat-96 코드·원본, 1362의 반올림 경계, 1566의 동일 합계와 다른 ID를 원격 객체와 대조했다. 여섯째인 새 비교는 d0e4e16 로컬 객체를 확인했다. 원격 대조는 푸시 뒤 PR에 기록한다.
- C26 유지. [기존 세 문항 재검](section40-rescore-reader.jsonl)에서 두 언어 모두 통지 미확인을 구별했다. [추가 발췌](coverage40-rescore-reader.jsonl)와 별도로 한국어 단답은 형식에 따라 바뀌었다. C21·26·42는 미결이다.

[격리 비교](../../../labs/editorial-103/membership-and-score/README.ko.md)와 [단답 형식 대조](../../../labs/editorial-103/reader/transfer/format40.md)는 각각 두 회차를 따로 기록했다. 한국어 fa6ea8a, 영어 f143fda의 해시와 번역 기준, 두 색인의 이동 경로를 재확인했다. 320·1280px에서 두 언어의 첫 화면과 요점 직행, 언어 전환, 표와 그림을 확인했다. 가로로 페이지가 넘치지 않았다. 본문에 별도 입력·초기화 위젯은 없다. 실제 독자의 독해는 미확인이다.

## 2026-12-24 · 한영 재심

18:10 UTC 최초 90.65와 종료 85.03 사이의 규칙 실행 점수는 미확인이다. 확정 12건의 75·90·92 이상은 각각 3→3, 3→2, 0→2로 두 회차가 일치한다. 경보 횟수나 통지 수신 여부로 읽을 수 없다. 발송 기록만 있을 때 미수신 판정도 보류한다. [검산·독해·화면](batch64-review.md)에서 V02·03·06·08·10의 개정 범위와 V04·05·07·09·11의 확인 한계를 구분한다. C26을 보류한다.

- V11 ml/anomaly-detection/04-reading-results.md 11:45 이상 12:00 미만과 18시 UTC 한 시간, 5분 구간, 확정 12건, 203·56.29ms, 예시 90과 기본 75, 92의 역전, 발송과 수신, 9.0 예외와 9.6 뷰, 코드 블록 일치 확인. 320·1280px 양 언어에서 표 6개와 이미지 6개, 일반·요점 직행, 언어 전환, 08 본문 링크와 실습 직접 진입(두 언어 각각 절 13개)을 점검했다. 04 자체 입력 위젯은 없다. 독해와 실제 Kibana 작업 실행, 발행 승인은 별개다.

## 2026-12-24 · 판단 근거와 응답 형식 재심

- V11 ml/anomaly-detection/04-reading-results.md 18:10 UTC, 203ms와 약 56.29ms, 최초·종료 점수와 규칙 시각 미확인, 대상 값과 임시 결과, 수신 여부 보류를 재확인했다. 08 실습 링크와 직접 진입을 대조했다. 한영 320·1280px 일반·요점 진입을 확인했다. 모델 단답의 불일치로 C26·V09는 보류했다. 실제 독자는 미확인이다. [수정 전후와 한계](batch84-review.md).

## 2026-12-25 · 점수와 순번의 범위 재심

- V11 ml/anomaly-detection/04-reading-results.md · 18시 구간의 3/12→2/12와 203ms, 통지 점수·수신 여부와 업무 영향에 따른 재판정 조건을 대조했다. 한국어 단답과 설명에서 결론이 갈려 C26·V09를 유지한다. 320·1280px 일반 진입·언어 전환·요점 링크와 직행·표를 확인했다. 별도 조작형 웹 실습은 없다. V04·05·07 및 실제 독자와 최종 승인은 미확인이다. [공식 근거·실험과 반론](batch102-review.md).

## 105회차 후속

- V04 ml/anomaly-detection/04-reading-results.md 정의·의무와 구현 동작은 공식 결과 API·화면·경보 설정·구독표로 대조했다. 영어에만 있던 효과 주장 두 문장을 지웠다. 최근 3년 동료 심사 연구 중 재정규화 점수와 평가 시점 점수를 직접 다룬 연구는 찾지 못했다. [105회차 검토](batch105-review.md)
- V09 ml/anomaly-detection/04-reading-results.md 요점 단독 자유 응답이 규칙 실행 기록의 평가 시점 점수를 첫 확인으로 꼽았고 31b 단답·설명이 한영 보류로 일치했다. 도입·결과 링크와 320·1280px 직접 진입을 확인했다. 모델 대리 독해이며 실제 독자는 미확인이다. [105회차 검토](batch105-review.md)
