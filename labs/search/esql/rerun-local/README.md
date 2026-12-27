# 9.6 runtime search 콘솔을 로컬 9.6.0 노드 두 곳에서 반복 (2026-12-27)

[검색 03](https://munsik.github.io/engineering-notes/search/03-esql/)의 위치 제한·option·analyzer 표는 2026-12-14 ECH 9.6.0에서 한 번 확인했고 [콘솔](../../console/03-esql-runtime-search-96.console) 주석만 남아 있었습니다. 같은 요청을 서로 독립인 새 로컬 노드 두 곳에서 두 번씩 보냈습니다. 계획은 실행 전에 [PLAN.md](PLAN.md)에 적었습니다.

- 환경: Elasticsearch 9.6.0 로컬 이미지(`--pull never`), 단일 노드, security·ML 끔, 루프백 포트, 볼륨 없음([node.sh](../../../change/upgrade-95-96/rerun-local/node.sh)). 라이선스 조회는 기동 직후라 비어 있어 등급을 기록하지 못했습니다(기본 self-generated 설정).
- 결과: `results/node1/`, `results/node2/`의 `round1.json`, `round2.json`(요청, 주석, 상태, 응답 원문).

## 결과

- 콘솔 요청 17개의 결과가 두 노드·두 회차 모두 주석과 같았습니다: 오류, 오류, 1행, 0, 1, 1, 오류, 1, 1, 0, 1, 0, 1, `_score` 3.0, 1, 0, 400. 오류는 모두 HTTP 400이었습니다. 메시지는 "[MATCH] function cannot be used after STATS(또는 LIMIT) when it targets an indexed field", "[analyzer] option is not supported for [TO_TEXT] on index-mapped field [message]"였습니다.
- 사전 등록한 대조는 기대와 달랐습니다. `TO_TEXT("Pools", {"analyzer":"english"})`와 `{"analyzer":"standard"}`에 `MATCH(s, "pool")`을 적용하자 두 노드·두 회차 모두 0건이었습니다(기대: english 1, standard 0). 상수를 넣은 식이라 필드 값에서 만든 식과 같은지는 이 시험으로 알 수 없습니다.
- 실험 A–G(9.5.7)와 H(ECH 9.5.5)는 로컬에 9.5.x 이미지가 없어 반복하지 않았습니다.
