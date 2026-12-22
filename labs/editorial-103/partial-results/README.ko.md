# 문서별 실패와 집계 종료 시각

[English](README.md) · [계획](plan.ko.md) · [1회차](run1.json) · [2회차](run2.json)

`python3 -B compare.py`로 요청과 응답 코드, 저장 ID와 값, 건수를 검산한다. 새 실행은 run 파일을 뺀 이 폴더와 옆의 forecast-and-limits 폴더를 새 상위 폴더에 함께 복사한 뒤 여기서 `python3 -B compare.py --capture`를 실행한다. Python 3.10 이상과 옆 폴더 trial.py에 지정한 Docker 이미지가 로컬에 필요하다. 매회 외부망을 차단한 새 Elasticsearch 9.6.0 Trial 노드에 CPU 1개, 메모리 3400 MiB, 힙 768 MiB를 할당했다. calls 순서는 메서드, 경로, 본문, 구분, HTTP 상태, 응답이다.

일반 인덱스의 항목 상태는 두 번 다 201, 400, 201, 201이었다. ID 1만 정수로 고쳐 INFO 행을 복원했다. 종료 미만 조건을 넣었을 때와 뺐을 때 오류 행 수를 전체로 나눈 값은 복구 전 1/1과 3/3, 복구 후 1/2과 3/4였다. 두 회차의 ID와 건수 차이는 없었다. 시각을 고정한 합성 로그이며 실패 저장소, 서비스별 묶음, 처리량과 요청 실패 여부는 시험하지 않았다.
