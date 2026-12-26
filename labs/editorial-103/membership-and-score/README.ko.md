# 검색 대상과 실행 시점 점수 확인

[English](README.md) · [실행 전 계획](plan.ko.md) · [1회 원본](run1.json) · [2회 원본](run2.json)

저장소 루트에서 `python3 -B labs/editorial-103/membership-and-score/check.py`로 요청, 상태 코드와 응답을 검산한다. 다시 실행하려면 두 JSON이 없는 별도 사본에서 명령 끝에 `--capture`를 붙인다. [실행기](../ids-and-source/trial.py)는 Docker와 로컬 Elasticsearch 9.6.0 이미지가 필요하다. 두 회차는 네트워크와 공개 포트가 없는 새 단일 Trial 노드에서 순차 실행했다. JSON에 이미지 ID와 버전, 합성 입력과 호출 기록이 있다.

두 회차 모두 메시지로 찾은 B·C가 서비스명으로는 A·C였다. 최초 91점과 현재 85점을 고정하고 실행 시점 값이 90 이상인지 비교하면 90은 충족, 89는 미달, 누락은 미확인이다. 회차 간 문서 구성과 판정 차이는 0건이다. 일반 색인에서 ES|QL로 조회했다. 성능, ML 점수 생성, 경보 실행이나 전달은 측정하지 않았다.
