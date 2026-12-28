# 템플릿과 대시보드 복원 시험

[English](README.md)

2026년 12월 21일에 로컬 Docker에서 Elasticsearch와 Kibana 9.6.0을 두 번 새로 띄웠습니다. Elasticsearch Basic 노드의 네트워크를 끄고 Kibana와 루프백을 공유했습니다. 호스트 디렉터리나 외부 클러스터를 사용하지 않았습니다. 각각 CPU 2개, 메모리 2160 MiB와 2304 MiB, Elasticsearch 힙 768 MiB를 할당했습니다. 보안을 끈 이 구성은 격리 시험 전용입니다.

이 폴더에서 [1회차](raw/run1.jsonl)와 [2회차](raw/run2.jsonl)는 `python3 -B check.py`로 대조합니다. [실행 코드](run.py)의 두 이미지를 로컬에 준비한 뒤 `python3 -B run.py fresh`, `python3 -B check.py fresh`로 새 결과를 확인합니다. fresh는 존재하지 않는 경로여야 합니다. 실행한 컨테이너와 볼륨은 종료 시 정리합니다.

- 1~17행에서 버전과 라이선스를 확인하고 합성 템플릿의 code 타입만 keyword → long → keyword로 바꿨습니다. 매 단계에 새 인덱스를 만들었습니다. 세 매핑은 생성 시 타입을 유지했습니다. version과 _meta는 세 번 모두 같았고 처음과 마지막 템플릿 조회에서 modified_date_millis만 달랐습니다.
- 18~25행은 패널이 없는 시험 대시보드와 참조 대상 데이터 뷰 하나를 사용합니다. 객체 생성 호출은 시험 준비용입니다. 내보내기에서 includeReferencesDeep 생략과 true를 비교했습니다. 반환된 NDJSON을 각기 빈 공간에 그대로 넣었습니다. 생성 시각과 ID 같은 서버 생성값은 회차마다 달라질 수 있어 각 가져오기 입력은 해당 내보내기 결과와 대조합니다.
- 본문 마지막 요약 행을 빼고 센 내보내기 객체 수는 1개와 2개, 가져오기 successCount는 0과 2였습니다. 모두 HTTP 200이었습니다. 기본 조건에서 두 번 다 missing_references가 나왔습니다. 조건별 개수의 회차 간 차이는 0입니다. 실제 패널 표시, 권한, 응답 시간, 과거 Hosted 동작은 검증 범위 밖입니다.
