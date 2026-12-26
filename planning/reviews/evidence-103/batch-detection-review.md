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

## 2026-12-22 · 만료 시각과 마지막 요청

[한국어 및 번역 기준](https://github.com/Munsik/engineering-notes/commit/42162f0f6ea9bfa4636bb4318099f18a69f0d527) · [영어](https://github.com/Munsik/engineering-notes/commit/be7439894c9a97ef3e2b03400671021708135425). [출처 1623과 실행 기록](../../../labs/editorial-103/receipt-and-silence/README.ko.md)에서 사전 비교 조건, run1.json, run2.json을 확인할 수 있다. 9.6.0 자체 관리형 Trial 노드를 매회 새로 띄워 같은 합성 입력을 두 번 비교했다. 결론은 정해 둔 입력과 시각에 한정한다. 실제 독자 시험은 하지 않았다.

- V01 detection/03-silencing.md main 8261b4a와 착수본 1ab09a9, 열린 PR 100·101·102, 공유 트리와 작업 경로를 확인했다. 양쪽 색인과 본문, 실험, [체크리스트 차이](project-v1.md) 49개와 추가 5개, 출처·문체·영문 용어와 권리 기준을 비교했다. 본문 CC BY 4.0, 코드 MIT, 상표와 제3자 자료는 별도다. 발행 시 LICENSE 재확인이 남는다. [기획 5-4](../../collections/05-detection-alerting.md)에서 02의 정책별 발송 비교를 바탕으로 점검 담당자가 인계할 중지 대상을 고른다. 작업 전에 언제부터 확인할지, 수신 합계로 대상별 억제를 알 수 있는지 물었다. 그룹별 마지막 동작과 만료, 대상 안팎의 수신 기록을 남긴다. 외부 전달 보장과 일반적인 준비 시간은 범위 밖이다.

### C45 수치별 출처

[보관한 ECH 요약](../../../labs/detection/silencing/results/ech-9.6.0.json)의 silence_actions와 정책별 수신 기록을 대조했다. 08:42 수신만으로 재전송을 확정하지 않는다. eps 요청 표기 08:44:22에 6분을 더하면 08:50:22다. 기록된 만료 08:50:11.334와 달라 원인을 보류했다. experiment_2의 09:25~09:33에서 근거 없는 09:22 생성 시각을 삭제하고 zeta 회복 3건과 theta 활성 3건을 분리했다. Classic의 후속 활성 표시 3건과 5건은 실제 발송을 입증하지 않는다. experiment_3은 대조 14+2, 중지 대상 발송 1·억제 15, 해제 뒤 조회 1행과 0행이다. experiment_4의 시작 14:22:55와 기준 14:27을 구분했다. 억제 5건인 mw1과 out은 14:36:25에 회복을 수신했고 억제 6건인 mw2는 14:47까지 확인되지 않았다. 서비스도 달라 필터만의 효과를 말할 수 없다.

점검 책임자가 억제율 절반을 대상 절반으로 읽을 가능성이 있었다. [로컬 원본](../../../labs/ops-checks/results) windows·explicit의 UTC 시작 포함, 종료 제외로 alerts를 다시 셌다. 각 두 회차의 fire/notified/suppress/수신은 120초 생략 4/4/0/4, V2 명시 90초 2/2/2/2다. 13:59:48과 14:03:48 기준 직전 평가 −5.12/−5.05초, fire +5.28/+5.39초, 수신 표기 모두 +6초, 다음 평가 +54.90/+54.94초, suppress +63.97/+63.94초다. notified를 뺀 동작 4건 중 2건을 억제했다. 수신 키가 사라져 그룹 귀속은 불명이다.

검토자가 두 번째 식으로 충분하다고 가정해 마지막 요청의 만료만 바꿨다. 11시 중지, 11:10 해제, 11:20 재설정 뒤 12:30 기준 MAX(expiry)는 이전 13시를 남겨 3개를 반환했다. 최신 요청의 만료가 12시·12:30·13시이면 끝 제외 기준 1개만 유효하다. 두 번 모두 초과 후보 2개다. 예제의 50은 조회 상한이다. 합성 이력의 결과로 Kibana 발송은 판정할 수 없다. 이력이나 순서가 불확실하면 인계를 보류한다.

[출처 대조](batch-detection-sources.tsv)에서 Universal Alerting overview의 9.6 정식 지원, Notifications and actions의 workflow 구독과 권한, Maintenance windows의 Classic 회복 조건을 확인했다. 자체 운영·Hosted의 Maintenance Windows는 Platinum·Enterprise, Elastic Workflows는 Enterprise로 확인한 기존 범위를 유지한다. 실제 계약은 미확인이다.

[발췌 시험](coverage38-detection-reader.jsonl)의 기호는 4/6 일치했다. 한국어는 후보 세 개를 실제 세 그룹 중지로 혼동했고 영어는 미시험을 미열람으로 단정했다. 영어 첫 답도 기호는 맞지만 이유에 한 그룹이라는 판단이 없다. 수치 출처만 확인하고 독해 확인은 유보한다. 한영 Chrome 320·1280px 일반 진입과 요점 직접 진입, 표 10개씩, 이미지와 언어 전환에서 페이지 넘침 0px, 390px 요점도 잘리지 않았다. ECH 개별 원본, 동일 구간 반복과 Classic 전달, 내부 필드와 전 인용 범위 C08·12·13·21·42·43·44가 남는다.

## 2026-12-23 · 점검 종료와 같은 그룹의 재발

[검토한 원문과 해시](batch-detection-sources.tsv), [비교 절차와 두 결과](../../../labs/editorial-103/collector-and-alert/README.ko.md)를 기준으로 5-4의 질문과 최초 미실측 목록을 나눴다.

### C08 · 점검 시각과 중지 범위

- Reduce notification noise에서 경보 하나의 확인 처리와 규칙 안의 그룹 중지, 정책 중지를 구분했다. 기존 경보를 닫은 뒤 11:43에 같은 그룹에서 열린 새 경보를 막은 것은 ECH 9.6.0의 그룹 중지였다. 합성 A·B 사례의 확인 처리와 다르다. 무기한 중지와 해제 기록도 다시 확인했다. 규칙 끄기는 다루지 않는다.
- 09:25 이상 09:33 미만 UTC에 시작한 zeta와 theta를 분리했다. 전자는 점검 중 회복했고 후자는 종료 시점에도 열려 있었다. 후자에서 첫 평가의 활성 통지가 나갔다. 타이머 초기화는 입증할 수 없어 삭제했다. Classic maintenance windows의 회복 통지 조건과 Universal의 활성 통지를 맞바꿀 수 없다. Classic은 connector가 없어 실제 전달은 확인 필요다.
- Create a maintenance window의 scope와 로컬 9.6.0 원본을 대조했다. UTC 시작 포함·종료 제외로 fire, notified, suppress, 수신 문서 순서로 세면 범위 생략 120초 두 구간은 각각 4·4·0·4, V2 명시 90초 두 구간은 각각 2·2·2·2였다. 명시 구간에서 첫 수신은 시작 6초 뒤이고 첫 구간 내 평가는 약 55초 뒤였다. 수신 시각만으로 그 구간의 평가가 발송했다고 정하지 않는다. notified를 별도 발송으로 더하지 않는다. 회복 사례는 서비스와 필터를 함께 바꿨고 관측은 14:47까지만 남았다.
- List action policies의 snoozed_until 생략 설명과 ECH 요약의 만료값 잔존·null을 분리했다. 전체 응답이 없어 계약과 구현의 차이는 확인 필요다. ES|QL의 건수 차이와 최대 만료 시각은 조사 후보로 한정한다. 02-setup.console의 p95 2000 경계는 코드에서 읽었다. 릴리스 노트의 Stack 9.6.0 GA와 9.5 실험 단계를 대조했다. 자체 운영과 Hosted의 구독표에서 Maintenance Windows는 Platinum·Enterprise, Workflows는 Enterprise다. 실제 계약과 역할 권한은 별도로 확인한다.

### 반론과 재심

당직 책임자는 확인 건수가 해제보다 많으면 처리 중이라 볼 수 있다. 시니어 실무자는 같은 그룹의 이전 경보와 새 경보를 구별해야 한다고 반론할 수 있다. A만 확인한 뒤 B가 열리거나 B도 확인했다가 해제하면 후보는 남아도 B는 미확인 처리 상태다. 09:44 인계 전 이력 7개에서 현재 확인 2개, 확인되지 않은 경우 2개, 판정 불가 3개였다. ID·이력 완전성·동시각 순서를 하나씩 빼면 각각 판정할 수 없다. 확인 이력을 수신이나 사람의 열람으로 대체하지 않는다.

- V08 detection/03-silencing.md 같은 서비스의 재발로 시작하고 경보와 통지를 나눴다. 양 언어에서 표와 절의 용어, 중지 해제와 회복, 경보 ID와 그룹의 범위, 보류 조건을 대조했다. Classic과 Universal 구현 차이를 사례에 붙였다.

[문단 응답](section52-detection-reader.jsonl)은 이전 확인, 해제 뒤 후보, 실제 열람 여부에 한영 모두 N·Y·U였다. 첫 초안의 자유 응답은 두 언어 모두 점검 종료 뒤의 통지를 놓쳤다. 첫 평가와 수신 확인을 앞세우자 가능성을 설명했지만, 별도 시험 여부를 묻는 전이 문항의 단답은 한영 U·N, 설명형은 U·U였다. 이전 원고의 별도 시험 지시를 복원하고 zeta와 theta를 나란히 뒀다. 실제 독자와 V04·05·07·09·11은 미확인이다.

[두 초안의 모델 응답](section52-detection-drafts.jsonl)과 마지막 원고의 [전이 단답](../../../labs/editorial-103/reader/transfer/responses.jsonl) 및 [설명형](../../../labs/editorial-103/reader/transfer/explain.jsonl)을 구분했다. 마지막에는 두 언어 모두 두 형식에서 Y였다. 자유 응답은 한영 모두 필요한 기록을 일부만 언급했다. 한국어 반론 응답에는 재발 여부 판단까지 덧붙인 대목이 있어 적용 범위에 주의한다. 별도 시험을 명시하고 활성 통지와 회복, 첫 평가와 실제 수신을 구분했으며 증거가 없을 때의 담당자와 보류 해제 조건까지 본문에 남겼다. 두 언어의 발췌만으로도 확인할 수 있어 C26의 기존 판정을 유지한다. 실제 초독자가 같은 판단을 내리는지는 별도 검증한다.

기존 검토의 출처 스냅샷은 [e2c89ed의 기록](https://github.com/Munsik/engineering-notes/blob/e2c89ed66e631149f5878e0abb0ee487c9487f3d/planning/reviews/evidence-103/batch-detection-sources.tsv)에 남아 있다. 현재 표는 이번 대조본이다.

## 2026-12-26 · 반복 범위와 요점 판정 재심

- V04 detection/03-silencing.md · 문서상 동작(정의), ECH 9.6.0 1회 관측·로컬 9.6.0 교차 구간·Kibana 9.6.0 태그 소스(구현)를 나눠 출처를 달았다. 효과 주장이 없다. [114회차](batch114-review.md)
- V09 detection/03-silencing.md · 한영 요점의 결정·사례·첫 기록·전환 조건이 같다. 기대 Y인 전이 질문에 31b 단답·설명형과 gemma4:latest 자유 단답·제한 응답이 한영 Y로 두 회차 같았다. 모델 대리 독해이며 실제 독자는 미확인이다.
- V11 detection/03-silencing.md · 시간 경계·부정·보류·단위·사례 ID를 대조했고 대응 C 기준(C25, C33~38, C44~50)이 모두 E 또는 N이다. 320·1280px 한영 일반 진입, 요점 직행, 언어 전환, 표를 확인했다. 실제 독자, 편집 승인과 공개는 미확인이다.
