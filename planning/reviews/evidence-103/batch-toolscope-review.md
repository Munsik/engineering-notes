# 검색 09 · 예약과 수신 기록의 대조

## 개정 전 계획 · 2026-12-22

- V01 search/09-agents-in-production.md 13:31:22 KST 개별 검토 착수. 기준 41d92c2e22ddfc7294a6fed4c60373761383e777의 [전회 검토](batch-agentops-review.md), [기획](../../collections/06-search.md), [한국어](../../../src/content/docs/search/index.md)와 [영어](../../../src/content/docs/en/search/index.md) 색인, 본문과 예약·수신·권한 기록을 대조한다. main 및 열린 PR, 권리와 편집 기준은 통합 검토에서 확인한다.
- V02 search/09-agents-in-production.md 매분 결과를 한 건씩 받아야 하는 운영 담당자는 다음 회차가 성공하면 중단을 해제해도 될까? 같은 이름으로 다시 만들면 이전 참조는 유효할까? 관리자 시험 성공이 수신을 입증할까? 판단은 어떤 회차를 다시 보낼지다. 07은 검색 문서 권한, 08은 모델 교체, 11은 호출 추적을 다룬다. 여기서는 잘못 연결된 참조와 대기·누락·중복을 구분한다. 수신처의 처리 보장, 영구 삭제 시점과 운영 지연 예측은 범위 밖이다.
- V03 search/09-agents-in-production.md 시리즈는 질문에 적합한 검색 언어 선택에서 출발해 필수 근거의 누락 지점과 배포·중단 조건을 남긴다. 두 색인의 09와 FAQ가 가리키는 언어별 주소를 유지한다. 예약과 수신을 대조할 독자는 작업명·예정 시각·실행 주체·실행 ID·상태·결과 건수·복구 여부를 남기고, 답 자체의 회귀는 10, 도구 호출 추적은 11로 이어 간다.

## 원전 재심 · 2026-12-22

- [예약 권한](https://www.elastic.co/docs/explore-analyze/workflows/authorization) How to keep a user's privileges current에서 저장과 Enabled 전환이 모두 이후 실행의 키 갱신에 해당함을 확인했다. [서비스 계정 시험](https://www.elastic.co/docs/explore-analyze/workflows/authoring-techniques/run-workflow-as-service-account)은 전체 저장본에 한정한다. 서비스 계정을 쓴 부모에서 자식으로 넘어갈 때와 외부 커넥터는 자격 증명을 별도로 확인한다. [에이전트 권한](https://www.elastic.co/docs/explore-analyze/ai-features/agent-builder/permissions)의 HTTP API tools도 실제 호출 작업 권한을 요구한다.
- [실행 이력](https://www.elastic.co/docs/api/kibana/operation/operation-get-workflows-workflow-workflowid-executions) Query parameters에서 시작·종료 시각의 필터와 실행을 일으킨 주체를 확인했다. 예정 구간만 조회하면 뒤늦게 시작한 회차는 빠질 수 있다. 현행 v9의 조회 방식이며 과거 9.5.5에서 모든 매개변수를 시험한 기록은 없다. [대시보드](https://www.elastic.co/docs/reference/integrations/elastic_workflows) Execution Overview의 기본 production 필터와 Requirements의 Enterprise, Kibana 9.6.0 이상을 명시했다. 패키지 0.1.0의 기술 미리 보기와 Workflows 자체의 단계를 분리했다. [자체 구축](https://www.elastic.co/subscriptions)과 [Hosted](https://www.elastic.co/subscriptions/cloud)의 Workflows 행은 직전 구독표 검토와 대조했다. 개인 계약과 과금은 미확인이다.
- [동시 실행 설정](https://www.elastic.co/docs/explore-analyze/workflows/authoring-techniques/settings) Concurrency control은 스페이스 안에서 평가한 키를 공유한다. [경보 트리거](https://www.elastic.co/docs/explore-analyze/workflows/triggers/alert-triggers)의 첫 번째 호스트 표현식이 다른 호스트까지 각각 묶어 준다는 오해를 줄이도록 배치를 나누는 조건을 추가했다. [릴리스 노트](https://www.elastic.co/docs/release-notes/kibana) #303000의 활성 또는 일시 중지 실행이 있는 서비스 계정 워크플로 삭제 거부와 아래 ID 재생성 실패는 서로 다른 요청이다.

## 개정 후 반론과 한계

- V06 search/09-agents-in-production.md [대기열 기록](../../../labs/search/agents-in-production/results/ech-9.5.5.json)의 최초 4건은 failed 0건, skipped 1건이다. 종료 시각이 있는 것은 두 건뿐이다. 세 번째는 시작만 확인했다. [설정](../../../labs/search/agents-in-production/lab-wf-concurrency.yaml)은 20초 대기, 동시 1건, 대기 2건이다. 수신을 요구하는 업무라면 실패 0건만 보고 네 건을 완료로 계산할 수 없다. 별도 예약 이력의 5건도 시작 시각과 상태를 보여 주며 수신 시각이나 보충 여부는 알 수 없다. [기존 검산](../../../labs/editorial-103/arrival-and-delivery/historical.py)을 별도 프로세스로 두 번 실행하고 최초 상태와 종료 시각 유무를 각각 다시 세어 차이 0건을 확인했다. 로컬 [쓰기](../../../labs/ops-checks/results/token-on.json)에서 관리자와 허용은 각각 2/2, 권한 밖과 계정 비활성은 각각 0/2였다. 기존 결과 재집계이며 새 전달 시험은 아니다.
- V10 search/09-agents-in-production.md 운영 책임자는 관리자 시험이 성공했으니 예약도 정상이라고 볼 수 있다. 실행 주체를 빼면 금지 대상에도 관리자만 쓸 수 있던 차이가 가려진다. 관리자 시험의 한계를 요점 첫 문장으로 옮겼다. 시니어 담당자는 같은 ID로 복구하면 기존 참조가 유지된다고 볼 수 있다. 보관한 definition_backup에서 삭제 200과 조회 404 뒤 같은 ID 생성은 즉시, 5초 뒤 모두 409였다. ID를 생략하면 다른 ID를 받았다. 재사용 가능 시점은 모른다. 호출 참조와 수신처에서 해당 회차 결과를 한 건 확인한 뒤 복구 판단을 재검토한다.
- [검색 응답](../../../labs/search/context-assembly/results/ech-9.5.5.json)의 12,847ms와 23,447ms, 도구 호출 1회와 3회를 재확인했다. [EIS 한도](https://www.elastic.co/docs/explore-analyze/elastic-inference/eis-rate-limits)의 Jina Reranker v3는 분당 600회·600만 토큰이다. 이 값으로 처리량이나 모델 교체 효과를 추정하지 않았다. 양쪽 제목·링크와 번역 기준은 유지했다. 독자 확인과 실제 운영 수신, 전체 복원, 전수 인용 대조 및 편집 승인은 보류한다.
2026-12-22 13:34:21 KST 개별 검토 종료.

## 통합 재심 · 2026-12-22

[실행 계획과 원본](../../../labs/editorial-103/restart-and-tools/) · [출처와 해시](batch-toolscope-sources.tsv) · [절별 응답](batch-toolscope-reader.jsonl) · [전이 시험](../../../labs/editorial-103/reader/transfer/) · [검토표](matrix.tsv)

열린 PR #100·101·102와 작업 중인 경로를 확인했다. main 8261b4a와 41d92c2의 출처·문체·용어·보안 문서는 같았다. PR의 추가 다섯 항목과 제3자 자료 고지를 포함해 검토했다. 언어별 색인의 구성 표·질문과 본문을 대조해 V03을 확인했다. V01·02·06·10은 이번 개정에 적용되는 근거만 재심했다. 문헌 전수 대조, 과거 실험 설계, 권리·문체·요점과 독자 검증이 남아 V04·05·07·08·09·11은 보류한다.

6-9의 C05는 Agent Builder·Workflows·settings·integration의 적용 범위와 구독·권한 문서를 기획에 연결해 확인했다. Stack의 Agent Builder 9.3+, Workflows 9.4+, queue 9.5+, run_as 9.6+의 GA 표시와 대시보드 패키지의 기술 미리 보기를 구분했다. 모든 하위 기능과 배포 형태를 확인할 때까지 C06은 보류한다.

C45는 한영 두 판에서 다음을 대조했다.

- [예약 및 대기열](../../../labs/search/agents-in-production/results/ech-9.5.5.json)에서 07:47:40 키 무효화 전 완료 두 번, 이후 실패 두 번, 07:49:15 전환 뒤 07:49:18 시작한 실행의 완료를 확인했다. 20초 대기 네 건 중 앞 두 건 종료에서 다음 시작까지 각 3초다. 삭제와 재생성 시각은 상태 코드 기록과 분리했다. 09:02와 09:03은 설명용이다.
- 설정 기본값은 max 1, queue-size 100, queue-ttl 24h다. [구성](../../../labs/search/agents-in-production/)에서 시험 한도는 1과 2다. 도구 호출의 12.847초와 23.447초를 소수 첫째 자리로 표시했다. 600회와 600만 토큰은 문서상 분당 제한이다. [계정 대조](../../../labs/ops-checks/results/)의 es-only, roles에서 설정 실패를 확인했다. roles의 활성 계정 교환 오류 400은 허용·금지 각 두 번이고 token-off의 400은 별도 단일 응답이다. token-on의 마지막 두 번은 401이다.
- [수신 비교](../../../labs/editorial-103/arrival-and-delivery/)와 별도로 새 노드 두 곳에서 합성 신호 하나에 대해 00:03 UTC로 고정한 조회를 실행했다. 00:00→00:05→00:00이면 1→0→1행이었다. 회차 차이는 0이다. 두 분 뒤 시각으로 기록한 신호 때문에 경과 조건에서 빠질 수 있다. 예약 누락의 빈도나 실제 장비의 시계 오차는 알 수 없다.

절 문항은 6/6이 일치했다. 자유 답변은 두 언어 모두 확인할 기록 세 가지를 찾았으나 한국어는 지침이 없다고도 답했다. 관리자 시험이 예약 실행의 성공을 증명하는지 묻자 한국어 단답 Y, 영어 N이었다. 설명형은 모두 N이다. C26은 계속 보류한다.

별도 프로세스 두 번으로 [기존 기록](../../../labs/editorial-103/arrival-and-delivery/historical.py)을 재검산했다. 출력 차이는 없다. 실제 독자·외부 승인과 공개 사이트는 미확인이다.

Chrome에서 한영 각각 320px·1280px의 일반 진입, 표 마지막 열, 언어 전환과 핵심 판단 직접 진입을 확인했다. 문서 가로 넘침이 없었다. 390px에서도 요점을 읽었다. 두 글에는 예측·초기화 버튼을 누르는 실습이 없다. 별도 실습 및 실제 초독자 확인으로 확대하지 않는다.

## 2026-12-24 · 비교 범위 재심

- V08 search/09-agents-in-production.md 09:03 한 건으로 직전 회차를 닫을지 묻는 도입, 실행 주체와 재실행 절을 따로 읽었다. 키 무효화 절의 반복을 덜고 두 스페이스가 대체 경로일 때의 예외를 양쪽에 넣었다.
- V11 search/09-agents-in-production.md 09:02 UTC와 시간대 불명인 과거 기록, 독립 보고서별 1건과 A 중복, 조회 불가·늦은 수신, space_id와 run_as를 대조했다. 320·1280px 한영 일반 진입·핵심 판단 직행·표·언어 전환 확인. 독립 웹 실습 없음. 실제 독자와 승인은 미확인. [근거와 반례](batch77-review.md).

## 2026-12-25 · 전송 크기와 예약 회차 재심

- V11 search/09-agents-in-production.md · 09:02 UTC의 v2, 409와 1/2 일치, 대기 중인 실행과 수신 미확인 시 보류를 대조했다. 한국어 제한 단답과 설명형이 갈려 C26·V09를 남긴다. 320·1280px 일반 진입·언어 전환·요점 링크와 직행·표를 확인했다. 별도 조작형 웹 실습은 없다. V04·05·07 및 실제 독자와 최종 승인은 미확인이다. [공식 근거·실험과 반론](batch99-review.md).

## 2026-12-26 · 단일 실행 범위와 모델 연결 재심

- V04 search/09-agents-in-production.md · 정의·구현·관측을 나누고 기능 단계(OpenAI connector 9.5 deprecated, inference endpoint)·배포를 출처와 함께 남겼다. 효과 주장이 없다. [120회차](batch120-review.md)
- V09 search/09-agents-in-production.md · 한영 요점의 결정·사례·첫 기록·전환 조건이 같다. 기대 N인 전이 질문에 31b 단답·설명형이 한영 N으로 두 회차 같았다. 320·1280px 한영 화면을 확인했다. 모델 대리 독해이며 실제 독자는 미확인이다.
