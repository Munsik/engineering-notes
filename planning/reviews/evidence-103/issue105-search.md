# 검색 12편의 한영 판단과 보관 자료 대조

검토 기준은 `b36daab`의 `src/content/docs/search/`와 `src/content/docs/en/search/`다. 아래 파일명은 두 경로에 공통이다. 실험 경로는 저장소 루트에서 시작한다. 12쌍 모두 각 글의 한영 외부 링크 대상 집합이 일치했다. 아래는 저장된 응답과 요약, 한영 표와 본문을 대조한 범위다. 제품 실행, 재생, 모델 호출, 새 문서·구독 확인과 실제 독자 시험은 하지 않았다. 요약만 보관된 경우 그 안의 집계 간 일관성까지 확인했다.

### 01 · `01-query-languages.md`

- `labs/search/query-languages/results/result.json`의 DSL 3개, ES|QL 3개, SQL 1개 표현은 모두 677건이다. EQL의 시퀀스 3개는 별도다. `labs/replay/results/language1.json`과 `language2.json`의 14목록은 각 677개가 고유하고 첫 순번 689와 끝 순번 998609까지 같았다. 본문의 상태별 455 + 222 = 677이다. 저장된 순번만으로는 상태 분포, 부분 응답 여부, 반환 순위를 복구할 수 없다.
- `labs/editorial-103/identity-and-restart/run1.json`과 `run2.json`에서 두 응답 모두 부분 응답이 아니다. `logs-24`의 b가 `logs-23`의 b로 바뀌어도 ID만 보면 a·b 두 건이다. `labs/editorial-103/search-scope/`와 `scope-recheck/`의 두 회차에서는 태그를 펼치면 각각 a·b, a·b·b가 된다. 한영 모두 원본 대상과 대상별 조치 횟수를 비교하며 사용자 지정 라우팅에서는 고유 이벤트 키를 요구한다. 677행을 바꿔 만든 ‘사본’은 목록 복사본이다.

### 02 · `02-query-dsl.md`

- `labs/search/query-dsl/results/exp_d.json`에서 결제 필터와 선택 조건은 125,063건, 최소 일치 수 1과 필터 안 별도 bool은 각각 8,652건이다. `labs/search/query-dsl/confirm154/captures/*/http.jsonl.gz` 네 묶음에서 `bool.added`는 a·b·c·e·g, `bool.required`는 a·b·e다. 한영 모두 필수 후보와 가점 대상을 나눈다. 이 두 자료는 입력 규모가 다르다.
- 같은 결과 폴더의 `exp_a.json`에서 84/(84+48) = 63.6%다. 추가 시험의 74/(74+50) = 59.7%도 분모가 캐시 조회 횟수다. `exp_f.json`의 128,385,022·103,213,820·59,936,665바이트는 십진 MB로 각각 128·103·60이다. 앞의 두 크기 차이를 둘째 크기로 나누면 24.4%다. `exp_e.json`의 300회 일반 조회 중앙값 0ms와 프로파일의 µs 단위는 분리했다. 원자료에 없는 개별 지연 표본이나 머신 간 속도 우열은 판정하지 않았다. ‘샤드 복사본’은 primary도 포함할 수 있다.

### 03 · `03-esql.md`

- `labs/repeat-96/README.md`에 적힌 네 실행 순서로 `labs/repeat-96/ech-runtime.json`의 첫 분포 응답 다음 28건을 나눴다. 본문 행 순서로 중앙값은 9·496.5·397·735·531.5·1,822·153ms다. 두 번째 조건은 네 번 모두 0건이고 네 번째와 일곱 번째는 모두 25,000건이다. 같은 문서인지 이 집계로는 알 수 없다.
- `labs/search/esql/confirm154/captures/*/http.jsonl.gz`의 560건 중 ES|QL 380건은 HTTP 200이 368건, 400이 12건이다. 성공 응답의 `is_partial=false`는 86 + 86 + 98 + 98건이다. 네 묶음 모두 조건 교체 시 B·C가 A·C로 바뀌었다. `labs/editorial-103/esql-limits/run1.json`과 `run2.json`에서 제한을 집계 뒤와 앞에 두면 각각 10,003건과 5건을 센다. 양쪽 다 한 행이어서 반환 행만으로는 성능 개선을 판단할 수 없다. ECH 9.5.5의 0건 원인은 후속 버전 결과로 확정하지 않는다.


### 04 · `04-korean-analysis.md`

- `labs/search/korean-analysis/results/exp_c.json`과 `exp_g.json`에서 ‘휴대폰’과 ‘폰’, ‘휴대폰케이스’의 조건을 구별했다. 7,173 + 7,131 = 14,304건이다. `mixed`로 넣고 검색만 `discard`에서 `none`으로 바꾸면 ‘폰’은 14,304건 그대로이고 ‘휴대폰케이스’의 구문 일치는 7,131건에서 0건으로 바뀐다. `description` 역색인 증가율은 (2,635,837 − 2,118,536)/2,118,536으로 약 24%다.
- `labs/replay/results/nori1.json`과 `nori2.json`의 `mixed` 제목 역색인은 1,080,039·1,079,628바이트다. 전체 저장 공간과 구별한다. `labs/editorial-103/stored-terms/run1.json`과 `run2.json`의 기존·신규 인덱스에서 분리 검색과 단어 전체 검색은 차례로 a·없음, 없음·a다. 양쪽 모두 새 인덱스에서 필수 구문별 ID를 확인한 뒤 별칭을 전환한다. ‘비급여’, ‘비정상’, ‘가곡역’, ‘도시교통’과 띄어쓰기를 포함한 입력은 분석 대상이므로 보존한다.

### 05 · `05-synonyms.md`

- `labs/search/synonyms/results/exp_a.json`에서 `mixed`의 ‘노트북’ 결과에는 ‘랩탑’이 없고, `exp_e.json`의 후보 네 개 중 두 개가 유효하다. `labs/editorial-103/keep-matches/run1.json`과 `run2.json`의 `titles` 검색에서 `notebook`과 `portable`이 a를 찾은 여부는 순서대로 (예, 아니요), (아니요, 예), (예, 예), (예, 아니요), (예, 예)다. 한영 모두 기존 검색어 누락 시 중단하고, 복원과 새 규칙 추가를 구분한다.
- `labs/replay/results/syn1.json`과 `syn2.json`에서 규칙 20개의 PUT 시간 합에 마지막 갱신을 더하면 486.400 + 14.171 = 500.571ms, 448.752 + 6.057 = 454.809ms다. 매번 갱신한 582.975·536.212ms와 같은 단위다. 사용자 지연과 운영 절감률은 알 수 없다. ‘색인을 닫았다가 다시 열기’의 목적어는 index이고 ‘색인 시점’은 indexing 작업을 가리킨다. `겔럭시 => 갤럭시`는 오타 교정용 입력이므로 양쪽을 통일하지 않는다.


### 06 · `06-retrieval-layer.md`

- `labs/search/retrieval-layer/results/ech-9.5.5.json`의 `C_models`에서 142,350과 50,960바이트를 각각 65로 나누면 벡터당 2,190·784바이트다. `E_rerank`의 v3 창 확대 전후 19번째 값의 차이는 서버 225 − 151 = 74ms, 왕복 288 − 208 = 80ms다. 개별 요청의 차이나 한 창만 바꾼 효과는 확인할 수 없다.
- 한영 본문의 ‘모든 정답’은 첫 정답과 복수의 정답 전체를 구별해야 한다. `labs/search/retrieval-layer/run_in_kibana.js`의 첫 일치 순위 계산을 적용하면 RRF 36문항 중 30개가 1위이고 MRR이 0.917이므로 나머지 6개의 첫 정답도 모두 2위다. 하나라도 3위 이하면 최대 (30 + 5/2 + 1/3)/36 = 0.9120…이다. `labs/search/retrieval-layer/corpus.json`의 ‘PageRota 교대’처럼 정답 절이 여러 개인 문항에서 **모든 절**이 3위 안에 있었는지, 어떤 문항이 개선됐는지는 이 요약으로 알 수 없다.
- 별도 로컬 자료 `labs/replay/results/rank1.json`과 `rank2.json`에서 정답 없는 8개를 빼면 36개다. EmbeddingGemma의 상위 세 자리 적중은 두 회차 모두 32 − 2 + 4 = 34개다. 13·34번이 빠지고 17~20번이 새로 들어왔다. 정답을 전부 포함한 문항은 31개다. 한영 모두 후보에 필요한 절이 있을 때 창을 시험하고 최종 표시 여부를 확인한다.

### 07 · `07-context-assembly.md`

- `labs/search/context-assembly/results/ech-9.5.5.json`의 `unit_experiment.rows` 8문항에서 1절·3절·10절·문서 전체 순으로 길이 중앙값은 150·493·1,807·533.5자이고 문구 적중은 6·7·8·8건이다. 보이는 절 수는 관리자 65, all 35, dev 49다. 역할 차이를 응답 품질 차이와 구별한다.
- `labs/replay/results/answer1.json`과 `answer2.json`은 각 32건이고 입력 토큰 중앙값은 147.5·309·925·353이다. 두 회차 모두 각 조건에서 6/8이 적중했다. 상위 10절의 시간 중앙값은 1,279.10·525.35ms다. `labs/controlled/results/context1.json`과 `context2.json`에서 정답 있는 7문항의 ID 일치는 1절에서 5건, 10절에서 6건이다. 출처를 제거한 8문항은 모두 ‘근거 없음’이었다. 한영 모두 예외 문장이 실제 최종 입력에 포함됐는지 먼저 대조한다. 인용 ID만으로는 이를 확인할 수 없다.

### 08 · `08-model-dependency.md`

- `labs/search/model-dependency/results/ech-9.5.5.json`의 `update_inference_id`와 `alias_switch`에서 36문항 중 절 1위는 같은 모델로 32개, query 쪽만 바꾸면 0개, 새 인덱스에서는 31개다. 가운데 조건의 문서 1위는 2개다. 두 인덱스 동시 검색에서는 같은 `vpn-win#3`이 0.706과 0.699로 두 번 나온다.
- `labs/replay/results/rank1.json`과 `rank2.json`의 모델 준비 시간 3,507.4·2,052.8ms와 4,467.2·1,560.6ms를 초로 바꾸면 3.51·2.05초와 4.47·1.56초다. 두 회차 모두 상위 세 자리 적중이 36/36에서 32/36으로 줄고 필수 긴급 패치 절은 1위에서 5위로 밀렸다. 양쪽 모두 전환 보류를 권한다. 복귀 응답에 65건이 있어도 복귀한 순위까지 확인되지는 않는다.


### 09 · `09-agents-in-production.md`

- `labs/search/agents-in-production/results/ech-9.5.5.json`의 `stale_api_key.runs`는 상태가 있는 다섯 실행 중 두 번 실패했다. 중간 설정 변경은 실행에서 뺀다. `concurrency_queue`의 최초 상태는 대기 1, 대기열 2, 건너뜀 1이다. 앞 실행 종료에서 다음 실행 시작까지 각각 3초이고 셋째 종료 시각은 없다.
- `labs/ops-checks/results/token-on.json`의 여덟 실행에서 관리자 대조군과 허용 대상은 각각 두 번 완료해 문서가 한 건씩 늘었다. 금지 대상과 계정 비활성화 뒤의 두 실행씩은 모두 증가분이 0이다. 양쪽 모두 예정 시각·실행 주체·수신 결과를 대조하며 대기 중이거나 수신 여부가 불명확하면 재전송을 보류한다. 수동 실행으로 예약 전달을 입증할 수 없다.

### 10 · `10-rag-evaluation.md`

- `labs/search/rag-eval/results/ech-9.6.0.json`에서 `hand_labels`와 `grounded_incorrect_sets`의 서로 다른 ID 수를 36에서 뺐다. Sonnet 5·GPT-5.2·Gemini 순으로 base 정답 일치는 30·29·30, 인용 근거 일치는 35·34·35다. flash에서는 각각 34·35·34, 35·34·35다. base에서 사람과 GPT-5.2가 모두 30건을 통과시켜도 q17과 u02의 판정이 뒤바뀌었다. 두 언어 모두 필수 오류를 놓치는 채점기에 단독 승인을 맡기지 않는다.
- `tokens_from_workflows_step_executions`에서 Sonnet 5의 두 평균 입력 합을 답변 생성 평균으로 나누면 (1,038.3 + 1,496.8)/20,899 = 약 12.1%다. 분모가 각각 216·291·146회로 달라 전체 토큰 비율이나 청구액 비율로 쓸 수 없다. doc의 수동 판정과 과거 답변 전문이 없어 원답을 다시 평가할 수 없다.

### 11 · `11-agent-traces.md`

- `labs/search/agent-traces/results/ech-9.6.0.json`의 `normal_runs_3_days`에서 352 + 110 = 462개 chat span, 3,051,226 + 65,256 = 3,116,482토큰이다. `error_tests`에서 문자열 인자 요청 둘은 각각 6개 중 4개와 13개 중 12개의 chat span 오류가 있었고 tool span은 없었다. 두 언어 모두 도구 경보가 없더라도 호출 전 오류를 해당 차례에서 확인한다.
- `dashboard`의 도구 성공률은 (186 − 2)/186 = 98.9%다. 다른 기간의 모델 요청 487건과 앞의 462건의 차이는 누락 수로 해석할 수 없다. `labs/search/agent-traces/results/recheck-9.6.0.json`의 첫 구간 두 규칙은 각각 실행 5회, 생성 1회, 활성 5회다. 기존 요약에 빠진 세 HTTP 상태와 실제 알림 전달은 미확인이다. ‘다섯’은 오류를 재현한 문자열이라 숫자로 고치지 않는다.

### 12 · `12-context-metrics.md`

- `labs/search/context-metrics/run1.json`과 `run2.json`의 72문항 × 네 방식의 저장 순위가 같았다. `labs/search/retrieval-layer/corpus.json`의 36개 정답 목록을 적용했다. 질문마다 상위 세 자리의 적중 여부·정밀도·재현율·첫 정답 순위 역수·평균 정밀도·nDCG를 구해 평균한 결과는 아래와 같다. 빈자리를 포함해 정밀도 분모를 3으로 고정했다.

| 검색 방식 | Hit Rate@3 | P@3 | Recall@3 | MRR@3 | MAP@3 | nDCG@3 |
| --- | --- | --- | --- | --- | --- | --- |
| BM25 | 0.944 | 0.343 | 0.889 | 0.870 | 0.833 | 0.858 |
| 벡터 검색 | 0.944 | 0.352 | 0.903 | 0.866 | 0.836 | 0.861 |
| RRF | 1.000 | 0.370 | 0.944 | 0.954 | 0.917 | 0.934 |
| RRF 후 reranking | 1.000 | 0.361 | 0.931 | 0.968 | 0.910 | 0.929 |

- BM25의 실제 반환량을 분모로 하면 0.439815로 저장된 `rank_eval.precision`과 같다. RRF 뒤에 reranking을 적용하면 정답을 모두 찾은 질문은 32개에서 31개로 줄었다. nDCG@3 차이는 s26이 +0.226, s06이 −0.080, s12가 −0.307이다. RRF의 nDCG@5·@10은 0.941·0.946이다.
- `labs/search/rag-eval/questions.json`에서 답할 수 있는 30개를 따로 골랐다. 같은 네 방식 순으로 첫 절이 정답인 질문은 25·28·29·30개, 첫 절에 필수 표현이 모두 있는 질문은 24·26·28·28개였다. 상위 세 절을 쓰면 모두 30개다. s23의 RRF는 DBGate가 3위, 기본 4시간이 4위다. 양쪽 모두 채점 범위와 실제 입력을 분리한다. 새 답변의 정확도는 검증하지 않았다.

### 용어와 근거 범위

- 검색 요청과 검색식에는 query, 후보를 다시 평가하는 과정에는 reranking, 평가 모델에는 reranker를 쓴다. 원래 사용자 질문과 재작성한 query를 구별한다. 06의 RRF 결합과 `rescore` 대조, 12의 순위 지표와 일반 정렬은 각각의 동작을 표시한다. `RERANK`, `text_similarity_reranker`, `norerank`, `rank_window_size` 등 명령·식별자와 실제 검색 예문을 보존한다.
- `labs/replay/retrieval.py`와 `labs/search/context-metrics/measure.py`는 `index: false`인 벡터를 대상으로 `match_all`과 `script_score`로 코사인 유사도를 계산해 상위 10개를 구한다. 06·08·12에서 이 방식은 exact kNN이다. 06의 별도 `knn.filter` 예와 구별한다.
- 저장 대상인 index, 문서를 넣는 indexing, 기존 문서를 다시 처리하는 reindex, 역색인 구조를 구분한다. 01~05에서 메모리 한도를 말하는 힙은 heap이다. 04의 ‘좁힙니다’와 08의 ‘막힙니다’는 일반 동사이므로 보존한다. 02·03의 필드 매핑과 09의 인덱스 매핑은 mapping이다. 06의 긴 절을 나눈 조각은 chunk, 07의 강조 표시 조각은 highlight fragment다. 10의 입력 사본과 워크플로 복사본은 각각 같은 입력과 테스트용 복제물을 가리킨다.
- 글별로 중복을 제거한 GitHub 실험 자료의 참조 버전과 경로 조합은 208개다. 고정 커밋을 가리킨 156개는 해당 커밋의 파일·디렉터리 존재를 확인했다. `main`을 가리킨 52개는 이 검토 기준의 대응 경로까지만 확인했다. 폴더 내용이나 추후 브랜치의 동일성을 보증하지 않는다. 특히 06의 `run_in_kibana.js`는 고정본 `96f7487`과 본문 검토 시점의 파일이 달라 첫 일치 순위 산식은 고정본에서도 별도로 확인했다.
