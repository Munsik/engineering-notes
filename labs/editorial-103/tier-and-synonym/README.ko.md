# 검색 성공만으로 확인할 수 없는 것

[English](README.md) · [실행 전 계획](plan.ko.md)

이 폴더에서 `python3 -B check.py`로 저장 응답을 검산한다. 새로 시험하려면 이 폴더와 옆의 forecast-and-limits를 같은 구조로 격리 복사하되 run1.json과 run2.json은 복사하지 않는다. Docker에 Elasticsearch 9.6.0 이미지를 준비하고 `python3 -B check.py --capture`를 실행한다. 회차마다 외부 통신이 없는 Trial 단일 노드를 새로 띄웠다. CPU 1개, 힙 768 MiB, 메모리 한도 3400 MiB다. 두 JSON에 입력과 요청 순서, 상태 코드, 응답을 담았다.

장부 전체에서는 항상 a가 나왔다. 한 회차 안에서 샤드가 같은 노드에 머물 때 hot 선호가 첫째, 둘째, 다시 첫째로 바뀌자 hot 필터에서는 a, 없음, a였다. 일반 인덱스이며 스냅샷이나 탐지 룰은 실행하지 않았다.

blue case 기본 검색은 blue를 navy로 바꾸는 규칙의 추가 전, 적용 중, 삭제 후 모두 두 ID를 반환했다. AND에서는 없음, a, 없음이었다. 세트가 비지 않게 grey 규칙은 유지했다. 영문 소문자와 standard 토큰화에 한정하며 Nori, 요청 캐시 무효화와 순위 품질은 평가하지 않았다. 두 회차의 ID 집합 차이는 없었다. 지연 시간은 비교하지 않았다.
