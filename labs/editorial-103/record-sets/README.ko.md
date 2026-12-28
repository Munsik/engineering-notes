# 필요한 기록이 남았는지 확인하기

[English](README.md) · [계획](plan.ko.md) · [1회](run1.json) · [2회](run2.json)

이 디렉터리에서 Python 3.10 이상으로 `python3 -B check.py`를 실행해 요청, 응답, 독립된 클러스터인지 확인한다. `python3 -B historical.py`는 과거 수집과 답변 기록을 따로 검산한다. 로그를 보내거나 답변을 생성하지 않는다.

새로 실행하려면 run1.json과 run2.json이 없는 임시 사본에서 Docker와 로컬 Elasticsearch 9.6.0 이미지, 작업 디렉터리의 analysis-nori-9.6.0.zip을 준비하고 `python3 -B check.py --capture`를 실행한다. [실행기](../field-visibility/trial.py)가 플러그인 해시를 대조하고 외부 통신을 차단한 Basic 노드 두 개를 순차로 띄운다. 각각 CPU 1개, 메모리 3400 MiB, 힙 768 MiB다. Nori는 시험에 쓰지 않는다. 기존 회차는 덮어쓰지 않는다.

합성 수신 기록의 event 값을 a와 b에 대조했다. 누락 수와 중복 수가 모두 0에서 1로 늘었다가 0으로 돌아왔다. 별도 시험에서 표시 범위와 순서를 고정했을 때 세 건을 반환한 경우에만 예외가 포함됐다. 두 회차의 상태 코드와 반환 내역 차이는 0건이다. 전송 장애, 권한 통제, 모델 동작, 성능은 측정하지 않았다.
