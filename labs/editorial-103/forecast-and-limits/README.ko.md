# 어느 시계열에 예측값이 남았을까

[English](README.md) · [계획](plan.ko.md) · [1](run1.json) · [2](run2.json) · [HTTP 400](setup-errors.json)

처음 두 Python 명령은 과거 원본을 재집계하고 이번 요청을 저장된 응답에 대조한다. 마지막 두 명령은 네트워크를 격리한 새 Docker 컨테이너 두 개를 차례로 실행하고 검산한다. trial.py에 명시한 Elasticsearch 9.6.0 이미지를 미리 받고 Python 3.10 이상에서 assert를 켜 둔다. 각 trial 노드는 CPU 1개, 3,400 MiB, 힙 768 MiB를 쓴다. 결과에 이미지 ID, 아키텍처, Python 버전, 생성 입력과 응답이 있다. 호출마다 메서드, 경로, 본문, 비교 대상, 상태 코드, 응답 순이다. 생성 ID와 상태 조회 횟수, 자원 사용량은 달라질 수 있다.

```sh
cd labs/editorial-103/forecast-and-limits
python3 -B archive.py
python3 -B trial.py
out=$(mktemp -d)
cp trial.py "$out"
python3 -B "$out/trial.py" --capture
python3 -B "$out/trial.py"
```

| mean | model_bytes 1 | model_bytes 2 | Δ (2 − 1) |
| --- | ---: | ---: | ---: |
| 16 MiB | 24,510,464 | 24,641,536 | +131,072 |
| 32 MiB | 24,772,608 | 24,248,320 | −524,288 |

가상 호스트 둘의 시간당 관측값을 168시간에 걸쳐 만들었다. 각 작업은 336건을 처리했다. 평균 단독 두 작업과 혼합 작업은 2026년 1월 7일 23시부터 8일 22시까지 UTC 기준 24개 시각에 모두 detector 0의 예측만 남겼다. 혼합 작업의 집단 분석 detector 1은 예측값이 없었다. 집단 분석 단독 예측은 두 번 모두 HTTP 400이었다. 요청 성공으로 지원을 판정하지 않는다. [예측 API](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-forecast)를 확인한다. 이번에는 마지막 입력 시간대가 포함됐으므로 시작 시각도 확인해야 한다.

평균 단독 작업을 다시 연 직후 최대치는 현재량과 같았고 표시 한도는 두 설정값과 일치했다. 모두 ok이고 초과량은 0이었다. 현재량이 더 크다는 사실만으로 hard_limit을 판정할 수 없다. 정상 운영 비용이나 예측 정확도, 이전 Hosted 실행은 이 표로 평가하지 않는다.

준비 중 두 차례 HTTP 400에서 중단했다. 처음에는 시작과 종료 시각을 숫자로 보냈다. 밀리초를 문자열로 바꿨다. 다음에는 이상 탐지 작업 통계에 from과 size를 넣었다. 분석 작업 통계 요청에만 페이지 설정을 남겼다. 두 오류 본문은 별도로 보존했다. 수정 후 각 회차는 새 노드에서 시작했다.
