# 검색 11 · 도구 오류 집계에서 빠지는 요청

2026-12-21 · 22078ff · [한국어](../../../src/content/docs/search/11-agent-traces.md) · [영어](../../../src/content/docs/en/search/11-agent-traces.md)

- V02 search/11-agent-traces.md 개정 전에 당직자가 에이전트 상태만으로 조사를 끝내도 되는지, 도구 알림에 인자 오류가 잡히는지, 대화 건수로 사용량을 판단할 수 있는지 검토했다. 09의 권한과 실행 상태, 10의 고정 질문 평가만으로 호출 실패 단계를 알 수 없다. 이 글에 요청별 대조를 보완했다. 청구액 확정과 모델 간 비교는 제외했다.
- V03 search/11-agent-traces.md [한글](../../../src/content/docs/search/index.md)과 [영문](../../../src/content/docs/en/search/index.md)의 11번 및 도구 알림 질문을 해당 절과 대조했다. 검색 결과가 달라지는 원인을 알아보려면 변경 전후의 기록이 필요하다. 요청별로 호출자 응답, agent·chat·tool span, 적용한 필터, 경보 상태와 수신 확인을 남긴다. 12에서는 답변에 필요한 근거가 입력에 남았는지 본다. 실패를 놓치거나 정상 요청까지 경보가 나면 조건 변경을 재검토한다.
- V06 search/11-agent-traces.md 호출자가 원하는 조회가 끝났는지부터 판단한다. 없는 인덱스 두 건은 agent Ok와 tool Error가 함께 남았다. 문자열 인자 두 건은 tool span 없이 chat 오류 4건과 12건이 남았다. 없는 커넥터 한 건은 HTTP 404만 확인된다. 다른 네 요청 중 HTTP 500은 두 번째 문자열 사례에서만 확인되므로 나머지 세 건의 HTTP 200 표기를 철회했다. 받은 답변과 후속 업무, 실제 통지 성공은 알 수 없다.
- V10 search/11-agent-traces.md 편집 뒤 책임자 관점에서 98.9%면 조사를 마쳐도 되는지 검토했다. 184/186의 분모에서 호출 전 단계의 두 사례가 빠진다. 시니어 운영자 관점에서 임계값만 낮춰도 되는지 검토했다. tool span 자체를 빼면 조건을 바꿔도 오류를 찾을 수 없다. 다른 한편 같은 이름에 도구별 오류 3건씩이 합쳐지면 개별 도구에서 5건이 넘었다고 오판할 수 있다. 실제 이름 수집을 권하기 전에 요청별 기록을 대조한다. 원본이 복원되면 각 요청의 상태부터 다시 심사한다.

## 원본과 재검산

[요청](../../../labs/search/agent-traces/error-tests.console) 다섯 건을 [Hosted 9.6.0 요약](../../../labs/search/agent-traces/results/ech-9.6.0.json)의 error_tests·normal_runs_3_days·dashboard에 대조했다. 입력 3,051,226과 출력 65,256의 합은 3,116,482다. 사흘 조회의 chat span 462건과 12월 14일 12시~15일 01시 UTC의 487건에는 서로 다른 기간이 적용됐다. 대화 ID별 토큰 집계 150행과 대시보드 150차례는 단위부터 다르다. 개별 처리 시간과 과거 응답 전문이 없어 지연 백분위와 실제 답변은 재구성하지 않았다.

[12월 19일 재집계](../../../labs/search/agent-traces/results/recheck-9.6.0.json)의 span 조회는 400으로 실패했다. 15일 00:46 이상 01:43 미만 UTC에 도구·토큰 규칙별 활성 이벤트는 53·54회였고 경보 문서의 유지 시간은 53분 4.436초와 54분 0.816초였다. 문서 종료와 복구 이벤트 시각 차이는 각각 987·1,001밀리초다. 두 규칙 모두 actions가 비어 있어 이 차이로 전달 시간을 구할 수 없다.

저장소 루트에서 python3 -B로 [과거 집계 검산](../../../labs/search/agent-traces/verify_recheck.py), [임계값 대조](../../../labs/editorial-103/trace-thresholds/replay.py), [호출 ID별 대조](../../../labs/editorial-103/correlation/trial.py)를 독립 프로세스로 각 두 번 실행했다. 출력 차이는 없었다. 기존 두 회차의 ES|QL 14개씩과 두 구간을 확인했다. 같은 이름으로 묶는 모의 계산도 두 번 모두 6건 한 그룹, 별도 이름은 3건씩 두 그룹이었다. 과거 클라우드 실험이나 모델 호출을 새로 반복한 횟수에는 넣지 않았다.

## 문서와 판정 범위

C05 · [기획 6-11](../../collections/06-search.md)의 질문 네 개를 다음 원문과 대조했다. [추적](https://www.elastic.co/docs/explore-analyze/ai-features/agent-builder/collect-traces)의 Trace privacy settings에서 기본 비수집 항목, 16자리 해시와 9.5.5 전후 설정 범위를 확인했다. 도구 인자·결과는 하나의 설정으로 제어한다. [경보](https://www.elastic.co/docs/explore-analyze/ai-features/agent-builder/create-alerts)의 도구 오류 예시는 이름별 5건 초과다. 공식 주석의 매개변수·스키마 검증 오류 조건과 과거 tool_error 요약의 차이는 원본 span이 없어 원인 미상이다. [대시보드](https://www.elastic.co/docs/explore-analyze/ai-features/agent-builder/agent-traces-dashboard)의 Conversation Volume & Latency는 차례 단위다. 세 페이지의 Stack 적용 표시는 9.5 이상이며 일부 설정은 9.6 이상이다.

C07 · [Kibana API v9](https://www.elastic.co/docs/api/kibana/group/endpoint-agent-builder)의 Enterprise 요구 조건과 [Cloud 구독표](https://www.elastic.co/pdf/subscriptions-cloud-2026-12-07.pdf) 15쪽 Agent Builder 기능을 확인했다. [Hosted 과금](https://www.elastic.co/docs/deploy-manage/cloud-organization/billing/cloud-hosted-deployment-billing-dimensions)의 Agent Builder executions, Workflow executions와 모델 사용량을 분리했다. 토큰 합계로 당시 계약이나 청구액을 추정하지 않는다.

C47 · 한영 모두 에이전트 상태를 보고 조사를 마쳐도 될지 묻고, 호출 전 오류와 통지 여부를 따로 확인하도록 고쳤다. 양쪽 외부 링크 목록이 같고 em dash는 없다. 핵심 판단 한 곳에 도입과 대시보드 결과에서 연결했다. C08·12·13·21·42·44·45는 과거 원본, 배포별 적용, 인용과 수치 전체의 검증을 더 해야 한다.

## 통합 재심 · 2026-12-21

[출처와 해시](batch-trace-sources.tsv) · [추가 시험](../../../labs/editorial-103/windows-and-turns/README.ko.md) [92c332d](https://github.com/Munsik/engineering-notes/commit/92c332d5ee3831033e163d797d6347004583e1fa) · 한국어 [ad77a44](https://github.com/Munsik/engineering-notes/commit/ad77a4487f17423a24bf67a4e52216ff3d61c7e0) · 영어 [b736bb2](https://github.com/Munsik/engineering-notes/commit/b736bb24e5a1b6f4e50ed14d7d50a942e9d66063)

정상으로 보이는 도구 기록만으로 인자 오류까지 배제할 수 있는지 물었다. 두 언어의 단답과 설명은 모두 N이었고 자유 응답은 chat span의 오류 메시지로 돌아갔다. 호출 측 응답이 없어 성공을 보류하는 조건, 임계값 변경 뒤 확인할 정상·실패 입력을 다시 읽고 C26의 근거를 유지했다.

두 회차 모두 동일한 세 행에서 대화 ID를 바꾸면 두 그룹과 세 그룹이 나왔다. 첫 대화에 이어진 행의 ID를 누락시키면 그룹은 여전히 두 개지만 두 번째 행이 어느 그룹에 속하는지 알 수 없다. 누락 집계 한 건이 이 차이를 보여 준다. 단일 샤드의 세 행에 버킷 세 개를 허용했다. 실제 대시보드와 Agent Builder를 새로 실행하지 않았고 과거 대화 수나 청구액을 이 값으로 대체하지 않았다.

독립된 자체 관리형 9.6.0 trial 단일 노드를 두 번 띄웠다. 합성 입력은 같고 기대 집합과 건수의 회차 간 편차는 0이었다. 성능과 운영 효과는 추정하지 않는다. [발췌 문항](section-questions.tsv) 6개에 대한 [응답](batch-trace-reader.jsonl)은 기호와 근거를 대조했다. 기대 기호와 6개가 일치했다. [자유 응답](../../../labs/editorial-103/reader/after.jsonl), [단답](../../../labs/editorial-103/reader/transfer/responses.jsonl), [설명 포함](../../../labs/editorial-103/reader/transfer/explain.jsonl)은 별도다. 변경되지 않은 질문과 발췌는 입력 해시를 대조해 재사용했다. 실제 초독자 검증은 미확인이다.

로컬 빌드에서 320px와 1,280px 한영 일반 진입, 표, 판단 링크와 언어 전환을 확인했다. 본문 안에 예측·초기화 위젯은 없다. 외부 실습과 실사이트는 미확인이다. V02·03·06·10은 위 개정 범위만 기록했다. 배포 전 권리 재확인, 미결 출처와 독립 연구의 적용, 독해 등 나머지 범위는 최종 승인하지 않았다.

## 2026-12-24 · 보관 자료와 개정본 재심

문자열 인자를 보낸 두 요청의 도구 span은 모두 없고 토큰은 48,859와 117,721이었다. 요청에 conversation_id를 지정하지 않았고 실제 ID는 요약에 없다. 같은 대화의 오류 둘이 한 행에 묶이는 예시와 구분해 차례별 trace_id와 호출자 기록을 확인한다. [대조 기록](batch65-review.md)에서 V02·03·06·10의 추가 근거와 나머지 검토 범위를 구분한다. C26 P · 한국어 근거형에서 도구 호출 전의 인자 오류를 배제할 수 있는지 유보했다.

## 2026-12-24 · 비교 범위 재심

- V01 search/11-agent-traces.md main 8261b4a와 PR 6ba123d에서 출처·용어·문체 기준은 같고 체크리스트 추가 5항과 권리 표시가 다르다. 열린 #100·101·102와 한영 색인, 검색 10→11→12 경로를 확인했다. 공개 시 권리 고지는 다시 확인한다.
- V08 search/11-agent-traces.md 성공 표시와 답의 누락에서 시작해 호출 여부를 먼저 묻는다. 한영 토큰 절에서 임계값 변경 전에 기록 유무를 확인하도록 하고 합산 순서를 별도로 설명했다.
- V11 search/11-agent-traces.md 한 시간과 사흘, 10만 초과, 70000·110000·110001, 누락과 0, 184/186과 대시보드 두 장, 청구액 미확인을 대조했다. 한영 320·1280px 일반 진입과 핵심 판단 직행, 표와 언어 전환을 확인했다. 별도 웹 실습은 없다. 실제 독자와 최종 승인은 미확인이다. [근거와 반례](batch78-review.md).

## 2026-12-26 · 문서 한정과 요점 재심

- V04 search/11-agent-traces.md · 정의(공식 예제·설정), 구현(9.6.0 ECH 관측, 로컬 합성 필터), 효과 주장(없음)을 나눠 발행처·절·확인일·버전·배포·구독을 남겼다. [120회차](batch120-review.md)
- V09 search/11-agent-traces.md · 한영 요점의 결정·사례·첫 기록·전환 조건이 같다. 기대 N인 전이 질문에 31b 단답과 개정 후 31b 설명형이 한영 N으로 두 회차 같았다. 320·1280px 한영 화면을 확인했다. 모델 대리 독해이며 실제 독자는 미확인이다.
