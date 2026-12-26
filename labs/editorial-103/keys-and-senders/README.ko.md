# 배열 유지와 송신량 대조

[English](README.md) · [비교 계획](plan.ko.md) · [실행 1](run1.json) · [실행 2](run2.json)

저장한 응답을 이 폴더에서 `python3 -B check.py`로 검산한다. 새 실행에는 두 JSON을 제외한 이 폴더와 [격리 실행기](../ids-and-source/trial.py)를 같은 상대 위치로 별도 복사하고 Docker에 9.6.0 이미지를 준비해 `python3 -B check.py --capture`를 실행한다. 외부 네트워크와 호스트 포트 없이 1 CPU, 메모리 2100m의 Trial 노드를 한 번에 하나씩 새로 띄우고 제거한다. 각 파일은 이미지 ID, Python 버전, 합성 입력과 HTTP 요청·응답을 담는다. 운영 데이터나 실제 송신 시험은 없다.

1. standard 인덱스에서 GET한 첫 경로와 최상위 키 service.name을 읽었다. stored는 b와 shop, synthetic은 a와 키 없음, synthetic에 arrays를 지정하면 b와 키 없음이다. 값 shop은 중첩 객체 안에 있다. 배열만 복원해도 최상위 키를 직접 읽는 프로그램은 같은 값을 얻지 못한다.
2. 두 시나리오에서 1분마다 순번을 새로 매겼다. minute은 송신 구간이고 observed는 기록을 확인할 수 있는 첫 구간이다. ES|QL로 시점별 행을 가져와 Python에서 시나리오·송신 구간별 송신 ID 집합에서 저장 ID 집합을 뺐다. 수신과 저장은 모두 4건에서 2건으로 줄었지만 두 번째 구간의 미확인은 0건과 2건이었다. 다음 관측에서 지연된 3·4번을 포함하면 모두 0건이다.

두 실행에서 판정값과 ID 차이는 0건이다. 크기, 지연 시간, 원인이나 증설 효과를 비교하지 않았다.
