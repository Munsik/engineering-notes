# RAG와 agent 답 품질 평가 실험

[10. RAG와 agent 답 품질 평가](https://munsik.github.io/engineering-notes/search/10-rag-evaluation/)에 쓴 실험입니다. 같은 질문 36개를 검색 구성과 모델을 바꿔 가며 Agent Builder agent에게 묻고, 결정론적 검사와 LLM judge 두 가지로 채점합니다. judge를 반복하고 모델을 바꾸고 직접 붙인 라벨과 대조해 judge를 얼마나 믿을 수 있는지 봅니다. 마지막으로 점수를 index에 쌓고 점수가 떨어지면 alert가 뜨는지 확인합니다.

## 파일

| 파일 | 내용 |
| --- | --- |
| `questions.json` | 답이 매뉴얼에 있는 질문 30개(`q01`에서 `q30`)와 없는 질문 6개(`u01`에서 `u06`). 질문마다 기준 답(`reference`), 근거 절(`relevant`), 답에 꼭 들어가야 할 표현(`must`, `\|`는 또는) |
| `build.py` | `../retrieval-layer/corpus.json`과 `questions.json`으로 `setup.console`과 `workflows.console`을 만듭니다 |
| `setup.console` | space `notes-96`, 절 단위와 문서 단위 index, 결정론적 검사 ingest pipeline, 결과 index 4개, ES\|QL tool 3개, agent 3개 |
| `workflows/rag-eval.yaml` | 질문을 agent(`ai.agent`)에게 묻고 기준 답 judge(`ai.prompt`)로 채점해 `notes-96-eval-results`에 저장 |
| `workflows/rejudge.yaml` | 저장한 답을 다른 judge 모델이나 같은 모델로 다시 채점 |
| `workflows/rejudge-grounded.yaml` | 답이 인용한 매뉴얼 절을 같이 넘겨 근거 없는 문장을 찾는 채점 |
| `workflows/eval-score.yaml` | 실행 하나를 correctness, citation_check, attribution 세 숫자로 요약해 `notes-96-eval-scores`에 저장 |
| `workflows/eval-nightly.yaml` | 위 세 workflow를 `workflow.execute`로 이어 하루 한 번 돌리는 묶음(저장할 때 꺼 둠) |
| `workflows.console` | workflow 다섯 개를 검증하고 저장하는 요청 |
| `run.console` | 네 가지 구성 실행, 재채점, grounded 채점, 점수 문서 |
| `results.console` | 결과를 보는 ES\|QL |
| `alert.console` | 점수 하락 rule과 alert, recovery 확인 |
| `cleanup.console` | 만든 객체 전부 삭제 |
| `results/ech-9.6.0.json` | 실측 결과와 환경 |

## 환경

- Elastic Cloud Hosted 9.6.0, `analysis-nori` 설치. 모델은 모두 배포에 미리 설정된 Elastic Inference Service(EIS) endpoint를 썼고 connector나 API key는 만들지 않았습니다.
- agent 답: `.anthropic-claude-4.5-haiku-chat_completion`, 모델 교체 비교: `.google-gemini-3.1-flash-lite-chat_completion`
- judge: 배포의 기본 AI connector인 Claude Sonnet 5(`.anthropic-claude-5-sonnet-chat_completion`), 그리고 미리 설정된 connector `OpenAI-GPT-5-2`(GPT-5.2), `Google-Gemini-3-0-Flash`(Gemini 3.0 Flash)
- [AI 단계의 모델 지정 방식](https://www.elastic.co/docs/explore-analyze/workflows/steps/ai-steps)을 확인하세요. `ai.prompt`의 모델은 단계 최상위 `connector-id`로 지정합니다. `ai.agent`는 `inference-id`도 받습니다. 이 실험에서 `ai.prompt`에 `inference-id`만 넣은 실행은 기본 커넥터를 사용했습니다. 이때의 동작을 다른 배포의 기본값으로 가정하지 마세요.
- 검색: `.jina-embeddings-v5-text-small`, `.jina-reranker-v3`
- 실험은 새 space `notes-96`에서 했습니다. Agent Builder trace 설정이 space별이라, 기본값에서 trace가 어떻게 남는지 같이 보기 위해서입니다.

## 실행

1. `python3 build.py`로 console 파일을 만듭니다(저장소에 만든 파일도 있습니다).
2. Kibana Dev Tools에 `setup.console`, `workflows.console`, `run.console`을 차례로 불러와 요청을 하나씩 보냅니다. workflow 실행은 비동기라 `run.console` 마지막 query로 끝났는지 보고 다음 단계로 넘어갑니다. 질문 36개 한 번에 6분에서 12분 걸렸습니다. `eval-nightly.yaml` 묶음(답, grounded 채점, 점수)은 8분 13초였습니다.
3. `results.console`로 결과를 보고, `alert.console`로 점수 하락 alert를 확인합니다.
4. `cleanup.console`로 지웁니다. 9.6.0에서 비활성 workflow는 수동 실행도 거부됩니다(`Workflow is disabled. Enable it to run it.`). `eval-nightly.yaml`을 손으로 시험하려면 scheduled trigger를 뺀 복사본을 만들어 돌립니다.

## 이전 결과를 재검산할 때

[보관한 집계](results/ech-9.6.0.json)에는 답변 전문과 모든 회차의 문항별 판정이 없습니다. `notable_answers`의 q17 설명은 `judge_vs_hand_labels`의 기록과 충돌합니다. q17을 모든 채점기가 통과시켰다고 해석하지 마세요. 원문을 함께 제공한 실험에서는 `grounded_incorrect_sets`의 문항 ID로 판정을 확인할 수 있습니다.

기존 재채점 파일은 요청한 커넥터를 `judge_model`로 기록했습니다. 지금은 요청을 `requested_connector_id`에, 단계 출력의 `metadata.usage.connectorId`를 `judge_model`에 따로 기록합니다. 새 인덱스에서 실행하세요. 이전 문서의 값을 새 필드와 같은 의미로 합치지 마세요. 실행 기록이 비어 있으면 모델 비교에서 제외하고 단계 출력을 확인하세요. 커넥터 식별자만으로 제공자의 모델 세부 버전까지 확정할 수는 없습니다.

저장소 루트에서 `python3 -B labs/editorial-103/provenance/records.py`를 실행하면 합성 입력과 생성한 콘솔 요청을 대조하고 두 수동 라벨에 대한 일치 건수를 다시 계산합니다. 이 검사는 외부 모델을 호출하지 않습니다.
