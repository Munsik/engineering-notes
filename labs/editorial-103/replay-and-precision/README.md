# 주문 재생과 측정 시각

[계획과 명령](plan.md) · [입력](compare.py) · [설정 시험](settings.py) · [보관 자료 재집계](recount.py)

2026-12-25 KST. 로컬 Elasticsearch 9.6.0 Basic 이미지 ID sha256:af6b869f3145a0f58406a780a6a212e50f54ab52f7eee94b402790d45858cb17. 컨테이너마다 메모리 3 GiB, 힙 1 GiB, 네트워크와 볼륨을 분리했다. 최초 라이선스 조회가 404이면 다음 조회를 확인한다. 모든 비교는 Basic 활성화 후 수행했다.

- [실행 1](run1/responses.jsonl)과 [실행 2](run2/responses.jsonl)에서 주문 A의 마지막 상태는 ordinary 결제, external 취소였다. wrong에서는 같은 3으로 정정할 수 없었다. 4는 원장에 새로 기록된 정정이라고 가정했다. 임의로 버전을 높여서는 안 된다. 이 시험은 재생 단계만 다룬다.
- TSDS에서 각각 100µs와 200µs인 두 관측과 후자의 재시도를 비교했다. date에서 10만 남았고 date_nanos에서 10과 25가 원장 시각별로 한 건씩 남았다. 쿼리의 fields로 읽었다. 재실행 시 최초 쓰기 범위가 입력 시각을 포함해야 한다.
- [설정 1](opt1/responses.jsonl)과 [설정 2](opt2/responses.jsonl)에서는 data_streams로 시작하는 생성 설정이 400으로 거절됐다. data_stream으로 시작하는 설정만 true 저장과 null 해제가 가능했다. 과거 인덱스 생성 자체는 이 시험에서 시도하지 않았다.
- 같은 입력에서 상태 코드와 조회한 업무 값의 회차 간 차이는 0건이다. 자동 생성 ID와 실행 시간은 판정에서 제외한다. 별도로 python3 -B recount.py를 두 번 실행한 recount1.txt와 recount2.txt는 과거 복원 결과, 충돌 상태와 안정화한 저장 바이트를 다시 계산한 것이다.
