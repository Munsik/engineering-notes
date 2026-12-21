# 검색 05 · 새 표현을 추가할 때 기존 검색 결과 지키기

2026-12-22 착수. 기준 8fa24e4d5a95a0f16aa3111ecf60c51da0346a90. 이번 편집 전 계획.

검색 담당자는 세트 변경 뒤 배포를 계속할지 결정한다. 새 검색어로 문서가 보이면 기존 검색어도 보존됐는가? 합계가 유지되면 무엇을 더 대조해야 할까? 저장 성공과 분석기 갱신 성공은 어떻게 구별할까? 04에서 토큰 분리를 확인했다. 05에서는 규칙별로 기대했던 ID를 비교한다. 06의 후보 검색 방식과 12의 순위 평가는 결정하지 않는다. 기존 실험의 단건 추가와 세트 전체 교체를 대조하고 캐시 우회와 일반 요청이 다를 때의 조치를 양쪽에 맞춘다. 한국어 분석 결과를 영문 표본에서 추정하지 않는다.

편집 전 계획 08:33:35 KST, 한영 원고와 절 문항 08:36:26 KST. 두 언어의 기존 SHA-256을 대조한 뒤 편집했다. 아래는 분담 초안에서 대조한 범위다.

## 개정 후 대조

- V01 search/05-synonyms.md [검색 기획](../../collections/06-search.md), [한국어 색인](../../../src/content/docs/search/index.md), [영어 색인](../../../src/content/docs/en/search/index.md), [이전 검토](batch-syn-review.md)에 있는 기존 결정과 미확인을 대조했다.
- V02 search/05-synonyms.md 04에서 토큰을 확인한 담당자에게 규칙 교체 뒤 검색어별로 어떤 문서를 잃었는지 묻는다. 기존 규칙을 보존하고 캐시까지 점검하는 방법을 고친다. 검색 방식 선정과 순위 개선은 별도 판단이다.
- V03 search/05-synonyms.md 검색 결과가 없을 때부터 후보를 조합하고 평가하기까지 05는 단어가 제대로 나뉘었는데도 같은 상품을 못 찾을 때 읽는다. 독자는 기존·신규 표현별 기대 ID와 제외 ID, 일반 검색과 캐시 우회 결과, 복원한 규칙을 남긴다. 직접 진입해도 사전과 규칙 변경의 차이를 알리며 04 경로와 색인의 기존 절 주소를 유지했다. 표기 차이만으로 해결되지 않을 때 06의 검색 방식 검토로 넘긴다.
- V06 search/05-synonyms.md [보관 응답](../../../labs/editorial-103/keep-matches/) 두 회차에서 titles의 notebook과 portable 순으로 a·없음, 없음·a, a·a, a·없음, a·a였다. 합계가 하나인 앞 두 경우의 성공 질의가 다르다. 기존 규칙을 되살린 결과와 별도 ID로 추가한 결과가 일치했다. 누락으로 인한 매출 영향과 운영 복구는 미확인이다.
- V10 search/05-synonyms.md 검색 책임자가 합계를 유지했으니 배포를 계속하자고 할 때 기존 검색어로 찾지 못한 상품이 반례다. 시니어 운영자가 저장 응답만 확인하자고 할 때 [검증 색인](../../../labs/editorial-103/rule-check/)의 cand-1은 두 번 모두 HTTP 201인데도 갱신 한 건이 실패했다. cand-2 반영 전, 반영 후, 삭제 후는 두 번 모두 0건, test-1 한 건, 0건이다. 갱신과 검색 대조 중 하나라도 빼면 재개를 보류한다.
- C47 한국어에서 규칙과 세트, 분석기 용어를 정리하고 영어의 과장된 절 제목과 불필요한 일인칭을 줄였다. 예전 제목의 링크는 별도 앵커로 보존했다. 실험 C의 저장 요청에 적혀 있던 HTTP 200은 원본에 상태 코드가 없어 양쪽에서 삭제했다. result와 실패 수는 남겼다.

## 공식 문서와 과거 기록 · 2026-12-22

[세트 PUT](https://www.elastic.co/docs/api/elasticsearch/operation/operation-synonyms-put-synonym) Query parameters에서 append는 Stack 9.5 이상, 기본 false이며 true여도 같은 ID는 덮어쓴다. refresh는 Stack 9.1 이상, 기본 true다. [세트 GET](https://www.elastic.co/docs/api/elasticsearch/operation/operation-synonyms-get-synonym)의 size 기본값 10과 [규칙 PUT](https://www.elastic.co/docs/api/elasticsearch/operation/operation-synonyms-put-synonym-rule)의 규칙 ID를 구분했다. [분석기 갱신](https://www.elastic.co/docs/api/elasticsearch/operation/operation-indices-reload-search-analyzers) 뒤 요청 캐시를 비우고 일반 검색을 확인한다. [실험 C](../../../labs/search/synonyms/results/exp_c.json)는 저장 후 failed 1과 세트에 남은 두 규칙 및 재개방 뒤 red, [실험 H](../../../labs/search/synonyms/results/exp_h.json)는 갱신 직후 count 0과 검색 한 건, 요청 캐시를 비운 뒤 count 한 건을 기록했다. 단일 기록을 새 실행으로 세지 않았다.

[1회차](../../../labs/replay/results/syn1.json)와 [2회차](../../../labs/replay/results/syn2.json)의 PUT 각 20개를 십진수로 다시 합산했다. 일괄 갱신은 각각 486.400+14.171=500.571ms와 448.752+6.057=454.809ms, 개별 갱신은 582.975ms와 536.212ms였다. 회차 차이는 각각 45.762ms와 46.763ms다. 사용자 검색 지연, 새 부하 비교, 캐시 유지 원인은 미확인이다. 과거 Basic 환경과 Hosted 최소 구독은 구분한다. 전체 사실 문장의 출처와 적용 범위, 실제 초독자 검증은 승인하지 않았다.
08:37:33 KST 분담 검토 종료.

## 통합본 재심 · 2026-12-22

[실험 계획과 두 원본](../../../labs/editorial-103/restore-and-scope/) · [본문 출처와 대조값](batch-restore-sources.tsv) · [절별 응답](batch-restore-reader.jsonl) · [요점 전이](../../../labs/editorial-103/reader/transfer/)

편집을 중단한 세트에서 기본 응답만 복사해도 전체가 돌아온다는 가정을 시험했다. 11개 중 첫 페이지에는 10개만 있었고 그 배열만 복원한 세트에는 두 번 모두 r10이 없었다. 다음 페이지까지 포함하면 11개 ID와 내용이 모두 같았다. r10이 늘 마지막이라는 보장은 없으며 변경 중인 세트나 검색 품질은 시험하지 않았다. 다시 쓰기를 허용하기 전 기대한 문서와 제외 문서를 별도 질의로 확인한다.

[자체 관리](https://www.elastic.co/subscriptions)와 [Hosted](https://www.elastic.co/subscriptions/cloud)의 Dynamically updateable synonyms와 Synonym management는 별도 행이다. Trial에서 된 요청으로 최소 구독을 결정하지 않았다. [Weller 등, EACL Findings 2024](https://aclanthology.org/2024.findings-eacl.134/)의 검색기별 효과 차이는 생성 모델을 쓴 확장 연구다. 수동 규칙이나 복원 후 개선율의 증거로 옮기지 않는다.

C47만 새로 확인해 10→9건. C12·13은 과거 갱신·캐시 시험의 일부 단일 응답과 불완전한 과거 실행 환경을 이번 복원 실험으로 대체할 수 없어 남긴다. C26은 합계만 보고 재개할 수 없다는 설명형 양쪽과 영어 단답은 일치했으나 한국어 단답이 Y였다. 영어 자유 응답은 재시험은 짚었지만 제외 문서와 재개 조건은 답하지 않았다.

한영 각 세 절 문항은 모델이 여섯 번 모두 편집 판단과 일치했다. 설명과 단답은 모델도 달라 불일치 이유를 번역 탓으로 단정하지 않는다. 실제 초독자는 미확인이다. Chrome 320px·1280px에서 한영 표와 언어 이동, 본문 링크와 #key-takeaway 직접 진입, 그림 3개 로딩과 페이지 가로 넘침 0을 확인했다. 390px에서 한영 요점을 읽고 결정과 철회 조건을 대조했다. 이 비교는 본문과 실행 파일로 제공한다. 별도 대화형 실습의 초기화를 통과로 세지 않았다.

[54개 기준](matrix.tsv)의 C06·08·21·42·43·44는 배포별 상태, 확인 과제와 전체 문장별 인용의 대응을 재검토해야 한다. 링크 응답이나 파일 해시만으로 인용 내용이 입증되지 않는다. [추가 표](project-v1.tsv)의 V03을 보완하고 V01·02·06·10의 범위를 재확인했다. V04·05는 전체 원전과 경계·실패 조건, V07은 공개 시점 권리, V08·09·11은 독해와 양 언어 전체 대조를 남겼다. 한영 SHA-256은 두 표에 기록했다. 실험 19588ce, 한국어 d1f7bb1, 영어 400377b. 최종 승인 보류.
