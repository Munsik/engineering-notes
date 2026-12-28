# 탐지 02와 검색 11 · 2026-12-24

한국 시각 13:30:08 시작. main 8261b4a, 열린 Draft 6ba123d에서 원고와 기획을 대조했다. 분리한 두 원고의 병렬 검토는 13:31:59~13:33:21이다. 모의 계산과 격리 실험 5d2d675, 첫 한국어 bc2ed9f와 영어 29be415, 재심 후 한국어·번역 기준 88c1584와 영어 835a880. [첫 검토 전 본문](pr100-history-6ba123d.md)과 [인계 기록](handoff-7f1a678.md)을 보존했다. 7f1a678 기준 28개와 교체 단계가 일치했다. 이전 제안의 재적용은 없다.

[원문과 원본 57행](batch78-sources.tsv)은 12월 24일 각 글에서 참조한 URL별 대조 기록이다. 공식 문서는 응답 해시, 저장소 자료는 Git 객체로 기록했다. 같은 자료를 여러 번 인용해도 독립 증거는 하나다. [실험 방법과 원본](../../../labs/editorial-103/policies-and-tokens/README.ko.md)에 실행과 모의 계산을 구분했다. 이번 계획은 이번 사례에만 적용한다.

## 탐지 02 · 시험 알림이 어디로 갈까

[개정 전 판단](batch-universal-review.md)과 [이번 비교 조건](../../../labs/editorial-103/policies-and-tokens/policy-plan.ko.md). 탐지 01에서 경보와 수신을 구분한 당직자가 기존 룰을 끄기 전 시험할 목적지를 고른다. 룰의 일반 태그가 같으면 충분할까? 정책에 태그가 두 개면 모두 일치해야 할까? 점검 중 억제는 03에서 따로 확인한다.

- [룰과 정책](../../../labs/detection/universal-alerting/02-rules-policy.console)의 metadata.tags는 notes-96이고 metadata.routing_tags와 matcher.tags에는 notes-96-route가 있다. 한 정책의 연결만 설명하던 실험 구성 절에 다른 정책의 수신처와 빈 범위 점검을 추가했다. [정책 범위 255](https://www.elastic.co/docs/explore-analyze/alerting/esql/action-policies/about-action-policies)의 Scope와 eligibility를 구분했다. 같은 스페이스에서 대상 경보가 라우팅 태그 하나를 공유해도 추가 KQL 조건이 거짓이면 그 정책은 제외된다. 반대로 빈 범위는 모든 적격 경보를 포함한다. 담당자가 시험용 태그만 믿으면 다른 수신처를 놓친다. 정책에 맞아도 실행·전달은 별도로 확인한다.
- 합성 6조건을 두 번 모의 계산했다. 기준, 한 태그 공유, KQL 참, 빈 범위는 통과하고 일반 태그만 일치하거나 KQL 거짓이면 제외됐다. 차이는 0건이다. KQL 결과를 입력으로 주었고 새 Kibana 정책을 실행하지 않았다. [기존 Hosted 9.6.0](../../../labs/detection/universal-alerting/results/ech-9.6.0.json)의 unmatched 13, dispatch_failed 4, throttled 10, dispatched 2는 이벤트 집계다. 룰 ID 없는 13건을 태그 오류로 귀속하거나 2건을 사람의 수신으로 세지 않는다.
- 두 룰의 07:14 활성만으로 전환할 수 없다. Classic에는 통지 동작이 없고 새 경로의 첫 수신은 07:25 recovering이었다. 기획의 알림 비교 표현을 바로잡았다. 필수 상태별 실제 목적지와 누락 시 재시도 기록을 대조하기 전에는 기존 경로를 유지한다. 설정 263·개요 264·Kibana 릴리스 1413에서 Stack 9.6 GA, 9.5 실험판과의 차이, Serverless Observability 범위를 확인했다. Stack 알림은 Enterprise가 필요하다. Workflows 구독표 566·567과 별도로 권한을 확인한다. 실행 이력 258, 지연 1418, 회복 261, 데이터 단절 260을 대조했다. 배포별 호환성, 외부 도착과 인수는 확인 필요다.

## 검색 11 · 임계값을 내리기 전에

[이전 판단](batch-trace-review.md)과 [추가 조건](../../../labs/editorial-103/policies-and-tokens/plan.ko.md). 검색 10의 고정 질문 평가 뒤 도구 경보가 없을 때 입력과 출력을 모두 기록했는지, 임계값을 바꾸면 놓친 대화를 찾을지 확인한다. 호출별로 기록된 쌍 수와 누락 필드를 남긴다. 문맥 품질은 12에서 판단한다.

- [공식 예제 239](https://www.elastic.co/docs/explore-analyze/ai-features/agent-builder/create-alerts)는 필드별로 합산한 뒤 256000 초과를 본다. 298c2df의 [진단 쿼리](https://github.com/Munsik/engineering-notes/blob/298c2df12ec24f16d9a7b8139bcf38ac887b3c1b/labs/search/agent-traces/queries.console)는 사흘간 필드별 합을, [등록 규칙](https://github.com/Munsik/engineering-notes/blob/298c2df12ec24f16d9a7b8139bcf38ac887b3c1b/labs/search/agent-traces/rules.console)은 한 시간 동안 호출별 덧셈 후 합계가 100000을 넘는지 본다. 공식 규칙 그대로 실측했다고 적은 기획과 임계값 차이만 강조한 한영 원고를 수정했다.
- [NULL 처리 1673](https://www.elastic.co/docs/reference/query-languages/esql/esql-null-values)를 확인하고 13:33:06~13:34:05에 자체 관리형 Elasticsearch 9.6.0 Trial 두 노드를 차례로 실행했다. 합성 한 대화의 두 행을 고정하고 둘째 출력만 바꿨다. 0이면 모두 110000, 누락이면 온전한 쌍 하나로 70000과 관측 필드 합 110000, 1이면 모두 110001이었다. 두 실행의 세 조건 모두 쌍 수와 합의 차이가 없었다. 조회창 차이, 모델 호출과 알림 동작은 시험하지 않았다.
- 책임자가 경보 누락을 막으려 임계값만 내리면 정상적인 긴 대화도 걸린다. 누락을 0으로 메우면 실제 0과 구별할 수 없다. 별도 SQLite 7조건에서 정확히 100000은 초과가 아니며 빠진 값이 5000으로 확인되면 115000이 된다. 둘째 호출이 통째로 없으면 두 계산 모두 70000이므로 합계 일치도 수집 완료의 증거가 아니다. 원래 대화에서 이 누락이 일어났다는 근거는 없다.
- Hosted 9.6.0 기록 1671과 재집계 609는 별도다. 기존 두 규칙의 active 이벤트 53·54건은 발송 건수가 아니다. 도구 성공률은 184/186이고 도구 span 자체가 없는 두 요청은 분모 밖이다. 추적 238·예제 239·대시보드 237은 Stack 9.5+, 개인정보 설정 일부는 9.6부터다. API 1411의 Agent Builder Enterprise 조건과 Hosted 과금 1412를 구분했다. 개별 계약과 청구액, 원래 span별 누락 여부는 확인 필요다.

## 독해와 판정

[첫 원고의 대리 시험](../../../labs/editorial-103/policies-and-tokens/first/reading.py)과 [수정 후 대리 시험](../../../labs/editorial-103/policies-and-tokens/reading.py)은 각 폴더에서 `python3 -B reading.py`로 질문·본문 해시와 응답을 확인한다. 새 실행은 출력 JSONL 두 개가 없는 별도 사본에서 `--capture`를 쓴다. 같은 모델과 질문으로 두 언어를 두 번씩 읽었다. 각 단계 내 두 회차 답변은 일치했다.

- 13:38:29~13:38:43 탐지 한국어는 KQL 거짓을 놓쳤고 영어는 서비스 입력을 설명했다. 검색 두 언어 모두 110000을 실제 총량으로 단정했다.
- 13:39:25~13:39:34 탐지에서 KQL이 거짓인 반례를 먼저 두자 양쪽 모두 제외와 일반 태그의 한계를 설명했다. 검색은 누락된 출력 5000의 가정을 더하자 두 언어 모두 실제 총량을 단정하지 않았다. 한국어는 관측값을 언급했지만 필드별 합산이라는 이름은 생략했다. [앞선 검색 11의 인자 오류 판단](batch65-review.md)은 다른 질문이므로 C26을 유지 보류한다. 탐지 02의 기존 핵심 판단과 수신 근거는 바뀌지 않았다.
- 각 글 양 언어 일반 진입, 핵심 판단 직행, 언어 전환, 표와 그림을 320·1280px에서 재확인했다. 별도 웹 실습은 없다. 실제 독자 검증과 편집 승인은 미확인이다.

두 컬렉션의 조사 범위와 확인 필요 항목을 나눠 C08만 확인했다. 공통 미결은 두 편 모두 C12·13·21·42·44·45, 탐지 C43과 검색 C26이다. 출처 접근과 부분 검산으로 전체 사실 문장, 버전 제약, 과거 실험 전부를 승인하지 않는다. 41편 304→302건 중 인계 14편은 100→98건이다. V01·08·11을 각각 기록했다. 양쪽 V04·05·07·09는 남긴다. v1.0 등록 44편에서 219→213건 미확인, 미등록 59편은 별도다.
