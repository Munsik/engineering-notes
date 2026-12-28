# 대시보드에 저장한 시간과 직접 검색한 시간

[English](README.md)

목적은 전체 정의를 다시 보낼 때 `time_range`를 생략하면 무엇이 저장되는지 확인하는 것이다. 먼저 [실행기](run.py)를 읽고 `timeRestore`의 변화를 예상한다. [형제 디렉터리의 예제](../dashboards-as-code/dashboards/web-logs-overview.json)에서 패널 배치만 가져와 합성 주문 건수를 표시하도록 설정했다. 샘플 데이터나 외부 레코드를 복사하지 않는다.

이 디렉터리에서 Python 3, Bash, jq로 확인한다. 새 실험에는 로컬 Docker 이미지 Elasticsearch와 Kibana 9.6.0이 필요하다. Basic, 각 2 CPU, 메모리 2160 MiB와 2600 MiB, Elasticsearch 힙 768 MiB. 회차마다 외부 연결과 공개 포트가 없는 네트워크에서 루프백만 공유한다. 이때만 인증을 끈다. 새 결과 경로는 미리 만들지 않는다.

```sh
python3 -B check.py
bash guards.sh
python3 -B run.py fresh
python3 -B check.py fresh
```

[첫째](raw/run1.jsonl)와 [둘째](raw/run2.jsonl) 모두 같은 ID로 저장, 생략, 복원 순서로 PUT했다. GET의 정의와 [내보내기](https://www.elastic.co/docs/api/kibana/operation/operation-post-saved-objects-export) 결과를 대조하면 시간 복원 플래그는 참, 거짓, 참이다. 2026-12-01 10:30 UTC의 주문 1건을 대상으로 10–11시와 11–12시를 직접 검색하면 각각 1건과 0건이다. 시작 포함, 끝 제외다. 같은 단계의 회차 간 건수 차이는 0건이다. 두 검색은 독립된 대조군이다. 화면의 자동 선택이나 렌더링은 확인하지 않는다.

[셸 시험](guards.sh)은 보관한 GET 본문을 임시 디렉터리에서 재생한다. 제목 변경, 경고와 빈 응답은 합성했다. [회차별 9건](raw/guards.txt)의 종료 코드와 경고 시 파일 보존을 검사한다. 실행 중 외부 요청을 보내지 않는다.

## 12월 27일 추가 검증

[실행 전 계획](PLAN-143.md) · [1회차](repeat143/run1.jsonl) · [2회차](repeat143/run2.jsonl) · [셸 재생](repeat143/guards.txt)

독립된 9.6.0 Basic 두 곳에서 세 단계 플래그와 1건·0건이 같았다. 회차 간 건수 차이는 0이다. 기존 GET 응답 두 건을 재생한 셸 시험도 각각 9개 종료 코드가 예상과 같았다. 정의 저장과 검색을 따로 확인했다. 브라우저에서 자동으로 선택한 시간은 측정하지 않았다.
