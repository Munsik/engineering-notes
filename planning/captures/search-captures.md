# 검색 컬렉션 화면 캡처 목록

`src/content/docs/search/` 글에 넣을 Kibana 실제 화면 목록입니다. 캡처 규칙은 `engineering-notes-writing` 스킬 4절을 따릅니다.

- 저장 위치: `src/assets/search/`, jpg, 내용을 알 수 있는 파일 이름
- lab 객체 이름은 글과 `labs/search/`의 이름을 그대로 씁니다(`lab-logs`, `lab-cat-discard`, `lab-syn-*` 등). 고객 환경처럼 보이는 이름은 쓰지 않습니다.
- 캡처 전에 계정명, 개인정보, 배포 ID가 화면에 없는지 확인하고 필요한 영역만 자릅니다.
- 본문 삽입 형식: `![화면에서 무엇을 봐야 하는지 한 문장.](../../../assets/search/<파일>.jpg)`
- 넣을 위치는 "절" 열의 제목 아래, "넣을 위치" 열의 문단 뒤입니다.
- 기준 버전: Kibana 9.5.x.

## 준비할 lab 상태

1. `labs/search/query-dsl/run.py --load`로 `lab-logs` 적재(캡처만 할 때는 `N=100000`이면 충분). 시각이 최근 3시간이므로 Discover 시간 범위를 Last 4 hours로 둠
2. `lab-logs`용 data view(`lab-logs`, time field `@timestamp`)
3. `labs/search/korean-analysis/run.py --exp C`로 `lab-cat-discard` 생성(10만 건, analysis-nori 필요)
4. `labs/search/synonyms/run.py --exp F`로 `lab-syn-domain`, `lab-syn-brand` set과 `lab-syn-multi` index 생성

## 목록

| # | 글 | 절 | 넣을 위치(이 문단 뒤) | 파일 이름 | 캡처할 화면 | alt 예시 |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | 01 | 일곱 가지 언어 | "KQL은 Kibana에서만 쓰는 언어로 알려져 있지만..." 문단 | `discover-language-switch.jpg` | Discover 검색창 왼쪽의 언어 메뉴를 연 화면. KQL, Lucene, ES\|QL 전환 항목이 보이게 | Discover의 언어 메뉴. 같은 화면에서 KQL, Lucene, ES\|QL을 바꿔 씁니다. |
| 2 | 01 | 실측: 같은 조건을 언어별로 쓰기 | 표 다음 "조건을 받는 필드가 `keyword`와 숫자일 때는..." 문단 | `discover-esql-kql-function.jpg` | ES\|QL 모드 Discover에서 `FROM lab-logs \| WHERE KQL("""service.name: "payment" and log.level: ("ERROR" or "WARN")""") \| STATS c = COUNT(*)` 실행 결과 | ES\|QL 안에서 KQL 문자열을 그대로 쓴 결과. KQL 검색창과 같은 건수가 나옵니다. |
| 3 | 01 | 기능별로 받는 언어 | 표 다음 문단 | `es-query-rule-query-type.jpg` | Stack Management, Rules, Create rule, Elasticsearch query의 query 유형 선택(KQL or Lucene, Query DSL, ES\|QL) | Elasticsearch query rule의 query 유형. 같은 rule 유형 안에서 네 가지 언어를 고릅니다. |
| 4 | 02 | query cache가 실제로 걸리는 조건 | `must`, `filter` 비교 표 다음 문단 | `search-profiler-must-filter.jpg` | Dev Tools, Search Profiler에서 같은 조건을 `must`와 `filter`로 각각 profile한 결과. query 종류별 시간 막대가 보이게 | Search Profiler. 같은 조건도 `must`에서는 점수를 계산하는 query로, `filter`에서는 점수 없는 query로 실행됩니다. |
| 5 | 02 | 매핑이 검색을 바꾸는 지점 | 세 가지 매핑 비교 표 바로 뒤 | `index-mapping-dynamic-host-name.jpg` | Index Management, `lab-map-dynamic`의 Mappings 탭에서 `host.name`이 `text`와 `.keyword`(ignore_above 256)로 잡힌 부분 | 매핑 없이 넣은 index의 `host.name`. `text`와 `.keyword` 두 필드로 만들어졌습니다. |
| 6 | 03 | Lucene pushdown | pushdown 표 다음 문단 | `esql-inspect-request.jpg` | ES\|QL 모드 Discover에서 `EVAL` 뒤 `WHERE` query를 실행하고 Inspect, Requests, Statistics를 연 화면. query 시간이 보이게 | Discover Inspect 패널. Elasticsearch가 query를 처리한 시간과 Kibana가 그린 시간을 나눠 봅니다. |
| 7 | 03 | 느린 query 찾기 | 표 바로 뒤 | `query-activity.jpg` | Stack Management, Query activity(9.4 preview)에서 실행 중인 ES\|QL query 목록과 취소 버튼. 긴 query는 `DISSECT` 실험 query를 반복 실행해 만듦 | Query activity. 실행 중인 query를 언어와 관계없이 보고 취소합니다. |
| 8 | 04 | analyzer의 구조 | `_analyze` 코드 블록 뒤 | `analyze-nori-explain.jpg` | Dev Tools에서 본문의 `_analyze`(`attributes`, `explain`) 실행 결과. token별 `posType`, `leftPOS`가 보이게 | `_analyze` 결과. Nori가 붙인 품사를 보고 어느 token이 품사 필터에서 빠질지 판단합니다. |
| 9 | 04 | 품사 필터와 기본 stoptags | "비급여", "비정상" 표 다음 문단 | `analyze-xpn-removed.jpg` | Dev Tools에서 `{"analyzer": "nori", "text": "비정상 종료와 재시작"}` 결과(정상, 종료, 시작) | 기본 `nori` analyzer가 접두사 "비"를 지워 "비정상"이 "정상"이 됩니다. |
| 10 | 05 | search-time synonym과 Synonyms API | 구성 코드 블록 뒤 | `synonyms-ui-set.jpg` | Kibana Synonyms 화면에서 `lab-syn-brand` set을 연 화면. rule ID와 rule 목록이 보이게 | Kibana Synonyms 화면. API로 만든 set과 같은 rule을 화면에서 보고 고칩니다. |
| 11 | 05 | 재색인 없이 바뀌는지 | `PUT _synonyms/lab-syn-b/r2` 코드 블록 뒤 | `synonyms-ui-add-rule.jpg` | Synonyms 화면에서 equivalent rule(`갤럭시, galaxy`)을 추가하는 입력 화면 | Synonyms 화면에서 rule을 추가하면 이 set을 쓰는 search analyzer가 바로 reload됩니다. |
| 12 | 05 | Nori와 같이 쓸 때 rule이 빠지는 조건 | `decompound_mode`별 표 다음 문단 | `validate-query-synonym.jpg` | Dev Tools에서 `GET lab-syn-multi/_validate/query?explain` 결과. `Synonym(title:galaxy title:갤럭시)`가 보이게 | `_validate/query` 결과. rule이 적용되면 검색어가 `Synonym(...)` query로 바뀝니다. |

## 캡처하지 않는 것

- 03의 `profile: true` 응답 전체: JSON이 길어 화면보다 본문 표와 `labs/search/esql/results/exp_b.json`이 읽기 쉽습니다.
- 05의 RED index 상태: 일부러 index를 열지 못하게 만드는 절차라 lab에서도 캡처 뒤 복구가 필요합니다. 본문 표와 `exp_c.json`으로 충분합니다.
