# API가 성공해도 복구 여부를 따로 확인해야 하는 두 사례

[English](README.md)

2026년 12월 20일 Rancher Desktop에서 Elasticsearch 9.6.0 Basic 단일 노드를 매회 새로 만들었다. 두 회차는 순서대로 실행했다. 각 노드는 CPU 2개, 메모리 2,160MiB, 힙 768MiB를 사용했다. [실행 코드](run.py)는 외부 네트워크·공유 데이터·공개 포트 없이 컨테이너 내부에서만 통신한다. 시험 입력을 모두 생성하고 직접 만든 컨테이너만 제거한다. 시험에 쓰는 할당 제한은 운영 클러스터에 적용하지 않는다.

## 재현과 집계

이 디렉터리에서 `python3 check.py`로 [1회](run1.jsonl)와 [2회](run2.jsonl)를 검산한다. 로컬에 9.6.0 이미지가 있다면 새 경로를 지정해 `python3 run.py /tmp/new-audit-pair`를 실행하고 `python3 check.py /tmp/new-audit-pair`로 확인한다. 시작 상태를 확인한 뒤 회차마다 요청 43개를 기록한다. 설정과 복구가 이전 요청에 의존하므로 반복 단위는 새로 시작한 두 환경이다. 입력과 응답 상태, 매핑, 실패한 샤드 수와 조회 건수는 두 회차에서 같았다. 지연 시간은 비교하지 않았다. 예비 시험에서는 라이선스를 너무 일찍 조회해 404가 돌아왔다. 본시험은 Basic을 확인한 뒤 시작했다.

## 두 가지 실패 조건

- **템플릿 복구.** 같은 별칭과 문서 ID에 같은 문자열을 보냈다. [인덱스 템플릿](https://www.elastic.co/docs/manage-data/data-store/templates)을 keyword에서 long으로 바꿔도 첫 세대에서는 수정에 성공했다(200). 다음 세대에서는 거절됐다(400). 템플릿만 복원해도 여전히 400이었다. 다시 [롤오버](https://www.elastic.co/docs/api/elasticsearch/operation/operation-indices-rollover)하자 keyword가 적용돼 201이 돌아왔다. 첫 세대와 셋째 세대에 각각 한 건이 남았다. 적재를 재개하기 전에 매핑을 확인하고 업무 ID로 재전송 내역을 대조한다.
- **샤드 미할당.** 같은 패턴의 인덱스 전체를 조회했다. replica 한 개가 빠졌을 때 한 건이 조회됐고 실패한 샤드는 없었다. 새 빈 인덱스의 primary 한 개가 빠졌을 때 [부분 결과](https://www.elastic.co/docs/api/elasticsearch/operation/operation-search)를 허용하면 한 건이 조회되고 샤드 하나가 실패했다. 허용하지 않으면 503이었다. 할당 제약을 풀어 두 primary가 모두 가동된 직후에도 한 건이었다. 두 번째 문서를 쓴 뒤에야 두 건이 됐다. 조회 건수는 조건에 맞는 문서 수다. 샤드 가용 여부는 별도로 확인한다. 실제 자료 손실, 장애 지속 시간과 다중 노드 복구 시간은 측정하지 않았다.
