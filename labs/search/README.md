# 검색 Labs

[검색](https://munsik.github.io/engineering-notes/search/) 컬렉션의 실험 자료입니다.

| 경로 | 내용 | 설명 페이지 |
| --- | --- | --- |
| [`query-languages/`](query-languages/) | 같은 조건을 Query DSL(`bool`, `kql`, `query_string`), ES\|QL(`WHERE`, `KQL()`, `QSTR()`), SQL로 쓰고 건수 비교, SQL translate, EQL sequence | [01. Query language 고르기](https://munsik.github.io/engineering-notes/search/01-query-languages/) |
| [`query-dsl/`](query-dsl/) | `must` 대 `filter`와 query cache, `now` 대 `now/m`, request cache, `track_total_hits`, `minimum_should_match`, 숫자 ID `long` 대 `keyword`, dynamic 기본 대 명시 mapping 대 logs data stream | [02. Query DSL](https://munsik.github.io/engineering-notes/search/02-query-dsl/) |
| [`esql/`](esql/) | `LIKE` 대 `MATCH` 대 `MATCH_PHRASE`, pushdown과 profile operator, `KEEP`, `CASE` 대 집계별 `WHERE`, DSL 대 ES\|QL 집계, text 필드 차이, `DISSECT` 대 `GROK`, 9.5 runtime search(preview) 동작 | [03. ES\|QL](https://munsik.github.io/engineering-notes/search/03-esql/) |
| [`korean-analysis/`](korean-analysis/) | standard와 Nori 분석 비교, 기본 stoptags와 `XPN`, `decompound_mode`별 크기와 검색 결과, 색인과 검색 mode 조합, 사용자 사전 변경과 `_update_by_query`, `nori_number`, 복합명사 검색을 좁히는 `operator` | [04. 한국어 분석기](https://munsik.github.io/engineering-notes/search/04-korean-analysis/) |
| [`console/`](console/) | 01에서 05 본문의 Dev Tools 요청을 글 순서대로 모은 `.console` 파일. Kibana Dev Tools에 붙여 넣어 위에서부터 실행합니다. 각 파일 끝에 정리용 `DELETE`가 있습니다. `03-esql-runtime-search-96.console`은 9.6 runtime search 확인용으로, 문서 한 건짜리 index를 직접 만듭니다. `03-esql-runtime-search-200k-96.console`은 20만 건 index를 만들어 03 본문의 runtime search 표를 다시 잽니다 | 01에서 05 |
| [`synonyms/`](synonyms/) | `decompound_mode`별 synonym 적용, 재색인 없는 반영, `lenient: false`의 RED, `lenient: true`의 조용한 누락, 검증 index 절차, 여러 set과 `refresh=false`, index-time 거부, rule 추가 직후 request cache와 explain | [05. Synonyms API](https://munsik.github.io/engineering-notes/search/05-synonyms/) |
| [`retrieval-layer/`](retrieval-layer/) | 가상의 사내 IT 운영 매뉴얼 18개 문서(65개 절)와 질의 36개, chunking 6종, Jina 모델과 차원 4종, lexical, semantic, rrf, linear, reranker 3종 비교 | [06. RAG 검색 계층 구성](https://munsik.github.io/engineering-notes/search/06-retrieval-layer/) |
| [`context-assembly/`](context-assembly/) | 넘기는 단위(1등, 상위 3, 상위 10, 문서 전체)별 LLM 답, DLS API key 두 개로 같은 질문, Agent Builder index search tool을 관리자와 DLS key로 호출 | [07. LLM context 조립](https://munsik.github.io/engineering-notes/search/07-context-assembly/) |
| [`model-dependency/`](model-dependency/) | `dot_product` unit length 허용 범위, 기본 endpoint, 같은 차원과 다른 차원으로 `inference_id` 변경, reindex와 alias 전환, 모델이 다른 두 index 동시 검색 | [08. 모델 의존성과 교체](https://munsik.github.io/engineering-notes/search/08-model-dependency/) |
| [`agents-in-production/`](agents-in-production/) | heartbeat workflow와 key 무효화, concurrency `queue` 실험 workflow, 정의 내보내기와 같은 id 재생성 결과 | [09. Agent와 Workflow 운영](https://munsik.github.io/engineering-notes/search/09-agents-in-production/) |
| [`rag-eval/`](rag-eval/) | 질문 36개를 검색 구성 네 가지로 Agent Builder agent에 묻고 결정론적 검사와 LLM judge(Claude Sonnet 5, GPT-5.2, Gemini 3.0 Flash)로 채점, 직접 붙인 라벨과 대조, 점수 index와 하락 alert | [10. RAG와 agent 답 품질 평가](https://munsik.github.io/engineering-notes/search/10-rag-evaluation/) |
| [`agent-traces/`](agent-traces/) | Agent Builder trace의 span 구성, 일부러 실패시킨 agent 실행, 공식 ES\|QL 알림 예제 시험, 대화별 토큰 rule | [11. Agent trace 관측과 알림](https://munsik.github.io/engineering-notes/search/11-agent-traces/) |
| [`context-metrics/`](context-metrics/) | 9.6.0 실측 2회, 06·10의 질문 72개로 검색 지표와 근거 누락 확인, [Dev Tools 예제](console/12-context-metrics.console) | [12. 검색 지표와 context 평가](https://munsik.github.io/engineering-notes/search/12-context-metrics/) |

## 환경

12편은 별도 환경입니다. [검색 지표 실습](context-metrics/)에서는 Elasticsearch 9.6.0 단일 노드의 Trial 라이선스로 RRF를 실행했습니다. 저장한 순위로 다시 채점할 때는 Node.js만 있으면 됩니다.

### 초기 검색 실험 환경

- 로컬 Elasticsearch 9.5.7 단일 노드(vCPU 1, heap 1GB), basic 라이선스, 보안 끔, `analysis-nori` 플러그인 설치. `ES` 환경변수로 주소를 바꿉니다.
- Python 3와 `requests`. 공통 도우미는 [`common.py`](common.py), 한국어 상품 카탈로그 생성기는 [`catalog.py`](catalog.py)(브랜드는 모두 지어낸 이름), 로그 생성기는 [`../_datagen/loggen.py`](../_datagen/loggen.py)입니다.
- 시험 디스크가 크고 남은 공간이 적어 merge가 멈췄기 때문에 `indices.merge.disk.watermark.high`를 `99%`로 올리고 실행했습니다(운영 권장 아님). 기본 `max_headroom`이 100GB라 큰 디스크에서 남은 공간이 100GB보다 적으면 force merge가 시작되지 않습니다.

## console 파일

- `01`, `02`, `03`은 `lab-logs`(명시 mapping, `message`는 `match_only_text`)와 `lab-map-dynamic`(mapping 없이 적재)이 있어야 합니다. `query-dsl/run.py --load`로 만들거나, 같은 필드 구조의 로그를 최근 3시간 시각으로 넣습니다. 시간 범위가 `NOW()` 기준인 요청은 데이터가 그 안에 있어야 결과가 나옵니다.
- `04`, `05`는 `analysis-nori` 플러그인만 있으면 필요한 index를 직접 만듭니다.
- 2026-11-29에 ECH 9.5.5(`analysis-nori` 설치)에서 Kibana console proxy로 다섯 파일의 요청을 모두 실행해 200을 확인했습니다. 이때 `lab-logs`는 3만 건, `lab-map-dynamic`은 5천 건으로 넣었습니다.
- `03-esql-runtime-search-96.console`은 2026-12-14에 ECH 9.6.0 Kibana Dev Tools에서 처음부터 끝까지 그대로 실행했습니다. 일부러 오류를 확인하는 요청 4건은 400이고, 나머지 결과도 각 요청 위 주석과 같았습니다. `MATCH`, `MATCH_PHRASE`는 `WHERE`와 `STATS`에서만 쓸 수 있어서, 결과를 `EVAL`로 true/false 열로 만들지 않고 건수로 봅니다.
- `03-esql-runtime-search-200k-96.console`도 2026-12-14에 ECH 9.6.0 Kibana Dev Tools에서 실행했습니다. 문서 64건을 넣고 `_reindex`로 5배씩 다섯 번 늘려 20만 건(`service.name` 값마다 25,000건)을 만듭니다. 건수와 took는 각 요청 위 주석에 적었고, 끝의 `DELETE`로 index를 지웠습니다.

## 06에서 09 실행

06에서 09는 ECH 9.5.5(`analysis-nori` 설치, EIS 사용 가능)에서 Kibana에 로그인한 브라우저의 개발자 도구 콘솔로 실행했습니다. EIS 모델을 쓰므로 로컬 basic 환경에서는 돌지 않습니다.

1. `retrieval-layer/` 폴더에서 `python3 corpus.py --json`으로 `corpus.json`을 만듭니다(저장소에 만든 파일도 있습니다).
2. 콘솔에 [`retrieval-layer/run_in_kibana.js`](retrieval-layer/run_in_kibana.js)를 붙여 넣고 `RL.CORPUS`에 JSON을 넣은 뒤 `RL.expA()`, `RL.expC()`, `RL.expD()`, `RL.expE()` 순서로 실행합니다.
3. 07, 08, 09는 각 폴더의 `run_in_kibana.js`를 같은 방식으로 실행합니다. 07과 09는 만료 1일 API key를 만들고 `cleanup()`에서 지웁니다.

## 10, 11 실행

10과 11은 ECH 9.6.0(`analysis-nori` 설치, EIS 사용 가능)의 Kibana Dev Tools에서 `.console` 파일을 불러와 요청을 하나씩 보내 실행했습니다. API key는 만들지 않았고, 모델은 배포에 미리 설정된 EIS endpoint와 connector만 썼습니다. 순서와 파일은 [`rag-eval/README.md`](rag-eval/README.md), [`agent-traces/README.md`](agent-traces/README.md)에 있습니다.

## 실행 순서

```bash
cd query-dsl && python3 run.py --load        # lab-logs 100만 건(최근 약 3시간 시각)
python3 run.py --exp A   # ... H까지. F가 lab-map-dynamic 등을 만듦
cd ../esql && python3 run.py --exp A          # ... H. query-dsl의 index를 씀
cd ../query-languages && python3 run.py
cd ../korean-analysis && python3 run.py --exp A   # ... H. G는 C의 index를 씀
cd ../synonyms && python3 run.py --exp A          # ... H
```

- 결과는 각 폴더의 `results/*.json`입니다. `esql`, `korean-analysis`, `synonyms`의 `exp_h`(2026-11-29 보완)는 같은 절차를 ECH 9.5.5에서 Kibana console proxy로 실행한 결과이고, 파일 안 `_env`에 환경을 적었습니다. 시간 측정은 실험마다 두 번 반복했고(`_round1`, `_round2`), 글에는 두 번의 중앙값을 적었습니다.
- `query-dsl` 실험 B는 시각이 실행 시점 기준이라 `--load` 후 3시간 안에 돌려야 범위 안에 문서가 있습니다.
