# 07. 검색 결과에서 모델 입력까지

## 검토 계획

- 시작 시각 2026-12-21 23:34 KST
- 독자와 결정 대상은 사내 절차서 검색을 운영하며 응답에서 빠진 조건을 복구할 RAG 개발자입니다. 어떤 절을 어떤 권한으로 얼마만큼 모델에 전달할지 정합니다.
- 질문
  1. 사용자에게 허용된 근거가 후보, 최종 입력, 답변 중 어디에서 사라졌는가?
  2. 상위 몇 건을 고정하거나 문서 전체를 읽으면 예외까지 회복할 수 있는가?
  3. 인용 형식과 근거 일치를 어떻게 구분하는가?
  4. 권한을 다시 확인할 지점은 어디며 진단 기록은 어디까지 필요한가?
- 인접 글은 검색 후보를 다루는 06, 평가를 다루는 10, 추적을 다루는 11, 순위 지표를 다루는 12와 접근 통제 02입니다. 이 글에서는 실제 입력과 답의 차이에 집중합니다.
- 기존 소규모 실험과 공개 문서의 범위에서만 판단합니다. 운영 지연, 권한 안전성, 최적 절 수를 일반화할 수 없습니다.

## 공개 근거 대조 · 2026-12-21 KST

- [RAG](https://www.elastic.co/docs/solutions/search/rag), [semantic_text 설정](https://www.elastic.co/docs/reference/elasticsearch/mapping-reference/semantic-text-reference), [Highlight the most relevant fragments](https://www.elastic.co/docs/reference/elasticsearch/mapping-reference/semantic-text-search-retrieval#highlighting-fragments)에서 원문 단위와 반환 문단을 구분했습니다. score 정렬과 match_all의 원래 순서를 대조했습니다. [Diversify retriever](https://www.elastic.co/docs/reference/elasticsearch/rest-apis/retrievers/diversify-retriever)의 field와 query_vector 조건을 확인했습니다. 측정하지 않은 기능은 별도 시험 대상으로 한정했고 벡터 기본값과 preview 시점 주장은 삭제했습니다.
- [Multiple roles with document and field level security](https://www.elastic.co/docs/deploy-manage/users-roles/cluster-or-deployment-auth/controlling-access-at-document-field-level)에서 같은 index의 사용자 역할 OR와 읽기 전용 범위를 확인했습니다. [자체 운영 가격표 Security](https://www.elastic.co/pricing/self-managed)와 [구독표](https://www.elastic.co/subscriptions)를 대조해 Platinum 및 Enterprise를 자체 운영에만 적용했습니다. Hosted Enterprise는 기록된 환경이며 최소 등급을 판정하지 않았습니다.
- [Agent Builder permissions](https://www.elastic.co/docs/explore-analyze/ai-features/agent-builder/permissions)의 Elasticsearch privileges에서 현재 사용자나 키, mapping 조회 및 Inference API 사용 조건을 확인했습니다. [Tools](https://www.elastic.co/docs/explore-analyze/ai-features/agent-builder/tools), [Context Engine](https://www.elastic.co/docs/explore-analyze/ai-features/context-engine)과 대조해 시험을 index_search에 한정했습니다. [How trace collection works](https://www.elastic.co/docs/explore-analyze/ai-features/agent-builder/collect-traces)에서 space별 data stream, 대화 본문 수집 선택 여부를 확인했습니다.
- [Sufficient Context](https://arxiv.org/abs/2411.06037)의 근거 충분성과 생성 오류 구분, [Do RAG Systems Suffer From Positional Bias?](https://arxiv.org/abs/2505.15561)의 방해 문단과 위치 실험은 검토할 가설입니다. 두 논문의 결과를 한국어 매뉴얼 성능으로 환산하지 않았습니다.

## 기존 기록 재집계와 반론

- [Hosted 원본](https://github.com/Munsik/engineering-notes/blob/main/labs/search/context-assembly/results/ech-9.5.5.json)의 unit_experiment 8행에서 각 조건의 첫 값을 정렬해 중앙값 150, 493, 1,807, 533.5자를 재계산했습니다. [실행 코드](https://github.com/Munsik/engineering-notes/blob/main/labs/search/context-assembly/run_in_kibana.js)의 unit은 문서 ID 일부와 문구를 검사합니다. 답 전체와 절 인용의 정확도를 판정하지 않습니다. 당직 질문은 띄어쓰기 때문에 실패한 자동 검사와 내용상 맞다는 원본 메모를 구분했습니다.
- “항상 3~5개를 주면 충분하다”는 가정은 DB 질문에서 3개가 모두 같은 매뉴얼인데 신청 방법이 빠진 사례와 충돌합니다. 5개와 앞뒤 절만 추가하는 조건은 실행 기록에 없습니다. 반대로 “문서 전체가 낫다”는 주장도 이 짧은 문서와 다른 길이, 혼합 권한, 여러 버전에서는 재검토해야 합니다. SEV2의 문구 적중과 모순된 답도 별개입니다.
- dls_experiment에서 보이는 절 수 65, 35, 49와 개별 답변 3행을 분리했습니다. 관리자와 all 키의 미기록 답을 추정하지 않았습니다. dls에서 검색은 esAs, 생성은 ask의 로그인 세션입니다. unit의 전체 문서는 합성 자료에서 읽었으므로 DLS 보장 근거가 아닙니다. agent_builder의 12,847ms와 23,447ms는 호출 주체별 단일 관찰입니다.
- [replay](https://github.com/Munsik/engineering-notes/tree/main/labs/replay)의 answer1과 answer2에서 각 32건을 조건별로 재집계했습니다. 입력 중앙값 147.5, 309, 925, 353과 조건별 6/8, 10절의 1,279.10ms 및 525.35ms를 확인했습니다. [controlled](https://github.com/Munsik/engineering-notes/tree/main/labs/controlled)의 context1과 context2에서는 각 24건의 답과 ID를 대조했습니다. 대괄호를 제거하기 전 5/7과 6/7, 제거 후 각각 7/7입니다. 문서 제외 시 8/8에 원래 답이 없는 한 문항이 포함됩니다. 질문과 채점 규칙이 바뀌어 앞 실험과 개선율을 계산하지 않았습니다.

## 재검토 범위와 미결

한영 도입부에서 경로 안내만으로 충분한 경우와 시간 안내까지 필요한 경우를 나눴습니다. 양쪽 본문에서 권한 회수, 이전 버전, 캐시, 인용 검증과 기록 최소화가 같은 판단으로 이어지는지 대조했습니다. 기존 제목과 명시적 핵심 판단 ID를 유지했고 한영 외부 URL 집합을 비교했습니다. 이번 대조에서 모델 호출이나 Hosted 재실행은 하지 않았습니다. 운영 권한 변경 직후 캐시 무효화, 장문에서의 위치 효과, 시간 제한에 따른 재시도 비용은 미확인입니다. 보안 컬렉션 전용 대화형 실습과 새 글 착수 절차는 기존 검색 글 개정에 해당하지 않습니다. 후속 실험과 핵심 판단, 최종 페이지 검사 및 발행 판정은 통합본에서 별도로 확인해야 합니다.
2026-12-21 23:40 KST에 기존 원고 대조를 마쳤습니다.

## 통합 후 재심 · 2026-12-21

- V01 search/07-context-assembly.md main 8261b4a와 열린 Draft #100 3784253, 열린 #101·102와 작업 트리의 변경 경로를 확인했다. 한영 색인과 본문, [체크리스트 차이와 권리 범위](project-v1.md), 출처·문체·용어 기준을 대조했다. main의 49개에 PR에서 추가한 다섯 항목을 유지했다. 저자 표기 확인은 [기록](../asset-sources.md)을 따랐다. 공개 시점의 권리 재확인은 남아 있다.
- [본문 출처와 지문](batch-context-sources.tsv)은 양쪽에서 같은 집합이다. 모든 문장과 출처의 의미 대조를 완료한 것은 아니다.
- [사전 계획, 원본과 검산](../../../labs/editorial-103/record-sets/) 08533d5. 새로 구성한 자체 관리형 Elasticsearch 9.6.0 Basic 노드 두 대에서 같은 요청을 순차 실행했다. 합성 입력의 상태 코드와 결과 내역은 두 회차 사이에 차이가 없었다. historical.py는 과거 결과만 재계산했다.
- [첫 모델 응답](batch-context-first.jsonl)은 한국어 106d340과 영어 78e23a5의 결과다. 한국어 ba71757과 영어 c49b5b6에서 핵심 판단을 다시 쓰고 [자유 응답](../../../labs/editorial-103/reader/after.jsonl), [전이 단답](../../../labs/editorial-103/reader/transfer/responses.jsonl), [전이 설명](../../../labs/editorial-103/reader/transfer/explain.jsonl)을 재실행했다. [실험 절 문답](batch-context-reader.jsonl)은 발췌문과 질문의 지문이 일치해 재사용했다. 실제 독자는 참여하지 않았다.
- V02 search/07-context-assembly.md 06에서 문서 후보를 정한 뒤에도 예외가 모델 입력에 들어갔다는 보장은 없다. 위 네 질문을 기준으로 07과 색인을 보완했다. 입력에 담긴 절과 버전을 기록한다. 답 전체의 평가는 10, 도구 추적은 11에서 다룬다.
- V06 search/07-context-assembly.md 기준은 base와 exception이 모두 있어야 한다. 세 절이 검색 조건에 맞지만 두 절만 반환하면 base와 note만 남는다. 반환 한도를 3으로 늘리면 누락 0건, 다시 2로 줄이면 1건이다. private은 전 구간 0건이다. 표시 필터는 합성 조건이다. 실제 접근 통제와 최종 답변은 이 비교에서 미확인이다.
- V10 search/07-context-assembly.md 책임자는 문서 전체를 넣으면 문제가 사라진다고 본다. 다른 권한과 버전의 문장이 섞이면 전제부터 틀린다. 실무자는 상위 세 건이면 된다고 본다. Hosted의 운영 DB 질문에서는 필요한 두 절 중 하나가 빠졌다. [문맥 내 위치 연구](https://aclanthology.org/2024.tacl-1.9/)와 [관련 없는 문단 연구](https://aclanthology.org/2025.acl-long.892/)는 다른 설명을 제시한다. 새 비교는 순위를 고정했으므로 생성 품질에 대한 인과 결론을 내리지 않는다.
- 절 시험 6/6. 첫 두 판 모두 영어 전이 단답 N과 설명 Y가 달랐다. [두 번째 판](batch-context-second.jsonl)의 별도 문항에서는 이미 검색된 조항이 입력에서 빠졌을 때도 재검색을 먼저 택했다. 한국어 07e6cef와 영어 1a3ed4c에서 검색 실패와 입력 잘림을 나누고 토큰 한도와 절 순서를 명시했다. [재시험](../../../labs/editorial-103/reader/transfer/holdout.jsonl) 결과는 6건 중 4건 일치에서 6건 모두 일치로 바뀌었다. 문항을 본 뒤 고쳤으므로 독립적인 일반화 평가에는 쓸 수 없다.
- 세 번째 판의 전이 시험은 한영 설명 두 건과 영어 단답이 맞았지만 한국어 단답이 N이었다. [다른 모델](../../../labs/editorial-103/reader/challenge.jsonl)의 한국어 자유 응답은 생성과 인용을 먼저 언급한 뒤 입력을 확인할 수 없다고 단서를 달았다. 영어는 입력 확인을 먼저 택했다. C26을 다시 열었다. C05·16·27·47을 확인했다. Hosted 단일 관측의 반복, 생성 평가 표본과 불확실성, 배포별 전체 권한·구독, 모든 문장·수치 검토는 남아 있다. 추가 기준 V01·02·06·10만 확인했다.

## 2026-12-24 후속 검토 · search/07-context-assembly.md

[한영 개정과 원본 대조](batch67-review.md)에서 기존 기획과 반론을 다시 검토했다. 위 독해 결과는 개정 전 기록이다.

- V03 search/07-context-assembly.md 양쪽 검색 색인에서 06→07→12→10을 확인했다. 후보를 이미 찾은 독자가 권한과 판본을 대조하고 요청별로 전달 문장을 남겨 필수 사실과 답변 평가로 넘긴다. 롤백 조건은 색인의 종료 과제다.
- V08 search/07-context-assembly.md 매뉴얼을 찾고도 이용 시간을 놓친 장면과 예외 누락의 조사 순서를 다시 읽었다. 반환과 실제 전달, DLS와 합성 필터, 문구와 인용을 각각 구별한다.
- 검색 07 V11 보류. PC에서 출처와 날짜 절로 직접 진입하면 제목이 화면 위로 벗어난다. 시간 경계와 v1·v2, 6/8·5/7·6/7, 대괄호와 코드, 기록 부재 시 보류를 대조했다. 한영 PC·모바일의 일반 진입과 요점 직행, 도식과 이미지, 표, 언어 전환을 확인했다. 실제 독자 검증과 편집 승인은 남았다.

## 2026-12-24 후속 대조 · search/07-context-assembly.md

[원본과 새 시험](batch68-review.md)에서 V02·06·08·10을 재검토했다. 이전 독해 결과를 새 원고의 응답으로 사용하지 않았다.

- V11 search/07-context-assembly.md 양쪽에서 같은 32건, 권한별 미기록 3칸, 문서와 절의 인용 단위, 기간·부정·보류를 확인했다. PC·모바일에서 일반 진입과 언어 전환, 표, 그림과 도식, 요점 직행에 이어 출처와 날짜 절로 두 번씩 직접 진입했다. 앞선 PC 제목 잘림은 해소됐다. 실제 독자 검증과 발행은 별도다.

## 2026-12-24 · 비교 범위 재심

- V11 search/07-context-assembly.md 11건과 첫 페이지 10건, 78자와 47자, ID와 문장의 차이, 입력 미확인 시 보류를 한영에서 대조했다. 일반 진입·판단 직행과 언어 전환, 표와 도식, 그림 한 장을 320·1280px에서 확인했다. V09와 C26은 대리 독해 재심을 남긴다. 실제 독자와 최종 승인은 미확인이다. [근거와 반례](batch79-review.md).

## 2026-12-24 · 요점과 근거 재심

- V11 search/07-context-assembly.md 기본 시간 질문과 근거 절 유무, DLS와 검색·추론 등급, 두 언어의 보류 조건을 확인했다. 320·1280px 일반 진입과 판단 직행, 변경 문단의 모델 대리 독해를 대조했다. V04·05·07은 이번 변경분에 한정한다. 기존 요점 전이 시험의 불일치가 남아 C26·V09와 최종 승인은 보류한다. 실제 독자 시험은 미확인이다. [원전과 비교](batch82-review.md).

## 2026-12-25 · 조회 결과의 행과 필드 재심

- V11 search/07-context-assembly.md · 두 ID와 본문 복원, 78자와 47자, 생성·인용의 점검 조건을 대조했다. Context Engine의 Experimental 표시를 확인했다. 영어 단답과 설명형이 달라 C26·V09는 보류한다. 320·1280px 일반 진입·언어 전환·요점 링크와 직행·표를 확인했다. 별도 조작형 웹 실습은 없다. V04·05·07 및 실제 독자와 최종 승인은 미확인이다. [공식 근거·실험과 반론](batch97-review.md).

## 2026-12-26 · 단일 실행 범위와 요점 번역 재심

- V04 search/07-context-assembly.md · 정의·구현·관측을 나누고 효과 주장 없이 arXiv 문헌을 가설로만 인용한다. [123회차](batch123-review.md)
- V09 search/07-context-assembly.md · 한영 요점의 결정·사례·첫 기록·전환 조건이 같다(영어 조건문 복원 뒤). 기대 Y인 전이 질문에 31b 단답·설명형이 한영 Y로 두 회차 같았다. 320·1280px 한영 화면을 확인했다. 모델 대리 독해이며 실제 독자는 미확인이다.
