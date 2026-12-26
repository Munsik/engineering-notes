# 조회한 이벤트와 대화의 수

[English](README.md) · [실행 전 기준](plan.ko.md) · [1회차](run1.json) · [2회차](run2.json)

이 디렉터리에서 Python 3.10 이상으로 실행한다. 첫 명령은 보존한 두 회차를 검산한다. 두 번째는 Docker와 [코드](trial.py)에 지정한 로컬 Elasticsearch 9.6.0 이미지로 두 회차를 새 파일에 남긴다. 매번 외부 네트워크를 끈 새 단일 노드 trial에서 CPU 1개, 힙 768 MiB, 메모리 한도 2,100 MiB를 사용했다. 각 기록에 이미지 ID와 요청·응답을 남겼다. 생성된 식별자와 소요 시간은 달라질 수 있다.

```sh
python3 -B trial.py
python3 -B trial.py --capture > fresh.jsonl
```

- 이벤트. 합성 문서 60건을 한 번에 색인했다. 두 정수 필드에 발생 시각과 50초 뒤로 가정한 검색 가능 시각을 적고 0·60·120·180초를 대입해 [범위 쿼리](https://www.elastic.co/docs/reference/query-languages/query-dsl/query-dsl-range-query)를 실행했다. 발생 후 경과 시간이 50초 이상이고 조회 폭보다 짧아야 한다. 폭 55초에서는 ID 6~10만 나왔다. 폭 111초에서는 총 61건 중 고유 ID가 60개였다. ID 10을 두 번 조회했다. 실제 스케줄 지연이나 중복 통지는 측정하지 않았다.
- 대화 차례. 세 행에 조건별 대화 ID 필드를 따로 넣었다. [terms 집계](https://www.elastic.co/docs/reference/aggregations/search-aggregations-bucket-terms-aggregation)에 세 값 모두 들어갈 수 있다. 후속 질문이 있으면 두 그룹, 매번 새 대화면 세 그룹이다. ID 하나가 빠지면 두 그룹 외에 [미확인 한 건](https://www.elastic.co/docs/reference/aggregations/search-aggregations-bucket-missing-aggregation)이 남아 전체 대화 수를 확정할 수 없다. Agent Builder 실행이나 HTTP 상태 추정은 하지 않았다.
- 두 회차의 집합과 건수는 기댓값과 일치했고 편차는 0이었다. 검산은 샤드 실패, 시간 초과, ID와 건수 불일치를 실패로 처리한다. 이 예제의 검색 결과에만 적용한다.
