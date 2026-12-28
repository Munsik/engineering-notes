# 두 건이 같아 보일 때

[English](README.md) · [계획](plan.ko.md) · [1회](run1.json) · [2회](run2.json)

여기서 `python3 -B compare.py`로 요청과 응답, 회차 차이를 확인한다. 새로 실행하려면 [격리 절차](../search-scope/README.md)의 mktemp부터 search-scope는 identity-check로, check.py는 compare.py로 바꾼다. [실행기](../field-visibility/trial.py)가 Nori를 설치한 자체 구축 Elasticsearch 9.6.0 Basic 단일 노드 두 개를 차례로 새로 만든다. CPU 한 개, 메모리 3,400 MiB, 힙 768 MiB이며 외부 네트워크가 없다.

합성 시험 두 번 모두 송신자가 A/B에서 A/A로 바뀌었다가 A/B로 돌아와도 순번은 1과 1이었다. 기본 nori로 정상과 비정상을 분석하면 둘 다 정상만 남았다. 정상으로 match를 실행하자 두 ID가 모두 나왔고 keyword 하위 필드의 term은 a만, 다시 match를 쓰면 둘 다 나왔다. 키별 건수와 토큰 목록의 회차 차이는 없었다. 저장 내역과 상태명 일치만 확인했다. Fleet 전달과 구문 재현율, 성능은 측정하지 않았다.
