# ES|QL은 어느 단계에서 행을 셀까?

[English](README.md) · [질의 언어](../../../src/content/docs/search/01-query-languages.md) · [ES|QL](../../../src/content/docs/search/03-esql.md) · [1회](run1.json) · [2회](run2.json)

2026년 12월 20일 한국시간 기준으로 Rancher Desktop arm64에서 회차마다 Elasticsearch 9.6.0 단일 노드를 새로 띄웠다. CPU 1개, 메모리 2,100MiB, 힙 768MiB, 기본 샤드 1개, 복제본 0개다. 0부터 10,002까지 정수 10,003개를 만들어 한 번의 bulk 요청으로 넣었다. 두 회차 모두 항목 오류가 없는지, 저장 건수가 맞는지 확인한 뒤 조회했다.

| 같은 인덱스에서 바꾼 조건 | 1회 | 2회 |
|---|---:|---:|
| n으로 정렬하고 LIMIT 생략, 반환 행 수 | 1,000 | 1,000 |
| 10,003행 요청 | 10,000 | 10,000 |
| STATS total = COUNT(*) 다음 LIMIT 5, total 값 | 10,003 | 10,003 |
| LIMIT 5 다음 STATS total = COUNT(*), total 값 | 5 | 5 |
| 상한만 10,003으로 올리고 10,003행 요청 | 10,003 | 10,003 |
| 바꾼 상한을 유지하고 LIMIT 생략 | 1,000 | 1,000 |
| 생략 시 기본값을 17로 바꾸고 LIMIT 생략 | 17 | 17 |
| 두 설정을 유지하고 20행 요청 | 20 | 20 |

두 집계 모두 출력은 한 행이다. 명령 순서를 바꾸자 집계로 들어가는 문서 수가 달라졌다. 상한만 높였을 때는 LIMIT 생략 시의 기본값이 유지됐다. 모든 항목의 두 회차 차이는 0건이었다. Elasticsearch API에서 FROM으로 시작한 질의를 시험했다. 시계열 질의, Discover 화면과 내보내기 한도, 처리량은 측정하지 않았다.

Python 3.10 이상에서 `python3 -B trial.py`로 저장 결과를 검산한다. Docker와 9.6.0 이미지가 있으면 `python3 -B trial.py --capture`로 회차별 JSON 한 줄을 출력한다. 외부 네트워크 연결과 호스트 마운트, 포트 공개가 없는 임시 컨테이너 안에서만 설정을 바꾼다. 회차가 끝나면 컨테이너를 삭제한다. 기존 원본을 보존하도록 새 파일에 출력한다.

`generated-ndjson`은 생성기가 실제 bulk 입력으로 펼친다. 정렬한 결과는 모든 행을 확인한 뒤 `values_range`로 저장한다. 원본 한 열은 `[[n] for n in range(*values_range)]`로 복원한다. 순번이 비거나 중복되거나 순서가 다르면 수집을 중단한다. 집계 결과 행은 그대로 보존했다. [LIMIT](https://www.elastic.co/docs/reference/query-languages/esql/commands/limit)과 [Discover 결과 표시](https://www.elastic.co/docs/explore-analyze/discover/esql-results)를 참고한다.
