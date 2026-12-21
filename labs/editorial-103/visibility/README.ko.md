# 검색 범위가 바꾼 결과

[English](README.md) · [실행 전 기준](plan.ko.md) · [코드](trial.py) · [첫 응답](run1.json) · [둘째 응답](run2.json)

2026-12-21. 합성 문서 네 건을 각각 새 Elasticsearch 9.6.0 trial 컨테이너에 색인했다. 단일 노드, CPU 1개, 메모리 2100 MiB, heap 768 MiB, 외부 네트워크 차단. 입력은 코드의 DATA, 시각은 UTC로 고정했다. 같은 관리자가 같은 match_all로 인덱스 4건(A 2, B 2)과 필터 별칭 2건(A 2)을 조회했다. 사용자 권한이나 DLS는 시험하지 않았다.

수집 06의 P7에서 인덱스와 시계만 고정한 뒤 조회 기간을 바꿨다. recent(14분)은 15분 기준 미달이다. 하루 창에는 edge와 day, 이틀 창에는 older도 나타났다. day와 older는 1초 차이지만 정수 분으로는 둘 다 1440이다. 다섯 번째 등록 대상 never는 입력이 없어 양쪽에서 빠졌다. 두 실행의 대상과 건수 차이는 0이다. 같은 분의 행 순서, 임의 ID, 지연과 처리량은 판정에 쓰지 않았다.

Python 3.10 이상과 로컬 Docker 이미지가 필요하다. 이 폴더에서 아래 명령으로 저장 응답을 확인하고 새 결과는 별도 경로에 둔다. 각 JSON 행의 calls는 순서대로 메서드, 경로, 입력, 태그, 상태, 응답이다. 컨테이너와 해당 볼륨은 실행 직후 제거한다.

```sh
python3 -B trial.py
out=$(mktemp)
python3 -B trial.py --capture > "$out"
```
