# English glossary

Terms that repeat across pages. Technical terms that are already English in the Korean pages stay as they are and are not listed here. Review this list first; it decides most of the tone of the English pages.

## Site structure

| Korean | English | Note |
| --- | --- | --- |
| 영역 | area | Elastic Stack is an area |
| 컬렉션 | collection | |
| 영역 개요 | Area overview | sidebar label |
| 개요 | Overview | collection index `sidebar.label` |
| 구성 (컬렉션 개요의 절) | Contents | |
| 자주 묻는 질문 | FAQ | |
| 읽는 순서 | Reading order | |
| 판단 기준 (절 제목) | Decision guide | |
| 참고 문서 | References | |
| 다음에 쓸 글 | Coming next | home |
| 현장 사례 하나 | a case from the field | not "a field case" |

## Collection titles

| Korean | English |
| --- | --- |
| 데이터 설계 | Data design |
| 수집 | Ingest |
| 안정성 운영 | Operations |
| 변경 관리 | Change management |
| Anomaly Detection in Production | Anomaly Detection in Production |
| 검색 | Search |

## Recurring labels

| Korean | English | Note |
| --- | --- | --- |
| 기준 (글 맨 위 블록) | Scope | `:::note[Scope]`. "Baseline" is kept for comparison baselines in the text (03) |
| 실측 | measured / Measured: | heading prefix "실측:" becomes "Measured:" |
| 실측 환경 | test environment | |
| 확인 필요 | (unverified) | |
| 로컬 9.5.5 확인 | verified on a local 9.5.5 node | |
| 공식 문서 | the official documentation | |
| 제가 쓰는 방법입니다 | This is the approach I use. | first person for judgment only |
| 현장 사례 | in the field / field cases | |
| 권장 | recommended / Recommendation | table header "권장" becomes "Recommendation" |
| 쓰는 상황 | When to use | table header |
| 증상 / 원인 / 조치 | Symptom / Cause / Fix | |
| 이상 징후 | Warning sign | |

## Operations vocabulary

| Korean | English | Note |
| --- | --- | --- |
| 변경 관리 | change management | |
| 작업 시간 | change window | |
| 소스 | source | |
| 수집기 | collector | Elastic Agent, Logstash, Beats |
| 적재 | indexing / ingest | "적재 속도" = indexing throughput |
| 무거운 query | expensive query | matches Elasticsearch's own term |
| 성능 저하 | slowdown | |
| 복사본 | copy (shard copy) | |
| 재처리 | reprocessing | |
| 시간 범위 | time range | |
| 보관 기간 | retention period | |
| 생명주기 | lifecycle | |
| 폐쇄망 | air-gapped network | common in Korean finance, manufacturing and public sector |
| 반출 심의 | data export review | approval needed to take files out of a closed network |
| 보안성 심의 | security review | a customer's internal review of a product's security controls before it is approved for use |
| 운영 조직 / 보안 조직 | operations team / security team | |
| 고객사 | customer | no customer names, industry level only |

## Search vocabulary

| Korean | English | Note |
| --- | --- | --- |
| 검색 효율화 / 검색 품질 | search efficiency / search quality | |
| 사용자 사전 | user dictionary | |
| 품사 필터 | part-of-speech filter | `nori_part_of_speech` |
| 형태소, 형태소 분석기 | morpheme, morphological analyzer | |
| 복합명사 | compound noun | |
| 조사 / 어미 / 접두사 | particle / ending / prefix | |
| 재색인 | reindex | |
| 검증 index, 검증 set | validation index, validation set | 05 |
| 운영 set | production set | 05 |
| 구 검색 | phrase search | |
| 명시 매핑 | explicit mapping | |
| 실험 H (보완 실측) | experiment H (follow-up measurement) | labs/search |
| 정답 (검색 결과 비교 표) | expected (count) | 04 |

Korean example words in tables and code stay in Korean. Add a short English gloss in parentheses the first time a reader needs the meaning to follow the point.

## Security vocabulary

Choose the term that describes the evidence in this workflow. Preserve exact product labels and field names. Explain an unfamiliar abbreviation when a reader first needs it.

| Korean | English | What to check |
| --- | --- | --- |
| 핵심 판단 | Key takeaway | Fixed label for the article's practical decision. |
| 관제 분석가 | SOC analyst | Spell out security operations center (SOC) on first use for a general audience. |
| 이벤트 / 경보 | event / alert | A recorded event may never trigger an alert. |
| 오탐 / 미탐 | false positive / false negative | State what counts as a violation and what the test counted. Use “missed violation” in plain prose when appropriate. |
| 판단 보류 | unresolved / hold for review | Use “unresolved” for an unknown outcome. Use “hold” only when someone can pause the action. |
| 거절 / 차단 확인 | denied / confirmed blocked | A denial records a decision. Check the downstream result before claiming a block. |
| 권한 회수 | revoke access | Name the permission or session when it matters. |
| 거래 대사 | reconcile transactions | Name both records being compared, such as the restored ledger and the closing statement. |
| 원장 / 감사 로그 | ledger / audit log | Identify the record of transactions and the history of actions separately. |
| 반출 승인 | export approval | Specify data export on first use if the context is ambiguous. |

## Number formats

| Korean | English |
| --- | --- |
| 1만 건 | 10,000 documents |
| 30만 건 | 300,000 documents |
| 2억 건 | 200 million documents |
| 1천 건당 | per 1,000 documents |
| 3분의 2 | two thirds |
