# fingerprint 재전송·충돌·rollover · 수집 05와 변경 관리 10 재검토

2026-12-25 KST · [사전 계획](plan.md) · [English](README.md)

## fingerprint 시험

로컬에 있던 `docker.elastic.co/elasticsearch/elasticsearch:9.6.0`(image `sha256:af6b869f…`)과 `docker.elastic.co/logstash/logstash:9.5.5`(image `sha256:d170c921…`)만 사용했습니다. 회차마다 새 `--internal` Docker 네트워크와 새 단일 노드를 만들었고 포트는 열지 않았습니다. 격리된 네트워크 안이라 보안 기능은 껐습니다. Logstash에 번들된 Elasticsearch output은 12.1.6, fingerprint filter는 3.5.0입니다([plugins.txt](fingerprint/plugins.txt)).

[합성 이벤트 5건](fingerprint/events.json)을 `clone`으로 복제해 기본 `logs` 템플릿(index.mode `logsdb`)이 적용되는 data stream 두 곳에 보냈습니다. `fpa`는 `message`, `host.name`, `@timestamp` 세 필드로, `fpb`는 여기에 `seq`를 더해 `[@metadata][_id]`를 만들고 `document_id`로 썼습니다. e2와 e3은 세 필드가 같고 `seq`만 다릅니다.

| 단계 | fpa 문서 | fpa 누적 409 | fpb 문서 | fpb 누적 409 |
| --- | ---: | ---: | ---: | ---: |
| 1. e1–e5 전송 | 4 (e3 없음) | 1 | 5 | 0 |
| 2. e1 재전송 | 4 | 2 | 5 | 1 |
| 3. rollover 뒤 e1 재전송 | 5 (e1이 두 backing index에 한 건씩) | 2 | 6 (e1 두 건) | 1 |

[1회차](fingerprint/run1/result.json)와 [2회차](fingerprint/run2/result.json)가 실행 전에 적은 기대값과 모두 같았습니다. 409는 Logstash 로그에 `WARN ... Failed action {status: 409, ...}` 한 줄로 남았고 재시도 로그는 없었습니다. Logstash 종료 코드는 모두 0이었습니다. 즉 Logstash 기준으로는 정상 종료여도 e3은 저장되지 않았습니다.

```sh
# 저장소 루트에서. 저장 원본만 읽는다.
python3 -B labs/editorial-103/ledger-and-migration/fingerprint/verify.py
# 새로 실행하려면 위 두 이미지가 있는 신뢰할 수 있는 Docker 환경의 빈 폴더에서
python3 -B <repo>/labs/editorial-103/ledger-and-migration/fingerprint/run.py run1
```

**한계** · 단일 노드, 보안 기능 끔, Logstash 한 대, 작업자 한 개(`-w 1`)입니다. Agent fingerprint processor 경로는 시험하지 않았습니다. 처리량과 색인 비용은 재지 않았습니다. 2 CPU 노트북에서 실행 시간 차이를 비용 비교로 쓸 수 없기 때문입니다. 실제 장애 중 재전송, 다중 Logstash, Kafka를 거친 ID 보존도 범위 밖입니다.

## 기존 원본 재검산

변경 관리 10이 인용한 수치는 저장된 원본을 읽는 기존 검사 코드로 두 번 다시 계산했습니다. 두 회차 출력은 바이트 단위로 같았습니다. 이것은 재집계이며 새 제품 실행 횟수에 넣지 않습니다.

| 코드 | 확인한 값 |
| --- | --- |
| `udp-and-cutover/verify.py` | 원격 복사 생성 4,500·충돌 0(276/179 ms), 재시도 생성 0·충돌 4,500(71/45 ms) |
| `routing-and-identity/recount.py` | Hosted 41건, 순번 합계 219 → 317 → 219, 두 회차 |
| `udp-and-cutover/trial.py` | 10월 경계 주문 합계 12와 6, 서울 기준 10/1 2·10/31 4 |
| `boundaries/verify.py` | 49개 요청 검증 두 회차 |
| `retries-and-revisions/check.py`, `recount.py` | 덮어쓰기 A 결제, 보존 A 취소, data stream rollover 뒤 A 두 건 |
| `bulk-and-deletes/check.py` | 1일 범위 재복사 삭제 0건, A만 갱신 |

과거 Elastic Cloud Hosted 9.5.5 점검은 개별 응답 원본이 없습니다. 변경 관리 10의 어떤 수치도 이 점검에 기대지 않으므로 본문 근거에서 뺐습니다.

## 출처 대조

두 글의 한영 본문에 있는 외부 링크 61개(수집 05 39개, 변경 10 24개, 공통 2개)를 2026-12-25 18:45 KST에 GET했습니다. 모두 HTTP 200이었고 리디렉션은 없었습니다. 페이지 제목과 인용한 주장을 대조한 결과와 본문 해시는 [batch104-sources.tsv](../../../planning/reviews/evidence-103/batch104-sources.tsv)에 있습니다. 페이지 본문은 제3자 저작물이라 저장소에 넣지 않았습니다.

## 독해

[retest104](../reader/retest104/)에서 기존 probe와 transfer 설정으로 수정 전(`first`)과 후(`revision`)를 각각 두 번 실행했습니다. 모델 대리 독해이며 실제 독자 시험이 아닙니다.
