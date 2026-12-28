# 송신 성공 ID와 복원한 필드

[English](README.md) · [실행 전 판정 기준](plan.ko.md)

저장소 루트에서 Python 3.10 이상과 미리 받아 둔 Docker 이미지 두 개를 사용한다. 첫 명령은 원본의 오프라인 검산이다. 나머지는 새 결과를 원본과 분리해 저장한다. 매 회차 외부 네트워크를 끈 새 컨테이너를 사용한다. 두 회차에서 합성 순번과 필드값을 같게 했다. 생성 시각, 포트와 클러스터 식별자는 달라질 수 있다.

```sh
python3 -B labs/editorial-103/ids-and-source/verify.py
python3 -B labs/editorial-103/ids-and-source/trial.py --capture > es-new.jsonl
for n in 1 2; do
  docker run --rm --pull=never --network none --cpus 1 --memory 96m -i -v "$PWD/labs/ingest/_sender/send.py:/tmp/send.py:ro" -w /tmp python:3.12-alpine python -B - <labs/editorial-103/ids-and-source/udp.py > "udp-new-$n.json"
done
```

- [UDP](udp.py) · [1회](udp1.json) · [2회](udp2.json). Python 3.12.16, aarch64. [송신기](../../ingest/_sender/send.py)로 IPv4 루프백에 정상 5건을 보내고, 2번 또는 4번 한 건의 크기를 늘려 로컬 EMSGSIZE 오류를 냈다. 성공한 메시지는 모두 수신했다. 두 오류 사례에서 2와 4를 빼고 5를 중복 기록한 모형은 모두 성공 4건 중 고유 3건이다. 빠진 4번 또는 2번을 추가하면 5건 중 고유 4건이다. 저장·재처리·중복 제거는 모의 계산이다. 네트워크 유실은 관측하지 않았다.
- [Elasticsearch](trial.py) · [1회](run1.json) · [2회](run2.json). 매번 자체 관리형 9.6.0 trial 한 노드, 1 CPU, 힙 768 MiB, standard 인덱스에서 GET으로 읽었다. stored에서는 두 keyword 배열이 유지됐고 synthetic에서는 둘 다 a,b였다. route만 all로 보존하면 해당 필드만 b,a,b로 돌아왔다. 두 배열이 모두 같아야 하는 소비자는 두 synthetic 설정 모두 보류한다.
- 회차 간 건수와 복원한 필드값의 차이는 없었다. [검산](verify.py)에서 [과거 hicard 결과](../../data/storage-footprint/results/9.6.0)도 다시 계산했다. force merge 후 logsdb가 std보다 59.15%, 59.09% 작았지만 CPU 시간의 순서는 뒤집혔다. 두 번의 확인으로 성능 순위를 정할 수 없다.
