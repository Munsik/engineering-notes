# 저장한 단어와 질의 토큰

[English](README.md) · [계획](plan.ko.md) · [첫째](run1.json) · [둘째](run2.json)

Python 3.10 이상에서 단언문을 켜고 이 경로에서 `python3 -B check.py`로 두 기록을 검산한다. 새로 실행할 때는 빈 폴더에 이곳의 check.py와 옆 폴더의 [실행 코드](../field-visibility/trial.py)를 상대 경로 그대로 복사한다. [이미지와 플러그인 준비](../field-visibility/README.ko.md)를 마친 뒤 검증한 ZIP이 있는 위치에서 `python3 -B stored-terms/check.py --capture`를 실행한다. 기존 기록은 덮어쓰지 않는다.

회차마다 Nori를 설치한 Elasticsearch 9.6.0 Basic 컨테이너를 격리했다. 실행 환경 식별자는 원본에 있다. 분리한 질의와 한 단어 질의 순으로 기존 인덱스에서는 ID a와 일치 없음, 재색인한 인덱스에서는 일치 없음과 ID a를 관측했다. 저장 단어, 질의 토큰, ID의 회차 차이는 없었다. 벡터에는 단어만 저장하고 구문 일치는 별도로 검색했다. 합성 제목 한 건으로 기존 인덱스의 사전 교체나 운영 검색 재현율을 평가할 수 없다.
