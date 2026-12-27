## 2026-12-23 · 검색 05 개정 전 계획

PR #100 cdaecbfdaf6ba485a8e9818e210b2f49bc356507의 6-5 기획, 양 언어 색인과 원고, ARTICLE-CHECKLIST, matrix, project-v1, batch-restore-review에서 복원과 새 배포의 합격 기준이 섞인 지점을 골랐다. 04에서 색인 당시와 현재의 토큰을 대조한 검색 운영자가 내릴 결정은 **직전 세트로 복구한 뒤 새 규칙 배포를 재개할지**다. 자체 관리 9.5.x와 ECH 9.5.5를 본문 범위로 두고 9.6.0의 저장 실험을 분리한다. 06의 후보 조합과 12의 순위 평가는 범위 밖이다.

1. 복구했는데 새 표현으로 상품이 안 나오면 복구가 실패한 걸까?
2. 규칙 수가 원래대로면 같은 규칙을 되찾은 걸까?
3. 요청 캐시를 끈 검색만 맞으면 배포를 다시 시작해도 될까?

기존 결과를 읽은 뒤 정한 편집 대조 기준이며 사전 실험 가설은 아니다. 원본 재계산 전 상품 a 하나, 두 단방향 규칙과 같은 분석기, 같은 요청에서 규칙만 바꾼다. notebook, portable 순서로 직전판 및 원복 기대는 a, 없음이며 추가판은 a, a다. 새 규칙 단독은 없음, a로 합계는 유지돼도 실패다. 각 회차별 두 질의와 다섯 상태를 확인한다. 별도 복원 표본은 11쌍의 ID·본문으로 비교한다. 응답 일부 누락, 갱신 실패, 일반 검색과 우회 결과 불일치는 보류한다. 기대와 다른 경우 원인별로 복원과 재검증을 분리한다. 기존 기록에 없는 제외 ID·운영 분포·복구 소요 시간·행동 변화는 추정하지 않는다. 핵심 판단 단독 독해와 한영 절, 링크, 수치와 예외를 재검토한다.

## 2026-12-23 · 검색 05 복구와 재개 조건

- V04 search/05-synonyms.md 2026-12-23 Elastic [세트 GET](https://www.elastic.co/docs/api/elasticsearch/operation/operation-synonyms-get-synonym)의 Query parameters와 Responses에서 from 0, size 10과 전체 count를 구분했다. [세트 PUT](https://www.elastic.co/docs/api/elasticsearch/operation/operation-synonyms-put-synonym) Query parameters의 append 기본 false와 동일 ID 덮어쓰기, [규칙 PUT](https://www.elastic.co/docs/api/elasticsearch/operation/operation-synonyms-put-synonym-rule)의 Path parameters와 Responses에서 rule_id와 reload_details를 확인했다. [분석기 갱신](https://www.elastic.co/docs/api/elasticsearch/operation/operation-indices-reload-search-analyzers) Important와 Note의 캐시 삭제, 노드별 갱신과 [요청 캐시](https://www.elastic.co/docs/deploy-manage/distributed-architecture/shard-request-cache)의 기본 size=0 조건을 구분했다. 일반 문서 검색의 성공만으로 캐시 적중을 판단하지 않는다. [검색 API](https://www.elastic.co/docs/api/elasticsearch/operation/operation-search) Responses의 timed_out과 _shards.failed를 보고 보류하는 것은 편집 권고다.
- V05 search/05-synonyms.md [저장된 두 회차](../../../labs/editorial-103/keep-matches/)를 다시 읽었다. 9.6.0 Basic, 단일 상품 a, standard와 lowercase 및 synonym_graph, request_cache=false 고정. labels는 편집 전 원고를 읽은 뒤 정한 재검산 기준이다. 각 회차 5상태×2검색어에서 시간 초과·실패 shard 없이 notebook, portable 순서로 a/없음, 없음/a, a/a, a/없음, a/a였다. 첫 생성은 대상 색인이 아직 없어 reload_details가 비었다. 이후 네 변경은 titles의 lookup과 노드 한 개가 기록됐다. [11개 복원](../../../labs/editorial-103/restore-and-scope/)은 원본 PUT과 각 GET을 ID·내용 쌍으로 대조했다. 두 회차 모두 첫 페이지로 복원하면 r10이 빠지고 두 페이지를 합치면 전부 일치했다. 동시 편집, 운영 복구 시간과 부하는 미확인이다.
- V07 search/05-synonyms.md keep-matches/check.py의 고정 입력과 저장 응답의 ID만 사용했다. 새 외부 데이터·그림·고객 입력은 없다. [고지](../../../LICENSE)는 본문 CC BY 4.0, labs MIT로 구별하며 기존 제품 화면에 대한 권리는 별도다. 원본 그림 이력과 최종 공개본 메타데이터는 확인이 필요하다.
- V09 search/05-synonyms.md C26에서 혼동한 합계 대신 직전판의 정상적인 신규 표현 누락과 추가판의 기존 표현 누락을 분리했다. 검색 담당자는 저장된 규칙과 직전판을 먼저 대조하고 직전판만 복구한 시점에는 추가 배포를 보류한다. 수정한 후보의 분석기 갱신과 캐시 우회·삭제 후 일반 검색 모두에서 필수·제외 ID가 맞아야 재개한다. 두 언어 요점 단독으로 같은 조치를 읽었으나 독립 독자 시험과 변경본 화면 검사는 남았다.
- V10 search/05-synonyms.md 책임자가 기존 상품을 되찾았으니 새 배포도 끝났다고 보면 4단계에서 portable이 누락된다. 실무자가 분석기 갱신으로 충분하다고 보면 2단계의 notebook 누락을 놓친다. 반대로 복구 시 두 표현을 모두 요구하면 정상 복구를 실패로 오판한다. [검증 색인](../../../labs/editorial-103/rule-check/)의 cand-1은 두 회차 모두 201에 갱신 실패 1건, cand-2는 없음/test-1/없음이었다. [공통 단어 시험](../../../labs/editorial-103/tier-and-synonym/) 두 회차의 기본 검색은 매번 a와 b를 반환했고 AND는 없음/a/없음이었다. AND는 규칙 분리용이며 운영 설정은 따로 확인한다.
- V11 search/05-synonyms.md 두 언어에서 도입과 결과의 링크 두 곳과 단일 요점, 절 14개, 표 67행, 외부 URL 집합, 주석 제외 Console 7개가 일치했다. 각 언어에서 기존·신규, 보류·재개, 복구 시점, 일반 검색과 캐시 우회 순서를 대조했다. [캐시 기록](../../../labs/editorial-103/synonym-cache/)은 두 번 모두 적중 횟수 2→3→4, 우회 후 4, 삭제 뒤 두 조회 각 1건이었다. syn1·2의 조건별 PUT 20개와 최종 reload 합은 일괄 500.571/454.809 ms, 개별 582.975/536.212 ms다. 재계산만 수행했다. 새 실측, 성능 개선율, 실서비스 적용과 편집 승인은 주장하지 않는다.

2026-12-23 [자체 관리](https://www.elastic.co/subscriptions)와 [Hosted](https://www.elastic.co/subscriptions/cloud)의 Dynamically updateable synonyms와 Synonym management 행은 확인했지만 등급별 표시를 텍스트로 구분하지 못했다. [동의어 필터](https://www.elastic.co/docs/reference/text-analysis/analysis-synonym-graph-tokenfilter) Synonym sets와 Circuit breaker의 최대 100세트, 기본 100,000개 규칙과 lenient별 예외를 대조했다. [릴리스 기록](https://www.elastic.co/docs/release-notes/elasticsearch)의 #146870·#147157·#146087도 대조했다. 모든 배포의 기능 단계, 버전별 도입 시점과 과거 단일 실행의 반복성은 남아 있다. C26과 V04·05·07·09·11은 추가 확인 전 보류한다.

## 조정자 재심 · 2026-12-23

기준 main 8261b4abce6278db30227b168e53723195e7247f과 열린 Draft의 cdaecbfdaf6ba485a8e9818e210b2f49bc356507를 확인했다. [출처별 식별자와 대조값](batch-syn05-sources.tsv)에서 기존 식별자는 유지했다. 각 문서의 본문과 구독표를 재조회했다. 본문 조회와 모든 주장에 대한 판정은 별개다.

[검산 계획과 원본](../../../labs/editorial-103/scope-and-rules/)에 두 번의 오프라인 비교를 남겼다. Python 3.12.16의 두 출력이 일치했고 3.13.7에서도 버전 필드를 제외한 JSON이 같았다. 제품이나 부하를 새로 실행하지 않았다. 한국어 67a919e와 영어 7c1ed1f 이후 원본 검사에서 발견한 사항을 5996aba와 4ab38be에서 고쳤다. 이때 요점 문단과 문항은 그대로였다.

두 구독표에서 열과 아이콘을 다시 확인했다. 자체 관리형 Basic·Platinum·Enterprise와 Hosted Standard·Gold·Platinum·Enterprise는 동적 갱신과 세트 관리가 모두 표시된다. 판매 중단된 자체 관리형 Gold는 동적 갱신만 표시된다. 기존 계약의 실제 권리는 별도로 확인한다. 첫 빌드의 한국어 홈이 문서 기준으로 집계돼 제목을 기준으로 복원했다.

[이전 검토](batch-restore-review.md)의 근거를 다시 읽었다.

- V01 search/05-synonyms.md 양 언어 색인과 검색 기획 6-5, 두 리비전의 체크리스트, 문체·용어·출처와 라이선스 고지를 대조했다. 공개 시점 권리와 환경은 다시 확인한다.
- V02 search/05-synonyms.md 04의 토큰 확인을 마친 담당자에게 새 규칙 배포를 재개할지 묻는다. 기존 글 개정으로 복구와 추가의 판단을 분리했다.
- V03 search/05-synonyms.md 검색 누락에서 시작해 표현별 기대 결과와 복원 파일을 남기고 06의 후보 조합과 평가로 이어진다. 색인과 기존 언어별 주소를 유지했다.
- V06 search/05-synonyms.md 직전판과 단독 새 규칙은 각각 한 건이나 상품을 찾은 질의가 반대다. 서비스 영향이나 매출은 미확인이다. r10 내용만 바꾼 합성 반례는 두 번 모두 전체 11개 중 한 건의 불일치를 잡았다.
- V08 search/05-synonyms.md 노트북과 랩탑의 토큰 대조에서 시작해 일방향 규칙, 복구와 재개를 한영 별도로 읽었다. 검색을 다시 할 시점과 조건을 명시했다.

기존 검색어의 회귀를 무시해도 되는지 묻는 단답은 모두 N이나 영문 설명형은 U였다. 한국어 자유 응답도 제외 ID에 관한 부정을 빠뜨렸다. C26과 C06·12·13·21·42~44를 유지한다. 새 규칙 배포 기준만으로 과거 단독 실험의 반복성과 모든 기능 단계를 주장할 수 없다.

[요점 단독 추가 응답](section57-syn05-reader.jsonl)의 [세 질문과 두 언어](section-questions.tsv)는 분류 6개가 기대와 일치했다. 모델 대리 시험이며 실제 독자 시험과 최종 승인은 미확인이다. 기존 실패를 상쇄하지 않는다.

## 합본 확인

12월 23일 한국 시각 17:36:20 시작. 분리한 후보의 기획 작성부터 검토 초안 저장까지 두 편의 작업이 겹친 구간은 17:38:26~17:41:15이다. 공유 저장소 예약은 17:44:28에 확보했다. 이전 초안의 미확인은 아래 결과가 있는 부분만 갱신한다.

한영 일반 진입과 요점 직행, 도입과 결과에서의 이동, 언어 전환, 표 끝 열을 320·1280px에서 확인했다. 표 10개와 그림 3개, Mermaid 2개를 확인했고 페이지 너비 초과는 0이었다. 390px 요점 화면을 별도로 읽었다. 독립적인 대화형 채점 화면은 이 글에 없다. 연결된 별도 실습 전체와 실제 독자 이해도는 미확인이다.

최종 한영 원고의 빌드, 251쪽 링크, 250쪽 SEO, 번역 기준, 재생 25쌍과 controlled의 원본 표를 확인했다. 한영 홈에서 실측 버전은 모두 9.6.0이다. [공통 판정](matrix.tsv)과 [추가 근거](project-v1.tsv)를 구분한다. V04·05·07·09·11은 보류한다. 편집 승인과 공개는 하지 않았다.

## 2026-12-25 · 분석 구간과 동의어 재심

- V11 search/05-synonyms.md · 원래 표현 유지 여부와 양방향 결과, 복구와 배포의 서로 다른 기대 ID, 실패·제외 조건을 대조했다. 한국어 자유 응답이 재시험 조건을 놓쳐 V09를 보류한다. 320·1280px 일반 진입·언어 전환·요점 링크와 직행·표를 확인했다. 별도 조작형 웹 실습은 없다. V04·05·07 및 실제 독자와 최종 승인은 미확인이다. [공식 근거·실험과 반론](batch93-review.md).

## 2026-12-25 · 점검 일정과 역방향 검색 재심

- V11 search/05-synonyms.md · 재현 절차와 고정 원본 주소, 단방향·동등 규칙의 반환 ID, 기존 표현 회귀와 재배포 조건을 대조했다. 한국어 자유 응답이 재시험 안내를 놓쳐 V09는 보류한다. 320·1280px 일반 진입·언어 전환·요점 링크와 직행·표를 확인했다. 별도 조작형 웹 실습은 없다. V04·05·07 및 실제 독자와 최종 승인은 미확인이다. [공식 근거·실험과 반론](batch94-review.md).

## 2026-12-26 · 원본 범위와 요점 재심

- V04 search/05-synonyms.md · 정의(동의어·구독·Serverless 문서)와 구현 관측(9.5.7·9.6.0·ECH)을 나눠 버전·배포·구독을 남겼다. 효과 주장이 없다. [119회차](batch119-review.md)
- V09 search/05-synonyms.md · 한영 요점의 결정·사례·첫 기록·전환 조건이 같다. 기대 N인 전이 질문에 31b 단답·설명형과 gemma4:latest 자유 단답·제한 응답이 한영 N으로 두 회차 같았다. 320·1280px 한영 화면을 확인했다. 모델 대리 독해이며 실제 독자는 미확인이다.

## 155회차 보존한 응답 재검산

[반례와 원자료](batch155-review.md) · [인용 대조](batch155-sources.tsv)

- V05 search/05-synonyms.md [실행 전 기준](https://github.com/Munsik/engineering-notes/commit/04bc10738c8a6f43458e73611809c58d31ab1be6)과 [두 환경의 원본](../../../labs/search/synonyms/rerun-local/results/)을 확인했다. 각 환경에서 233건 중 준비 5건, A–H 181건, 추가 대조 47건이다. 기존 검색어와 새 검색어로 각각 찾아야 하는 문서 ID를 비교한다. 이전 9.5.x 기록은 요약만 있어 독립 반복으로 세지 않았다. 캐시의 잔존 시간과 운영 부하에 대한 주장은 보류한다.
- V07 search/05-synonyms.md 화면 세 장을 제거하고 [실험 E](../../../labs/search/synonyms/results/exp_e.json)의 규칙 ID, [실험 F의 코드](../../../labs/search/synonyms/run.py)와 실험 H의 쿼리 설명을 대조했다. 검증 결과와 실제 상품 검색을 구분했다. 입력의 출처는 합성 상품명과 명시한 규칙이다. 화면의 게시 범위와 제품 권한을 새로 판단하지 않았다.
- V09 search/05-synonyms.md 기존 표현이 사라지면 새 표현이 맞아도 배포를 보류한다. 같은 총수에서 다른 표현만 남는 사례가 있다. 요점의 두 언어 해시와 질문을 유지했다.
- V11 search/05-synonyms.md 한영 링크는 각각 47종 64회로 같다. 색인을 여는 요청이 성공해도 검색이 불가능할 수 있어 영문 제목 한 곳을 고치고 기존 앵커를 유지했다. 코드와 나머지 절 제목은 유지했다.
