# 쓰기와 검색은 어느 노드에서 처리했나

[English](README.md) · [데이터 04](../../../src/content/docs/data/04-shards-and-bulk.md) · [1회](run1.json) · [2회](run2.json)

이 폴더에서 `python3 -B check.py`로 확인한다. 다시 실행하려면 JSON에 적힌 이미지 두 개를 미리 받고 Python 3.10 이상과 Docker에서 `python3 -B capture.py NEW_DIRECTORY`를 실행한다. 회차마다 별도 내부망에 Elasticsearch 9.6.0 Basic 두 대와 합성 입력용 클라이언트를 만든다. 호스트 경로나 포트는 연결하지 않는다. 일회용 노드에서만 보안과 mmap을 껐다. 호스트 커널 설정은 건드리지 않는다.

2026년 12월 20일 Rancher Desktop arm64에서 두 노드가 VM의 vCPU 2개와 저장장치를 공유했다. 노드당 CPU 상한 1개, 메모리 1,700 MiB, 힙 640 MiB다. 3,000건으로 예열한 뒤 작업자 4개가 합성 문서 500건씩 40회 전송한다. 자동 ID를 쓰고 복제본은 두지 않는다. 다시 만들 수 있는 데이터라 주기적인 새로 고침을 끄고 읽기 전에 명시적으로 실행한다. 인덱스마다 노드당 샤드를 하나로 제한했다. 두 번째 클러스터에서는 primary 수를 바꾸는 순서를 뒤집었다.

| primary 수 | 1회차 A / B 노드 색인 | 2회차 | 초당 문서 1회 / 2회 |
| ---: | ---: | ---: | ---: |
| 1 | 0 / 20,000 | 0 / 20,000 | 31,268 / 42,180 |
| 2 | 9,921 / 10,079 | 10,029 / 9,971 | 35,765 / 29,682 |

각 행은 샤드, 노드, primary 여부, 문서 수, 색인 횟수, 쿼리 수 순서다. 처리량은 2만 건을 동시 전송에 걸린 초로 나누고 마지막 새로 고침은 제외한다. 모두 1초 미만이다. 분산은 재현했지만 지속 처리량이나 독립 서버 증설 효과는 예상할 수 없다.

primary 하나에서 두 노드에 번갈아 범위 검색 32건을 동시성 4로 보낸다. 복제본이 없을 때 한 번, 하나를 추가해 green이 된 뒤 한 번 실행했다. 요청 캐시만 껐다. i번째 요청(1~32)의 기대 건수는 i × 200이다. 사본마다 실행 전후 카운터를 뺀다. 복제 전에는 B가 32건을 모두 처리했다. 복제 뒤에는 A가 19건과 13건, B가 13건과 19건을 처리했다. 실행 위치 확인용이며 지연 시간과 최대 QPS는 측정하지 않았다. [색인](https://www.elastic.co/docs/deploy-manage/production-guidance/optimize-performance/indexing-speed) · [검색](https://www.elastic.co/docs/deploy-manage/production-guidance/optimize-performance/search-speed)
