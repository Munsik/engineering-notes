# 탐지와 알림 03 · 배포 당직자의 알림 중지 범위

2026년 12월 21일 10:38:00 KST 작업 시작. 4279e5955c8f347ba66e97f0509dd4cb12e06c89의 [기획 5-4](../../collections/05-detection-alerting.md), 한국어와 영어 색인, 01의 원인 구분과 02의 이전 시험을 읽고 기존 03을 개정했다. 앞의 5-3은 게시 순서상 02다. 행은 수정한 [한국어](../../../src/content/docs/detection/03-silencing.md)와 [영어](../../../src/content/docs/en/detection/03-silencing.md) 순이다.

## 이번 개정의 출발점

기존 글과 실험은 이미 있었다. 이번 편집 전에 적은 질문은 “대상 밖 서비스는 통지를 받나?”, “같은 시계열에 새 경보가 뜨면 다시 오나?”, “점검 중 회복하거나 종료 뒤에도 계속 열려 있으면 누가 확인하나?”다. 01은 데이터와 전달 경로를 구분하고 02는 전환 전후의 발송 조건을 비교한다. 이 글은 같은 공간에서 한 서비스를 잠시 멈출 방식을 고른다. 일정·대상·정책·종료 전후 수신 내역과 미확인 경보를 인계한다. 대조군도 조용하면 억제 성공 판정을 멈춘다. 외부 메시지 전달과 시간 보장은 범위 밖이다.

## 공식 근거와 기획 차이

- 16–21 / 13–18. [Universal Alerting overview](https://www.elastic.co/docs/explore-analyze/alerting/esql/system-overview)의 9.5 실험 단계와 9.6 정식 지원, [Notifications and actions](https://www.elastic.co/docs/explore-analyze/alerting/esql/notifications-actions)의 workflow 구독과 역할 조건을 대조했다. [자체 운영](https://www.elastic.co/subscriptions)과 [ECH](https://www.elastic.co/subscriptions/cloud)의 Maintenance Windows 행은 Platinum과 Enterprise, Elastic Workflows 행은 Enterprise에 체크돼 있다. [Maintenance windows](https://www.elastic.co/docs/explore-analyze/alerting/alerts/maintenance-windows)의 Configure access에서 관리 권한과 조회 권한을 구분한다. 시험 환경에서 성공한 것만으로 사용자의 라이선스를 알 수 없다.
- 26–38 / 23–35. [Reduce notification noise](https://www.elastic.co/docs/explore-analyze/alerting/esql/action-policies/reduce-notification-noise)의 Mechanism 표와 Snooze scope에서 같은 rule_id·group_hash 범위와 정책 단위의 차이를 확인했다. resolve 이후 다음 실행에서 새 alert가 **가능**하다는 의미를 보존했다. 문서의 공간 단위 설명을 생략한 API 요청의 보장으로 쓰지 않았다.
- 145–195 / 140–190. Maintenance windows 도입부의 Classic 두 분기를 확인했다. 점검 중 시작한 경보의 회복과 theta의 활성 통지를 구별했다. 첫 기록에 ID가 없다는 사실에서 전송 여부를 추론하지 않도록 소스 실행 순서와 해시 생성 설명은 삭제했다. 문서 확인일은 모두 2026년 12월 21일이다.
- 기획의 rule 중지는 실험 범위 밖이다. Classic 실제 발송도 미확인이다. 기획 메모의 무기한 중지·새 경보·회복 조건은 아래 ECH 요약이, scope 생략은 별도 로컬 기록이 있다. 자료가 남지 않은 분기까지 확인한 것으로 확대하지 않는다.

## 원본과 검산

1. 40–143 / 37–138. [설정](../../../labs/detection/silencing/02-setup.console)의 breach는 p95 > 2,000ms다. severity의 >=와 구분했다. [합성 입력](../../../labs/detection/silencing/gen.py)과 [ECH 요약](../../../labs/detection/silencing/results/ech-9.6.0.json)의 _env, silence_actions, rule_events_main, notifications_by_policy_minute, alert_actions_counts_since_0829를 대조했다. 12월 14일 ECH 9.6.0에서 delta는 08:40에 no_data로 닫혔다. int3도 08:46:50에 추가됐다. 08:41–45에 다른 서비스가 모두 평소대로 받았다는 문장은 alpha와 eps에 다른 중지가 겹쳐 beta만 대조로 남겼다. eps의 suppress 합계 7과 pst3 50분 수신만으로 44–50분의 모든 평가가 억제됐다고 볼 수 없어 범위를 줄였다.
2. ECH의 experiment_2~4 및 [범위 설정](../../../labs/detection/silencing/12-recovery-scope.console)을 대조했다. zeta 회복은 09:30 세 정책으로 나갔고 theta 활성 통지는 09:33부터다. 새 episode 비교의 대조군은 active 14, inactive 2건, snooze 쪽은 active 1건이다. 별도 세 서비스의 회복 실험에서 mw1은 14:36:25 수신, mw2는 14:47까지 미수신이다. 서비스와 조건을 같이 바꿔 해시 하나의 효과로 단정하지 않았다.
3. 197–258 / 192–253. [이력 조회](../../../labs/detection/silencing/07-find-silences.console)와 experiment_3_indefinite_and_unsnooze의 두 오판을 확인했다. 마지막 snooze가 이전보다 일찍 끝나면 MAX(expiry)가 틀릴 수 있다. 13시·12시·12시 30분은 설명용 반례다. 정책 목록의 snoozed_until은 만료 뒤에도 남고 다른 정책은 null로 기록됐다.
4. 260–273 / 255–268. [실험 조건](../../../labs/ops-checks/README.md), [입력과 기록](../../../labs/ops-checks/alerts.py), results 아래 windows.json·explicit.json·alerts.json·window-status.json을 대조했다. 12월 18일 로컬 9.6.0의 west·east 5,000ms 입력, 한 규칙과 한 정책에서 예약 시작 포함·끝 제외로 .alert-actions의 @timestamp를 세고 수신 측 executed_at 합계를 별도로 셌다. 원본 각 두 구간을 오프라인으로 두 번 재집계해 출력이 일치했다. scope 생략 120초는 fire/notified/suppress/수신 4/4/0/4, V2 명시 90초는 2/2/2/2다. notified를 제외한 억제율은 각각 0%와 50%, 조건별 회차 차이는 0%p다. V2에서 첫 구간 내 평가는 +54.90/+54.94초이고 억제는 +63.97/+63.94초다. 수신 키가 문자열로 소실돼 서비스별 수신 여부는 판정할 수 없다.

## 수정 후 반론과 보류

- 업무 책임자의 반론은 억제율 50%면 점검 실패라는 것이다. 평가 시각을 빼면 점검 직전 평가의 발송 2건을 점검 중 평가로 잘못 센다. 운영 판단에는 대조 서비스의 전달 및 누락된 수신처 확인이 필요하다. 회복만 받은 티켓을 곧바로 닫으면 미해결 장애를 숨길 수 있다.
- 시니어 운영자의 반론은 종료 시각이 남아 있거나 마지막 조회가 비면 충분하다는 것이다. 해제와 재설정의 순서를 빼면 긴 과거 만료 시각 때문에 거짓 양성이 생긴다. 반대로 무기한 중지는 단순 만료 비교가 놓친다. 50행을 넘거나 이력이 누락된다면 마지막 동작을 별도로 확인해야 한다.
- 단일 ECH 요약에서 알림별 원문과 동일 분 중복을 복구할 수 없다. 동등한 구간과 평가 위상으로 설정 하나만 바꾼 실험, Classic connector 전달, 공개·내부 API의 버전별 응답 필드, 개별 문장과 인용 위치 검증은 남겼다. 조건부 분기의 관측에 국한하며 성능·효과 연구로 해석하지 않는다. 이번 검산에서 제품을 새로 실행하지 않았다. 두 관점은 편집 검토이며 외부 승인이나 실제 독자 평가가 아니다.

편집 담당 검토 종료 시각은 2026-12-21 10:43:16 KST다.

## 통합 검토와 판정

[한국어 기준](https://github.com/Munsik/engineering-notes/commit/55ace696f0151353da0f17aea6f47b8286cfbc03) · [영어 번역](https://github.com/Munsik/engineering-notes/commit/5072b8dbbd5930e095a7a5b0bee4abb6e357e784) · [원전 대조 목록](batch-detection-sources.tsv) · [미결과 결정 사유](decisions.tsv) · [원고 해시](project-v1.tsv) · [모델 원문](batch-detection-reader.jsonl) · [문항](section-questions.tsv)

2026년 12월 21일에 개정 계획을 먼저 기록했다. 과거 실험의 사전 설계까지 입증하지 않는다. [탐지와 알림 기획](../../collections/05-detection-alerting.md)에는 두 경로가 있다. main 8261b4a와 검토 시작 4279e59의 출처·양 언어 문체와 용어 기준을 대조했다. 54개 기준은 PR 기준이다. 권리 고지의 차이는 [공통 대조표](project-v1.md)를 따른다. 보안 전용 실습을 다루는 원고는 아니다.

[신규 실험 계획](../../../labs/editorial-103/handoff/plan.ko.md)과 [실행 기록](../../../labs/editorial-103/handoff/README.ko.md)은 기존 제품 실험과 구분한다. 10:40:36에 실행 전 계획을 기록했다. 초기 정렬 열 오류를 고쳐 10:41~10:42에 격리한 두 노드에서 차례로 실행했다. ES|QL의 [ROUND](https://www.elastic.co/docs/reference/query-languages/esql/functions-operators/math-functions/round)와 [조건별 집계](https://www.elastic.co/docs/reference/query-languages/esql/commands/stats-by)를 사용했다.

- V02 detection/03-silencing.md 개정 전 질문은 위 ‘이번 개정의 출발점’에 있다. 02의 발송 설정으로 판단할 수 없는 종료 시점과 수신 증빙을 기존 03에 보강했다. 다른 억제와 겹친 서비스를 대조군에서 뺐다.
- V03 detection/03-silencing.md [한국어 색인](../../../src/content/docs/detection/index.md)과 [영어 색인](../../../src/content/docs/en/detection/index.md)에서 조용한 당직의 원인 구분부터 대조 서비스 확인, 점검 전후 평가와 수신 인계까지 연결했다. 양쪽 FAQ는 각각 기존 03 한 곳으로 연결한다. 후속 확인 대상은 현재 정책과 누락된 수신처다.
- V06 detection/03-silencing.md 업무상 A와 B가 각각 받아야 할 때 합성 집계에서 A·A와 A·B가 두 건으로 같았다. 식별자가 빠진 경우와 늦은 B가 더해진 경우를 재확인했다. 12월 18일의 실제 그룹 키는 복구할 수 없어 수신 합계로 대상별 도착을 확정하지 않는다. 누락한 장애와 불필요한 재통지를 함께 줄이려면 같은 평가의 대상별 인계가 필요하다.
- V10 detection/03-silencing.md 수정 후 별도로 검토했다. 책임자가 두 건이면 종료하자는 조건에서 대상 ID를 제거하자 재시도와 누락을 가릴 수 없었다. 운영자 관점에서는 50%를 설정의 효과로 읽을 수 있다. 시작 직전 평가를 빼고 다시 보면 구간 안의 발송 시각만으로 인과를 추정할 수 없다. 위 원본 수치와 정책별 수신을 재대조했다. resolve 직후의 다음 평가와 정책상 발송 가능성을 두 언어의 표와 본문에서 구별했다. Classic의 실제 전달과 ECH 요청별 이력은 미결로 유지한다.

모델에 scope 생략 절만 제공한 결과 V2 수신 각 두 건, 구간 길이 동일 여부, 당직자 열람 횟수 질문에서 양쪽 모두 Y·N·U였다.
이 결과는 실제 독자 검증에 포함하지 않았다. 두 언어 각각 320px와 1280px에서 끝열, 도입과 결과의 핵심 판단 링크, 언어 전환을 확인했다. 첫 화면 시험 후 표현을 다듬어 해당 절의 입력 해시를 다시 확인했다. 별도 실습 직접 진입·초기화 적용 범위, 권리와 문헌, 미확인인 다른 항목은 승인하지 않는다.
