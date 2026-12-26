# 건수가 같으면 같은 요청일까

[English](README.md) · [1회](run1.json) · [2회](run2.json)

`python3 -B trial.py`로 저장한 응답을 검사한다. Python 3.10 이상과 스크립트에 적힌 이미지가 로컬에 있으면 `python3 -B trial.py --capture`로 새 결과를 출력할 수 있다. 회차마다 외부와 통신하지 않는 Elasticsearch 9.6.0 trial 컨테이너를 만들고 종료 후 제거한다. 임의 비밀번호, CPU 1개, 메모리 2,100 MiB, 힙 768 MiB이며 호스트 경로와 포트를 연결하지 않는다. 2026년 12월 20일 Rancher Desktop arm64에서 실행했다.

각 파일에는 요청 23개와 응답, 합성 요청 ID 다섯 개에 해당하는 감사 기록 10건의 관련 필드를 보관했다. 두 회차의 결과가 같았다.

- 있는 ID와 없는 ID를 검색하면 허용 이벤트가 각각 두 건씩 남고 검색 결과는 1건과 0건이었다. 문서 반환은 응답에서 확인한다.
- 권한 없는 역할 세 개로 변경 주체 기록 옵션을 기본값, 참, 거짓으로 시험했다. 참일 때만 변경 이벤트에 행위자가 남았다. 세 조건 모두 허용 이벤트와 요청 ID가 같았다. 통합 패키지가 가공하기 전 원본에 대한 결론이다.
- 합성 문서 일곱 건 중 처음 3분에 A에는 x, y, z가 있고 B에는 x, x, z가 있다. 3분 경계의 B 기록은 종료 시각을 늘릴 때만 포함됐다. 검사기는 적재 요청의 원본에서 두 빈도표를 독립적으로 구한다. 이 값으로 과거 ECH 감사 기록이나 Agent Builder 호출을 복원할 수 없다.

[감사 이벤트](https://www.elastic.co/docs/reference/elasticsearch/elasticsearch-audit-events) · [접근 03](../../../src/content/docs/access/03-audit-log.md) · [검색 11](../../../src/content/docs/search/11-agent-traces.md)
