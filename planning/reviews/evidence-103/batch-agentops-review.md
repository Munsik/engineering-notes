# 검색 09 운영 권한과 실행 누락 검토

## 편집 전 계획 · 2026-12-22

- 독자는 매분 결과를 저장하는 예약 워크플로를 인수한 운영 담당자다. “내 관리자 시험과 새벽 작업이 같은 권한을 쓰나?”, “가장 최근 문서가 방금 쓰였어도 한 회차가 빠질 수 있나?”, “기록이 없을 때 지금 다시 실행해도 되나?”, “누구의 권한으로 어떻게 복구를 확인하나?”를 묻는다.
- 한영 검색 색인의 09와 FAQ 주소를 유지한다. 07은 검색에 적용된 문서 권한을, 11은 에이전트 호출과 실패를 추적한다. 09는 예정 회차를 기준으로 실행 이력과 실제 산출물을 대조해 재실행과 보류 중 하나를 고른다. 실행 키의 수명은 접근 통제 04로 연결한다.
- 편집 기준은 e932bf6095f7e7afb3c74ebe8ff19652f5d87623의 한영 원고와 색인, 검색 기획 6-9, 공통 점검표와 보완 검토 v1이다. Elastic 권한·예약·동시성 문서와 구독표, 9.5.5 예약 및 대기열 이력, 로컬 9.6.0의 대상별 문서 증가분으로 가설을 확인한다.
- 예외는 실행 이력이 없어도 수신처에 결과가 있거나 대기 중인 경우다. 재처리하면 중복될 수 있다. 산출물은 예정 시각, 실행 주체, 실행 ID와 상태, 업무 키별 결과, 조치와 복구 확인을 남긴 대조표다. 이력이 없다는 사실만으로 실패나 안전한 재시도를 확정하지 않는다.
- 기존 실험의 재집계와 제안 사례를 분리한다. 자동 보충, 외부 시스템의 중복 방지, 전체 복원, Serverless 동작이나 처리량을 이번에 시험하지 않는다.

## 원문 대조와 수정 · 2026-12-22

- [Agent Builder](https://www.elastic.co/docs/explore-analyze/ai-features/elastic-agent-builder)와 [Workflows](https://www.elastic.co/docs/explore-analyze/workflows)의 Stack 정식 지원 시작은 각각 9.3과 9.4다. [자체 구축](https://www.elastic.co/subscriptions)과 [Hosted](https://www.elastic.co/subscriptions/cloud)의 Elastic Workflows 행에서 Enterprise 열을 확인했다. [통합 패키지 0.1.0](https://www.elastic.co/docs/reference/integrations/elastic_workflows)의 Requirements는 Enterprise와 Kibana 9.6.0 이상이다. 9.5.5 실험에 대시보드를 소급하지 않았다.
- [권한 표](https://www.elastic.co/docs/explore-analyze/ai-features/agent-builder/permissions)의 Kibana feature privileges와 Elasticsearch privileges를 분리했다. [Workflow authorization](https://www.elastic.co/docs/explore-analyze/workflows/authorization)의 Whose privileges, Execution identity in child workflows, How steps use the execution identity, How to keep a user's privileges current를 대조했다. 키 직접 무효화와 사용자 비활성화를 동일시하던 설명을 고쳤다. [계정 지정](https://www.elastic.co/docs/explore-analyze/workflows/authoring-techniques/run-workflow-as-service-account)의 Before you begin 및 시험 절에 따라 HTTPS, 토큰 서비스, 전체 저장본 시험, 커넥터의 별도 인증을 명시했다.
- [Workflow settings](https://www.elastic.co/docs/explore-analyze/workflows/authoring-techniques/settings)의 run_as는 9.6 이상, Concurrency control의 queue는 9.5 이상이며 기본 대기 한도는 100건과 24시간이다. [Get workflow executions](https://www.elastic.co/docs/api/kibana/operation/operation-get-workflows-workflow-workflowid-executions)의 스페이스와 페이지 범위를 명시했다. [EIS Rate limits](https://www.elastic.co/docs/explore-analyze/elastic-inference/eis-rate-limits) Jina Reranker v3 행은 분당 600회, 600만 토큰이다.
- [Hosted 9.5.5 기록](https://github.com/Munsik/engineering-notes/blob/main/labs/search/agents-in-production/results/ech-9.5.5.json)의 stale_api_key는 설정 변경 행을 빼면 5회 중 완료 3회, 실패 2회다. concurrency_queue에서 4건 중 2건 대기, 1건 건너뜀, 앞 실행 종료에서 다음 시작까지 3초씩 두 번, 세 번째 종료 미기록이다. definition_backup의 같은 ID 재생성은 삭제 직후와 5초 후 409다. 장기 재사용 여부와 전체 복원은 보류한다.
- [검색 07의 agent_builder](https://github.com/Munsik/engineering-notes/blob/main/labs/search/context-assembly/results/ech-9.5.5.json)는 12,847ms와 23,447ms를 초로 환산해 소수 첫째 자리까지 반올림했다. 호출 1회와 3회는 접근 범위도 달라 증분 비용을 추정하지 않았다. [로컬 9.6.0 기록](https://github.com/Munsik/engineering-notes/blob/main/labs/ops-checks/results/token-on.json)은 같은 쓰기에서 완료와 after − before가 1인 경우를 성공으로 셌다. 관리자와 허용은 각각 2/2, 금지와 비활성은 각각 0/2다. 설정 오류의 400, 비활성의 401과 쓰기 거부를 구분했다. 모두 기존 합성 실험의 재검산이다.

## 반증과 남은 확인

- 시니어 실무자의 반론은 실행 ID가 재시도마다 달라질 수 있고 최신 시각 집계가 중간 누락을 숨긴다는 점이다. 09시 03분 결과가 있어도 02분을 보장하지 않는다. 양쪽 본문에 원래 예제의 한계와 회차별 업무 키 대조를 추가했다.
- 운영 책임자의 반론은 지연 비용 때문에 바로 재전송하자는 것이다. 이미 기록된 결과를 다시 보내면 중복 비용이 든다. 대기나 수신 불명은 보류, 수신 확인은 중단, 미처리 확인과 진행 작업 부재 및 중복 방지 확인 뒤에만 원인을 고치고 해당 회차를 처리한다. 한영 사례 표와 핵심 판단에서 같은 분기를 확인했다.
- 3분 경보 기준은 예시다. 편집 초안 시점에는 변경한 조회식의 빈 입력, 이력 공백, 자동 재처리와 외부 수신처는 새로 실행하지 않았다. 실제 허용 지연과 재처리 절차는 환경별 검증이 필요하다. 최종 합본의 링크, 화면, 언어 전환, 모델 독해 및 공개본 권리 확인은 별도다.

## 독립 재검토 · 2026-12-22

- V01 search/09-agents-in-production.md main 8261b4a와 Draft e932bf6, PR 101·102의 변경 경로와 한영 색인·본문을 확인했다. 출처·양쪽 문체·용어집·보안 기준은 두 리비전에서 동일하다. main 49개와 PR의 54개 차이 및 본문 CC BY 4.0, 별도 코드 MIT, 제3자 자료의 범위는 [대조 기록](project-v1.md)을 따랐다. 공개 시 권리 범위를 다시 확인한다. 보안 전용 실습은 이 글에 없다.

- V02 search/09-agents-in-production.md 검색 07의 문서 접근 기록과 11의 호출 이력만으로 예약 회차별 재전송은 결정할 수 없다. 앞의 계획대로 기존 09를 수정하고 두 색인의 FAQ에서 최신 문서 하나만으로 판단하지 않도록 바꿨다.
- V06 search/09-agents-in-production.md 예약 세 회차에 수신 한 건씩을 요구했다. [별도 시험](../../../labs/editorial-103/arrival-and-delivery/README.ko.md)에서 총 세 건은 같아도 A·A·C는 2/3만 확인된다. B만 추가해 3/3을 확인해도 A가 두 건이다. 한 건이 더 있는 원인이나 중복 업무 처리 여부는 알 수 없다. 실행 완료, 수신과 업무 종결을 구분했다.
- V10 search/09-agents-in-production.md 책임자의 신속한 복구와 실무자의 중복 처리 반론을 재심했다. 수신 증거를 빼면 이미 끝난 회차를 다시 보낼 수 있다. 수신이 확인되면 재송신을 중단하고 이력 공백을 조사한다. 원래 예제에 예정 시각이 없으므로 실행 ID만으로 자동 재처리하지 않는다. 실제 외부 업무 처리는 미확인이다.

[조회식](../../../labs/editorial-103/arrival-and-delivery/heartbeat.py)을 새 Basic 노드 두 곳에서 각각 실행했다. 다른 작업만 있을 때와 정확히 3분 경과 시 각 한 행, 고정 시각에서 1ms 더 최근이면 0행이었다. NOW() 원문은 두 문서 모두 오래돼 2건이 집계됐다. 3분을 운영 유예 시간으로 권장하지 않는다. [통합 대시보드](https://www.elastic.co/docs/reference/integrations/elastic_workflows)는 Stack 9.6+ preview, Enterprise로 한정했다. [릴리스 노트](https://www.elastic.co/docs/release-notes/kibana)의 실행 중 삭제 제한과 9.5.5에서 삭제 후 같은 ID를 썼을 때의 409를 혼동하지 않는다. [Styx 연구](https://research.tudelft.nl/en/publications/styx-transactional-stateful-functions-on-streaming-dataflows/)의 트랜잭션 보장을 이 워크플로나 외부 수신처에 옮기지 않았다.

첫 영어 자유 응답은 실행 이력이 없을 때 이력을 다시 찾으라고 했다. 예정 시각·실행 주체·수신 기록을 첫 문장으로 옮겼다. 영어 자유 답변은 세 기록을 모두 찾았다. 한국어 답변은 세 기록을 말했지만 절차가 없다고도 했다. 관리자 시험만으로 예약 성공을 확정할지 묻는 질문의 기대값은 N이다. 두 차례 모두 설명은 한영 N/N, 단답은 Y/N이었다. C26을 다시 열었다.

[출처와 해시](batch-agentops-sources.tsv) · [첫 요점 문답](batch-agentops-first.jsonl) · [절 문답](batch-agentops-reader.jsonl) · [문항과 기준](section-questions.tsv) · [개별 결정](decisions.tsv)

초안 당시 보류 사항과 아래 재심 결과를 구분한다. 첫 원고 513e2cb·8a7528a, 재심 후 6dfeb2e·7eeb3eb. 요점과 별도로 절 문항은 양쪽 언어 각 3개가 기대값에 맞았다. 재심 후 지문과 질문 해시가 같아 재사용했다. 모델 대리 시험으로 실제 초독자와 외부 실무자의 승인은 없다. C05·06·08·21·42~45는 모든 사실과 수치의 근거 및 버전별 제약·링크 전수 대조가 남았다. C12·13은 기존 제품 조합과 외부 전달까지 독립적으로 재현한 원본이 부족하다. V03~05·07~09·11은 시리즈 종료 과제, 전체 출처·반례, 공개 범위, 문체와 독자 확인을 계속한다. 발행 보류.
