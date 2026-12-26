# 미래 수신 시각과 배열 일부 누락

[English](README.md) · [실행 전 계획](plan.ko.md) · [1회차](run1.json) · [2회차](run2.json)

여기서 `python3 -B check.py`로 저장 응답을 검사한다. 재실행하려면 두 결과 파일을 제외하고 이 폴더와 이웃 forecast-and-limits를 같은 상대 위치에 복사한다. Docker와 로컬 Elasticsearch 9.6.0 이미지를 준비하고 `python3 -B check.py --capture`를 실행한다. 매회 독립된 Trial 노드에서 인덱스별 기본 샤드 하나, 복제본 없이 실행했다. 합성 입력, 요청, 응답과 이미지 ID는 각 파일에 있다.

UTC 01시 기준 00시 45분 한 건이면 15분 행이 나타났다. 01시 00분 01초를 추가하면 사라지고 상한을 포함하면 돌아왔다. 비교에는 NOW()를 상수로 대체했고 실제 시계 요청은 문법만 확인했다. 별도 일반 인덱스 네 문서 중 exists는 both와 short, _ignored는 both와 long에 일치했다. abcd는 두 번 모두 검색되지 않았다. 비교한 집합의 회차 간 차이는 없었다. 실제 수집과 화면 필터, columnar 모드, 성능은 시험하지 않았다.
