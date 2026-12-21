# 검색 10 · RAG 평가 경보를 받은 배포 담당자

## 편집 전 계획 · 2026-12-22

기준은 c964e148032cbffc42a070fefcefec95c69fb1f1의 검색 10 한영 원고와 두 색인, 검색 기획 6-10, 공통 체크리스트와 추가 검토 기준이다. 기존 글에 배포 보류와 재채점의 분기점을 보완한다.

- 독자는 사내 IT 매뉴얼로 답하는 에이전트의 배포 담당자 한 사람이다. 점수가 떨어지면 바로 되돌릴까? 36건씩 있어도 같은 질문인가? 수동 판정과 일치한 건수가 같으면 같은 오류를 놓쳤을까? 경보가 복구되면 통지도 끝났을까?
- 07에서 어떤 절을 보냈는지, 12에서 필수 사실이 어느 단계에서 빠졌는지 확인한다. 10에서는 저장한 답에 대한 판정 차이와 새 답의 회귀를 구분한다. 도구 실행 자체가 의심될 때는 11에서 요청 기록을 찾는다.
- Hosted 9.6.0의 합성 질문 36개와 수동 라벨, 채점별 탈락 ID, 단계 출력, 점수 생성 쿼리와 경보 기록을 대조한다. 먼저 동일한 답과 원문, 지시문, 실제 커넥터에서 판정이 달라지는지 확인한다. 새 구성에서만 필수 절차 오류가 재현되면 총점과 관계없이 배포를 보류한다.
- 산출물은 실행 쌍과 질문 ID, 누락·중복, 수동 정답과 인용 판정, 실행 커넥터, 변경 전후의 오류 및 조치를 남긴 대조표다. 원문이나 실행 증거가 없으면 원인 판정을 보류한다. 새 모델 호출, 운영 오탐률 추정, 청구액과 다른 배포 형태의 검증은 범위 밖이다.

## 출처와 대조 범위 · 2026-12-22

- Elastic Docs [Agent Builder 시작](https://www.elastic.co/docs/explore-analyze/ai-features/agent-builder/get-started)의 구독 전제와 Stack GA 9.3+, [Steps](https://www.elastic.co/docs/explore-analyze/workflows/steps)의 Stack GA 9.4+, [AI steps](https://www.elastic.co/docs/explore-analyze/workflows/steps/ai-steps)의 모델 지정 설명과 ai.prompt, ai.agent 매개변수 표를 확인했다. 신규 ai.agent는 inference-id를 권장하며 connector-id와 함께 쓸 수 없다. 실험에서 잘못 지정한 ai.prompt의 동작은 해당 배포 관측으로 한정했다.
- [자체 구축](https://www.elastic.co/subscriptions)과 [Hosted](https://www.elastic.co/subscriptions/cloud)의 Elasticsearch 및 Machine Learning / AI 항목, [Agent Builder 연동 사전 요건](https://www.elastic.co/docs/explore-analyze/ai-features/agent-builder/agents-and-workflows), [Cloud Connect의 EIS 요건](https://www.elastic.co/docs/deploy-manage/cloud-connect), [EIS 사용량 확인](https://www.elastic.co/docs/explore-analyze/elastic-inference/eis)을 대조했다. Enterprise 구독과 사용량 청구는 별개다.
- [실험](https://github.com/Munsik/engineering-notes/tree/89735c400ca5f95de6626bb5f440d62c6199f261/labs/search/rag-eval)의 README, questions.json, build.py의 SCORE_SCRIPT, run.console 3·4단계, alert.console, results.console과 workflows의 저장·재채점·집계·예약 단계를 대조했다. [보관 기록](https://github.com/Munsik/engineering-notes/blob/89735c400ca5f95de6626bb5f440d62c6199f261/labs/search/rag-eval/results/ech-9.6.0.json)은 Hosted 9.6.0, 12월 14~15일 UTC다. labs/replay의 검색 06~08 로컬 실험 수치는 사용하지 않았다.
- grounded_incorrect_sets와 hand_labels의 한쪽에만 있는 ID 수를 36에서 뺐다. 모델 순서는 Sonnet 5, GPT-5.2, Gemini 3.0 Flash다. base 정답 일치 30·29·30, 인용 일치 35·34·35, flash 정답 34·35·34, 인용 35·34·35다. 기준 답만 본 Sonnet의 33·34·33·32는 집계이고 개별 판정 전체가 없다. 토큰 평균 합은 2,535.1 / 20,899로 약 12.1%다. 단계 집계 차이는 148 + 36 - 146 = 38건이며 원인은 미확인이다.

## 반증과 재검토 · 2026-12-22

- 시니어 실무자라면 두 채점기가 35건씩 일치해도 동일한 결함을 놓쳤는지 물을 수 있다. Sonnet은 q17을 통과시켰고 Gemini는 근거가 충분한 q27을 탈락시켰다. 두 도입에서 먼저 예측을 묻고 첫 표에서 오류 방향을 갈랐다. q17의 답변 전문은 남지 않아 직접 인용을 요지로 바꿨다. 규칙 검사는 found가 false이고 인용이 비면 본문과 모순돼도 통과한다. 이 반례는 코드 판독이다.
- 책임자라면 근거 점수 하락을 검색 단위 탓으로 돌려도 되는지, 복구가 확인되면 배포해도 되는지 물을 수 있다. 재정렬을 양쪽에서 끈 경우도 문서 구성의 통과 수가 7·7·3건 적지만 doc 수동 라벨은 없다. base 점수를 다시 썼을 때 경보가 복구됐고 통지 동작은 없었다. 양쪽 결론에서 새 구성에만 재현된 필수 절차 오류는 총점과 무관하게 배포를 멈추도록 했다.
- 재현 과정에서 예전 jg-base-s1과 jg-doc-s1을 새 콘솔이 생성하지 않는 점을 확인했다. 본문에 gd-base-gpt와 gd-doc-gpt 대체 절차를 안내했다. eval-score는 판정 실행 ID만 걸러 원본 실행과 채점 기준, 중복을 따로 확인해야 한다. 현재 예약 파일의 하위 단계 기본 요청만으로 과거 수동 실행 모델은 확정할 수 없다.
- 남은 범위는 실제 재실행, 청구서, 외부 통지, 운영 오류율과 수동 라벨의 독립 재현이다. 두 언어에 같은 분모, 누락 시 보류, 중대한 오류 시 중단 조건을 대조했다. 검색 평가 글이므로 보안 전용 실습은 해당하지 않는다. 공개본 권리·최종 빌드·화면·독해 검사와 발행 판정은 이 원고 검토에 포함하지 않았다.

## 독립 재검토 · 2026-12-22

- V01 search/10-rag-evaluation.md 열린 Draft c964e14와 main 8261b4a, 다른 두 PR의 변경 경로, 한영 색인과 본문을 확인했다. [판본 대조](project-v1.md)와 같이 두 판본의 출처·한영 문체·용어·보안 기준이 일치한다. main 49개에 PR의 추가 5개를 적용했다. [LICENSE](../../../LICENSE)의 본문 CC BY 4.0, 별도 코드 MIT, 제3자 자료 예외를 대조했다. 공개 시 권리 재확인이 남는다. 두 기술 글에 보안 전용 실습은 없다.

- V02 search/10-rag-evaluation.md 07과 12의 입력 근거 유실 여부에서 한 걸음 더 나아가 저장한 답과 재생성한 답을 분리한다. 앞의 네 질문을 기존 10에서 다룬다. 실행 ID별 오류표가 산출물이고 도구 호출 추적은 11로 넘긴다.
- V06 search/10-rag-evaluation.md 긴급 변경의 올바른 시스템 안내가 필수라면 같은 일치 35/36이어도 q17 미탐과 q27 오탐의 비용이 다르다. 점수가 회복돼도 필수 절차 오류가 새 구성에만 재현되면 배포를 멈춘다. [집계 시험](../../../labs/editorial-103/approval-and-grades/grades.py)의 미일치 ID는 m=0, 근거 점수 null이었다. 누락은 정상 판정이나 실제 사용자 피해로 세지 않는다.
- V10 search/10-rag-evaluation.md 담당자의 즉시 롤백 요구와 채점 편향 가능성을 대조했다. 검색 단위만 바뀌었다는 가정은 재정렬도 바뀐 base와 doc 사이에서 성립하지 않는다. 정확도가 0.9이면 근거 점수 0.8과 결측 모두 기존 필터에 잡히지 않는다. 결측 조건을 더했을 때만 결측 행이 반환됐다. 실제 통지와 배포 후 업무 결과는 알 수 없다.

[Rating Roulette, EMNLP Findings 2025](https://aclanthology.org/2025.findings-emnlp.1361/)의 채점 변동성은 재채점이 필요한 이유다. 이 실험의 변동 폭을 그 연구에서 가져오지 않았다. 인용 원문을 본 동일 답 세 회의 통과 수가 모두 31인 사례와 기준 답으로 네 번 채점한 33·34·33·32를 구별했다. [Kibana 릴리스 노트](https://www.elastic.co/docs/release-notes/kibana)의 9.6.0 기능별 변경을 확인했다. Agent Builder 전체의 지원 단계로 모든 커넥터의 상태를 판단하지 않는다.

C47을 확인했다. 자유 답변은 모두 수동 판정과 대조했으나 영어에서는 서비스 품질 하락을 보류한다는 답이 불분명했다. 채점기 교체 전 고정 답과 사람 판정을 대조할지 묻자 설명은 양쪽 Y, 단답은 양쪽 N으로 C26을 다시 열었다.

[원전과 해시](batch-raggrade-sources.tsv) · [절별 모델 응답](batch-raggrade-reader.jsonl) · [문항과 기대값](section-questions.tsv) · [요점 독해](../../../labs/editorial-103/reader/transfer/) · [결정 이력](decisions.tsv)

[새 실험](../../../labs/editorial-103/approval-and-grades/README.ko.md)은 각 비교를 별도 Basic 노드 두 개에서 실행했다. 두 실행 사이 기대 ID와 집계 차이는 0이었다. [기존 자료 재집계](../../../labs/editorial-103/approval-and-grades/historical.py)와 별개다. [WHERE](https://www.elastic.co/docs/reference/query-languages/esql/commands/where)의 결측 처리와 대조했다. 절별 질문은 한영 각 세 문항의 기대값과 모두 일치했다. 원고는 한국어 7e4397a와 영어 4caa21c다. 독해 결과는 모델 대리 시험이다. 실제 초독자와 외부 실무자의 승인 기록은 없다.

C05·08·21·42~45는 기획 원전과 모든 사실·수치, 발행 시점 상태와 링크 의미 대조가 남았다. C12·13은 당시 실행 전체를 독립 재현할 기록이 부족하다. 보완 기준 V03~05·07~09·11은 시리즈 종료 과제, 전체 문헌과 실험 조건, 공개 범위·문체, 동선과 독해 확인이 남았다. 발행 보류.

## 합본 화면과 미결

한영 각 320px와 1280px에서 일반 진입, 도입·결과 링크 두 곳, 언어 전환, 표 마지막 셀까지 확인했다. 핵심 판단으로 바로 들어가 도식 렌더 뒤에도 해당 절이 화면에 남는지 검사했다. 각 화면에서 표 8개와 도식 1개의 표시를 확인했고 문서 너비 초과는 0px였다. 본문에 별도 실행형 실습 화면은 없다. 링크된 실험의 실제 외부 환경 실행, 실사이트와 실제 독자 확인은 이 검사에 포함하지 않았다.
