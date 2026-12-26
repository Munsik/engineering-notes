# 수신 대기열과 월 경계 대조

[English](README.md) · 2026-12-21 · [실행 전 기준](plan.ko.md)

매번 네트워크를 차단한 새 Docker 컨테이너에서 독립 합성 입력을 사용했다. UDP와 이관은 서로 다른 실험이다.

- [UDP](udp.py) [1회](udp1.json) · [2회](udp2.json). Linux 루프백에서 512바이트 64개를 보낸 뒤 읽기 시작했다. 두 회차 모두 요청 4,096바이트(실효 8,192)는 7개, 요청 262,144(실효 425,984)는 64개를 읽었다. 회차 간 누락 수 차이와 초과 사본은 모두 0개다. [이미지 ID](udp-image.txt)를 기록했다. 수신을 일부러 늦춘 상황에서 얻은 결과라 지속 부하의 적정 버퍼나 과거 유실 위치는 알 수 없다.
- [Elasticsearch 9.6.0 trial](trial.py) [1회](run1.json) · [2회](run2.json). 각 1 CPU, 2100 MiB, 힙 768 MiB. UTC로 10월을 조회하면 ID 2와 3의 합은 12다. 서울로 범위를 바꾸면 ID 1과 2의 합은 6이지만 UTC 집계는 ID 1을 9월 30일로 분류한다. 집계까지 서울로 맞추면 10월 1일과 31일에 각각 2와 4가 잡힌다. 두 회차의 ID와 금액 차이는 없다. 네 건을 일반 인덱스에 create로 복사하고 다시 요청하자 기본 처리는 HTTP 409로 실패했고 proceed에서는 HTTP 200과 충돌 네 건을 확인했다. 이미 존재하던 네 건의 값은 그대로였다. 원격 연결이나 전환 중 쓰기는 시험하지 않았다.

Python 3.10 이상으로 이 폴더에서 실행한다. 앞 두 명령은 보관 자료와 새 응답의 검산이다. 나머지는 로컬 이미지로 새로 실행해 별도 경로에 쓴다. [검산 코드](verify.py)의 과거 수치는 [중단](../../replay/results), [원격 복사](../../repeat-96/local-remote.json), [Hosted](../../repeat-96/ech-migration.json) 원본에서 다시 계산했다.

```sh
python3 -B verify.py
python3 -B trial.py
out=$(mktemp -d)
for n in 1 2; do
  docker run --rm --pull=never --network none --memory 96m --cpus 1 -i python:3.12-alpine python -B - <udp.py >"$out/udp$n.json"
done
python3 -B trial.py --capture >"$out/runs.jsonl"
```
