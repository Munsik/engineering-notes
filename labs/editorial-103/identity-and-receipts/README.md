# Same totals, different records

[개정 전 비교 계획](plan.md). 이 폴더에서 로컬 Docker 이미지와 Python 3으로 python3 -B compare.py new1과 python3 -B compare.py new2를 순차 실행한다. 사용한 이미지 ID는 run1.txt 첫 줄에 있다. 컨테이너당 메모리 3 GiB, 힙 1 GiB, 단일 샤드와 keyword 필드 두 개다. terms 집계의 키는 필드별 최대 두 종류다. 임의 규모의 완전한 목록을 얻는 방법으로 해석하지 않는다.

[첫 응답](run1/responses.jsonl)과 [다음 응답](run2/responses.jsonl)은 메서드, 주소, HTTP 상태, 본문, 경고 순이다. run1.txt와 run2.txt에서 각 단계의 기준선과 세부 조회의 건수, 누락·초과 내역은 같았다. 자동 ID와 시간은 비교에서 제외했다. events1은 b 한 건 부족, a 한 건 초과였다. receipts1은 Webhook 수신 미확인, 메일 한 건 초과였고 receipts2에서는 메일 초과만 남았다. 각 단계는 미리 정한 별도 사본이며 실제 복구 작업을 수행하지 않았다.

python3 -B recount.py의 출력 recount1.txt와 recount2.txt는 과거 두 중단 시험의 압축 순번과 Hosted 집계를 두 번 다시 읽은 값이다. 개별 사건과 수신을 연결할 수 없는 한계는 그대로다.
