# 클러스터가 거절하는 검색은 무엇인가

[English](README.md) · [1회](raw/run1.jsonl) · [2회](raw/run2.jsonl)

Python 3, Docker와 로컬 이미지 `docker.elastic.co/elasticsearch/elasticsearch:9.6.0`을 준비하고 이 디렉터리에서 실행합니다. 매번 새 출력 경로를 사용하세요. 회차마다 외부 네트워크와 포트 공개 없이 새 Basic 노드를 만들고 종료 시 제거합니다. 보안은 끄고 CPU 2개, 메모리 2160 MiB, 힙 768 MiB를 할당합니다.

```sh
python3 -B check.py
python3 -B run.py fresh
python3 -B check.py fresh
```

회차마다 복제본 없이 기본 샤드 하나에 같은 시각으로 service-1, api-1, service-2를 넣었습니다. 각 값을 색인한 keyword(name), doc values만 있는 keyword(name.dv), wildcard 필드(name.pattern)에 담았습니다. 정확한 값은 service-1, 패턴은 *-1로 검색했습니다. 표의 숫자는 일치한 문서 수이고 HTTP 표시는 오류입니다. 열은 search.allow_expensive_queries에 넣은 값입니다. null은 직접 지정한 값을 지웁니다.

| Request / 요청 | true | false | null |
| --- | --- | --- | --- |
| term · name | 1 | 1 | 1 |
| term · name.dv | 1 | HTTP 400 | 1 |
| wildcard · name | 2 | HTTP 400 | 2 |
| wildcard · name.pattern | 2 | 2 | 2 |

12칸 모두 두 회차 결과가 같았습니다. 설정을 원복하고 search.max_buckets를 2로 낮추자 버킷 2개는 성공하고 3개는 HTTP 400이었습니다. composite는 2개, 1개, 0개 순서로 키를 반환했습니다. PIT에서 시각만 넘기면 빈 페이지가 왔고 전체 정렬값을 쓰면 세 ID를 모두 읽었습니다. 건수와 HTTP 상태 코드의 회차 간 차이는 0이었습니다. 지연이나 힙 절감량은 판단하지 않습니다. 각 격리 노드의 PIT는 마지막에 닫았습니다.

검증기는 [과거 로컬 요청](../../repeat-96/local-restart.json)과 [Hosted 집계](../../repeat-96/ech-aggregation.json)를 따로 읽습니다. 과거 [생성 코드](../../repeat-96/console.py)는 고정 키를 사용했고 해당 키가 기록된 응답과 일치하는지 확인했습니다. 새 코드는 응답의 after_key를 다음 요청에 직접 넘깁니다.
