# 동의어를 바꿨는데 이전 건수가 남을까?

[English](README.md) · [검색 05](../../../src/content/docs/search/05-synonyms.md) · [두 회차 기록](runs.ndjson) · [실행 코드](trial.py)

2026년 12월 20일(KST) Rancher Desktop(arm64)에서 Elasticsearch 9.6.0 컨테이너를 회차마다 새로 띄워 `laptop` 문서 한 건을 넣었다. 두 회차 모두 primary 하나, replica 없이 기본 요청 캐시를 사용했다. 자동 새로 고침은 끄고 문서를 넣을 때만 새로 고쳤다. 검색 분석기는 standard 토크나이저, lowercase 필터와 갱신 가능한 synonym graph 필터로 구성했다. `laptop, notebook` 규칙을 넣기 전후에 `notebook`을 반복해 검색했다. 다른 클라이언트의 쓰기는 없었다.

파일의 한 줄이 한 회차다. 요청별 배열은 일치 건수와 primary의 누적 캐시 적중·실패 횟수 순서다. `start`와 `updated`에는 두 카운터만 있다. 응답에서 확인에 필요한 필드만 남기고 인증 정보와 노드 ID는 제외했다. 두 회차의 값은 같았다.

| 요청 | 일치 | 적중 | 실패 |
| --- | ---: | ---: | ---: |
| 변경 전 count와 size 0을 반복한 뒤 | 각각 0 | 2 | 2 |
| 분석기를 다시 읽은 뒤 같은 count | 0 | 3 | 2 |
| 같은 size 0 검색 | 0 | 4 | 2 |
| `request_cache=false`로 size 0 검색 | 1 | 4 | 2 |
| size 10 검색 | 1 | 4 | 2 |
| 캐시 삭제 후 count와 size 0을 한 번씩 실행한 뒤 | 각각 1 | 4 | 4 |
| 두 요청을 다시 실행한 뒤 | 각각 1 | 6 | 4 |

캐시를 지우기 전에도 우회하면 문서를 찾았다. 이 조건에서 캐시의 영향을 분리해 확인했다. Nori의 동작, 이전 값이 남는 시간과 처리량은 측정하지 않았다. [기존 count](../../search/synonyms/results/exp_b.json)와 [ECH 비교](../../search/synonyms/results/exp_h.json)는 각각 별도 실험이다. ECH 기록에는 캐시를 지운 뒤의 size 10 결과가 없다.

여기서 `python3 -B trial.py`로 보관 결과를 오프라인에서 검사한다. 새로 실행하려면 Python 3.10 이상, Docker와 코드에 지정한 이미지가 로컬에 있어야 한다. `python3 -B trial.py --capture > fresh.ndjson`으로 두 회차를 실행한다. 각 노드는 CPU 하나, 메모리 2100 MiB, 힙 768 MiB를 사용한다. 외부 네트워크, 공개 포트와 호스트 마운트는 없다. 매회 실행 뒤 컨테이너를 제거한다. 기존 기록을 바꾸기 전에 항목별로 비교한다.

[캐시 대상](https://www.elastic.co/docs/deploy-manage/distributed-architecture/shard-request-cache) · [분석기를 다시 읽은 뒤 캐시 비우기](https://www.elastic.co/docs/api/elasticsearch/operation/operation-indices-reload-search-analyzers)
