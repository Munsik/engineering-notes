# 주문이 두 건인데도 누락이 있을까?

[English](README.md)

```sh
cd labs/operations/restore-gap
python3 -B check.py
python3 -B run.py trial
python3 -B check.py trial
```

Python 3과 공식 Elasticsearch 9.6.0 이미지가 준비된 Docker에서 실행한다. 재실행할 때는 새 경로를 쓴다. 첫 명령은 저장된 [1회차](raw/run1.jsonl)와 [2회차](raw/run2.jsonl)를 오프라인으로 검산한다. 매회 외부 네트워크와 공개 포트가 없는 Basic 컨테이너를 새로 띄운다. CPU 2개, 메모리 2160 MiB, 고정 힙 768 MiB다. 보안을 끄는 범위는 격리 컨테이너의 루프백으로 제한한다. 임시 파일 저장소와 데이터는 컨테이너와 함께 사라지므로 운영 백업에 이 구성을 쓰지 않는다.

[run.py](run.py)로 가상의 주문 세 건을 만든다. 기본 샤드 한 개에 복제본은 없다. 먼 미래로 예약한 SLM 정책을 수동 실행한다. A와 B의 스냅샷이 SUCCESS가 된 뒤 C를 넣고 A를 삭제한 다음 전역 상태를 제외하고 새 이름으로 복원한다. 같은 금액순 검색을 두 번의 실험에서 각각 대조하니 현재 인덱스에는 B와 C, 복원본에는 A와 B가 있었다. 각각 두 건이고 실패한 샤드는 없었다. 양쪽에 함께 있는 주문은 B뿐이다. 단계별 건수의 회차 간 차이는 모두 0건이었다. [check.py](check.py)는 ID와 금액도 확인한다. 상태 조회 횟수와 스냅샷 식별자는 달라질 수 있다. 예약 실행, 보관 정책, 영역 장애, 업무 재개 시간은 측정하지 않았다.

별도로 같은 장비에서 두 번 기록한 [과거 재시작 결과](../../repeat-96/local-restart.json)의 protected 인덱스를 [당시 절차](../../repeat-96/restart.py)에 따라 네 단계로 검산한다. 두 실험 모두 과거 Hosted 9.5.5의 요청별 응답을 대신할 수 없다.
