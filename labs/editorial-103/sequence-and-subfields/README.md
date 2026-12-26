# 순번 배열과 나중에 추가한 검색 필드

[사전 계획](plan.md) · [요청과 합성 입력](compare.py) · [실행 1](run1/responses.jsonl) · [실행 2](run2/responses.jsonl)

2026-12-24. 이 디렉터리에서 로컬 Docker 이미지 Elasticsearch 9.6.0(sha256:af6b869f3145a0f58406a780a6a212e50f54ab52f7eee94b402790d45858cb17)로 아래 명령을 순서대로 실행한다. 출력 경로는 새 이름을 써야 한다. 각 실행에서 새 단일 노드와 임시 볼륨을 사용하고 종료 때 제거한다. 외부 네트워크·공개 포트 없이 Trial, 보안 비활성, 3 GiB 컨테이너와 1 GiB heap을 사용했다. 각 줄은 메서드, 경로, 상태 코드, 응답 순서다. 두 번 모두 시작 직후 라이선스 조회에서 HTTP 404를 받았다. 재조회로 Trial을 확인하고 입력을 보냈다.

```sh
python3 -B compare.py fresh1
python3 -B compare.py fresh2
```

- a–d 순서로 long은 1·2·2·null, keyword는 1·1·2·null이었다. b만 [7]로 다시 쓰면 두 매핑 모두 1·1·2·null이다. b의 원문 배열을 정정했는지 keyword의 수치만으로 판별할 수 없다. 순번 7의 실제 송신 횟수는 시험하지 않았다.
- items의 전체 검색은 전후 모두 두 건, _ignored 존재 검색은 모두 0건이었다. title.raw 정확 일치 검색은 new에서 new와 old로 늘었다. old만 다시 색인한 응답에서 갱신 1건과 충돌 0건을 대조했다. 동시 변경과 운영 부하는 시험하지 않았다.
- 두 회차 간 문서별 값 수와 검색 ID 집합의 차이는 없다. 처리 시간은 비교하지 않았다. 과거 수집 경로나 필드 비용 시험과 별개의 기능 시험이다.

보관 자료 재계산은 저장소 루트에서 `python3 -B labs/editorial-103/sequence-and-subfields/recount.py`로 실행한다. run1과 run2의 recount.txt는 동일하다. 추가 독해는 이 폴더의 reading.py에 --capture를 붙여 로컬 모델로 실행했다. 기존 응답 파일이 없는 별도 사본이 필요하다. initial은 7b9ca21, 현재 응답은 2e04ae5의 요점이다. 인수 없이 실행하면 현행 입력 해시를 대조한다.
