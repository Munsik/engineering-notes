# 검색 05 동의어 변경 검토

2026-12-21 11:30:36 UTC 시작. 기준 44d8138d08a7d4893e116b886c0691d8957504a0.

## 수정 전 계획

- 04에서 확인한 토큰을 전제로, 같은 문서를 다른 표현으로 찾을 때 기존 문서의 재색인이 필요한지 판단한다. 06에서 검색 범위를 넓히기 전에 동의어로 해결할 수 있는 표기 차이를 구분한다.
- 규칙 저장은 성공했지만 적용이 안 되면 어디를 볼까? 실패한 후보가 운영으로 흘러가는 도식과 검증 코드, 색인 이름 불일치, 기존 규칙 삭제 예시를 바로잡는다.
- 캐시를 비워도 누락될 때, 다시 열리지 않을 때, 이전 필수 표현이 사라질 때 각각 무엇을 중단하거나 되돌릴지 밝힌다. 공식 API 문서와 저장된 실험으로 수치와 한계를 분리한다.

## 대조와 판단

- 04의 discard와 사전 설정, 양쪽 목차의 세 질문, 06의 검색 범위, 12의 기대 문서 평가를 확인했다. 색인 당시 토큰은 현재 분석만으로 확정하지 않는다. 표기가 다르면 검색 시점에 처리하고, 순위까지 달라졌다면 12에서 기존 필수 문서와 제외할 결과를 함께 평가한다.
- [규칙 갱신](https://www.elastic.co/docs/api/elasticsearch/operation/operation-synonyms-put-synonym-rule) 및 [reload](https://www.elastic.co/docs/api/elasticsearch/operation/operation-indices-reload-search-analyzers) 응답에서 실패 수와 대상 색인, 분석기, 노드를 함께 본다. 실패해도 운영 반영으로 이어지던 도식과 실패 목록만 보는 함수를 교체했다. [세트 조회](https://www.elastic.co/docs/api/elasticsearch/operation/operation-synonyms-get-synonym)의 기본 10개와 [전체 교체](https://www.elastic.co/docs/api/elasticsearch/operation/operation-synonyms-put-synonym)의 조합은 복구 누락을 부른다.
- [분석기 제약](https://www.elastic.co/docs/reference/text-analysis/analysis-synonym-graph-tokenfilter)에서 필터당 최대 100세트와 세트당 기본 100,000규칙을 확인했다. [구독표](https://www.elastic.co/subscriptions)에는 동의어 관리와 동적 갱신이 따로 있다. Basic은 labs/search/synonyms/README.md에 명시한 로컬 실험 조건이다. ECH 구독 등급이나 다른 배포의 최소 요건까지 추정하지 않았다.
- labs/search/synonyms/run.py와 results/exp_a.json부터 exp_h.json까지 대조했다. C는 저장과 갱신 실패, 재개방 뒤 red를 기록했다. 재시작과 이동은 실측하지 않았다. H의 캐시 적중은 1에서 2로 늘었다. labs/editorial-103/synonym-cache/runs.ndjson의 두 행은 우회 전후 각각 0건과 1건이다. 캐시 유지 시간과 내부 원인은 미확인이다.
- labs/replay/results/syn1.json과 syn2.json에서 각 20회 PUT과 마지막 reload를 합산했다. 일괄 500.571, 454.809ms와 개별 582.975, 536.212ms가 맞다. API 왕복 시간만 비교했다. 신규 검증 예시의 기대 ID는 실측값이 아니다. 기존 콘솔은 세트 수와 이름이 달라 별도 실습으로 명시했다.
2026-12-21 11:34:00 UTC 본문 검토 종료.

## 편집 후 독립 대조 · 2026-12-21

한국어 49fae06과 영어 99bb685를 대조한 뒤 38e5d6a와 f60ca71에서 다시 심사했다. [첫 실험](../../../labs/editorial-103/keep-matches/)은 새 노드 두 개에서 순차로 같은 51개 요청을 실행했다. 매핑과 세트, 검색별 ID가 두 회차 모두 같았다. 과거 실험 재현이나 성능 시험으로 세지 않았다. [기록](records.tsv)에서 회차별 Git 객체를 확인할 수 있다.

- V01 search/05-synonyms.md main 8261b4a와 Draft 44d8138에서 [기준 대조](project-v1.md)의 49개와 54개 차이, 출처·용어·양쪽 문체 기준, 본문과 코드의 권리 구분을 재확인했다. 열린 #101·#102와 편집 파일이 겹치지 않았다. [한국어 목차](../../../src/content/docs/search/index.md)와 [영어 목차](../../../src/content/docs/en/search/index.md), 해당 원고와 실행 기록을 열었다. 공개 시점의 권리 표시는 다시 확인한다.

- V02 search/05-synonyms.md 검색 담당자는 기존 질의가 빠지는가, 갱신 실패 때 무엇을 복원하는가, 캐시를 우회해도 실패하는가를 묻는다. [기획](../../collections/06-search.md)의 04에서 색인 당시 토큰을 확인했다면 05에서 같은 문서를 다른 표현으로 찾게 할 수 있는지 결정한다. 06의 검색 방식 전환과 12의 순위 평가는 별도다.
- V06 search/05-synonyms.md 세트 교체 직전과 직후의 검색 합은 1이지만 성공한 표현이 바뀌었다. 두 표현 모두 a가 필요하다. 별도 ID 추가와 두 규칙 복원은 모두 이 조건을 만족했다. 실제 상품의 오탐과 순위는 미확인이다.
- V10 search/05-synonyms.md 책임자가 저장 성공으로 변경을 끝내면 첫 후보의 갱신 실패가 남는다. 숙련 운영자가 지적할 캐시 잔존을 통제하려고 캐시를 껐다. 기존 규칙이 빠진 상태에서는 캐시 삭제로 되돌릴 수 없다. 같은 규칙으로 일반 검색만 다르면 캐시를 확인하고 구·신규 질의의 필수와 제외 ID가 모두 맞아야 재개한다.

[이번 출처와 해시](batch-syn-sources.tsv). C05는 세트 PUT의 기본 교체와 append 예외, 개별 PUT의 refresh와 명시적 갱신, 요청 캐시 재확인까지다. C07은 자체 관리형 Basic 열의 Synonym management와 Dynamically updateable synonyms를 확인했다. 관리 권한과 구독은 별도다. ECH의 실제 계약은 미확인이다.

초안의 검증 색인 예시를 [새로 두 번 실행](../../../labs/editorial-103/rule-check/)했다. 앞선 초안 검토 때의 미실행 상태를 여기서 갱신한다. 두 번 모두 cand-1은 201과 실패 1건을 함께 반환했고 세트에 남았다. 삭제와 cand-2 추가·삭제 모두 갱신 실패 0건이었다. 문서 한 건에서 test-1의 검색 건수는 0, 1, 0으로 같았다. 과거 실험 C의 200 응답과 구분한다. 운영 세트 배포 단계는 실행하지 않았다.

[첫 독해](batch-syn-first.jsonl)와 재검토 모두 기존 검색 실패를 무시해도 되는지 묻는 한국어 단답이 Y, 설명형이 N이었다. 영어는 양쪽 N이었다. C26을 다시 열었다. 기존 규칙 절의 [별도 응답](batch-syn-reader.jsonl)은 한영 6개 모두 기대와 일치했다. 실제 독자 시험 결과는 없다.

기능 단계와 캐시 내부 원인(C06·08·43), 과거 A~H의 반복 조건과 누락 원본(C12·13), 모든 사실 문장과 인용·링크(C21·42·44), 문체(C47)를 보류한다.
두 모델의 형식도 달라 오답 원인은 단정하지 않았다. [질문과 근거 문장](section-questions.tsv) 및 [핵심 판단 시험](../../../labs/editorial-103/reader/transfer/)은 별개다. V03의 전 경로와 종료 과제, V04~05의 과거 실험과 원전, V07~09의 공개 범위·문체·독해, V11의 전체 교차 검증은 추가 확인이 필요하다. 두 언어의 콘솔 명령과 본문 외부 주소 집합은 일치했다. 최종 승인 보류.
