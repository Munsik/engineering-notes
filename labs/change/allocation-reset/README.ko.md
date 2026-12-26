# 노드가 돌아온 뒤 복제본은 언제 복구될까

[English](README.md)

노드 시작값은 `primaries`, 작업 전 persistent 값은 `all`이다. 재합류 뒤 `null`과 원래 값 복원 중 어느 쪽이 복제본 할당을 허용할지 예상한 다음 [실행기](run.py)와 [검산 코드](check.py)를 본다.

Python 3, Docker와 로컬 Elasticsearch 9.6.0 공식 이미지가 필요하다. 이 디렉터리에서 실행한다. 첫 명령은 보관 기록만 확인한다. 새 실험은 빈 경로를 새로 만든다.

```sh
python3 -B check.py
python3 -B run.py fresh
python3 -B check.py fresh
```

Basic. 회차마다 컨테이너 3개를 새로 띄운다. 각 2 CPU, 메모리 1650 MiB, 힙 512 MiB. 외부망과 공개 포트 없이 루프백을 공유하는 환경에서만 인증을 끈다. n0은 마스터 전용이고 n1, n2는 마스터 후보이자 데이터·수집 노드다. n2만 중단하고 기존 데이터로 다시 시작한다. 합성 주문 1건, 기본 샤드 1개와 복제본 1개다. 할당 제한만 확인하기 위해 [노드 이탈 후 할당 지연](https://www.elastic.co/docs/deploy-manage/distributed-architecture/shard-allocation-relocation-recovery/delaying-allocation-when-node-leaves)을 이 인덱스에 한해 0으로 정했다.

[첫째](raw/run1.jsonl)와 [둘째](raw/run2.jsonl) 각각 요청과 응답 26행을 대조한다. 중단 전, 중단 중, 재합류, 해제, 복원 순으로 미할당은 0, 1, 1, 1, 0개였다. 조회 건수는 매번 1건이다. 단계별 회차 간 절대 차이는 각 지표에서 0이다. 노드 ID나 시각, 소요 시간은 비교하지 않는다. 계층별 설정과 할당 설명을 함께 본다. 장애 영역 손실, 동시 중단이나 선출 실패는 재현하지 않았다.
