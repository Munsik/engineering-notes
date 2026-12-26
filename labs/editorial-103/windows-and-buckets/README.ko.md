# 검색 결과 결합 창과 평균을 구하는 시간 간격

[English](README.md) · [사전 조건](plan.md) · [1차](run1.json) · [2차](run2.json)

이 폴더에서 `python3 -B check.py`로 두 원본을 대조한다. 새 실행은 두 결과 파일이 없는 별도 사본에서 `--capture`를 붙인다. [실행 코드](../forecast-and-limits/trial.py)는 네트워크를 차단한 Docker에서 Elasticsearch 9.6.0 Trial을 CPU 1개, 힙 768 MiB로 두 번 새로 띄운다. 반환 ID와 점수, 표본 수와 평균의 회차 간 차이는 없었다.

반환 수가 2일 때 창 2에서는 2번, 창 10과 창 생략에서는 3번이 1위였다. 다섯 문서로 창 10과 그보다 큰 값을 구분할 수 없다. 검색 품질이나 지연은 평가하지 않았다. 별도 색인에서는 시간 평균이 모두 16%여도 10분 평균이 달랐다. ML 작업은 실행하지 않았다.

`python3 -B fusion-check.py`와 `python3 -B interval-check.py`의 출력을 각각 같은 이름으로 시작하는 두 JSONL 파일과 대조한다. 후보 일부가 전달되지 않은 경우와 표본 누락·복구를 포함한 별도 모의 계산이다.
