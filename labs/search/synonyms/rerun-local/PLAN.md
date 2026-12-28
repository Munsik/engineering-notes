# 동의어 실험 A–H를 독립 로컬 9.6.0 두 곳에서 반복하는 계획 (2026-12-27, 실행 전 기록)

대상: [검색 05](https://munsik.github.io/engineering-notes/search/05-synonyms/). 원래 실험 A–G는 로컬 9.5.7에서, H는 ECH 9.5.5에서 한 번씩 실행했고 `../results/exp_*.json`은 응답 일부만 뽑은 요약이다. 로컬에 9.5.x 이미지가 없으므로 이번 실행은 9.6.0에서의 새 측정이며 원래 결과를 대체하지 않는다. 원래 결과 파일은 바꾸지 않는다.

## 환경
- `docker.elastic.co/elasticsearch/elasticsearch:9.6.0` 로컬 이미지(`--pull never`), analysis-nori 9.6.0은 2026-12-20에 받아 둔 로컬 zip(sha512 `42da7d07…0608f76`, `labs/editorial-103/field-visibility/trial.py`와 같은 값)을 설치한다. 새 다운로드 없음.
- 단일 노드, Basic, security·ML 끔, 1 vCPU, 힙 1 GB, 메모리 3400 MB, 루프백 포트, 볼륨 없음([node.sh](node.sh)). 원래 9.5.7 기록(Basic, vCPU 1개, 힙 1 GB, 보안 끔)에 맞췄다.
- env1을 지운(`docker rm -fv`) 뒤 새 이름의 env2를 만든다. 두 환경은 같은 호스트의 순차 실행이다.

## 요청
- [drive.py](drive.py)가 `../run.py`를 바꾸지 않고 불러 A부터 H까지 원래 순서로 실행한다. `common.es`를 감싸 모든 요청과 응답 원문을 `calls.jsonl`에 남기고, `save`를 출력 폴더로 돌린다. 코드 해시, python·requests 버전, `GET /`, 플러그인, 라이선스, 힙, breaker 기본값을 `environment.json`에 남긴다.
- 이어서 대조 네 개를 실행한다(원래 실험에 없던 추가 요청):
  - a1: 실험 A의 `mixed` + `lenient: false` 색인을 같은 설정으로 다시 만들고 `_cluster/allocation/explain` 원문을 남긴다.
  - c0: 실험 C에서 `lenient`만 기본값으로 둔다.
  - d1: 실험 D에서 r2만 `의, 에서`로 바꾼다.
  - h1: 실험 H의 `검증용규칙, 시험규칙`을 `lenient` 기본값 검증 색인에 넣는다.

## 기대값 ([compare.py](compare.py)가 환경마다 판정)
1. A–H의 판정 필드가 원래 `exp_*.json`과 같다. 판정에서 빼는 것: 시간(ms), `memory_size_in_bytes`, `_env`, 응답 본문 전체.
2. 응답 본문은 다음 필드로 판정한다.
   - B: `result` created, `failed` 0, `lab-syn-live`의 `ko_search` reload.
   - C: `result` created, `failed` 1, 가장 안쪽 이유 `term: 그리고 was completely eliminated by analyzer`.
   - F: reload `failed` 0.
   - G: 오류 문구에 `analyzer [a] contains filters [s] that are not allowed to run in index time mode` 포함.
   - H: request cache hit/miss/evictions가 원래 값과 같음.
3. 시간에 민감한 항목: C의 4단계(규칙 삭제 2초 뒤 health)는 원래 red였다. green이 나오면 실패가 아니라 편차로 기록한다.
4. 대조는 가설만 적고 결과를 그대로 보고한다.
   - c0: `failed` 0, 재오픈 green, 검색 1.
   - d1: `failed` 0, green, `에서` 토큰 `[]`.
   - h1: `failed` 0.
   - a1: 할당 실패 이유에 동의어 규칙이 언급됨.
5. 기록만: env1과 env2의 판정 필드와 대조 결과가 서로 같은지.

## 판단 규칙과 철회 기준
- 두 환경 모두 기대값 1–2를 충족하는 표와 문장에만 "9.6.0 독립 두 환경에서 같은 결과"를 덧붙인다. 9.5.7·ECH 값은 원래 한 번 실행한 요약이라고 표시를 유지한다. 이 경우 C12·C13을 근거로 볼 수 있는지는 기록표에서 판단한다.
- 어느 환경에서든 필드가 다르면 그 표나 문장은 "9.5.7(또는 ECH 9.5.5)에서 한 번"으로 범위를 줄이고 9.6.0 결과는 별도 문장으로 적는다.
  - A 토큰: 본문 KO 214–220 / EN 211–217.
  - A strict: KO 210 / EN 207.
  - C 표: KO 231–242 / EN 228–239.
  - E 표: KO 319–326 / EN 316–323.
  - G 문구: KO 69 / EN 66.
  - H: KO 121·184·206 / EN 118·181·203.
- d1에서 실패가 보고되면 KO 211 / EN 208의 `lenient: true` 칸에서 `의, 에서`를 뺀다. 두 환경 모두 가설대로이면 9.6.0 결과로 적는다.
- c0가 가설과 다르면 KO 245 / EN 242의 첫 항목을 실험 D의 관측으로 줄인다.
- h1은 두 환경이 같을 때만 KO 212 / EN 209 "시험하지 않음" 칸에 9.6.0 결과로 적는다.
- env1과 env2가 다른 항목은 두 값을 모두 적고 "같음"이라고 쓰지 않는다.
- 결과와 무관하게 범위를 표시할 곳:
  - KO 18·19·21·206·211·239·355 / EN 15·16·18·203·208·236·352.
  - 콘솔 응답 미보존, 9.6.0 일괄 반영의 두 회차는 노드 하나, C 5단계는 2초 뒤 한 번 확인.
- 콘솔(`05-synonyms.console`)과 Kibana 화면은 반복하지 않는다.

## 실행 뒤 기록
- 첫 판정에서 `compare.py`의 `strip()`이 tuple과 set을 합치다 TypeError로 멈췄다. 결과 수집은 끝난 뒤였다. `set(...)`로 고쳐 다시 판정했고, 판정 기준은 바꾸지 않았다.
