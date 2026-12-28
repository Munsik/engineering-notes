# 같은 순번을 두 번 쓰고 분석기 설정을 확인한 결과

[English](README.md) · [실행 전 기준](plan.ko.md) · [1회차](run1.json) · [2회차](run2.json)

2026년 12월 21일, 같은 합성 입력으로 [trial.py](trial.py)를 두 번 실행했다. 매번 외부 네트워크를 끊은 새 Elasticsearch 9.6.0 trial 컨테이너에 CPU 1개, 메모리 2100 MiB, 힙 768 MiB를 할당했다. calls의 각 행에는 메서드, 경로, 요청 본문, 태그, HTTP 상태, JSON 응답 원본이 있다. 실행 직후 컨테이너와 해당 볼륨을 제거한다.

두 번 모두 같은 순번을 두 번 POST했을 때 자동 ID는 두 문서가 남았고, 같은 일반 인덱스에서 ID를 고정하면 두 번째 쓰기가 기존 문서를 갱신했다. 정규식 두 개는 각각 단독 분석과 새 인덱스에서 예상 토큰을 반환했다. 두 인덱스 모두 green이었고 회차 간 건수와 토큰 목록은 같았다. 과거 중복의 원인, 구버전 인덱스 재개방, 복구 시간은 판정하지 않는다.

Python 3.10 이상에서 이 폴더를 기준으로 실행한다. 첫 두 명령은 [이전 원본](../../replay/results)과 새 응답을 재검산한다. 마지막 명령은 로컬 Docker 이미지를 사용해 두 번 새로 실행하고 임시 파일에 한 줄씩 남긴다.

```sh
python3 -B archive.py
python3 -B trial.py
out=$(mktemp)
python3 -B trial.py --capture > "$out"
```
