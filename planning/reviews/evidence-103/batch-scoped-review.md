# 이상 탐지 05 · 예외를 적용할 때 비교에서 놓치기 쉬운 것

2026-12-22 08:33:28 KST 착수. 기준 8fa24e4d5a95a0f16aa3111ecf60c51da0346a90. 이번 개정 전 계획.

점검을 맡은 당직자는 04의 확정 점수와 업무 원장을 보고 특정 호스트에만 결과 예외를 허용할지 결정한다. 90점 이상인 건수가 같으면 같은 장애가 남았는가? 구간이 0점이면 장애가 없었다는 뜻인가? 점검 때 알림만 끄려면 모델 설정까지 바꿔야 하는가? 과거 입력의 표본과 두 회차 점수를 재검산하고 75와 90의 반례를 비교한다. 독자에게 남길 것은 작업, 탐지기, 대상과 구간을 갖춘 전후 기록이다. 규칙 실행과 발송은 06과 알림 03에서 다룬다. 장애 검출률이나 점수 변화의 인과, 운영 적용은 범위 밖이다.

## 편별 재심

- V01 ml/anomaly-detection/05-noise-and-exceptions.md main 8261b4a의 49개 기준과 이 PR의 54개 기준, 양 언어의 문체·용어·출처 기준, 권리 고지와 열린 PR을 확인했다. 04 및 06과의 경계는 아래 두 색인과 기획에서 대조했다. 공개 시점 고지는 다시 확인한다.

- V02 ml/anomaly-detection/05-noise-and-exceptions.md 04에서 읽은 과거 점수로 시작해 예외 설정을 바꿀 때까지 어떤 근거가 더 필요한지 확인했다. [직전 판정](batch-noise-review.md)의 75점 사례를 유지하되 본문에 합계가 같은 90점 반례를 남겼다. 최종 요점은 호스트를 둘로 나눠 비교한 새 결과로 바꿨다.
- V03 ml/anomaly-detection/05-noise-and-exceptions.md [기획](../../collections/05-detection-alerting.md)과 [한국어](../../../src/content/docs/ml/anomaly-detection/index.md)·[영어](../../../src/content/docs/en/ml/anomaly-detection/index.md) 색인의 시작 질문은 어떤 이상에 대응할지다. 작업 하나의 관측, 조사 시점 점수, 임계값과 조치에 규칙 유지·변경 사유를 남기는 것이 종료 과제다. 두 색인의 예외 관련 질문은 각 언어의 05 한 곳으로 간다. 직접 진입 시에도 04의 확정 기록과 조치 원장을 먼저 대조한다. 05에서는 시각과 호스트별 누락을 기록해 06의 규칙 실행 이력에 연결한다. 발송 제어만 필요하면 알림 03을 쓴다.
- V06 ml/anomaly-detection/05-noise-and-exceptions.md 운영자 기대는 배치 서버의 계획된 급증만 제외하고 주문 장애를 보존하는 것이다. 기존 15분 실험은 한 시계열이라 이 기대를 확인할 수 없다. 90점 이상인 대상이 달라져도 총수는 그대로다. 점검 기본값의 0점 요약, 개별 기록 부재, 업무상 장애 부재, 발송 실패는 구분해야 한다.
- V10 ml/anomaly-detection/05-noise-and-exceptions.md 운영 책임자는 전후 모두 한 건이면 조치 비용도 같다고 반론할 수 있다. 기준을 90에서 75로 바꾸면 검토 대상의 수부터 달라진다. 시니어가 한 시간 전체를 제외하자고 해도 같은 시각의 주문 장애와 배치 서버 자체 장애를 함께 놓칠 수 있다. 호스트 범위를 제거하면 주문 서버도 예외 대상이 된다. 기본 작업부터 해당 장애가 없다면 효과 판단을 보류한다. 예외 적용 뒤에만 놓치면 규칙을 철회하고 원본을 다시 분석한다.

## C45 수치 재검산 · 2026-12-22

[입력과 요청](../../../labs/repeat-96/console.py)에서 지연 시간은 50 + (7i mod 11)ms, i=3960~3962에만 150ms 추가다. 4,032개 중 UTC 2026-12-16 18:00 이상 19:00 미만의 12개를 세 개씩 묶었다. 평균은 203.33·56·55·54ms다. [응답 순서](../../../labs/repeat-96/README.md)에 따라 [기존 두 회차](../../../labs/repeat-96/ech-ml.json)의 15m와 skip 위치를 따로 읽었다. 기록 행 자체에는 작업명이 없다. 확정 점수는 시각순으로 94.89·25.21·13.12·5.38과 없음·94.85·76.02·32.00이다. 반올림 전 75 이상 1→2, 90 이상 1→1이다. 첫 구간 대신 다음 구간이 90 이상이다. 회차 간 차이는 0건이다. 120ms 경계는 gt 연산의 해석이며 같은 값으로 시험하지 않았다.

[로컬 두 회차](../../../labs/repeat-96/local-ml.json)는 모두 h12.window.count=4, skip.window.count=0이다. [생성기](../../../labs/anomaly-detection/operating-loop/gen_metrics.py)의 5분 간격에서 양 끝 시각을 제외해 11개 표본이 높아졌다. 55분은 이 표본 수에 5분을 곱했다. Hosted와 입력이 달라 원인을 분리하지 않았다. 이전 [문서 선별 시험](../../../labs/editorial-103/vector-and-exclusions/)의 두 원본에서 1분간 A·B·C·D 중 경로 제외 시 C·D, 표시로 제외 시 B·C·D, 복원 시 전부 다시 조회됐다. 모두 기존 기록의 재확인이다.

[편집 화면](../../../src/assets/ml-ad/job-rule.jpg)의 실제 값 101, 평소 값 1.17과 입력 조건 actual < 20을 따로 읽었다. 101과 20 모두 조건을 벗어난다. [설정 화면](../../../src/assets/ml-ad/settings.jpg)에서 두 종류의 일정과 필터 목록을 확인했다. 본문에 연결된 Kibana v9.6.0의 high_mean_cpu_iowait_ecs와 dns_tunneling_ea 원본에서 각각 high_mean actual < 0.25, high_info_content actual < 350이며 두 규칙 모두 skip_result다. 두 호스트 예제의 detector_index 0은 첫 탐지기, 120은 예시 임계값이다. 일정의 날짜와 시각도 실측이 아니다.

[작업 생성 API](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-put-job)의 actions, conditions, scope와 [변경 API](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-update-job)의 detectors를 대조했다. [rare 함수](https://www.elastic.co/docs/reference/machine-learning/ml-rare-functions)에서는 조건을 허용하지 않는다고 해 time 지원은 미확인으로 남긴다. [일정 추가](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-post-calendar-events)의 두 기본값 true, [작업 실행](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-ad-run-jobs)의 Scheduled events에서 0점, 소급 불가와 반복 일정 첫 회만 가져오는 제약을 확인했다. [복귀 API](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-revert-model-snapshot)는 delete_intervening_results 기본값이 false다. [경보](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-configuring-alerts)의 Alert delay는 연속 일치 횟수다. 기능 상태와 전체 문장별 검증, 반례 재실행, 권리, 실제 독자와 발행 승인은 별도 판단으로 남긴다.

## 통합본 재심 · 2026-12-22

[실험 계획과 두 원본](../../../labs/editorial-103/restore-and-scope/) · [본문 출처와 대조값](batch-scoped-sources.tsv) · [절별 응답](batch-scoped-reader.jsonl) · [요점 전이](../../../labs/editorial-103/reader/transfer/)

두 호스트의 업무 라벨을 먼저 나눴다. 계획된 배치 급증은 제외하고 주문 급증은 조사해야 한다. 2025-12-14 18:00 이상 18:15 미만 UTC, 호스트마다 5분 간격 세 값의 평균 203.33ms다. 작업마다 8,064개 처리와 종료를 확인했다. 기준선 두 건, actual > 120으로 skip_result 적용 시 0건, 같은 조건에 batch 범위를 더하면 orders 한 건이었다. 두 회차 모두 남은 주문 점수는 기준선과 같은 97.343910857944였다. 범위 하나를 빼면 필요한 레코드를 잃는다. 같은 호스트의 비계획 장애를 구분하거나 학습 영향과 통지 수신을 확인한 시험은 아니다.

C05 · [기획의 공식 목록](../../collections/05-detection-alerting.md) 16곳을 다음 범위로 대조했다.

- Anomaly detection, Getting started, AI in chat은 시계열 분석과 작업 구성의 범위를 정한다. Customizing detectors는 탐지기 동작을, Generating alerts는 그 결과를 확인하는 주기적 규칙을 다룬다. 새 실험은 [직접 입력](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-post-data)이 지원 중단 예정인 점을 표시하고 [결과 조회](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-get-records)에서 확정 레코드를 확인했다.
- ML settings와 Working at scale은 자원과 작업 배치, Set upgrade mode와 Prepare to upgrade는 클러스터 업그레이드 범위다. 특정 호스트의 결과 제외를 위한 설정으로 안내하지 않는다.
- Classic Alerting, Create and manage rules, Maintenance windows는 조건 일치와 알림 억제를 구별한다. Event log index의 기술 미리 보기와 Troubleshoot rule behavior의 쿼리 확인으로 수신을 확정할 수 없다. Compare alerting systems와 Universal overview의 ES|QL 규칙을 이번 ML 작업으로 간주하지 않았다.
- [자체 관리](https://www.elastic.co/subscriptions)와 [Hosted](https://www.elastic.co/subscriptions/cloud)의 Machine learning anomaly detection 행에서 Platinum 및 Enterprise를 확인했다. Trial에서 확인한 동작을 모든 배포판으로 넓히지 않았다.

C05·45를 새로 확인해 9→7건. C26은 예외 적용 전 동시 장애의 보존을 확인한다는 설명형 두 답과 한국어 단답이 일치했지만 영어 단답은 N이었다. 영어 자유 응답은 업무 원장은 찾았으나 확정 레코드 대조를 빠뜨렸다.

한영 각 세 절 문항은 모델이 여섯 번 모두 편집 판단과 일치했다. 설명과 단답은 모델도 달라 불일치 이유를 번역 탓으로 단정하지 않는다. 실제 초독자는 미확인이다. Chrome 320px·1280px에서 한영 표와 언어 이동, 본문 링크와 #key-takeaway 직접 진입, 그림 2개 로딩과 페이지 가로 넘침 0을 확인했다. 390px에서 한영 요점을 읽고 결정과 철회 조건을 대조했다. 이 비교는 본문과 실행 파일로 제공한다. 별도 대화형 실습의 초기화를 통과로 세지 않았다.

[54개 기준](matrix.tsv)의 C06·08·21·42·43·44는 배포별 상태, 확인 과제와 전체 문장별 인용의 대응을 재검토해야 한다. 링크 응답이나 파일 해시만으로 인용 내용이 입증되지 않는다. [추가 표](project-v1.tsv)의 V03을 보완하고 V01·02·06·10의 범위를 재확인했다. V04·05는 전체 원전과 경계·실패 조건, V07은 공개 시점 권리, V08·09·11은 독해와 양 언어 전체 대조를 남겼다. 한영 SHA-256은 두 표에 기록했다. 실험 19588ce, 한국어 d1f7bb1, 영어 400377b. 최종 승인 보류.

## 2026-12-23 · 기준 작업까지 바뀌는 필터

[438d283의 이전 근거](https://github.com/Munsik/engineering-notes/tree/438d283ac5245ae2ef34074190b860ae304c795f/planning/reviews/evidence-103)와 구분한다. 04의 확정 점수와 업무 원장을 가진 당직자는 어느 작업이 같은 목록을 참조하는지, 변경안을 철회하면 무엇이 복구되는지 확인한다. 06의 알림 실행과 10의 운영 이력 전체를 여기서 판정하지 않는다.

- C08 ml/anomaly-detection/05-noise-and-exceptions.md [기획](../../collections/05-detection-alerting.md)에 05만의 별도 사실 목록은 없다. 5-1-10 중 규칙·목록 변경에 해당하는 부분과 [공식 문서 및 원본 29개](batch-scoped-sources.tsv)를 대조했다. 10의 열린 작업에서 h07의 앞선 이틀 기록은 남았고 11월 30일 02:00 KST에는 두 작업 모두 h07이 없다. 최초 반영 구간과 02:15는 확인 필요다. 작업 생성 API의 time 조건과 rare 문서가 달라 rare·freq_rare 지원을 확정하지 않았다(147·468). 566·567의 단일·다중 지표 이상 탐지는 Platinum·Enterprise이며 자체 운영 Platinum 신규 판매 제한을 밝혔다.
- 책임자 반론은 작업을 복제하면 기준이 고정된다는 것이다. [실행 전 계획과 두 회차](../../../labs/editorial-103/index-and-filter/README.ko.md)에서 high_mean, host별 15분, actual > 120ms, include와 skip_result를 고정했다. 필터 생성·변경(1493·150) 뒤 작업별 ID와 실제 항목(1659·1660)을 함께 읽었다. 두 회차 모두 orders가 들어간 작업은 처음 0개, 공유 목록 수정 후 기준과 공유 작업 2개, 제거 후 0개, 독립 목록 수정 후 독립 작업 1개, 제거 후 0개였다. 기준까지 바뀌면 비교를 철회한다. 목록을 분리해도 보호 대상이 변경안에 들어가면 채택할 수 없다.
- 시니어 반론은 목록을 되돌려도 과거 판정 복구는 별개라는 것이다. 닫힌 작업으로는 반영 지연이나 점수, 통지를 알 수 없다. 앞선 8,064건 비교의 확정 레코드 2·0·1과 점수 97.34391은 재검산이다. 점검 밖 h12는 h07이 아니므로 같은 호스트에서의 실제 장애 보존은 확인 필요다. 이 조건 또는 기준 작업의 장애가 빠지면 채택을 보류하고 원본으로 별도 재분석한다.
- V08 ml/anomaly-detection/05-noise-and-exceptions.md 한영 첫 문장에서 점검 중 주문 장애와 점검 밖 배치 서버 장애를 분리했다. 한국어는 당직자의 비교 순서로, 영어는 두 사건과 보류 조건을 짧은 문장으로 썼다. 예외 판정 원리와 제품의 필터 ID·항목 조회를 나누고 표를 설정상 범위로 한정했다. [발췌](section53-scoped-reader.jsonl) 한영 각 3개는 Y·N·U로 일치했다. 같은 구간의 다른 이상을 확인할지 묻는 요점 단답은 한국어 Y, 영어 N이고 설명형은 양쪽 Y였다. 실제 독자 결과는 없다. C26을 포함해 C06·21·42·43·44는 열어 둔다.

[작업 조회](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-get-jobs)의 monitor_ml과 [필터 조회](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-get-filters)의 manage_ml을 구분했다. 조회 권한이 없어 목록을 확인하지 못한 상황을 빈 목록으로 처리하지 않는다. [9.6.0 릴리스 노트](https://www.elastic.co/docs/release-notes/elasticsearch)와 API를 적용 범위로 삼았다. 2026-12-23에 [PATE, KDD 2024](https://doi.org/10.1145/3637528.3671971)의 초록과 시간 근접성 기준도 대조했다. 지연된 탐지에 부분 점수를 주는 평가와 달리 여기서는 같은 호스트와 지정 구간의 확정 기록이 필요하다. 업무상 허용 지연이 달라지면 평가 구간부터 다시 정한다. 제품 검출률 비교는 하지 않았다.

## 2026-12-25 · 점검 일정과 역방향 검색 재심

- V11 ml/anomaly-detection/05-noise-and-exceptions.md · 120ms 초과, 75·90점 이상, UTC 시각과 두 장애의 보류·철회 조건, 일정과 ID 수를 대조했다. 설명형에서 다른 이상을 확인할지 판정하지 못해 V09는 보류한다. 320·1280px 일반 진입·언어 전환·요점 링크와 직행·표를 확인했다. 별도 조작형 웹 실습은 없다. V04·05·07 및 실제 독자와 최종 승인은 미확인이다. [공식 근거·실험과 반론](batch94-review.md).

## 2026-12-25 · 되돌리기 조건과 효과 주장 재심

- V04 ml/anomaly-detection/05-noise-and-exceptions.md · 정의·의무(API 권한·필드), 구현 동작(9.6.0 실험), 문서 권고를 나눠 출처를 달았다. 탐지 성능 개선 같은 효과 주장이 없어 대조할 연구 주장이 없다. 효과 문장이 생기면 다시 심사한다. [110회차](batch110-review.md)


## 2026-12-27 · [143회차 재심](batch143-review.md)

- V05 ml/anomaly-detection/05-noise-and-exceptions.md [추가 계획](../../../labs/repeat-96/exceptions143/PLAN.md)을 두 단계로 고정했다. 첫 두 노드의 20시 주문 레코드로 최초 전체 집합 예측은 실패했다. 이 실패를 남긴 뒤 21시로 옮겨 새 노드 둘에 각각 작업당 8,064개 표본을 주고 예외 없음·지연만·호스트 추가·시간 추가를 대조했다. 원장의 필수 장애 2건 중 2·0·1·2건을 각각 확인했다. 후속 시험은 두 회차의 점수 차이도 0이다. 콘솔 입력과 h12의 점수 비교는 45d1be7에서 기준을 먼저 정하고 별도 노드에서 작업 순서를 바꿨다. 과거 Hosted 측정의 사전 계획이나 실제 탐지율로 소급하지 않는다. [호스트 범위](../../../labs/editorial-103/restore-and-scope/plan.ko.md)·[공유 필터](../../../labs/editorial-103/index-and-filter/plan.ko.md)는 기존 독립 계획과 두 회차 기록을 따로 대조했다.
- V09 ml/anomaly-detection/05-noise-and-exceptions.md 영문 설명형이 같은 시간의 다른 이상을 확인할지와 실제 레코드가 남는지를 혼동해 보류한다. 서술형 개선만으로 판정을 바꾸지 않는다.
- V11 ml/anomaly-detection/05-noise-and-exceptions.md 개정본의 양 언어에서 18:00·20:00·21:00 UTC, 120ms 초과, 18:15 제외, 두 장애의 호스트와 점수, 변경안 철회와 기준선 미확인 시 보류을 대조했다. 일반·직행·언어 이동은 143회차 화면 검사에 기록한다. 실제 독자 참여와 최종 승인은 미확인이다.

## 153회차 기존 원본 재검산

[반례와 원자료](batch153-review.md) · [인용 대조](batch153-sources.tsv)

- V05 ml/anomaly-detection/05-noise-and-exceptions.md [사전 계획과 보존본](../../../labs/repeat-96/exceptions143)을 대조했다. 최초 두 환경의 20시 주문 서버에 56.33ms의 추가 레코드가 있어 원래 예측과 어긋났다. 후속 두 환경에서는 21시로 옮긴 배치 장애를 구분했다. 8,064개 표본의 작업별 확정 결과에서 호스트와 시각이 맞는 필수 장애 2건 중 예외 없음·시간 지연값만·호스트 추가·점검 시간 추가의 순서로 2·0·1·2건을 찾았다. 97.34점과 91.69점의 반올림 전 값도 두 환경에서 같았다. 점수를 실제 발송 결과로 읽지 않는다.
- V07 ml/anomaly-detection/05-noise-and-exceptions.md 120ms, 서버 이름, 장애 발생 시각은 실험 입력과 사건 목록에서 왔다. [공유 필터](../../../labs/editorial-103/index-and-filter)의 변경 전후 5단계와 [열린 작업](../../../labs/anomaly-detection/operating-loop/rerun-local)의 a-records 두 원본을 대조했다. 02시와 02시 15분 KST의 h07은 예외가 없는 작업에서만 확인했다. 변경 직후의 첫 반영 구간은 미확인이다. 실제 화면 두 장을 빼고 20 미만의 경계는 설명용 예로 구분했다.
- V09 ml/anomaly-detection/05-noise-and-exceptions.md 같은 구간의 다른 이상이 남는지 확인하라는 판단을 첫 문장으로 올렸다. 그 필요성과 실제 결과를 구분한다. 변경 전 영문 설명형은 N이었다. 변경 후 두 번 모두 한국어와 영어에서 Y를 골랐고 무엇을 먼저 확인할지 설명했다. 작은 모델의 제한 단답 오류는 별도로 기록한다.
- V11 ml/anomaly-detection/05-noise-and-exceptions.md 두 언어에서 40개 주소를 각각 50회 인용한다. 점검 종료 시각 제외, 호스트, 작업, 확정 결과와 통지, 철회와 보류를 대조했다. 두 폭에서 표 7개의 마지막 칸과 두 경로의 요점 진입이 가능했다.
