# 첫 값과 문서 수

[English](README.md) · [사전 기준](plan.ko.md) · [1회](run1.json) · [2회](run2.json)

여기서 `python3 -B check.py`로 검산한다. 새 실행은 [ids-and-source](../ids-and-source/) 옆에 빈 폴더를 만들고 check.py만 복사해 그곳에서 `--capture`를 붙인다. Python 3.10 이상과 [trial.py](../ids-and-source/trial.py)의 Elasticsearch 9.6.0 Docker 이미지가 로컬에 필요하다. 매번 외부망을 차단한 새 Trial 노드에 CPU 1개, 메모리 2100 MiB, 힙 768 MiB를 할당했다. calls에는 메서드, 경로, 본문, 단계, HTTP 상태와 응답이 들어 있다.

원문 저장, 합성, route만 보존, 둘 다 보존 순으로 두 첫 값은 bb, aa, ba, bb였다. 고유 순번과 전체 건수는 정상 10/10, 누락 8/10, 보충 10/12, 재시도 10/12, 초과분 제거 10/10이었다. 두 회차 사이에 이 값의 차이는 없었다. 합성 입력과 첫 값 판정만 시험했다. 실제 앱과 성능, 네트워크 유실은 측정하지 않았다.
