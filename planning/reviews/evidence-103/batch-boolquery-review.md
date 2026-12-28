# 검색 02 필터와 선택 조건 재심

2026-12-22 06:33:46 KST 시작. 기준 4ee94ad0082a5a66ce6cf373538e89c17e0969f5. 이번 수정 전 계획.

결제 로그 화면을 유지하는 개발자가 검색 01에서 Query DSL을 골랐다. 왜 필터 뒤에 선택어가 없는 문서가 보이는가? 어떤 문서를 반드시 빼야 하는가? 건수만 같으면 배포해도 되는가? 화면의 허용 범위를 기준으로 필수 OR을 설정할지 결정한다. 검색 04의 한국어 분석과 운영 06의 비용 보호는 별도 과제다. 같은 건수에 ID가 바뀐 기존 세 문서 원본과 bool 기본값을 대조해 인계할 ID 목록과 철회 조건을 명시한다. 이전 독해 오답을 검토하고 절과 핵심 판단을 따로 재시험한다. 성능 우열과 실제 사용자의 만족도는 이 비교로 판단하지 않는다.

## 기존 근거와 수정 후 대조

- V01 search/02-query-dsl.md [기존 검토](batch-dsl-review.md)와 6-2 기획, 두 색인의 FAQ 및 실험 README를 대조했다. 보안 통제 효과와 권리 고지 변경은 이번 개정 범위에 없다.
- V02 search/02-query-dsl.md 기존 질문과 실험을 유지했다. 첫 화면에서 장애만 남기는 결정과 가점만 주는 결정을 나눴다. 가점으로 최종 순서까지 보장할 수 없어 순위 단정을 뺐다. 독자가 인계할 것은 허용·제외 ID와 요청이다.
- V06 search/02-query-dsl.md 기존 series-and-filters/run1.json과 run2.json의 마지막 검색 다섯 건에서 a,b → a,c → a → a → a,c를 대조했다. 같은 두 건이면서 잘못 들어간 문서가 b에서 c로 달라진다. 요구 사항이 A팀 운영 문서뿐일 때 최소 하나를 요구하는 요청과 내부 bool 요청은 각각 누락·오포함이 없었다. 서버를 새로 실행한 결과가 아니다.
- V10 search/02-query-dsl.md 책임자가 전 팀 운영 로그에 가점만 주려 하면 1을 강제할 때 c를 잃는다. 실무자가 8,652건 일치를 충분하다고 보더라도 exp_d.json에는 ID가 없어 두 요청의 집합 동일성은 판단할 수 없다. 별개 두 문서의 exists 예시와 세 문서의 운영 환경 필터를 명시적으로 분리했다.

2026-12-22 [Boolean query의 Using minimum_should_match](https://www.elastic.co/docs/reference/query-languages/query-dsl/query-dsl-bool-query)와 [노드 쿼리 캐시](https://www.elastic.co/docs/reference/elasticsearch/configuration-reference/node-query-cache-settings), [샤드 요청 캐시](https://www.elastic.co/docs/reference/elasticsearch/rest-apis/shard-request-cache), [Search API의 took](https://www.elastic.co/docs/api/elasticsearch/operation/operation-search), [9.6.0 릴리스](https://www.elastic.co/docs/release-notes/elasticsearch)와 [구독표의 Query DSL](https://www.elastic.co/subscriptions)을 확인했다. 기존 로컬 Basic 기록을 ECH 계약이나 Serverless에 적용하지 않았다.

C15. exp_a.json과 run.py exp_a, common.py timed_search의 준비 3회와 측정 40회를 구분했다. 조회 84/(84+48)와 요청 시간의 분모가 다르다. 최대 점수 4.0789347은 두 자리로 반올림한 4.08이다. 필터만으로도 0점인 677건이 남아 점수를 일치 여부로 해석할 수 없다. 조회가 없을 때의 비율, 낮은 적중률에서 확인할 사용 이력과 세그먼트 조건, 중앙값에서 놓치는 긴 지연과 다음 확인 대상을 양쪽에 추가했다. F의 캐시 효과와 J의 프로파일 시간은 일반 응답 시간으로 옮기지 않는다.

C47. 한국어의 ‘순위를 올리는 조건’과 영어의 모호한 절 나열을 가점, 포함, 제외로 구체화했다. 필드 수만으로 속도를 단정하던 두 곳을 문서 집합과 시간을 함께 비교하는 절차로 바꿨다. 양쪽의 em dash 부재, 분담 초안에서 코드 블록과 외부 주소를 보존했다. 합본에서는 실험 커밋을 고정하고 took과 비율 계산 출처를 추가했다.

C26. 기존 transfer/responses.jsonl 113·114의 한국어 Y와 영어 N을 확인했다. 새 요점은 선택어가 모두 없어도 통과하는 이유, 두 문서 교체와 최소 일치 수를 0으로 돌리는 경우를 직접 연결한다. 절 독해는 이전과 같은 세 문서 기록에서 교체·필수 조건·응답 시간 미측정을 묻는다. 실제 독자 시험은 하지 않았다. 전체 원고의 모든 기능 상태, 링크 내용과 실험 반복 여부, 새 독해와 화면은 이 검토만으로 통과시키지 않는다.
2026-12-22 06:37:49 KST 담당 초안 종료.

### 합본 재심

- 필터 때문에 최소 일치 수가 달라지는 경우와 사용자가 비율을 지정한 경우를 따로 검토했다. [계산 규칙](https://www.elastic.co/docs/reference/query-languages/query-dsl/query-dsl-minimum-should-match)에서 5의 75%는 내림해 세 개, 허용 누락은 5의 25%를 내림해 한 개다. 운영 세 건 중 three와 four가 전자에, four만 후자에 남았다. 비율을 동일하게 보면 하나까지만 빠져야 하는 화면에 three를 잘못 포함한다. 개발 문서는 모두 맞아도 제외했다. 네 절이면 두 식의 요구량은 같아진다. 정답 목록을 바꾸면 허용 여부도 다시 심사한다.
- [저장값 검사](../../../labs/search/query-dsl/verify_saved.py)에서 A·C·D·E·F·I를 확인하고 [초기 재검산](../../../labs/editorial-103/series-and-filters/historical.py) 및 같은 폴더의 check.py로 기존 원본을 다시 읽었다. B의 문서 10건 조건에서 상대 시각 그대로인 경우와 분 단위의 2회차 쿼리 캐시 적중은 각각 19와 38이다. G의 집계는 20회 중 19회씩 요청 캐시에 적중했다. J의 고유 ID 1,000개에서 두 프로파일 중앙값 차이는 long 0.563ms, keyword 0.006ms다. 계정 ID 100개의 99,457건은 1회차에만 있다. F의 조건별 한 묶음과 ECH 결과는 새 실행에 넣지 않았다.
- 쿼리 캐시 10,000개와 힙 10%는 자체 관리형 기본 상한이다. 숫자 ID 실험은 집계·범위 조건에 대한 권고로 확대하지 않았다. 9.5.7 로컬 A~G와 ECH 9.5.5, 별도 9.6.0 시험을 구분했다. [Query DSL 구독표](https://www.elastic.co/subscriptions)와 [릴리스](https://www.elastic.co/docs/release-notes/elasticsearch)를 대조했다.
- C15와 C47을 확인했다. C26은 보류한다. 절 독해는 5/6이다. 한국어 응답은 속도를 비교하지 않았다고 설명한 뒤 더 빨랐는지에 N을 골랐다. 기대한 U로 고치지 않았다. 요점만 읽은 영어 자유 응답은 기본값 변경을 설명하지 않았다. 전이 설명은 한국어와 영어 모두 Y로 일치했으나 단답은 Y와 N으로 갈렸다.

### 판정 범위

기준 4ee94ad0082a5a66ce6cf373538e89c17e0969f5와 main 8261b4abce6278db30227b168e53723195e7247f. PR #101·102와 진행 중인 별도 수정에는 손대지 않았다. main의 49개와 PR의 54개 중 PR 기준을 적용했다. 양 언어의 출처·문체·용어와 권리 고지를 비교했다. 본문 CC BY 4.0과 코드 MIT, 제3자 자료 예외는 유지하고 공개 시점의 권리 대조는 남겼다. 보안 특수 기준이 필요한 통제 효과 주장은 추가하지 않았다.

2026-12-22 [원전과 지문](batch-boolquery-sources.tsv) · [비교 전 조건](../../../labs/editorial-103/query-and-rollout/plan.ko.md) · [두 응답과 검증 코드](../../../labs/editorial-103/query-and-rollout/) · [절 독해](batch-boolquery-reader.jsonl) · [자유 응답](../../../labs/editorial-103/reader/after.jsonl) · [단답](../../../labs/editorial-103/reader/transfer/responses.jsonl) · [설명](../../../labs/editorial-103/reader/transfer/explain.jsonl).

독립 노드 두 곳의 합성 검색에서 ID 집합과 순번별 건수 편차는 0이다. 원본의 실행 환경과 입력을 고정했으며 시간 성능 비교는 하지 않았다. 2024~2026년 ACM·USENIX 등 공개 검색에서 같은 조건의 효과를 확인해 줄 동료 심사 비교를 확보하지 못했다. 제품 문서를 독립 효과 연구에 포함하지 않았다.

실험 2ec3a6280cf06df1390dd62508e5f6706cc7ff9e, 한국어 da22bbc7f203e52a4b9a6dc21c16995be9f679e9, 영어 8c660e6c73e4a2f9b4a2573dbcf7a973aa602701. 원고 SHA-256은 다음과 같다.

| 언어 | 직전 | 합본 |
| --- | --- | --- |
| KO | 95834676c4cb512ad22546826d68f815c2ed22f932ee796702f65163073ce808 | cdfba8a40d046478d58de8f2459ff79353e69f87b9e60054b331d9e9e55f6c6e |
| EN | 51e207fff205bdf740bc8e708a71bc45f535f92b088313f38460324b2f6ed1ca | 53e3e22a6594b2575dba7a43ee56cf5ceaea1fbf1a909507b4fb7cbd0a3cd87a |

V01·02·06·10만 재확인했다. C06, C08, C12, C13, C21, C26, C42, C43, C44, C45 및 V03·04·05·07·08·09·11을 보류했다. 전체 문장과 링크가 뒷받침하는 범위, 과거 조건의 독립 반복, 버전·구독별 예외와 실제 독해는 미결이다. 모델 결과로 실제 독자를 대신하지 않았다. 새 비교는 정적 원본과 코드로 제공해 직접 진입할 대화형 예측·초기화 화면이 없다. 발행 보류.

### 화면과 공통 검사

2026-12-22 로컬 빌드에서 Chrome 320·1280px로 한영 일반 진입, 표 끝 열, 요점 링크 두 개와 언어 전환을 확인했다. #key-takeaway 직접 진입에서 가로 넘침 없이 이미지가 언어별로 두 개 로드됐다. 390px에서는 두 언어의 요점 캡처를 읽고 본문과 코드 표기의 잘림이 없는지 확인했다. 빌드·내부 링크·SEO·번역·원본 재검산은 통과했다. 완결 검사는 375건 미결로 종료 코드 1이다. 실사이트 확인은 하지 않았다.
