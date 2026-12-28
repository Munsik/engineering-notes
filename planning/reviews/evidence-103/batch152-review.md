# 152회차 문서 복구와 경보 판정 재검증

2026년 12월 27일. [직전 상태](pr100-history-068e015.md) · [한국어](https://github.com/Munsik/engineering-notes/commit/a05fad547c5c647fe1b026e222a42a6a2405b6fd) · [영어](https://github.com/Munsik/engineering-notes/commit/1461dd649fdd122cb0fe3c12296987d6be788e32) · [주장별 원문과 원자료](batch152-sources.tsv).

수집 02는 독립 환경을 새로 만들었다. 이상 탐지 10은 기존 독립 두 회차의 원자료로 다시 계산했다. 두 글에서 인용한 외부 문서와 구현 51개, 과거 저장소 자료 25개를 확인했다. 각각의 원문 또는 고정 리비전의 대표 파일을 내려받아 대조했다. 출처표의 행 번호는 해당 링크가 처음 등장하는 곳이다.

## 수집 02 · 재처리한 문서와 필수 값 검색

### 판정 범위

2026년 12월 27일, [기존 검토](batch-parse-review.md) 및 [109차 미결](batch109-review.md), 한국어와 영어 원고, [새 네 회차의 본문과 응답](../../../labs/ingest/failure-remediation/confirm152/captures/)을 대조했다. 기존 C13·V05·V07의 P를 재검토할 근거다. 두 언어에서 새로 확인한 범위로 결론을 좁혔다. 과거 응답을 복구했다는 판정이나 최종 편집 승인이 아니다.

- C13 ingest/02-where-to-parse.md E. [입력과 실행 환경](../../../labs/ingest/failure-remediation/confirm152/captures/start.json), [원본 지문](../../../labs/ingest/failure-remediation/confirm152/captures/manifest.json), 네 노드의 `node.json`, `http.jsonl.gz`와 `summary.json`을 확인했다. 자체 관리형 단일 노드 Trial, 버전별 두 회차, 총 네 UUID가 모두 달랐다. 모든 회차에 같은 합성 문서 300건을 넣었다. 첫 쓰기·쓰기 후 위치·개별 오류·수정 전후 메시지와 ID·복구 뒤 값별 검색·명시한 ID의 반복 결과를 구별한다. 이번 주장의 기준을 당시 요약에서 이 관측으로 옮긴다. 최초 적재와 별도 반복에서 항목별 Bulk 응답을 확인했다. `_reindex` 자체는 집계와 전후 저장본으로 확인했으며 내부 항목 응답을 보았다고 쓰지 않는다.
- V05 ingest/02-where-to-parse.md E. [사전 계획](../../../labs/ingest/failure-remediation/confirm152/PLAN.ko.md)과 [검산 안내](../../../labs/ingest/failure-remediation/confirm152/README.ko.md)를 대조했다. Python 3.14.2, requests 2.32.3, arm64, Docker 29.1.3, CPU 1개, 메모리 2,600 MiB, 힙 1 GiB로 고정했다. 보안·ML·GeoIP 다운로드를 끈 격리 노드에 9.5.5와 9.6.0을 번갈아 두 번씩 사용했다. 매번 새 노드의 버전·활성 Trial과 UUID를 처음과 끝에 확인했다. 요청과 응답은 준비 대기 및 헤더를 제외하고 회차당 45쌍이다. 최초 정상 240건, 실패 저장소 60건, 생성 60/60, 최종 300건, 사용자명 270건, 원래 응답 문자열 30건, 이전 실패 60건, 별도 재시도 충돌 60건이다. 버전별 두 회차의 건수 차이와 기대 ID 불일치는 모두 0건이다. 자동 ID 문자열은 회차별로 다를 수 있다. 부분 검색·대상 오인·기대값 한 건이라도 불일치 시 해당 판단을 거둔다. 이 기록으로 운영 처리량·경보 도착·과거 환경·기타 구독과 배포 형태까지 평가하지 않는다.
- V06 ingest/02-where-to-parse.md 보강. `errors: false`와 300개 항목 각각 201이 함께 나와도 원래 스트림에서 찾은 문서는 240건이다. 재색인 뒤 실패 기록의 `_id`로 60건 모두를 찾았다. [실패 저장소 문서 구조](https://www.elastic.co/docs/manage-data/data-store/data-streams/failure-store)의 `document.id`는 실패 당시 입력 ID다. 이번 매핑 오류 30건에서는 이 값이 실패 저장소 기록의 `_id`와 달랐다. 처리 실패 30건에서는 `document.id` 필드 자체가 없었다. 같은 ID라는 말의 범위를 자료와 함께 기록한다. 이름이 없는 원문 30건은 송신 측 보완 또는 명시적 제외 전까지 사용자별 집계 승인을 보류한다.
- V07 ingest/02-where-to-parse.md E. [원본 생성기](../../../labs/ingest/failure-remediation/run.py)와 [파이프라인](../../../labs/ingest/failure-remediation/remediate.console)의 합성 메시지와 시각, [새 실행기](../../../labs/ingest/failure-remediation/confirm152/record.py)의 복제·재생과 응답 저장을 대조했다. 이름 `u0` 등은 순번으로 생성한다. `user=kim`은 별도 모의 입력 한 건이다. 외부 데이터셋 또는 실제 사용자 활동의 표본이 아니다. 로컬 노드와 인덱스 식별자는 이 회차에서 생성됐다. 원응답에서 인증 헤더·일반적인 비밀값 접두사·사용자 홈 경로와 클라우드 주소 표식을 점검했으며 일치하지 않았다. 제3자 화면 `ingest-streams-data-quality.jpg`는 다른 `logs-lab.syslog-default`의 120·35건이다. 당시 요청과 응답이 없고 해당 실험의 입력으로 증명할 수 없어 두 원고에서 사진과 관련 숫자만 뺐다. [원파일과 출처 기록](../asset-sources.md)은 보존한다. 파일 자체의 공개 권한, 저장소 전체 권리, 최종 사이트 번들의 포함 여부는 별도 심사다. 기존 화면을 다시 쓴다면 이 범위의 V07은 보류한다.
- V11 ingest/02-where-to-parse.md 수집 글은 한영 모두 외부 링크 51종 62회다. 한국어와 영어 사전 계획, 재현 안내와 후속 실험을 두 언어에서 모두 열 수 있게 연결했다. 기존 절 제목·코드 블록과 핵심 판단은 그대로다. 실제 화면 검사 결과는 해당 커밋의 PR 본문에 남긴다.

### 과거 기록과 검산기 수정

[이전 9.5.5 요약](../../../labs/ingest/failure-remediation/results/remediation.json)은 초기 정상 240을 예상값으로 남겼다. [9.6.0 첫 파일](../../../labs/replay/results/failure1.json)과 [둘째 파일](../../../labs/replay/results/failure2.json)은 바이트 단위로 같다. 세 자료는 이전 로컬 시험이다. 당시 개별 응답·생성 ID와 회차를 새 실험에서 소급해 확인할 수 없다. 원고의 Elastic Cloud Hosted는 [Fleet 롤백 기간 설정](https://www.elastic.co/docs/reference/fleet/roll-back-integration)의 적용 범위다. 이 글의 이전 재처리 기록에서 Hosted 실험은 찾지 못했다. 다른 글의 ECH 수치를 가져오지 않는다.

사전 고정 파일 5개를 변경하지 않았다. 수집 후 [기존 검산기](../../../labs/ingest/failure-remediation/confirm152/verify.py)의 과거 요약 대조 단계에서 `LAB`이 정의되지 않은 오류가 났다. [보완 진입점](../../../labs/ingest/failure-remediation/confirm152/verify_capture.py)은 같은 [프로토콜](../../../labs/ingest/failure-remediation/confirm152/protocol.py)의 경로만 주입한다. 보관된 검산 출력 두 개가 일치했다. 이 두 출력은 새 실험 회차로 세지 않는다. 별도로 원시 응답 네 개를 직접 읽어 HTTP 45쌍, 최초 쓰기 300개의 대상 및 ID, 전후 원장, 실패 기록과 내부 ID, 개별 검색 및 별도 Bulk 반복을 검산했다. 원래 실행기는 불러오면서 고정 이름의 스트림을 삭제할 수 있다. 오프라인 검토는 확인 절차에 따라 `python3 -B verify_capture.py`를 쓴다.

### 실제 응답이 바꾼 판단

| 관찰 | 독립 대조와 반례 | 결정 |
| --- | --- | --- |
| 첫 Bulk 요청 | HTTP 200, 오류 표시 false, 300개 모두 201. 그중 60개는 `failure_store: used`다. 원래 스트림에 있는 240건의 인덱스·ID·내용이 복구 뒤에도 일치했다. | 적재 성공 건수에 실패 저장소 이동을 합치지 않는다. |
| 실패 단계 | 문자열을 객체 자리에 넣은 30건은 `document_parsing_exception`이고 `error.pipeline`이 없었다. `find_match` 30건만 이 필드가 있었다. | 전자는 이미 적용한 변환을 반복하지 않고, 후자는 빠진 처리부터 재검사한다. |
| 60건 복구 | `op_type: create`로 총 60건 생성, 충돌 0건, 실패 목록이 비었다. 대상 300건과 원래 실패 기록 60건이 공존했다. | 실패 시각과 인덱스, 복구한 ID를 분리한다. 롤오버 이후의 `::failures` 전체를 이전 범위로 간주하지 않는다. |
| 필수 값 330개 검색 | 네 회차 각각 후보 이름 300개 중 270개는 한 ID씩 일치하고 끝자리 7인 30개는 결과가 없었다. 끝자리 3인 별도 30개 문자열도 한 ID씩 일치했다. `u3`와 `3kb`는 같은 ID다. `broken line 7`에는 이름이 없다. | 전체 적재 300건과 검색 가능한 이름 270건을 분리한다. 이 시험으로 모든 필드의 완전한 보존은 주장하지 않는다. |
| 별도 스트림 반복 | 실패 60건의 ID를 지정해 같은 쓰기 인덱스에서 요청 본문을 바꾸지 않고 생성 요청을 반복했다. HTTP는 두 번 모두 200이다. 첫 60항목은 201, 다음 60항목은 409이고 저장된 ID·내용은 바뀌지 않았다. | 같은 쓰기 인덱스의 명시적 ID로 범위를 제한한다. 자동 생성 ID나 다른 쓰기 인덱스로 넘어간 뒤의 재시도는 미확인이다. |

### 공식 출처와 연결 범위

- [Elasticsearch 9.1.0 및 9.2.0 릴리스 노트](https://www.elastic.co/docs/release-notes/elasticsearch), [Failure store](https://www.elastic.co/docs/manage-data/data-store/data-streams/failure-store), [복구 절차](https://www.elastic.co/docs/manage-data/data-store/data-streams/failure-store-recipes)에서 새 로그 스트림의 기본 활성화, `error.pipeline`에 따른 복구 단계, 201과 저장 위치, 롤오버, 실패 보존 기간을 확인했다. 이 실험용 템플릿은 직접 켠다. 실제 기본값을 시험한 결과로 쓰지 않는다.
- [Bulk](https://www.elastic.co/docs/api/elasticsearch/operation/operation-bulk), [Reindex](https://www.elastic.co/docs/api/elasticsearch/operation/operation-reindex), [Exists](https://www.elastic.co/docs/reference/query-languages/query-dsl/query-dsl-exists-query), [ignore_malformed](https://www.elastic.co/docs/reference/elasticsearch/mapping-reference/ignore-malformed), [keyword](https://www.elastic.co/docs/reference/elasticsearch/mapping-reference/keyword)에서 요청·항목의 차이와 생성 전용 쓰기, 검색 가능한 값과 필드 존재의 차이를 확인했다. 별도 배열 시험에서 문서 c는 짧은 값만 검색돼도 존재 검사를 통과한다. 기존 요점은 이 반례와 일치한다.
- [Ingest pipelines](https://www.elastic.co/docs/manage-data/ingest/transform-enrich/ingest-pipelines), [Streams 품질](https://www.elastic.co/docs/solutions/observability/streams/manage-data-quality), [통합 필터](https://www.elastic.co/docs/reference/logstash/plugins/plugins-filters-elastic_integration), [Logstash 출력](https://www.elastic.co/docs/reference/logstash/plugins/plugins-outputs-elasticsearch), [Filebeat 출력](https://www.elastic.co/docs/reference/beats/filebeat/elasticsearch-output), [Fleet 갱신](https://www.elastic.co/docs/reference/fleet/upgrade-integration)에서 처리기 및 파이프라인 예외 처리의 차이, 필드 제외, 플러그인 구독, 409와 429, 통합 자동 갱신 예외를 대조했다. 재처리 실험으로 Agent·Logstash·Fleet의 실제 동작까지 입증하지 않는다.

## 이상 탐지 10 · 예외 적용 전후의 이상 기록과 경보

### 재심 범위

2026년 12월 27일. [117차](batch117-review.md)에서 사전 계획과 화면 출처를 보류했다. [138차](batch138-review.md)는 사전 계획에 따른 로컬 두 회차로 C12만 확인하고 Hosted 원자료가 없어 C13을 남겼다. [이전 구간 검토](batch-loopwindow-review.md)는 당시 Hosted 요약을 다시 셌다. 이번에는 [한국어](../../../src/content/docs/ml/anomaly-detection/10-operating-loop.md)와 [영어](../../../src/content/docs/en/ml/anomaly-detection/10-operating-loop.md)에서 주된 근거를 로컬 두 회차로 바꾸고 그 회차의 저장 결과를 다시 대조한다. 새 실험 횟수는 0이다.

- C13 ml/anomaly-detection/10-operating-loop.md 한영 교정 후 로컬 관측 범위에서 E로 판정했다. [계획](../../../labs/anomaly-detection/operating-loop/rerun-local/PLAN.md) 4617688, [실행기](../../../labs/anomaly-detection/operating-loop/rerun-local/run.py) e0323a0, [첫째](https://github.com/Munsik/engineering-notes/tree/e13efccda2b21604d5e0e6fdb1e24c6dac3f77e9/labs/anomaly-detection/operating-loop/rerun-local/results/run1)·[둘째](https://github.com/Munsik/engineering-notes/tree/e13efccda2b21604d5e0e6fdb1e24c6dac3f77e9/labs/anomaly-detection/operating-loop/rerun-local/results/run2) 실행의 환경·입력·조회 결과와 [검산 코드](../../../labs/anomaly-detection/operating-loop/rerun-local/analyze.py)를 구분했다. 실행 기록에는 선별한 응답과 결과 행이 있다. Bulk 본문과 개별 항목 응답, 일부 전체 HTTP 응답은 보존하지 않아 계획의 전량 보존 목표에 미달했다. 작업별 입력과 처리 건수, 이상 기록, 우선순위, 경보 문서와 판정별 집계는 해당 파일에서 직접 확인된다. 개별 입력의 전송 이력, 외부 통지, 이전 Hosted 수치까지 입증해야 하는 경우에는 보류한다.
- V05 ml/anomaly-detection/10-operating-loop.md 아래의 고정 입력과 무처리 대조, 호스트 조건과 값 조건을 구분했다. 계획의 5구간 이상 예상은 두 번 모두 틀렸다. 실패를 4구간 이상으로 사후 조정하지 않는다. 본문에는 관찰된 차이와 실패, 범위 밖의 장애, 배치 경보와 필수 경보를 다시 대조할 조건을 명시했다. 두 언어에서 이 범위에 한해 E로 판정했다.
- V07 ml/anomaly-detection/10-operating-loop.md [합성 입력](../../../labs/anomaly-detection/operating-loop/gen_metrics.py), [요청 예시](../../../labs/anomaly-detection/operating-loop/operating-loop.console), 별도 실행기의 생성·수집·변형과 관측값을 대조했다. 호스트와 팀은 합성 값이다. 로컬 실행의 식별자는 생성된 환경의 것이다. 일반적인 인증 헤더, 비밀값 접두사, 사용자 홈 경로 표식은 원자료 점검에서 확인되지 않았다. 두 과거 Kibana 사진 `loop-alert-row-actions.jpg`와 `loop-explorer-h07.jpg`는 새 실행의 결과를 보여주지 않는다. 양쪽 원고에서 사진과 화면 고유 주장은 제외하고 [기존 파일과 출처](../asset-sources.md)는 보존한다. 이미지를 제외한 두 언어의 근거에 한해 E로 판정했다. 기존 파일의 공개·재허락 권리, 기존 화면의 재사용 조건은 별도다.
- V11 ml/anomaly-detection/10-operating-loop.md 이상 탐지 글은 한영 모두 외부 링크 34종 40회다. 경보와 조사 상태, 실험 기능 및 등급과 실패의 범위를 함께 교정했다. 기존 절 제목·코드 블록과 핵심 판단은 그대로다. 실제 화면 검사 결과는 해당 커밋의 PR 본문에 남긴다.

### 독립 두 회차의 원자료 대조

회차마다 Elasticsearch와 Kibana 9.6.0의 새 로컬 Docker 환경, 보안 사용, 활성 Trial이다. `requests.json`의 클러스터 UUID와 Kibana UUID가 각각 다르다. 입력은 같은 seed 42와 같은 시간대이므로 서로 다른 현장 표본으로 보지 않는다. 2026년 12월 13일 10:10부터 27일 10:10 직전까지(KST) 50대 × 14일 × 하루 288건으로 회차마다 201,600건이다. Bulk 21회의 항목 수 합계와 `errors=false`를 확인했다. `a-data-counts.json`에서 네 작업 각각 처음 13일 입력·처리 187,200건, 마지막 하루를 더해 누적 201,600건이며 누락 필드·시각 역전 0건이다.

| 대조 대상 | 1회와 2회에서 일치한 관측 | 판단 한계 |
| --- | --- | --- |
| `a-jobs-after-change.json`, `requests.json` | 15분 단위 `high_mean(latency_ms)`를 `host.name`으로 나눴다. 처음 13일 후 네 작업을 다시 열고 J0 무처리, J1 기존 규칙의 목록을 h99에서 h07로 교체, J2 같은 목록과 `actual > 0` 추가, J3 목록 조건만 추가했다. | h99는 입력에 없다. J1과 J3의 차이는 적용 시점, J2와 J3은 값 조건이다. 어느 쪽도 배치 시간에만 한정되지 않는다. |
| `a-records.json` | 마지막 사흘 h07의 02:00 이상 02:30 미만 지연을 4배로 했다. 25일과 26일의 02:00·02:15 점수는 네 작업 모두 99.9·99.0, 51.2·41.8이었다. 27일 J0은 30.7·26.0, J1–3은 두 시각 모두 기록이 없었다. | 변경 전부터 점수가 내려갔다. 마지막 J0의 두 값은 모두 75 미만이고 J0에는 경보 규칙이 없었다. 경보 감소량이나 점수 하락 원인은 알 수 없다. |
| `a-notifications-after-change.json`, `a-notifications.json` | 직후의 시간 조건으로는 0건이었다. 전체 조회에서 J1 목록 교체와 J2·J3 탐지기 변경 통지를 확인했다. | 변경과 실제 적용 사이의 시간 또는 첫 구간의 즉시 적용을 증명하지 않는다. |
| `b-triage.json`, `a-records.json` | J1 조회의 기준 시각은 고정했다. h12, high, payments 한 행과 최고 99.27, 50 이상 4구간을 확인했다. 27일 04:15, 04:30, 04:45, 05:00에 99.3, 95.7, 89.0, 76.4로 모두 75 이상이었다. | 최고 90 이상과 높은 중요도로 예시 1등급이다. 다른 행이 없어 누락된 중요도에 대한 검사 결과는 증거가 되지 않는다. 예상한 최소 5개에 미달했다. |
| `c-rules-created.json`, `c-alerts.json`, `c-event-log.json` | J1에 기록 단위, 기준 75, 조회 12시간, 최근 48구간, 1분 간격, 중간 결과 제외, 외부 동작 없음으로 구성했다. 해당 규칙의 경보 하나가 열리고 복구됐다. h12 04:15의 최고 99.27 하나가 남았다. | 과거 요청을 요약에서 재구성했다. 점수 4개와 경보 문서 1개라는 차이로 미탐 3건을 셀 수 없다. h12는 배치 밖 다른 호스트다. 별도 기본값 규칙은 사전 기대가 없어 결론에서 뺐다. |
| `c-ilm.json` | `.alerts-ilm-policy`의 hot 단계에서 `max_age=30d`와 `max_primary_shard_size=50gb`, 삭제 단계 없음을 직접 확인했다. | 검산 코드의 이름에 50gb가 있지만 용량 값은 원문을 따로 대조해야 한다. 다른 환경의 삭제 기한으로 해석하지 않는다. |

[검산 결과](../../../labs/anomaly-detection/operating-loop/rerun-local/results/summary.json)에서 각 회차 16개 검사 중 거짓은 `B_first_row_buckets_ge5` 한 개다. 이 비율을 업무 성공률로 쓰지 않는다. 같은 입력에서 재현된 표의 값은 표기 자릿수 기준이다.

### 판정 원장과 철회 조건

`d-verdicts.json`에서 조인 직전과 직후 모두 V0–3은 7행, V4는 8행이다. 기본 5건은 정탐 2, 오탐 1, 미정 1, 누락 1로 두 회차에서 완료 3/5, 정탐 2/3, 미완료 2/5, 완료 대기 1·2·3분의 중앙값 2분이다. 미정을 지우거나 누락 행에 미정을 넣어도 그대로다. 정탐 하나를 계획 작업으로 바꾸면 완료 3/5가 유지되고 정탐은 1/3로 바뀐다. 별도 미완료만 2건인 그룹은 정탐 비율과 중앙값 모두 `null`이다. V4는 여기에 1분 후 정탐으로 판정한 **새 경보**를 하나 추가해 완료 1/3, 정탐 1/1, 중앙값 1분이다. 기존 두 건 중 하나를 완료했다는 설명은 분모가 다르다. 응답 시각은 합성이다. 판정 저장 화면, 워크플로 실행과 담당자의 실제 처리 시간은 재현하지 않았다.

낮 시간의 h07 장애와 배치 시간의 다른 호스트 장애는 시험하지 않았다. 현장 변경 승인은 보류한다. 책임자는 예외 전후 같은 입력과 같은 경보 규칙으로 두 조건을 추가하고, 장애 ID별 최초 경보·판정·전달 내역을 별도 장애 원장과 맞춰야 한다. 승인된 배치 경보만 줄고 필수 경보가 모두 남을 때 유지한다. 필수 경보가 하나라도 빠지면 변경을 되돌려 다시 전달되는지 확인한다. 현재 요점에 이 판단과 미확인이 있어 수정하지 않았다.

### 이전 자료의 한계

- [Hosted 9.5.5](../../../labs/anomaly-detection/operating-loop/results/ech-9.5.5.json)는 종료 시각 2026년 11월 30일 15:10(KST), 대조 작업 없는 한 번의 요약이다. h12의 50 이상 6구간과 75 이상 5구간, 경보 문서의 점수 4개, h27 94.47은 당시 요약만의 값이다. 원문 및 점수별 구간 대응은 미확인이다. 버전·하루 중 시각이 함께 달라 편차를 버전 효과로 해석하지 않는다.
- [Hosted 9.6.0 재조회](../../../labs/anomaly-detection/operating-loop/results/agent-recheck.json)는 12월 20일 두 ID를 지정한 조회의 HTTP 404, 접두어 조회의 HTTP 200과 작업 0건을 전사했다. 12월 14일 처리 건수나 데이터 피드·대화의 삭제 여부는 알 수 없다.
- [단일 노드 첫째](../../../labs/replay/results/verdict1.json)·[둘째](../../../labs/replay/results/verdict2.json) 집계는 위의 독립 두 회차에 더하지 않았다. [마감 경계 사례](../../../labs/editorial-103/verdict-and-rank)는 별도의 합성 입력과 실행으로, 같은 수의 판정 행에서 ID가 중복되는 반례다.

### 공식 자료 대조

- [탐지기 규칙](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-update-job)에서 `skip_result`와 `skip_model_update`의 동작이 다르다. [ML 경보](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-configuring-alerts)의 구간 선택과 점수, 외부 동작을 분리했다. [경보 확인과 태그](https://www.elastic.co/docs/explore-analyze/alerting/alerts/view-alerts)는 조사 상태를 나타낼 수 있다. 확인 처리만으로 최종 판정이나 외부 전달 중지를 증명하지 않는다.
- [COUNT_DISTINCT](https://www.elastic.co/docs/reference/query-languages/esql/functions-operators/aggregation-functions/count_distinct)의 구간 수는 근삿값이어서 개별 시각을 대조했다. [LOOKUP JOIN](https://www.elastic.co/docs/reference/query-languages/esql/commands/lookup-join)은 중복 일치하면 행이 늘어날 수 있어 경보 ID별 유일성과 조인 전후 건수를 함께 본다.
- [자체 구축 구독](https://www.elastic.co/subscriptions)의 주 5와 [Hosted 구독](https://www.elastic.co/subscriptions/cloud)의 주 4에서 이상 탐지 기반 경보에 Platinum 또는 Enterprise가 필요하다. [사용자 정의 워크플로](https://www.elastic.co/docs/explore-analyze/workflows/authoring-techniques/troubleshooting)는 두 배포에서 Enterprise가 필요하다. [입력 대기](https://www.elastic.co/docs/explore-analyze/workflows/steps/wait-for-input), [Agent Builder 작업 생성](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-jobs-from-agent-builder)은 이번 로컬 집계에서 실행하지 않았다. Trial의 관측으로 개별 구독 권한을 판정하지 않았다.

## 예상하지 못한 문서 오류와 후속 비교

[최초 계획](https://github.com/Munsik/engineering-notes/commit/13df07ebf89b2c1ff076151927745f2d15b17901)과 [기록](https://github.com/Munsik/engineering-notes/commit/f376b0dfd1806186c69eb07146e24ea3335d0f37)은 실행한 파이프라인의 순서를 확인했다. 각 회차의 20번째 응답에는 HTTP 200과 두 이름이 있었지만 `docs[0].doc.error`에 `_id` 관련 `document_parsing_exception`도 있었다. 첫 검산기는 이 문서 오류를 검사하지 않는다. 모의 검증이 통과했다는 결론은 채택하지 않았다. 실제 재색인은 별도의 요청과 전후 원문·ID·검색 결과로 확인했다. 원문은 11월 26일자지만 실패 시각은 12월 27일이다. 기록기와 노드의 시각 차이가 있어 두 시계로 처리 지연을 추정하지 않았다.

이 오류를 본 뒤 [후속 계획](https://github.com/Munsik/engineering-notes/commit/3e43039ea369af05df0af3b1db514b7da51bf377)을 별도로 고정했다. [실행기와 원자료](https://github.com/Munsik/engineering-notes/commit/207d7680816e95d9be112e337f798c9f72a46a6a)를 기존 실험과 분리했다. 각 버전의 첫째 노드는 원래 요청 뒤 ID를 지정한 요청을, 둘째는 그 역순으로 받았다. 요청한 입력 문서의 `_id` 외에는 조건을 유지했다. 원래 네 회차 180쌍과 후속 네 회차 84쌍을 따로 보존했다. 별도 작업본의 계획과 결과를 순서대로 가져왔고 최종 실험 디렉터리의 Git 트리 식별자를 대조했다.

| 버전 | 회차 | ID 생략 | sample-1 지정 | 두 요청 뒤 원래 스트림 |
| --- | --- | --- | --- | ---: |
| 9.5.5 | 1·2 | 모두 문서 오류 | 모두 문서 오류 없음 | 각각 240건 |
| 9.6.0 | 1·2 | 모두 문서 오류 | 모두 문서 오류 없음 | 각각 240건 |

모든 쌍에서 HTTP 200, 복구 다음 기본 파이프라인, 대상 인덱스와 변환된 원문은 일치했다. [모의 수집](https://www.elastic.co/docs/api/elasticsearch/operation/operation-simulate-ingest)은 실제 색인이 아니다. 일반 쓰기에 항상 ID가 필요하다고 해석하지 않는다. [재현 안내](../../../labs/ingest/failure-remediation/confirm152/simulation-id/README.ko.md)에 새로운 폴더를 쓰는 실행과 보존본 검산을 구분했다. 기존 실험의 README에서는 재색인한 ID가 실패 저장소 기록의 ID임을 명시했다.

## 운영 판단을 바꾼 예외

- 수집 02에서 전달 구간의 메타데이터가 유실되면 기본 파이프라인이 다시 실행될 수 있다. Filebeat 기본 정책과 두 태그의 출력 카운터 등록명을 구별했다. 스칼라 필드의 잘못된 값, 문서 전체 거부, 필드 한도를 넘긴 동적 필드의 무시를 구분했다. 연도가 없는 시각을 모두 1년씩 빼지 않도록 수정했다. 두 예전 배열 실험에서는 실제 보낸 `exists`, `_ignored`와 긴 값 조회로 해석을 좁혔다.
- 이상 탐지 10은 한 회차당 경보 하나가 있어도 모든 장애에 통지된다는 주장을 보류한다. 04:15는 최고 점수 구간의 시작이다. 로컬 경보는 11:39:38.297→11:40:38.304, 11:45:44.957→11:46:44.974(KST)에 열렸다가 복구됐다. 조사 상태는 계속 열려 있었다. 과거 Hosted 태그 편집 실패와 공식 버전 지원을 분리했다. 기존 실습 파일 7번의 설명은 현행 Console과 달라 양쪽 원고에서 `kbn:`과 모의 동기화를 안내했다. 실험의 내부 초기화 요청과 공개 API 안내는 별개다.
- [자산 기록](../asset-sources.md)에서 이전 캡처와 현재 인용을 구분했다. 두 원고의 핵심 판단과 시나리오는 그대로라 기존 모델 독해와 불일치 기록을 유지한다. 사람의 이해도나 현장 적용, 최종 편집 승인을 확인하지 않았다.
