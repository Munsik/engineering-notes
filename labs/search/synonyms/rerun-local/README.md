# 동의어 실험 A–H를 독립 로컬 9.6.0 두 곳에서 반복 (2026-12-27)

[검색 05](https://munsik.github.io/engineering-notes/search/05-synonyms/)의 실험 A–G(로컬 9.5.7)와 H(ECH 9.5.5)는 한 번씩 실행했고 결과 파일은 응답 일부만 뽑은 요약입니다. 같은 코드(`../run.py`, 바꾸지 않음)를 서로 독립인 새 로컬 Elasticsearch 9.6.0 노드 두 곳에서 차례로 실행하고 응답 원문을 남겼습니다. 기대값과 철회 기준은 실행 전에 [PLAN.md](PLAN.md)에 적었습니다. 9.6.0의 새 측정이므로 원래 9.5.7·ECH 결과를 대체하지 않습니다.

- 환경: 로컬 이미지(`--pull never`), 로컬에 보관한 analysis-nori 9.6.0(sha512 확인), 단일 노드, Basic(active 확인), security·ML 끔, 1 vCPU, 힙 1 GB, 루프백 포트, 볼륨 없음([node.sh](node.sh)). env1을 지운 뒤 env2를 만들었습니다.
- 실행: [drive.py](drive.py)가 `run.py`의 A–H를 원래 순서로 부르고 모든 요청·응답을 `results/envN/calls.jsonl`에 남겼습니다. 이어서 사전 등록한 대조 네 개를 실행했습니다. 환경과 코드 해시는 `results/envN/environment.json`에 있습니다.
- 판정: [compare.py](compare.py) → `results/compare.json`. 오프라인에서 두 번 실행해 출력이 같았습니다.

## 결과

- A–H: 두 환경 모두 판정 필드가 원래 결과 파일과 같았습니다(실패 0). 실험 C의 4단계(규칙 삭제 2초 뒤)도 red였습니다. 두 환경의 판정 필드는 서로 같았습니다.
  - 응답 본문 판정: B의 `ko_search` reload·실패 0, C의 실패 1과 `term: 그리고 was completely eliminated by analyzer`, F reload 실패 0, G의 index time mode 문구, H의 request cache hit 1→2·miss 1.
- 대조(원래 실험에 없던 요청). 두 환경 모두 가설과 같았습니다.
  - a1: `mixed` + `lenient: false` 색인은 red이고, 할당 실패 원인은 `term: 노트북 analyzed to a token (노트) with position increment != 1 (got: 0)` → `Invalid synonym rule at line 1`이었습니다.
  - c0: 실험 C에서 `lenient`만 기본값으로 두면 같은 규칙 추가가 실패 0, 닫았다 연 뒤 green, 검색 1이었습니다.
  - d1: 실험 D에서 규칙만 `의, 에서`로 바꾸면 실패 0, green, `에서` 토큰 `[]`였습니다.
  - h1: `검증용규칙, 시험규칙`을 `lenient` 기본값 검증 색인에 넣으면 실패 0이었습니다.

반복하지 않은 것: `05-synonyms.console`의 ECH 실행, Kibana 화면, 9.5.7·ECH 9.5.5 자체.
