# 검색 컬렉션 화면 캡처

`src/content/docs/search/` 글에 넣은 Kibana 실제 화면입니다. 캡처 규칙은 `engineering-notes-writing` 스킬 4절을 따릅니다.

- 캡처: 2026-11-29, lab ECH 9.5.5(Kibana 다크 테마), built-in browser
- 파일: `src/assets/search/`, jpg, 가로 최대 1280px
- 노드 ID가 보이는 곳(Search Profiler의 shard 이름, Query activity의 Task ID)은 흐리게 처리했습니다.

## 캡처한 lab 상태

글의 이름을 그대로 쓰고, 캡처가 끝난 뒤 모두 지웠습니다.

| 객체 | 내용 |
| --- | --- |
| `lab-logs` | `labs/search/query-dsl/run.py`의 명시 매핑(`message`는 `match_only_text`), synthetic 로그 6만 건, 최근 3시간 |
| `lab-map-dynamic` | 같은 생성기 5천 건, 매핑 없이 적재 |
| `lab-cat-discard` | 한국어 카탈로그 1만 건, Nori `discard` analyzer |
| `lab-syn-domain`, `lab-syn-brand`, `lab-syn-multi` | `labs/search/synonyms/run.py` 실험 F와 같은 구성 |
| data view `lab-logs` | time field `@timestamp` |

## 목록

| # | 글 | 절 | 파일 | 화면 |
| --- | --- | --- | --- | --- |
| 1 | 01 | 일곱 가지 언어 | `discover-language-switch.jpg` | Discover의 Filter language 메뉴(KQL, Lucene)와 "Query in ES\|QL" 버튼 |
| 2 | 01 | 실측: 같은 조건을 언어별로 쓰기 | `discover-esql-kql-function.jpg` | ES\|QL 편집기에서 `KQL()`로 감싼 조건과 건수 |
| 3 | 01 | 기능별로 받는 언어 | `es-query-rule-query-type.jpg` | Elasticsearch query rule의 query 유형 선택 |
| 4 | 02 | query cache가 실제로 걸리는 조건 | `search-profiler-must-filter.jpg` | Search Profiler. `must`는 `+`, `filter`는 `#` |
| 5 | 02 | 매핑이 검색을 바꾸는 지점 | `index-mapping-dynamic-host.jpg` | `lab-map-dynamic` Mappings 탭의 `host.name`, `host.ip` |
| 6 | 03 | Lucene pushdown | `esql-documents-processed.jpg` | 계산한 열 조건과 필드 조건의 "documents processed" 비교(두 화면을 위아래로 붙임) |
| 7 | 03 | 느린 query 찾기 | `esql-inspect-statistics.jpg` | Discover Inspect의 Statistics 탭 |
| 8 | 03 | 느린 query 찾기 | `query-activity.jpg` | Query activity(9.4 preview)에 실행 중인 query가 보이는 화면 |
| 9 | 04 | analyzer의 구조 | `analyze-nori-explain.jpg` | `_analyze`의 `attributes`, `explain` 결과 |
| 10 | 04 | 품사 필터와 기본 stoptags | `analyze-xpn-removed.jpg` | 기본 `nori`로 "비정상 종료와 재시작"을 분석한 결과 |
| 11 | 05 | search-time synonym과 Synonyms API | `synonyms-ui-set.jpg` | Kibana Synonyms 화면의 set과 rule |
| 12 | 05 | 구성 | `validate-query-synonym.jpg` | `_validate/query?explain`의 `Synonym(...)` |
| 13 | 05 | rule 형식 | `synonyms-ui-rule-type.jpg` | rule 추가 시 Equivalent, Explicit 선택 |

## 캡처하지 않은 것

- 03의 `profile: true` 응답 전체: JSON이 길어 본문 표와 `labs/search/esql/results/exp_b.json`이 읽기 쉽습니다.
- 05의 RED index 상태: 일부러 index를 열지 못하게 만드는 절차라 본문 표와 `exp_c.json`으로 대신합니다.

## 다시 찍을 때

Kibana 버전이 바뀌어 화면이 달라지면 위 lab 상태를 같은 이름으로 만들고 같은 파일 이름으로 덮어씁니다. 영어판은 같은 이미지를 쓰고 alt만 번역합니다.
