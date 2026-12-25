# 탐지 01 · 통지 누락을 조사할 때 확인하는 기록

2026-12-21 KST · 기준 22078ffa8ea69089d3bba36001eafc8e45e82564 · [한국어](../../../src/content/docs/detection/01-trustworthy-alerting.md) · [영어](../../../src/content/docs/en/detection/01-trustworthy-alerting.md)

- V02 detection/01-trustworthy-alerting.md 당직자가 통지 누락을 어느 담당자에게 넘길지 결정한다. 수집이 정상이어도 경보가 빠질까? 룰 실행 성공으로 전달을 증명할 수 있을까? 재시도 횟수는 어디에 남을까? 수집 06의 도착 지연만으로는 평가 여부를 알 수 없어 기존 01에 실제 조회 시점과 수신 기록을 보강했다. 02의 시스템 전환, 03의 점검 중 억제 범위, Security 탐지 룰은 별도다.
- V03 detection/01-trustworthy-alerting.md [기획 5-2](../../collections/05-detection-alerting.md)와 [한국어](../../../src/content/docs/detection/index.md)·[영어](../../../src/content/docs/en/detection/index.md) 색인에서 ‘조용할 때 정상임을 어떻게 확인할까’라는 출발 질문을 대조했다. 사건별 검색 가능 시각과 룰 실행, 경보 상태와 수신처 확인을 남긴 뒤 02로 넘어간다. 끝에서는 점검 종료 뒤에도 도착하지 않은 통지를 인계한다. 두 언어 모두 기존 대표 주소를 유지한다.
- V06 detection/01-trustworthy-alerting.md 최초 고부하 표본과 기대 조건을 기준으로 Kibana의 경보 생성·복구와 실제 수신을 분리했다. Index 수신 31건은 Webhook 수신이나 당직자 열람이 아니다. host-b의 조회 룰은 성공 34건이고 별도 Webhook 실행은 실패 6건이다. 같은 사건의 전달 여부와 재시도 수는 연결 키가 없어 미확인이다.
- V10 detection/01-trustworthy-alerting.md 초안 뒤 책임자의 ‘수집량만 정상이라면 종료해도 된다’는 주장에 대해 정상 수집 뒤의 룰 실패와 경로 장애를 대조했다. 시험 입력을 운영 로그에 의존시키면 수집 중단 때 경로 검증도 멈춘다. 시니어 운영자가 제안한 ‘p99보다 긴 조회’에서 평가 시각을 빼면 누락이 생긴다. 범위를 늘리면 평균도 바뀐다. 수신 근거가 돌아오면 전달 판정을 재개하고, 같은 알림 경로에 의존하는 감시의 잔여 위험은 별도 수신처로 확인한다. 두 반론은 편집 검토다.

## 공식 출처와 적용 조건

C05 · 기획의 일곱 문서를 2026-12-21에 다시 열었다. [Classic](https://www.elastic.co/docs/explore-analyze/alerting/alerts)의 check interval은 예약과 실행의 차이, [Create and manage rules](https://www.elastic.co/docs/explore-analyze/alerting/alerts/create-manage-rules)의 Alert flapping은 관측 범위와 상태 변경 기준, [Event log](https://www.elastic.co/docs/explore-analyze/alerting/alerts/event-log-index)는 technical preview 범위를 확인했다. [Rule query inspector](https://www.elastic.co/docs/explore-analyze/alerting/alerts/troubleshoot-rule-behavior)는 custom threshold 전용이다. [Maintenance windows](https://www.elastic.co/docs/explore-analyze/alerting/alerts/maintenance-windows)의 시작 전후 경보 예외를 구분했다. [시스템 비교](https://www.elastic.co/docs/explore-analyze/alerting/compare-alerting-systems)의 Notifications와 [Universal 개요](https://www.elastic.co/docs/explore-analyze/alerting/esql/system-overview)의 9.5 실험 기능, 9.6 GA와 action policy를 대조했다.

C07 · [Hosted](https://www.elastic.co/subscriptions/cloud)의 Elastic Connectors에서 Index는 Standard부터, Connectors (Actions)에서 Webhook은 Gold부터, Maintenance Windows는 Platinum부터 표시된다. [자체 관리형](https://www.elastic.co/subscriptions)의 Basic은 Index를 포함하고 나머지 둘을 제외한다. 기존 Platinum과 중단된 Gold는 신규 계약으로 간주하지 않는다. 두 유형 조회 API의 minimum_license_required 및 enabled_in_license로 대상별 사용 가능 여부를 확인한다. 당시 ECH 계약은 확인하지 못했다. Custom threshold의 If there is no data는 이미 보고한 그룹을 전제하므로 미등록 대상은 따로 대조한다.

## 두 번 재검산한 과거 기록

[입력 생성기](../../../labs/detection/trustworthy-alerting/run_in_kibana.js)의 lat와 tick을 대조했다. host-c의 4분 전송 지연은 T+12 이상 18 미만, 400 ms는 T+12 이상 16 미만이다. [9.5.5 기록](../../../labs/detection/trustworthy-alerting/results/ech-9.5.5.json)의 notifications에서 처음 세 active 시각은 UTC 07:24:31·34·40이다. host-b 필터의 첫 active는 07:28:58이다. 두 flapping 설정이 동시에 달라 새 active 기록 하나로 특정 설정의 효과를 판단할 수 없다. 공용 환경의 다른 시간 집계는 본문에서 제외했다.

[첫 시험](../../../labs/replay/results/notifications.json)과 [고정 입력 시험](../../../labs/controlled/results/events.json)은 두 룰에서 서비스별 new-instance 시각을 뺀 결과가 각각 57.140·82.274초, 57.336·56.256초였다. 고정 입력에서는 첫 예정 시각부터 측정했고 두 추가 지연 차이는 1.080초다. 각 룰·서비스 조합에 recovered-instance가 한 건씩 있었다. 두 번의 검산 결과는 같았다. 실행 당시 편차는 남으며 외부 전송 지연을 측정하지 않았다.

C14·15·16·27 · 경보 수와 수신 수의 적용 범위, p99에 미도착 문서가 빠지는 이유와 재확인 조치, 실험과 운영 전 기대값을 명시했다. C47 · 두 언어에서 첫 행동과 담당자, 34건과 6건의 서로 다른 단위, 재시도 미확인, T+ 경계와 UTC 표기를 맞췄다. 과거 시험의 반복 원본, 설정별 독립 효과, 전체 인용 및 공개 범위는 여전히 재심 대상이다.

## 통합 재심 · 2026-12-21

[출처와 해시](batch-trigger-sources.tsv) · [추가 시험](../../../labs/editorial-103/windows-and-turns/README.ko.md) [92c332d](https://github.com/Munsik/engineering-notes/commit/92c332d5ee3831033e163d797d6347004583e1fa) · 한국어 [ad77a44](https://github.com/Munsik/engineering-notes/commit/ad77a4487f17423a24bf67a4e52216ff3d61c7e0) · 영어 [b736bb2](https://github.com/Munsik/engineering-notes/commit/b736bb24e5a1b6f4e50ed14d7d50a942e9d66063)

[첫 모델 응답](batch-trigger-first.jsonl)에서 누락된 통지의 조사 시작점을 물었을 때 영어 단답은 U, 설명 포함은 Y였다. 한국어 자유 응답도 예제의 여섯 건부터 언급했다. 담당자에게 넘기기 전에 먼저 대조할 실제 실행 시각과 해당 사건의 마지막 증거를 앞에 두고, 기존 한영 색인의 지연 FAQ도 고쳤다. 재심 한국어 [bbf7aba](https://github.com/Munsik/engineering-notes/commit/bbf7abacf28bb057b87fed1ec7c916f1ac9821c0) · 영어 [4b6bc73](https://github.com/Munsik/engineering-notes/commit/4b6bc7353e381fd213527574daef487a8a630c3d). 한국어 단답과 설명은 Y였지만 영어는 단답 N, 설명 Y였다. 영문 자유 응답은 경보가 열렸다고 가정했다. 마지막 이벤트가 지금 보인다는 사실만으로 경보 생성까지 확인할 수 없어 C26을 다시 열었다.

실제 범위 쿼리에서 60초에 55초 폭으로 조회하면 시작점인 5초는 빠지고 6초는 포함된다. 10초 발생분은 60초에 보이지만 11초 발생분은 아직 보이지 않는다. 111초 폭에서는 10초 발생분이 120초에도 들어온다. 두 회차 모두 55초 폭 5/60, 111초 폭 60/60이고 후자는 총 61회 일치했다. 두 정수 필드로 가정한 지연과 실제 쿼리 결과를 분리했다. Kibana의 실행 간격이나 중복 통지에 대한 실측은 아니다. 이 조회에서는 과거 시험의 실패 원인을 알 수 없다.

독립된 자체 관리형 9.6.0 trial 단일 노드를 두 번 띄웠다. 합성 입력은 같고 기대 집합과 건수의 회차 간 편차는 0이었다. 성능과 운영 효과는 추정하지 않는다. [발췌 문항](section-questions.tsv) 6개에 대한 [응답](batch-trigger-reader.jsonl)은 기호와 근거를 대조했다. 기대 기호와 6개가 일치했다. [자유 응답](../../../labs/editorial-103/reader/after.jsonl), [단답](../../../labs/editorial-103/reader/transfer/responses.jsonl), [설명 포함](../../../labs/editorial-103/reader/transfer/explain.jsonl)은 별도다. 변경되지 않은 질문과 발췌는 입력 해시를 대조해 재사용했다. 실제 초독자 검증은 미확인이다.

로컬 빌드에서 320px와 1,280px 한영 일반 진입, 표, 판단 링크와 언어 전환을 확인했다. 본문 안에 예측·초기화 위젯은 없다. 외부 실습과 실사이트는 미확인이다. V02·03·06·10은 위 개정 범위만 기록했다. 배포 전 권리 재확인, 미결 출처와 독립 연구의 적용, 독해 등 나머지 범위는 최종 승인하지 않았다.

### 2026-12-23 · e48bfd7 기준 개정

[한국어·번역 기준](https://github.com/Munsik/engineering-notes/commit/1a30992a62a497fe62eb248480bd37bd0860000e) · [영어](https://github.com/Munsik/engineering-notes/commit/de4e3cbee62265720a8efb9be59c056cddc88587) · [실행 전 계획](../../../labs/editorial-103/visibility-and-rollover/plan.ko.md) · [원본 1632](../../../labs/editorial-103/visibility-and-rollover/README.ko.md)

- V01 detection/01-trustworthy-alerting.md · main 8261b4a의 49개와 이 브랜치의 54개 기준 차이를 [추가 기준](project-v1.md)과 대조했다. 출처·한영 문체·용어집과 두 보안 문서는 같고 PR의 LICENSE에는 제3자 화면·상표 범위가 추가됐다. 공개 시점 권리는 재확인한다. PR 101·102와 공유 트리의 탐지 02 수정은 분리했다. 양쪽 색인은 01에서 누락 조사, 02에서 전환을 다룬다. 본문의 ECH 9.5.5와 새 검색 시험의 배포 형태를 구분했다.
- C08 · [5-2](../../collections/05-detection-alerting.md)와 [출처표](batch-trigger-sources.tsv) 508 Handle missing data의 9.4+ 회복·누락 알림·유지와 이전에 보인 그룹 조건을 확인했다. 등록 후 한 번도 안 보인 그룹은 예상 목록이 필요하다. 251·1409 Advanced options에서 연속 충족 기본은 1회다. 상위 그룹만 검사하면 누락을 판단하기 어렵다. 248 Alert flapping에서 확인 범위와 상태 변경 횟수는 별개다. 249의 event.outcome 실패와 실제 수신을 구분한다. 자체 관리형 구독표의 Index와 Webhook은 지원 등급이 다르다. 1407·1408의 룰·커넥터별 조건을 확인한다. Universal 전환은 02에 남기고 과거 버전별 flapping 설정 경계, 전체 유형별 지연 지원과 배포별 이벤트 로그 접근 권한은 확인 필요로 계획에 남겼다.
- 1169 Realtime과 1632의 before·after를 대조했다. 운영 책임자가 도착과 GET 성공을 제시해도 자동 refresh를 끈 두 회차 모두 end는 검색 0건에서 1건으로 바뀌었다. 시니어 운영자가 최근 한 시간의 시작만 지정하면 T+1초의 future도 들어가 지연이 −1초인 그룹이 생긴다. NOW를 T로 고정하고 상한을 포함하면 종료 시각인 end만 남았다. 시작점과 도착 시각 누락은 두 쿼리 모두 제외했다. 같은 조건으로 실제 룰이 실행된 기록이 있어야 그때 보였다고 판단한다. 기존 windows-and-turns 저장 응답의 55초 5/60, 111초 60/60, 중복 10초 표본도 재검산했다. Kibana를 새로 돌린 결과는 없다.
- V08 detection/01-trustworthy-alerting.md · 한영 도입의 당직자 질문, 늦게 들어오는 데이터와 Late data, 실행 실패와 통지 절을 차례로 읽었다. 도착과 검색 가능 시각을 구별하도록 GET 반례를 넣고 두 언어의 SQL 블록에서 미래 시각을 제외했다. [절별 모델 응답](section45-trigger-reader.jsonl)은 refresh 전 검색 N, 이후 1건 Y, 10초 지연 U로 한영 6개 모두 근거와 일치했다.

05:43:20~05:46:41 두 글의 최종 원고를 합쳐 빌드하고 링크 251쪽, SEO 250쪽, 번역과 저장 응답 검사를 마쳤다. 로컬에서 한영 각 320·1280px 일반 진입과 언어 전환, 요점 링크와 직접 진입, 도식 1개, 이미지 2개, 표 11개의 마지막 셀을 확인했다. 페이지 가로 넘침은 0px였다. 390px 요점 화면도 직접 읽었다. 별도 조작형 웹 실습은 없으며 실제 독자와 실사이트는 미확인이다.

새 발췌문 시험으로 기존 요점의 독해 불일치를 해소하지 않았다. 과거 원본, 배포 형태별 기능 상태와 문장·수치·인용 전수 확인이 남아 C06·12·13·21·26·42·43·44·45 및 V04·05·07·09·11은 보류한다.

## 2026-12-25 · 누락과 수신 경로 재심

- V11 detection/01-trustworthy-alerting.md 한영에서 T+6 이상 T+8 미만, 9.2.8과 그룹별 패치, 실행 성공 34건과 별도 실패 6건, 사건 X의 두 경로와 미확인 조건을 대조했다. 영어 자유 응답이 경보 확인을 건너뛰어 V09는 미결이다. 320·1280px 일반 진입·언어 전환·요점 링크와 직행·표를 확인했다. 별도 조작형 웹 실습은 없다. V04·05·07 및 실제 독자와 최종 승인은 미확인이다. [공식 근거·실험과 반론](batch90-review.md).

## 2026-12-26 · 단일 회차 범위와 요점 재심

- V04 detection/01-trustworthy-alerting.md · 정의(문서 기본값·기능 단계), 구현(9.5.5·9.6.0 관측), 효과 주장(없음)을 나눠 버전·배포를 남겼다. [121회차](batch121-review.md)
- V09 detection/01-trustworthy-alerting.md · 한영 요점의 결정·사례·첫 기록·전환 조건이 같다. 기대 Y인 전이 질문에 31b 단답·설명형이 한영 Y로 두 회차 같았다. 320·1280px 한영 화면을 확인했다. 모델 대리 독해이며 실제 독자는 미확인이다.
