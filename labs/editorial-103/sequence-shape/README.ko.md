# 집계 뒤의 원문 대조

[English](README.md) · [제품 시험 계획](plan.md) · [순번](seq_shape-plan.ko.md) · [기기](disks-plan.ko.md)

여기서 `python3 -B check.py`로 두 회차 응답을 대조한다. 새로 실행할 때는 빈 폴더에 check.py와 ../forecast-and-limits/trial.py의 상대 위치를 유지해 복사한다. 자체 관리형 Elasticsearch 9.6.0 이미지를 준비하고 복사본에서 `python3 -B check.py --capture`를 실행한다. 외부 통신을 차단하고 CPU 1개와 힙 768 MiB로 Trial 단일 노드를 매회 새로 띄운다. 합성 입력과 요청은 JSON에 있다. batch 1에서 null 그룹을 제외하면 batch 0과 순번별 건수가 같다. 색인된 값 개수로 두 문서를 구별한다. batch 2는 별도 중복 대조가 필요하다. 송신 성공이나 값의 순서는 검증하지 않는다.

Python 3.12에서 `python3 -IB seq_shape.py`와 `python3 -IB disks.py`를 각 두 번 실행해 표준 출력을 각각의 1·2 JSONL과 비교한다. 마감 판단 7개와 복구 조건 5개의 모의 계산이다. 이벤트 B는 똑같이 재전송한다. 원장이 없으면 복구 판단을 보류한다. [과거 TSDS 응답](../series-and-filters/)은 별도다.
