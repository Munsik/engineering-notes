# replica가 빠졌는데 HTTP 성공률이 올라간 이유

[English](README.md)

2026년 12월 20일 Rancher Desktop에서 두 실험을 각각 두 번 진행했다. 매회 새 Elasticsearch 9.6.0 Basic 컨테이너에 CPU 2개, 메모리 2,160 MiB, JVM heap 768 MiB를 할당했다. 외부 네트워크, 공개 포트, 호스트 데이터와 실제 인증 정보는 쓰지 않았다. 이 일회용 노드 안에서만 보안을 껐다. 스크립트는 직접 만든 컨테이너만 제거한다.

## 재현

이 디렉터리에서 Python 3.10 이상으로 실행한다. 단언문을 끄지 않는다. 처음 세 줄은 보관 자료를 검산한다. 새 실험에는 사용하지 않은 경로와 로컬 Docker 환경, 미리 받은 `docker.elastic.co/elasticsearch/elasticsearch:9.6.0` 이미지가 필요하다.

```sh
python3 -B check.py
python3 -B ../../editorial-103/readiness/check.py
python3 -B check_search.py
python3 -B run.py new-capture
python3 -B check.py new-capture
python3 -B search.py new-hits
python3 -B check_search.py new-hits
python3 -B headers.py new-headers.jsonl
```

## 두 실험의 입력과 결과

1. [수집 실험](run.py)은 [GET 37건](../offline-collect.sh)과 [콘솔 요청 12건](../incident-first-30min.console)을 순서대로 보냈다. 조치 전후 설정을 확인하는 같은 요청 두 건을 포함한다. 합성 index에 primary 하나만 둔 뒤 같은 노드에서 replica 한 개를 요구하고 수집을 반복했다. [1회](raw/run1.jsonl)와 [2회](raw/run2.jsonl) 모두 녹색일 때 HTTP 200은 36/37건과 11/12건, 노란색일 때는 37/37건과 12/12건이었다. 응답 본문은 모두 있었다. 유일한 400은 미할당 shard가 없을 때 대상을 지정하지 않은 [할당 설명 요청](https://www.elastic.co/docs/api/elasticsearch/operation/operation-cluster-allocation-explain)이었다. 미할당 replica가 생기면 같은 요청이 200을 반환했고 `same_shard`가 배치를 거부했다. 상태 코드별 건수의 회차 간 차이는 모두 0이었다. 노란색일 때 클러스터 전체의 활성 primary 수는 1회 2개, 2회 1개였다. 백그라운드 작업과 순서 효과는 통제하지 않아 대상 index와 응답 코드만 비교했고 처리량은 비교하지 않았다. 회차별 준비 기록 5건과 관측 98건에 응답 코드, 바이트 수, 응답 본문의 SHA-256을 남겼다. 준비, 상태, 할당 설명, 명시적 클러스터 설정의 JSON 응답을 보관했다. 다른 응답 내용과 OS 출력은 제외했다.
2. [검색 실험](search.py)은 [기존 입력](../../editorial-103/readiness/run.py)에서 집계 요청을 포함해 검색의 `size`만 0에서 2로 바꿨다. [1회](hits/run1.jsonl)와 [2회](hits/run2.jsonl) 각각 기동 확인 뒤 요청과 응답 43건을 모두 보관했다. [검산 코드](check_search.py)가 이전 두 회차와 요청 및 상태 코드를 대조한다. 새 빈 index의 primary가 미할당일 때 부분 결과를 허용하면 HTTP 200, 실패한 shard 하나, ID 1이 나왔다. 허용하지 않으면 503이었다. 두 primary가 모두 활성화된 뒤에도 ID 2를 직접 쓰기 전까지는 ID 1만 나왔다. 두 회차의 ID, 건수, 실패 수가 같았다. 문서 손실은 없었다. 두 실험 모두 복구 시간은 측정하지 않았다.

[헤더 시험](headers.py)은 별도의 로컬 HTTP 서버와 가상 값만 사용했다. 호스트 진단 명령은 실행하지 않았다. [관측 6건](raw/headers.jsonl)은 헤더 없음, API 키, HTTP Basic 인증을 각각 두 번씩 확인한 결과다. 각 조건에서 37건 모두 헤더 유무와 값이 일치했다. 새 디렉터리 권한은 0700이었고 두 번째 호출은 덮어쓰기를 거부했다. 전송 형식만 검사했다. Elasticsearch 권한, TLS, Hosted 환경과 Support Diagnostic의 마스킹은 검증하지 않았다.
