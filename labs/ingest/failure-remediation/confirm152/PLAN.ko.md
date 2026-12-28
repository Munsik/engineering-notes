# 실패 저장소의 재처리와 필수 값 검색 · 사전 계획

[English](PLAN.md) · [기존 실행기](../run.py) · [파이프라인 정의](../remediate.console) · [실행](record.py) · [입력 고정](protocol.py) · [오프라인 검산](verify.py)

실행 전에 위 코드 세 개와 두 언어의 계획을 한 커밋으로 고정한다. 아래 값은 사전 예상이다. 결과가 달라져도 이 계획을 수정해 맞추지 않는다. [9.5.5 요약](../results/remediation.json)과 [9.6.0 요약 1](../../../replay/results/failure1.json)·[2](../../../replay/results/failure2.json)는 과거 기록이다. 뒤의 두 파일은 바이트가 같고 각 회차의 실행 환경과 문서별 응답이 없다. 새 실험은 그 당시의 개별 결과를 복원하지 않는다.

## 질문과 개입

1. 같은 Bulk 요청에서 상태가 201인 항목은 모두 원래 스트림에 저장됐을까?
2. 실패한 문서 60건을 모두 만들면 300건의 사용자별 집계를 승인할 수 있을까?
3. 과거 실패가 그대로 남은 상태에서 같은 ID를 다시 만들면 어떻게 될까?

기본 비교는 같은 합성 입력으로 버전만 바꾼다. 매번 새 로컬 단일 노드를 쓰며 9.5.5, 9.6.0을 순서대로 두 차례 실행한다. 원본은 9.5.5 Trial을 명시한다. 새 비교는 두 버전 모두 자체 관리형 Trial로 고정한다. Basic과의 차이, Hosted·Serverless, 접근 권한, 처리량, 실제 고객 복구율은 검증하지 않는다. 컨테이너마다 임의로 배정된 루프백 포트, CPU 1개, 메모리 제한 2,600 MiB, 힙 1 GiB를 사용한다. 보안과 ML, GeoIP 다운로드는 끈다. 격리된 로컬 실습 전용이다.

[원본](../run.py)은 가져오기만 해도 고정 이름의 스트림을 지우고 요약을 쓴다. 새 실행기는 원본과 Console 파일을 임시 폴더에 바이트 그대로 복사한다. 원본의 네트워크 요청은 생성한 노드의 허용된 18개 메서드·경로 순서에만 연결한다. ES 환경값, 프록시와 리디렉션을 따르지 않는다. 원본의 첫 DELETE는 빈 노드에서 404를 예상한다. 저장·조회 요청은 원본을 유지한다. 중간에 읽기 요청을 더하고 정리 직전에 최종 상태를 보존한다. 과거 9.6.0용 [상위 실행기](../../../replay/failure.py)는 당시 사설 노드 주소를 사용하므로 실행하지 않는다.

## 회차별 판정표

| 단계 | 사전 예상과 구분 기준 |
| --- | --- |
| 입력 | 각 버전·회차의 분모는 300건이다. 0~299의 초 단위 시각과 메시지가 합성 순번을 구별한다. 끝자리 3은 객체 자리에 문자열을 넣은 30건, 7은 dissect에 맞지 않는 30건, 나머지 240건은 정상이다. 입력 원본은 교차 검산하며 새 ID나 필드를 넣지 않는다. |
| 최초 쓰기 | 요청 HTTP 200, 오류 표시 false, 300항목 모두 201을 예상한다. 실패 저장소 사용 60건과 정상 240건을 구분한다. 응답의 인덱스·ID를 각 저장소의 실물과 대조한다. 이름을 추출한 색인 실패 30건은 `document_parsing_exception`, 원문에 이름이 없는 처리 실패 30건은 `find_match`다. 후자에만 `error.pipeline`이 있다. |
| 재처리 전 | 최초 대상 실측 240건과 실패 저장소 60건을 확인한 뒤 실패 저장소를 롤오버한다. 이 단독 실험에는 동시 쓰기가 없다. 원본의 `lte: now` 조건은 운영 중의 재처리 범위를 동결하지 않는다. |
| 복구 | 수정한 기본 pipeline은 dissect 오류를 건너뛴다. 복구 pipeline은 문자열 응답을 `labels.response_raw`로 옮긴다. 모의 문서 한 건에서 복구와 기본 pipeline 순서를 확인한다. 두 유형을 함께 처리한 원본의 `_reindex`는 `op_type: create`로 60/60 생성, 충돌 0, 실패 목록 비어 있음을 예상한다. |
| 문서 대조 | 최초 정상 건의 저장 ID와 원문은 그대로이고 대상은 최종 300건, 실패 이력은 같은 이전 인덱스·ID·내용의 60건으로 예상한다. 순번별 메시지·시각·사용자·동작·응답 또는 보존한 문자열을 대조한다. `exists` 예상은 사용자 270건과 보존 문자열 30건이다. 사용자 이름 300개와 보존 문자열 30개를 각각 `match`로 검색한다. 이름이 없는 30개는 일치 없음, 나머지는 기대한 ID 하나만 나와야 한다. |
| 별도 Bulk 비교 | 원본의 정리가 끝나면 같은 템플릿의 빈 스트림 `logs-lab.remedy-confirm`을 만든다. 앞서 저장한 실패 60건의 `document.index`와 복제한 복구 pipeline의 목적지만 바꾸고, 실패 문서 ID를 명시한 create 60건을 보낸다. 201과 일치하는 ID·값 60건을 예상한다. 같은 쓰기 인덱스에 같은 ID를 다시 보내면 요청은 200, 항목은 409가 60개이고 새 저장은 0건일 것이다. |

별도 Bulk는 `_reindex` 내부의 항목 응답을 보여 주지 않는다. 기존 실행기의 `_reindex`는 요약 응답과 전후 저장본으로 판단한다. 명시한 ID의 반복, 자동 생성 ID와 롤오버를 거친 재시도는 서로 다른 조건이다. 복구한 문서 ID가 실패 저장소 ID와 같은지는 관측값으로만 보고하며 자동 중복 방지를 전제하지 않는다.

## 실행과 보존

저장소 안의 `labs/ingest/failure-remediation/confirm152/`에 놓고 해당 디렉터리에서 실행한다. Python 3.10 이상, requests와 로컬 Unix 소켓 Docker가 필요하다. 공식 Elasticsearch 이미지 9.5.5와 9.6.0은 미리 설치해 둔다. 이미지를 당겨오지 않는다. 실험 중 두 번째 부하 작업은 피한다.

```sh
python3 -B record.py inputs
python3 -B record.py capture
python3 -B verify.py
```

기존 `captures/`를 덮어쓰지 않는다. 재현할 때는 `capture --output <새 디렉터리>`와 `verify.py <같은 디렉터리>`를 쓴다. 각 회차의 `node.json`에는 실행 옵션과 이미지 ID가, `summary.json`에는 원본 실행기가 만든 새 요약이 남는다. `http.jsonl.gz`는 순번·시작과 종료 UTC·단계·메서드·경로·자료형·요청 본문·상태·응답 본문 순서다. 환경 정보는 필요한 필드만 요청한다. 준비 대기 요청과 헤더, 호스트 주소는 저장하지 않는다. 응답 본문은 HTTP 전송 압축을 푼 UTF-8이다. 입력·실행기·원시 자료 지문과 네 클러스터 UUID를 검산한다. 검산에는 Python 표준 라이브러리만 사용한다.

가용 공간 1 GiB 미만 또는 노드 여유 비율 15% 이하, 활성 Trial·버전·노드 식별 불일치, 예기치 않은 요청·응답·부분 검색, 판정표와 한 항목이라도 불일치하면 해당 근거를 보류한다. 수집 도중 오류가 나면 생성한 컨테이너만 정리하고 부분 기록을 보존한다. 새 전제는 별도 계획으로 먼저 남긴다. 일치하더라도 사용자별 보고에는 원문에 이름이 없는 건의 보완 또는 명시적 제외가 필요하다. 과거 Kibana 화면의 120·35건과 원본 요청을 이 시험으로 확인할 수 없다.

[Failure store](https://www.elastic.co/docs/manage-data/data-store/data-streams/failure-store) · [단계별 복구 권고](https://www.elastic.co/docs/manage-data/data-store/data-streams/failure-store-recipes) · [Bulk](https://www.elastic.co/docs/api/elasticsearch/operation/operation-bulk) · [Reindex](https://www.elastic.co/docs/api/elasticsearch/operation/operation-reindex) · [Exists](https://www.elastic.co/docs/reference/query-languages/query-dsl/query-dsl-exists-query)
