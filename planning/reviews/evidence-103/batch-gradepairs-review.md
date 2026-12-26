# 검색 10 · 채점기 교체와 답변 회귀를 구별하는 근거

## 이번 개정 전 계획 · 2026-12-22 12:34:25 KST 착수

- V01 search/10-rag-evaluation.md 기준 db850b695bb7e24f549c71fcad7870eec968201b. [직전 검토](batch-raggrade-review.md), [기획 6-10](../../collections/06-search.md), [한국어](../../../src/content/docs/search/index.md)와 [영어](../../../src/content/docs/en/search/index.md) 색인, 양쪽 본문과 실험을 확인했다. main과 권리 고지는 조정자 확인 범위다.
- V02 search/10-rag-evaluation.md 독자는 사내 IT 안내 에이전트 배포 담당자다. 두 구성의 정답 수가 같아도 새 오답이 있나? 채점기를 바꾸기 전에 어떤 결과를 대조해야 하나? 실행 시간이 길면 채점 탓인가? 결정은 새 배포를 멈출지다. 07과 12는 답에 필요한 사실이 입력에 도달하는지를 추적한다. 여기서는 수동 판정을 문항별로 맞춰 정답에서 오답으로 바뀐 질문을 찾는다. 답변 전문이 없으므로 실패 원인과 향후 오류율, 모델별 처리량은 판단하지 않는다.
- V03 search/10-rag-evaluation.md 01의 검색 언어 선택에서 시작해 필요한 문서를 빠뜨리지 않았는지, 오류와 비용을 어디까지 감수하고 언제 되돌릴지 기록하는 것이 종료 과제다. 색인의 06→07→12→10 경로를 따라온 독자와 직접 들어온 독자 모두 구성별 실행 ID, 문항 ID와 두 판정, 보류 사유를 남긴다. 도구 호출 문제는 11의 추적으로 이어진다. 언어별 기존 주소를 유지한다.

## 기획 6-10의 원전 대조 · 2026-12-22

- [AI steps](https://www.elastic.co/docs/explore-analyze/workflows/steps/ai-steps) 도입의 모델 지정과 Note에서 ai.prompt의 connector-id, ai.agent의 inference-id 선택, Generative AI 커넥터의 사용 중단 예고를 확인했다. [Kibana 9.6.0](https://www.elastic.co/docs/release-notes/kibana)의 변경 내역과 구분했다. 미지정 시 다른 환경의 기본 모델은 확정하지 않는다.
- [Workflows의 Setup and permissions](https://www.elastic.co/docs/explore-analyze/workflows/authoring-techniques/troubleshooting)에서 자체 구축과 Hosted의 Enterprise 조건, [Cloud Connect](https://www.elastic.co/docs/deploy-manage/cloud-connect)에서 Hosted Enterprise의 자동 설정과 자체 구축 EIS의 Enterprise 또는 무료 체험 예외를 확인했다. [EIS](https://www.elastic.co/docs/explore-analyze/elastic-inference/eis)의 Monitor your token usage는 사용량 조회 절차다. [Hosted](https://www.elastic.co/subscriptions/cloud)와 [자체 구축](https://www.elastic.co/subscriptions) 구독표로 실제 청구액을 알 수 없다.
- [Rating Roulette, Findings of EMNLP 2025](https://aclanthology.org/2025.findings-emnlp.1361/)의 초록은 여러 과제에서 반복 판정의 변동을 다룬다. 여기서 같은 근거를 본 Sonnet 세 회차의 오답 ID 다섯 개는 일치했다. 이 표본으로 다른 구성의 변동 폭을 예측하지 않는다.

## 반론과 재심

- V06 search/10-rag-evaluation.md [실험 자료](../../../labs/search/rag-eval/)의 questions.json과 results/ech-9.6.0.json에서 문항 ID 36개 중 hand_labels.correctness의 오답 합집합을 제외했다. 두 구성의 공통 정답은 34개다. 오답은 base에서만 q17, flash에서만 q07이다. grounded_incorrect_sets와 수동 인용 판정이 일치한 수는 Sonnet·GPT·Gemini 순서로 두 구성 모두 35·34·35다. 두 번 별도 Python 프로세스로 재집계해 차이가 없었다. 새 모델 호출이나 수동 라벨의 독립 검증은 아니다. 절차 오안내와 반복 잠금에 대한 오답의 실제 피해는 미확인이다.
- V10 search/10-rag-evaluation.md 책임자는 수동 정답 35개가 같으니 교체를 허용할 수 있다고 볼 수 있다. 두 문항 모두 필수라면 어느 구성도 통과할 수 없다. q07을 제외하면 flash가, q17을 제외하면 base가 나머지를 모두 맞힌다. 실제 필수 목록을 별도로 정한다. 시니어 담당자가 경보 지연을 12초라고 해도 workflows/eval-score.yaml은 집계 시작 시각을 저장한다. scores의 00:31:28과 score_drop_rule의 00:31:40.516만으로 저장 이후 지연을 확정할 수 없다. alert.console에 맞춰 KEEP에 judge_run_id를 포함했다. README와 run.console의 6~12분은 요약값이며 실행별 시각이 없다.
- 두 언어 절 제목과 링크, 핵심 판단 1곳 및 연결 2곳을 대조했다. 이전 C26 단답에서 놓친 채점기 교체 전 대조를 요점 첫 문장으로 옮겼다. 판정 사유 전문, 독립 재실행과 실제 초독자, 외부 통지 및 최종 승인은 보류한다.
2026-12-22 12:37:29 KST 편별 대조 종료.

## 통합 재심 · 2026-12-22

[새 실험과 원본](../../../labs/editorial-103/limits-and-grades/) · [출처와 해시](batch-gradepairs-sources.tsv) · [절별 모델 대리 시험](batch-gradepairs-reader.jsonl) · [전이 시험](../../../labs/editorial-103/reader/transfer/) · [검토표](matrix.tsv)

main 8261b4a와 PR db850b6에서 문체·용어·출처·보안 문서는 같았다. PR의 54개 항목과 제3자 자료를 구분한 권리 고지를 적용했다. 두 언어의 색인과 본문에서 대표 주소와 다음 과제를 확인해 V03을 기록했다. V01·02·06·10은 위 개정 범위에 한한다. 모든 문헌·실험 설계·권리·문체·판단과 독해 확인까지 V04·05·07·08·09·11은 보류한다.

6-10에 AI 단계·구독표·Cloud Connect·EIS·채점 변동 연구와 집계 예외를 연결해 개정 C05를 확인했다. C08·12·13·21·26·42·43·44·45는 유지했다. 수동 오답 집합과 점수 시각을 확인했지만 비용 전체와 과거 답·사유 전문을 재현하지 못했다. 자체 구축 EIS의 무료 체험 예외를 Workflows 요건으로 확대하지 않았다.

문항별 점수가 하나라도 없을 때 평균으로 배포를 결정해도 될까? 합성 문서 a·b가 그대로인데 b의 실패 점수만 제거하면 값 수가 2→1, 평균은 0.5→1이다. 복원하면 다시 2와 0.5였다. run1과 run2의 단계별 편차는 0이다. 같은 입력을 쓴 fed1과 fed2에서도 일치했다. Elasticsearch 9.6.0 Trial의 avg와 value_count 동작을 확인한 것으로 과거 워크플로나 모델 성능의 증거로 쓰지 않았다.

모델 대리 시험에서 요점 절 문항은 6/6이 일치했다. 영어 자유 답변은 점수를 확인하라고만 하고 저장한 답을 다시 채점하지 않았다. 채점기 교체 전 대조를 묻는 새 상황에서 한영 모두 단답 N, 설명형 Y였다. 설명형 정답으로 단답의 실패를 상쇄하지 않아 C26을 보류했다.

Chrome에서 한영 320px·1280px 일반 진입, 표와 요점 링크 두 곳, 언어 전환, 핵심 판단 직접 진입을 확인했다. 문서 가로 넘침이 없었다. 390px에서도 요점을 읽었다. 양쪽 도식도 표시됐다. 글 안에 예측·초기화 버튼이 있는 실습은 없다. 실제 독자·외부 승인·실사이트는 미확인이다.

## 2026-12-24 · 보관 자료와 개정본 재심

36건 중 수동 판정과 GPT-5.2가 모두 30건을 수용했어도 q17을 놓치고 u02를 거절했다. 변경 절차 오류가 중대하면 전체 일치율로 채점기를 승인하지 않는다. 동일 답안·문항 ID·실제 연결 설정을 확인한다. [대조 기록](batch65-review.md)에서 V02·03·06·10의 추가 근거와 나머지 검토 범위를 구분한다. C26 P · 영어 단답과 근거형이 갈렸다.

## 2026-12-24 · 채점 입력과 모델 한도 재심

- V08 search/10-rag-evaluation.md 긴급 변경을 어디에 등록할지부터 묻고 채점 문항과 판정 방향을 연결했다. 정답과 인용 근거, 처음 채점과 재채점을 구별했다. 한영 제목과 절, 용어와 반복을 재독했다.
- V11 search/10-rag-evaluation.md q17·u02, 29+5, 36개와 각 30개, n과 m, 엄격한 미만 조건과 구성별 최신 시각, 도식 한 개를 대조했다. 한영 320·1280px 일반 및 요점 직행, 표와 언어 전환을 확인했다. 독립 웹 실습 없음. [근거와 독해 미결](batch75-review.md).

## 2026-12-26 · 기본 모델과 비용 전제 재심

- V09 search/10-rag-evaluation.md · 한영 요점의 결정·사례·첫 기록·전환 조건이 같다. 기대 Y인 전이 질문에 31b 단답·설명형이 한영 Y로 두 회차 같았다. 320·1280px 한영 화면을 확인했다. 모델 대리 독해이며 실제 독자는 미확인이다. [123회차](batch123-review.md)

## 2026-12-26 · 효과 주장과 출처 계보 재심

- V04 search/10-rag-evaluation.md · 원고 해시가 matrix와 같아 123회차 출처·기본값 표를 재사용했다. 2026-12-26 Elastic 공식 12쪽(11쪽 해시 동일)과 실험 원본 raw 9개(results/ech-9.6.0.json 단일 결과, 해시 동일)를 GET했다. 효과 주장 16개를 정의·구현과 구분했고, 2023~2026 동료 심사 7편(ACL 2025, GEM² 2025, Eval4NLP 2025, NeurIPS 2024·2023, EACL·NAACL 2024)과 반대 결과(MT-Bench 80% 일치, TREC 2024 RAG 근거 판정)를 초록으로 대조했다. 설명문·요점의 GPT-5.2 q17 누락은 인용 원문 채점에 한정되고 EN283은 측정하지 않은 길이 방향을 단정해 축소를 제안했다. 133회차에 설명문·요점의 30/36과 q17 판정에 '인용 원문을 함께 준 채점' 조건을 한영 모두 넣고, 영어의 측정하지 않은 '짧은 답 선호' 방향을 지웠다. 요점 변경 뒤 31b 단답·설명형이 기대 Y로 한영 두 회차 같았다. 문헌은 일반 웹 검색과 초록 기준이며 학술 데이터베이스와 전문을 직접 확인하지 않았다. [133회차](batch133-review.md)
