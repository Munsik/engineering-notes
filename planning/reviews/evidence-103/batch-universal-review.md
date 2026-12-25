# 탐지 02 · 기존 룰을 꺼도 되는 시점

2026-12-21 KST · 기준 3df1c51b41d0d59a5f91da48c311d9e0e07dd0e0 · [한국어](../../../src/content/docs/detection/02-universal-alerting.md) · [영어](../../../src/content/docs/en/detection/02-universal-alerting.md)

- V02 detection/02-universal-alerting.md 서비스 당직자가 두 시스템을 병행하다가 기존 룰의 중지를 결정한다. 경보를 같은 분에 열었다면 전환해도 될까? 회복 알림만 받았다면 어느 기록을 볼까? 수신 건수가 많으면 중복일까? 01의 수집·평가·전달 경로 진단을 전제로 기존 02의 전환 절차와 대조 표를 보강했다. Classic 경보가 열려도 수신이 입증되지는 않는다. 전환 근거가 없으면 기존 경로를 유지한다. Anomaly Detection 전용 기능의 이전과 전달률 비교는 범위 밖이다.
- V03 detection/02-universal-alerting.md [기획 5-3](../../collections/05-detection-alerting.md)과 [한국어](../../../src/content/docs/detection/index.md)·[영어](../../../src/content/docs/en/detection/index.md) 색인의 전환·미수신 질문을 대조했다. 바로 온 독자는 도입부에서 버전과 Classic의 빈 알림 설정을 확인하고 두 언어의 같은 항목에서 전환 순서로 간다. 룰·그룹별 활성과 종료 시각, 필요한 상태별 수신 기록, 미확인 경로를 인계한다. 03에서 점검 범위와 종료 후 미수신을 구분한다. 기존 대표 주소를 유지했다.
- V06 detection/02-universal-alerting.md 당직자는 장애 발생 때 호출받아야 한다. 정책 생성 뒤 Workflow가 준비되기 전에 checkout이 active가 됐다. 정책은 07:14:26에 실패했고 첫 수신은 07:25:29 recovering이었다. 병행하면 두 경로에서 같은 사람을 호출할 수 있어 별도 시험 수신처를 쓰고, 중지 전에는 운영 경로에서 다시 확인한다. 수신 index 기록만으로 사람의 열람은 알 수 없다.
- V10 detection/02-universal-alerting.md 개정 뒤 책임자의 ‘경보 시각이 같다면 중지해도 된다’는 반론에 첫 수신 상태를 대조했다. 회복만으로 통과시키면 장애 발생 통지가 없어도 전환된다. 운영 수신처에서 필수 상태를 모두 확인하면 중지할 수 있다. 시니어 운영자의 ‘같은 그룹·상태는 중복’이라는 반론에서 룰 ID를 빼면 서로 다른 두 룰이 보낸 네 쌍이 합쳐졌다. 같은 룰도 재발할 수 있어 경보 ID와 시각을 복원했다. 재시도 여부는 개별 실행 기록이 있어야 판단한다. 두 반론은 편집 검토다.

## 공식 출처와 적용 조건

C05 · 기획의 알림 문서 일곱 편을 2026-12-21에 대조했다. [Classic의 Schedule](https://www.elastic.co/docs/explore-analyze/alerting/alerts)은 평가 주기, [Alert flapping](https://www.elastic.co/docs/explore-analyze/alerting/alerts/create-manage-rules)은 상태 변경 횟수와 관측 범위를 설명한다. [Event log index](https://www.elastic.co/docs/explore-analyze/alerting/alerts/event-log-index)는 기술 미리보기이며 룰과 동작 성공을 구분한다. [Query inspector](https://www.elastic.co/docs/explore-analyze/alerting/alerts/troubleshoot-rule-behavior)는 custom threshold에 한정된다. [Maintenance windows](https://www.elastic.co/docs/explore-analyze/alerting/alerts/maintenance-windows)의 시작 전후 회복 조건은 Classic 범위로 읽었다. [시스템 비교의 Notifications](https://www.elastic.co/docs/explore-analyze/alerting/compare-alerting-systems)와 [Universal 개요의 신호 기록](https://www.elastic.co/docs/explore-analyze/alerting/esql/system-overview)에서 정책과 경보 없이 남는 이벤트를 구분했다.

C06·C07·C08 · [Kibana 9.6.0의 Universal Alerting](https://www.elastic.co/docs/release-notes/kibana)과 [Before you begin](https://www.elastic.co/docs/explore-analyze/alerting/esql/setup)에서 9.5 실험 기능, 9.6 GA·기본 활성화, Stack 알림의 Enterprise 조건과 Serverless의 Observability 범위를 확인했다. 당시 ECH 계약과 다른 배포 형태의 실동작은 확인하지 않았다. [룰 생성 방법](https://www.elastic.co/docs/explore-analyze/alerting/esql/rules/create-a-rule)과 [Severity](https://www.elastic.co/docs/explore-analyze/alerting/esql/rules/configure-a-rule)에 따라 ES|QL로 재작성하는 절차를 제안했다. 자동 변환 기능의 부재를 단정하지 않았다.

C21 · [룰 이벤트 필드](https://www.elastic.co/docs/explore-analyze/alerting/esql/rules/rule-event-field-reference)의 일치 행과 회복·데이터 부재 추가 기록, [Classic의 advanced options](https://www.elastic.co/docs/explore-analyze/alerting/alerts/rule-type-es-query)와 [Universal의 count 및 timeframe](https://www.elastic.co/docs/explore-analyze/alerting/esql/rules/configure-rule-alert-delay), [Recovery delay](https://www.elastic.co/docs/explore-analyze/alerting/esql/rules/configure-rule-recovery)와 [No-data strategy options](https://www.elastic.co/docs/explore-analyze/alerting/esql/rules/configure-no-data-handling)를 대조했다. 첫 시험의 두 번째 연속 위반 때 활성화된 결과는 주기와 시간 조건이 달라지면 유지되지 않을 수 있다. [룰 API](https://www.elastic.co/docs/api/kibana/operation/operation-post-alerting-v2-rules)의 alert 필수 필드와 [Workflows API](https://www.elastic.co/docs/api/kibana/group/endpoint-workflows)의 단건·일괄 생성 경로를 확인했다.

[Policy scope](https://www.elastic.co/docs/explore-analyze/alerting/esql/action-policies/about-action-policies)는 태그와 KQL을 함께 쓰면 두 조건을 요구한다. [Match conditions와 Frequency](https://www.elastic.co/docs/explore-analyze/alerting/esql/action-policies/action-policy-reference)에서 회복 시 severity 부재와 Alert 단위 간격 제한을 확인했다. [Dispatch outcomes 및 이벤트 로그 대응표](https://www.elastic.co/docs/explore-analyze/alerting/esql/action-policies/review-action-policy-execution-history)는 정책 실행, 경보별 fire, 호출별 notified를 구분한다. [권한 오류 표](https://www.elastic.co/docs/explore-analyze/alerting/esql/manage/authorization)는 정책 키 부재와 Workflow 단계 실패를 구분한다. [VALUES](https://www.elastic.co/docs/reference/query-languages/esql/functions-operators/aggregation-functions/values)는 중복값을 합친다.

## 기존 결과 재검산과 보류 범위

C12·C13·C14 · [입력](../../../labs/detection/universal-alerting/gen.py)의 10초 간격을 적용하면 45분씩 두 서비스와 17분 한 서비스가 642건이다. [ECH 요약](../../../labs/detection/universal-alerting/results/ech-9.6.0.json)의 643건과 다르며 원래 입력이 없어 차이의 원인은 미확인이다. [Classic 설정](../../../labs/detection/universal-alerting/02-rules-policy.console)의 actions는 비었다. checkout과 inventory에 각각 두 시점의 실패가 있고 수신 두 건은 모두 checkout이다. 감시 룰의 [조회문](../../../labs/detection/silencing/08-results.console)은 있으나 [두 번째 요약](../../../labs/detection/silencing/results/ech-9.6.0.json)은 주 룰의 08:40:32만 입증한다. HTTP 400도 요청·응답 원본이 없어 원인을 보류했다.

C15·C16·C27 · 두 번째 요약에서 rep1은 서비스별 수신 분이 19·22·19·10·20개였다. 90개와 호출 97건의 차이를 중복으로 분류할 근거가 없다. 전체 fire 153건과 notified 150건의 차이는 int3에서 나왔다. 네 건 한 묶음과 두 건씩 세 묶음 모두 같은 차이를 만든다. [이전 시험](../../../labs/replay/results/notifications.json)은 수신 여덟 건에 개별 경보 ID가 없다. [고정 입력](../../../labs/controlled/results/inputs.json)과 [로컬 기록](../../../labs/controlled/results/events.json)에서 두 대상 룰의 연속 전환을 경보별로 추려 룰·그룹·경보 ID·밀리초 시각·상태로 수신 12건과 일대일 대조했다. 그룹과 상태 조합은 8개, 룰을 포함하면 12개였다. 전체 룰 이벤트 40건 중 alert 객체 32건, episode 객체 0건으로 ECH 조회 필드와 달랐다. 두 설정이 함께 달라져 각각의 효과를 분리할 수 없다.

C42·C43·C44·C45·C47 · 두 언어에서 기존 룰 중지 조건, 합성 입력의 종료 경계, HTTP 오류의 불확실성, 수신 단위와 미확인 범위를 다시 대조했다. 실험별 수신처와 실제 당직자 확인을 구분했다. 이 기록은 저장된 결과 재계산이다. 새 제품 시험과 반복 편차, 외부 전달 및 열람, 최종 공개 범위와 독자 검증은 별도 확인이 필요하다.

## 통합 재심 · 2026-12-21

[출처와 해시](batch-universal-sources.tsv) · [추가 시험](../../../labs/editorial-103/labels-and-events/README.ko.md) [f9c6232](https://github.com/Munsik/engineering-notes/commit/f9c62329b732990173fb51b71840e2089eb98558) · 한국어 [013a0ff](https://github.com/Munsik/engineering-notes/commit/013a0ff5dbbc440cdc1a34d5d2bc43f2d3b57097) · 영어 [63e28e0](https://github.com/Munsik/engineering-notes/commit/63e28e0db462a1866f1b1f9d8fddafffba45e98e)

한영 단답과 설명은 모두 N이었다. 두 자유 응답 모두 발생과 회복을 연결했고 영어는 정책 이력을 우선했다. 실수신과 사람의 열람을 구분했다. 실습 위젯은 없고 본문 표와 Console 예시를 검토했다.

합성 생성기에서 inventory의 마지막 입력은 07:19:50 UTC이고 07:20:00부터 없다. 보관된 별도 로컬 시험의 fire 이벤트에서 출발해 수신을 하나씩 가리면 12개 경우 모두 전환 하나의 전달이 미확인으로 남았다. 외부 전송 실패와 기록 유실을 구별할 수 없다. [Liu 외, 2025](https://doi.org/10.1145/3721126)의 Java 예외 우선순위 연구는 조사 대상을 줄이는 문제를 다룬다. 통지의 수신을 입증하거나 이 룰의 운영상 효과를 추정하는 근거로 쓰지 않았다.

두 번의 오프라인 시험은 결과 파일이 바이트 단위로 일치했다. 새 클러스터를 실행하지 않았다. [발췌 문항](section-questions.tsv) 6개에 대한 [응답](batch-universal-reader.jsonl)은 기호와 근거를 대조했다. 기대 기호와 6개가 일치했다. [자유 응답](../../../labs/editorial-103/reader/after.jsonl), [단답](../../../labs/editorial-103/reader/transfer/responses.jsonl), [설명 포함](../../../labs/editorial-103/reader/transfer/explain.jsonl)은 별도다. 변경되지 않은 질문과 발췌는 입력 해시를 대조해 재사용했다. 실제 초독자 검증은 미확인이다.

로컬 빌드에서 320px와 1,280px 한영 일반 진입, 표, 판단 링크와 언어 전환을 확인했다. 실사이트, 공개 시점의 권리·구독 및 전수 인용 검토는 남았다. 공통 지침에서 V02·03·06·10은 이번 개정에 해당하는 근거를 확인했다. 나머지는 부분 확인만으로 승인하지 않는다.

## 2026-12-24 · 보관 자료와 개정본 재심

Classic 전환 전 발생·회복 수신을 대조한다. 12건의 키를 확인했고 합성 중복은 총계가 같아도 한 건을 가렸다. 별도 정책별 기록에서 08:47~08:50 beta의 rep1 수신이 없어도 08:50 pst3 수신이 있다. 이를 전체 정책 정지로 해석하지 않는다. [대조 기록](batch65-review.md)에서 V02·03·06·10의 추가 근거와 나머지 검토 범위를 구분한다. C26 E · 발생 알림과 회복을 맞추고 단절·재개 확인 전에는 전환하지 않는 조건을 두 언어에서 대조했다.

## 2026-12-24 · 비교 범위 재심

- V01 detection/02-universal-alerting.md main 8261b4a와 PR 6ba123d에서 출처·용어·문체 기준은 같고 체크리스트 추가 5항과 권리 표시가 다르다. 열린 #100·101·102와 한영 색인, 탐지 01→02→03 경로를 확인했다. 공개 시 권리 고지는 다시 확인한다.
- V08 detection/02-universal-alerting.md 07:14 활성과 07:25 첫 수신으로 전환 보류 이유를 제시한다. 실험 구성에서 정책 이름만 따라 쓰는 대신 두 종류의 태그를 대조하도록 한영 문단을 고쳤다.
- V11 detection/02-universal-alerting.md UTC, notes-96-route와 ops, 태그 하나와 KQL 동시 조건, 목적지 확인, Classic의 동작 미설정, 도식과 캡처 두 장을 대조했다. 한영 320·1280px 일반 진입과 핵심 판단 직행, 표와 언어 전환을 확인했다. 별도 웹 실습은 없다. 실제 독자와 최종 승인은 미확인이다. [근거와 반례](batch78-review.md).

## 2026-12-26 · 실험 범위와 소스 근거 재심

- V04 detection/02-universal-alerting.md · 문서 정의, ECH·로컬 9.6.0 관측, Kibana 9.6.0 태그 소스(구현)를 나눠 출처를 달았다. 효과 주장이 없다. [116회차](batch116-review.md)
- V09 detection/02-universal-alerting.md · 한영 요점의 결정·사례·첫 기록·전환 조건이 같다. 기대 N인 전이 질문에 31b 단답·설명형과 gemma4:latest 자유 단답·제한 응답이 한영 N으로 두 회차 같았다. 320·1280px 한영 화면을 확인했다. 모델 대리 독해이며 실제 독자는 미확인이다.
