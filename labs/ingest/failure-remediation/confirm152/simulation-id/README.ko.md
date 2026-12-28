# 모의 응답에서 문서 오류 확인하기

[English](README.md) · [사전 계획](PLAN.ko.md) · [요청과 응답](runs)

HTTP 상태가 200이어도 `docs[0].doc.error`를 확인합니다. [모의 수집 API](https://www.elastic.co/docs/api/elasticsearch/operation/operation-simulate-ingest)는 변환된 문서를 반환하며 실제로 색인하지 않습니다.

합성 문서 한 건을 복구하는 요청을 새 로컬 Trial 노드 네 곳에서 비교했습니다. 9.5.5와 9.6.0에서 두 번씩 실행했습니다. 모든 노드에서 두 요청 모두 HTTP 200이었습니다. 복구와 기본 파이프라인 순서로 실행됐고 변환한 원문도 같았습니다. 입력 문서 ID를 생략하면 `_id`를 언급하는 문서 파싱 오류가 나왔고, `_id`에 `sample-1`을 지정하면 문서 오류가 없었습니다. 각 버전의 두 번째 회차에는 순서를 바꿨습니다. 대상 문서 수는 네 번 모두 240건으로 유지됐습니다. 이 결과는 해당 모의 요청과 파이프라인 조합에 한정합니다. 일반 쓰기에 ID 지정이 필수라는 근거로 사용할 수 없습니다.

이 폴더에서 `python3 -B compare.py verify runs`로 요청과 응답 84쌍을 오프라인 검산합니다. 새로 수집하려면 아직 없는 폴더 이름을 써서 `python3 -B compare.py capture fresh`를 실행합니다. Python 3.10 이상과 requests, 로컬 Docker Unix 소켓, 설치된 두 공식 이미지가 필요합니다. [수집기](../record.py)는 CPU 1개, 메모리 2,600 MiB, 힙 1 GiB인 임시 노드를 한 번에 하나씩 시작합니다. 합성 입력을 쓰고 접근 제어 없이 로컬 루프백 포트를 사용합니다. 격리된 실험 장비에서 실행하고 외부에 포트를 노출하지 마세요.
