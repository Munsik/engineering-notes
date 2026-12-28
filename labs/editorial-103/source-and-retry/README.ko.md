# 복사한 필드와 다시 보낸 항목 확인

[English](README.md) · [실행 전 기준](plan.ko.md)

저장소 루트에서 아래 명령으로 두 회차의 요청과 응답을 검산한다. 새 실행은 run1.json과 run2.json이 없는 별도 사본에서 같은 명령 뒤에 --capture를 붙인다. Python 3.10 이상과 Docker, 로컬에 저장한 Elasticsearch 9.6.0 공식 이미지가 필요하다. [공통 도구](../field-visibility/trial.py)에서 이미지 이름과 Docker 호출만 가져온다.

```sh
python3 -B labs/editorial-103/source-and-retry/compare.py
```

외부 연결과 포트 공개 없이 단일 노드 두 개를 하나씩 실행했다. 각 노드는 Trial, CPU 1개, 메모리 3400m, JVM 힙 768m로 설정했다. [코드](compare.py)가 합성 입력과 판정식을 정의한다. [첫 회차](run1.json)와 [두 번째](run2.json)에 이미지 ID, 플랫폼, Python 버전, 요청 및 응답을 남겼다. 클러스터와 자동 문서 ID, 소요 시간은 비교에서 제외했다.

- 일반 색인 두 곳에서 code의 ignore_above는 3이다. abc만 일치했다. 제한이 4인 대상으로 재색인하자 두 조건 모두 문서 2개가 생성됐다. 원문을 보존하면 abc와 abcd를 모두 찾았다. 매핑에서 code를 원문에서 빼면 둘 다 찾지 못했다.
- 자동 문서 ID로 a와 b를 함께 보냈다. 첫 요청은 HTTP 200이지만 항목 상태는 201과 400이다. b의 정수 필드를 고친 뒤 전부 다시 보내면 a가 두 건이고 b가 한 건이다. b만 다시 보내면 각각 한 건이다.

두 번 모두 결과 ID와 개수가 같았다. 이 비교는 새 대상의 필드 검색과 업무 키별 저장 내역에 한한다. 수집기 동작과 처리량, 운영 복구를 검증하지 않았다.
