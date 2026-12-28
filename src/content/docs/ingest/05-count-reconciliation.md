---
title: "ES|QL로 로그 수집 누락과 중복 검증하기"
description: "같은 시간 범위에서 소스, 수집기 입력과 출력, Elasticsearch 저장 건수를 비교합니다. 누락과 중복이 서로 상쇄될 수 있으므로 순번도 대조합니다."
related:
  - ingest/06-flow-dashboard
  - ingest/04-syslog-udp
  - detection/01-trustworthy-alerting
sidebar:
  label: 05. 건수 정합성
  order: 5
tags: [ingest, audit]
measuredVersions: ["9.5.5", "9.6.0"]
lastReviewed: '2026-12-28'
---

어제 보낸 로그 10건이 Elasticsearch에서도 10건으로 조회됩니다. 수집 담당자는 일일 보고서에 수집률 100%라고 써도 될까요? 송신 기록과 검색 결과에서 어떤 항목을 맞춰 볼지 먼저 정해 보세요.

:::note[정정 · 2026년 12월 19일]
과거 UDP 시험의 송수신 원본을 확인할 수 없어 해당 손실률과 손실 지점에 대한 추정을 뺐습니다. 순번을 대조할 수 있는 실험으로 계산 근거를 바꿨습니다.
:::

:::note[기준]
- Elastic Stack 9.x 기준으로 2026년 12월 24일에 공식 문서를 확인했습니다. 실측은 로컬 self-managed와 Elastic Cloud Hosted(ECH)에서 했습니다. 배포별 기능·알림 채널은 [구독표](https://www.elastic.co/subscriptions)와 계약을 확인하세요.
- [failure store](https://www.elastic.co/docs/manage-data/data-store/data-streams/failure-store)는 Stack 9.1부터 GA입니다. [Data Set Quality](https://www.elastic.co/docs/solutions/observability/data-set-quality-monitoring)는 Stack과 Serverless에서 beta입니다.
- [ES|QL 예제와 fingerprint 설정](https://github.com/Munsik/engineering-notes/tree/main/labs/ingest/reconciliation)은 수집 대조 실습에 있습니다.

- [순번별 대조와 복구](https://github.com/Munsik/engineering-notes/tree/e1df2540c1b63e2195ee8ce43b4b65078ccdc96b/labs/editorial-103/first-value-and-counts)는 로컬에서 같은 입력으로 두 번 확인했습니다. [2026년 12월 18일 기록](https://github.com/Munsik/engineering-notes/tree/main/labs/repeat-96)과 이전 실험 자료는 당시 수치를 다시 계산할 때만 사용합니다.
:::

[핵심 판단](#key-takeaway)

## 대조 구간

```mermaid
flowchart LR
    S["① 소스<br/>보낸 건수"] --> I["② 수집기 입력<br/>받은 건수"]
    I --> O["③ 수집기 출력<br/>ack 받은 건수, drop, filter"]
    O --> E["④ Elasticsearch<br/>성공, 실패, failure store"]
    E --> D["⑤ 저장 건수<br/>검색되는 문서"]
```

| 구간 | 카운터 | 어디서 보나 |
| --- | --- | --- |
| ① 소스 | 장비의 송신 통계, 파일 줄 수, 애플리케이션 순번, 큐의 메시지 수 | 소스 시스템 |
| ② 수집기 입력 | Agent 입력 지표, Logstash pipeline events `in` | Agent 모니터링 data stream, Logstash node stats API |
| ③ 수집기 출력 | Agent 출력 확인 응답(ack), 실패, 중복, 버림. Logstash `out`, `filtered`, dead letter queue(DLQ) | Agent 모니터링, Logstash node stats와 DLQ |
| ④ Elasticsearch | bulk 실패, failure store로 redirect된 문서 | failure store, 수집기 로그 |
| ⑤ 저장 | data stream별 문서 수 | `_count`, ES\|QL |

한 이벤트에서 문서 하나를 만드는 경로라면 차이가 처음 나타나는 구간부터 조사합니다. 먼저 진행 중인 전송과 큐 적체, 필터 정책, 한 이벤트를 여러 건으로 나누는 처리를 확인하세요. 확인 응답은 다음 단계가 보냈을 수 있고, failure store로 보낸 문서도 성공 응답을 받습니다. 카운터 차이만으로 유실 지점을 확정할 수 없습니다.

- ①과 ② 사이: 네트워크, UDP drop([04](../04-syslog-udp/)), 수집기가 멈춘 구간([03](../03-no-gap-ingest/))
- ②와 ③ 사이: 수집기의 drop processor, 조건부 버림, Logstash filter의 `drop`, memory queue 유실
- ③과 ⑤ 사이에는 파싱 오류와 mapping 충돌을 조사합니다. [Logstash의 문서별 400·404 처리](../02-where-to-parse/#처리-실패-후-문서의-경로)도 확인합니다.
- ⑤가 ①보다 크면 분할이나 다른 소스의 유입을 제외한 뒤 중복 ID를 찾습니다.

카운터는 같은 프로세스가 계속 실행된 구간끼리 비교하세요. 누적값은 끝값에서 시작값을 뺍니다. 재시작으로 초기화된 구간은 따로 계산하고 경계값이 없으면 미확인으로 남깁니다.

- [Agent 모니터링](https://www.elastic.co/docs/reference/fleet/monitor-elastic-agent)을 켰다면 실제 수집된 [Beat 필드](https://www.elastic.co/docs/reference/beats/metricbeat/exported-fields-beat)를 확인합니다. `beat.stats.libbeat.pipeline.events.*`에서 `published`, `filtered`를, `beat.stats.libbeat.output.events.*`에서 `acked`, `failed`, `dropped`, `duplicates`, `failure_store`를 찾습니다. 필드가 없으면 0으로 간주하지 마세요.
- Logstash는 [`GET /_node/stats/pipelines`](https://www.elastic.co/docs/api/logstash/operation/operation-nodestatspipelines)에서 pipeline별 `events.in`, `events.filtered`, `events.out`과 각 plugin의 입출력을 봅니다. `filtered`는 필터를 거친 건수입니다. 버린 건수로 빼지 마세요.

## 시간 기준과 대조 범위

| 필드 | 의미 | 대조에 쓰는 곳 |
| --- | --- | --- |
| `@timestamp` | 이벤트가 생긴 시각(파싱 결과) | 소스 기준 건수와 비교 |
| `event.ingested` | Elasticsearch가 받은 시각 | 수집 지연, 늦게 도착한 데이터 판단 |

[ECS의 이벤트 시각 정의](https://www.elastic.co/docs/reference/ecs/ecs-event)에 맞게 `@timestamp`가 소스 시각인지 확인합니다. Fleet을 쓰더라도 실제 문서와 적용된 pipeline에서 `event.ingested`가 언제 채워졌는지 확인하세요. 값이 없다면 [수신 시각을 저장하는 pipeline](https://www.elastic.co/docs/manage-data/ingest/transform-enrich/ingest-pipelines)을 만들어 수집 경로에 연결합니다. 아래 요청은 정의만 만듭니다.

```console
PUT _ingest/pipeline/add-event-ingested
{
  "processors": [
    { "set": { "field": "event.ingested", "value": "{{{_ingest.timestamp}}}" } }
  ]
}
```

어제 00시 이상 오늘 00시 미만처럼 소스와 같은 시간대의 이벤트 구간을 고정합니다. [06의 지연 분포](../06-flow-dashboard/)에서 지연의 99백분위수(p99)를 보고 첫 집계 시각을 정하세요. 그보다 늦게 도착하는 건도 있으므로 마감 때 같은 구간을 다시 셉니다. 시계 오차나 재처리로 바뀐 시각도 따로 확인합니다.

## 순번으로 유실 구간 찾기

[시험 송신기](https://github.com/Munsik/engineering-notes/tree/main/labs/ingest/_sender)는 syslog 본문에 `run`과 `seq`를 씁니다. 수신 쪽에서 각각 `labels.run`(keyword)과 `labels.seq`(long)로 추출합니다. 송신기의 `sent-<run>.json`에서 `sent`, `send_errors`, `first_seq`, `last_seq`를 확인하세요. 전송 오류 때도 순번은 증가합니다. 오류가 있으면 성공한 ID 목록을 따로 확보할 때까지 수집률 확정을 보류합니다.

다음 식은 한 소스의 한 실행에서 순번이 연속이고 문서마다 순번 하나가 있을 때 씁니다. 범위 밖 값이 없고 양끝을 모두 받았을 때만 전체 누락 건수가 맞습니다. 재시작으로 순번이 겹치면 실행부터 나눕니다.

```sql
FROM logs-lab.syslog-*
| WHERE labels.run == "run-01"
| STATS copies = COUNT(*) BY labels.seq
| STATS received = COUNT(*), duplicated = SUM(CASE(copies > 1, 1, 0)), min_seq = MIN(labels.seq), max_seq = MAX(labels.seq)
| EVAL expected = max_seq - min_seq + 1, missing = expected - received
```

[별도 합성 시험](https://github.com/Munsik/engineering-notes/tree/530cff0decb4badb746a2f68e50df0e0f8773959/labs/editorial-103/missing-keys-and-ratings)에서 순번 1~3을 기대하고 1번, 3번, 순번 없는 문서 한 건을 색인했습니다. 첫 번째 `STATS`는 순번이 없는 문서도 한 그룹으로 묶습니다. 두 번째 [`COUNT(*)`](https://www.elastic.co/docs/reference/query-languages/esql/functions-operators/aggregation-functions/count)는 이 그룹까지 세므로 2번을 확인하지 못했는데도 `missing = 0`이 됩니다.

같은 실행에서 [`WHERE labels.seq IS NULL`](https://www.elastic.co/docs/reference/query-languages/esql/commands/where)로 순번이 없는 문서를 먼저 찾으세요. 집계할 때는 첫 번째 `STATS` 앞에 `WHERE labels.seq IS NOT NULL`을 넣습니다. Elasticsearch 9.6.0 Trial에서 두 번 모두 이 필터를 넣자 `missing`이 0에서 1로 바뀌었습니다. 원문에서 순번을 확인할 때까지 수집률 확정과 2번 재전송은 보류하세요.

순번이 두 개 들어간 문서도 확인하세요. 예를 들어 1번과 2번을 보냈는데 한 문서의 순번은 `[1, 2]`이고 다른 문서에는 순번이 없다고 합시다. 순번 없는 문서를 빼고 [순번별로 묶으면](https://www.elastic.co/docs/reference/query-languages/esql/commands/stats-by) 첫 문서가 두 그룹에 모두 들어갑니다. 전체 문서도 두 건이고 1번과 2번도 한 건씩 보이지만 두 이벤트가 따로 저장됐는지는 알 수 없습니다.

순번 범위를 제한하기 전에 같은 실행에서 `WHERE labels.seq IS NULL OR MV_COUNT(labels.seq) > 1`로 두 문서를 찾으세요. [`MV_COUNT`](https://www.elastic.co/docs/reference/query-languages/esql/functions-operators/mv-functions/mv_count)는 문서마다 해당 필드에 값이 몇 개 있는지 셉니다. 원문과 순번 추출 결과를 대조한 뒤 다시 집계하세요. 처음부터 여러 이벤트를 문서 하나에 모으는 경로라면 이벤트별로 대조해야 합니다.

[9.6.0 Trial에서 같은 숫자 배열을 두 번 비교했습니다](https://github.com/Munsik/engineering-notes/tree/76bf0651044f1a70f5ec3eb8587923a0d152445c/labs/editorial-103/sequence-and-subfields). 원문 순번이 `[7, 7]`인 문서에서 `MV_COUNT`는 `long`이면 2, `keyword`이면 1이었습니다. `[7, 8]`은 양쪽 모두 2였습니다. [doc values](https://www.elastic.co/docs/reference/elasticsearch/mapping-reference/doc-values)에 같은 키워드가 한 번만 남기 때문입니다. 원문을 `[7]`로 고쳐 다시 쓰자 두 mapping 모두 1이 나왔습니다. 따라서 키워드의 값 수가 1이어도 원래 순번이 하나였는지는 송신 원문을 열어 확인하세요.

`duplicated`는 여러 번 온 순번의 수입니다. 한 순번이 세 번 오면 이 값은 1이고 중복 문서는 2건입니다. [9.6.0 Trial 단일 노드의 두 회차 기록](https://github.com/Munsik/engineering-notes/tree/7a268fe8be8a352391ad1cf95bbfe08c18ed358a/labs/editorial-103/reconciliation)에서 다시 세어 보겠습니다. 1~20,000에서 5,001~5,300을 빼고 12,001~12,050을 두 번씩 넣었습니다. 두 회차 모두 저장 문서는 19,750건, 고유 순번은 19,700개, 중복된 순번은 50개입니다. 송신 목록에서는 300개가 빠졌지만 문서 수만 빼면 250개로 보입니다.

### 10건을 보내고 10건을 받아도 2건이 빠지는 경우

1번부터 10번까지 보냈는데 `2, 3, 4, 4, 4, 5, 6, 7, 8, 9`가 도착했습니다. 1과 10이 빠지고 4가 두 번 더 왔습니다. 위 식은 2번부터 9번까지만 보고 **누락 0건**이라고 합니다. 송신 범위를 알면 그 범위로 제한한 뒤 [순번별로 묶어](https://www.elastic.co/docs/reference/query-languages/esql/commands/stats-by) 셉니다. 아래의 1, 10, 기대 건수 10은 송신 기록에 맞춥니다.

```sql
FROM logs-lab.syslog-*
| WHERE labels.run == "run-01"
| WHERE labels.seq >= 1 AND labels.seq <= 10
| STATS copies = COUNT(*) BY labels.seq
| STATS received = COUNT(*), stored = SUM(copies), duplicated = SUM(CASE(copies > 1, 1, 0))
| EVAL missing = 10 - received, extra = COALESCE(stored, 0::long) - received
| KEEP received, stored, duplicated, missing, extra
```

[로컬 시험의 계획과 원본](https://github.com/Munsik/engineering-notes/tree/e1df2540c1b63e2195ee8ce43b4b65078ccdc96b/labs/editorial-103/first-value-and-counts)에서는 한 소스의 한 실행에서 성공한 순번을 1~10으로 고정했습니다. 매회 새 Elasticsearch 9.6.0 단일 노드에 정상 입력과 양끝이 빠진 입력을 서로 다른 일반 index에 넣었습니다. 실행기에서 Trial을 지정했습니다. 매 단계 `_refresh` 후 `STATS copies = COUNT(*) BY seq`로 읽었습니다. 위 예제의 `labels.seq`에 해당하는 필드가 시험에서는 `seq`입니다. 아래 수치는 반환된 순번별 건수로 계산했습니다.

| 단계 | 저장 문서 | 고유 순번 | 누락 | 초과 복사본 |
| --- | ---: | ---: | ---: | ---: |
| 정상 대조군 | 10 | 10 | 0 | 0 |
| 1과 10 누락, 4가 세 번 | 10 | 8 | 2 | 2 |
| 누락된 1과 10 보충 | 12 | 10 | 0 | 2 |
| 보충한 두 건을 같은 문서 ID로 다시 쓰기 | 12 | 10 | 0 | 2 |
| 미리 표시한 4의 중복 문서 두 건 제거 | 10 | 10 | 0 | 0 |

두 회차 모두 다섯 단계의 값이 같았습니다. 보충과 재시도 후에도 12건 중 고유 순번은 10개라는 예상과 일치했습니다. 한 번이라도 부분 결과가 나오거나 순번별 건수가 예상과 다르면 이 결과로 마감할 수 없습니다. 누락과 중복은 입력에 넣었습니다. 이 시험으로 전송 중 유실량이나 유실 지점은 알 수 없습니다.

`received`는 송신 범위 안의 고유 순번 수입니다. 4번이 세 번이면 중복된 순번(`duplicated`)은 1개, 중복 문서(`extra`)는 2건입니다. 양끝 누락 사례의 수집률은 8/10, **80%**입니다.

누락된 순번까지 알 수 있을까요? [이전 ECH 응답](https://github.com/Munsik/engineering-notes/blob/main/labs/repeat-96/ech-sequence.json) 두 회차에서 송신 성공 목록을 1~10으로 고정하고 관측 범위와 비교해 보겠습니다. 두 회차의 계산값은 같았습니다.

| 과거 기록의 입력 | 관측 범위 기준 누락 | 송신 범위 기준 누락 | 초과 복사본 |
| --- | ---: | ---: | ---: |
| 정상 | 0 | 0 | 0 |
| 양끝 누락, 4가 세 번 | 0 | 2 | 2 |
| 5와 9 누락, 4가 세 번 | 2 | 2 | 2 |
| 양끝 누락 사례에 11 추가 | 1 | 2 | 2 |

1·10번과 5·9번이 빠진 두 사례는 송신 범위에서 모두 누락 2건, 초과 2건입니다. 양끝 누락에 11을 더한 사례의 관측 범위는 2~11이라 빈 번호가 10 하나로 보입니다. 11은 송신 범위 밖이므로 수집률의 분자에서 빼고 따로 조사하세요. 누락과 중복은 예제에 넣은 조건입니다. 당시 기록에는 9.6.0으로 적혀 있지만 요청 원문과 버전 조회 응답이 없어 특정 버전의 동작이나 네트워크 유실로 해석할 수 없습니다.

운영에서는 실제 소스와 실행, 송신 범위에 맞게 조건을 바꾸고 위 query를 첫 번째 `STATS`까지만 실행하세요. 순번별 저장 건수가 나옵니다. 결과가 일부만 반환되거나 행 수 제한에 걸리면 빠진 순번을 확정할 수 없습니다. 송신 성공 목록의 각 순번을 이 결과와 대조하세요. 저장 결과에 없는 순번은 마감 때 다시 조회하고, 여러 건인 순번은 재전송 이력을 확인하세요. [핵심 판단](#key-takeaway)

### 수집 경로에서 확인한 예

[보관한 UDP 기록](https://github.com/Munsik/engineering-notes/tree/main/labs/controlled)에서 누락과 중복을 다시 세어 보겠습니다. Logstash 두 대 중 한 대에 종료를 요청한 두 회차에서 각각 순번 0~63,999의 64,000건을 기준으로 삼았습니다.

| 회차 | 저장 문서 | 고유 ID | 누락 | 중복 문서 |
| --- | ---: | ---: | ---: | ---: |
| [1회](https://github.com/Munsik/engineering-notes/blob/main/labs/controlled/results/path-1-stop-256.json) | 63,706 | 63,706 | 294 | 0 |
| [2회](https://github.com/Munsik/engineering-notes/blob/main/labs/controlled/results/path-2-stop-256.json) | 53,306 | 51,706 | 12,294 | 1,600 |

2회차에 저장 문서 수만 빼면 10,694건이 모자라 보입니다. 64,000에서 고유 ID 51,706개를 빼면 누락은 12,294건입니다. 그 차이는 중복 문서 1,600건입니다. 보관된 ID로 계산한 값이라 종료 요청의 영향이나 유실 지점, 일반적인 손실률을 추정할 수 없습니다. 경로와 수신기 카운터는 [04](../04-syslog-udp/#lab에서-본-것)에서 비교합니다.

아래는 순번과 시각이 있는 별도 예시입니다. 분별로 조사할 구간을 좁힌 뒤 송신한 순번 목록과 다시 대조합니다.

```sql
FROM logs-lab.syslog-*
| WHERE labels.run == "run-01"
| STATS got = COUNT(*), lo = MIN(labels.seq), hi = MAX(labels.seq) BY m = BUCKET(@timestamp, 1 minute)
| EVAL span = hi - lo + 1, miss = span - got, pct = ROUND(100.0 * miss / span, 1)
| KEEP m, got, miss, pct
| SORT m
```

분별 식은 이벤트 시각순으로 순번을 매겼고 중복이 없을 때만 씁니다. `pct`는 그 분에 관측한 양끝 사이에서 빈 순번이 차지하는 비율입니다. 중복이 있으면 음수도 나옵니다. 분 전체나 양끝이 빠졌는지는 송신 기록으로 확인하세요. 아래 1,000건 묶음도 전부 빠지면 행이 없습니다.

```sql
FROM logs-lab.syslog-*
| WHERE labels.run == "run-01"
| STATS BY labels.seq
| EVAL block = FLOOR((labels.seq - 1) / 1000)
| STATS present = COUNT(*), first_seq = MIN(labels.seq), last_seq = MAX(labels.seq) BY block
| WHERE present < 1000
| SORT block
```

순번이 1부터 시작하면 1을 빼야 1~1,000이 같은 구간에 들어갑니다. 위의 20,000건 예제에서 부족한 구간은 5번뿐입니다. 첫 순번이 5,301이고 마지막이 6,000이며 고유 순번이 700개라서 앞쪽 300개가 빠진 것을 알 수 있습니다. 마지막 구간의 기대 건수는 송신 범위로 계산하세요.

묶음 하나가 통째로 빠지면 어떻게 될까요? 같은 예제의 두 번째 입력은 1~7,000 중 2,001~3,000과 5,001~5,300을 빼고 5,301을 한 번 더 넣었습니다. 문서 수로 계산하면 1,299건이 모자라지만 실제로 빠진 순번은 1,300개입니다. 위 식에는 5번만 나옵니다. 2번에는 집계할 행이 없습니다.

[묶음 크기를 3으로 줄인 기록](https://github.com/Munsik/engineering-notes/tree/a20f199b7ceb5ad15bfe1b7b6d373e23b530c830/labs/editorial-103/counting)에서는 1~12 중 2를 한 번 더 넣고 7~9를 뺐습니다. 중복을 제거하면 0번, 1번, 3번 묶음만 각각 3건입니다. `present < 3`을 적용하면 빈 결과가 나오는데도 2번 묶음이 빠져 있습니다. 송신 기록에서 예상 묶음과 크기를 먼저 정하고, 수신 결과에 없는 묶음은 0건으로 채워 비교하세요.

[`COUNT_DISTINCT`](https://www.elastic.co/docs/reference/query-languages/esql/functions-operators/aggregation-functions/count_distinct)는 근삿값입니다. 정확한 대조가 필요하면 시험처럼 순번별로 묶고 행 수를 셉니다. [부분 결과](https://www.elastic.co/docs/reference/query-languages/esql/esql-rest)(`is_partial: true`)는 증빙에서 제외하세요. 묶음별 결과를 내려받을 때는 [반환 행 수 제한](https://www.elastic.co/docs/reference/query-languages/esql/limitations)도 확인합니다. 범위를 나눈다면 같은 순번의 복사본이 같은 구간에 들어가도록 나누세요.

## 송신 오류가 한 건이라면

1번부터 5번까지 순서대로 송신을 시도했습니다. 요약에는 성공 4건, 오류 1건이 남았고 저장 목록은 `1, 3, 5, 5`입니다. 어떤 ID를 다시 처리해야 할까요?

같은 저장 목록에 두 가지 송신 기록을 대입한 합성 예입니다. 송신 성공은 송신 호출이 오류 없이 끝났다는 뜻입니다. 수신 여부는 따로 확인해야 합니다.

| 송신 실패 | 송신 성공 ID | 저장 목록에서 빠진 성공 ID |
| --- | --- | --- |
| 2 | 1, 3, 4, 5 | 4 |
| 4 | 1, 2, 3, 5 | 2 |

송신 성공 네 건 중 세 건이 저장됐다는 집계는 같습니다. 하지만 저장 쪽에서 다시 찾아볼 순번은 첫째 경우 4번, 둘째 경우 2번입니다. 5번의 초과 복사본 한 건이 어디서 생겼는지는 모릅니다. 송신에 실패한 건은 송신 측 복구 목록에 남기고, 성공했지만 저장되지 않은 건은 마감 시각에 다시 조회하세요. 그때도 없으면 원본과 재처리 이력을 확인해 복구 대상을 정합니다. 성공 목록이 없으면 이 두 목록을 구분할 수 없습니다.

고유 순번 수도 같다면 어떨까요? 첫째 행의 성공 목록은 `1, 3, 4, 5`로 그대로 두고, 저장 목록만 `1, 2, 3, 5`로 바꿔 봅시다. 양쪽 모두 고유 순번은 네 개지만 일치하는 건 세 개뿐입니다. 성공 목록 기준 수집률은 3/4(75%)입니다. 4번은 다시 조회하고, 성공 목록에 없는 2번은 출처를 따로 확인하세요. 뒤늦게 4번이 들어오면 네 건이 모두 일치하지만 2번을 확인할 일은 남습니다. [핵심 판단](#key-takeaway)

### 실제 수신과 모의 저장

[IPv4 루프백 시험](https://github.com/Munsik/engineering-notes/tree/3b2e86b36a6b2c281aa28abbcb77e6cdf39aa63b/labs/editorial-103/ids-and-source)에서는 1초 동안 1~5번을 보내되 정상 대조군과 2번 또는 4번 메시지만 너무 큰 경우를 구분했습니다. 두 회차 모두 수신 소켓에서 정상은 5개, 오류 조건별로는 성공한 4개를 모두 확인했습니다. 송신 성공 목록과 소켓의 순번이 다르거나 다른 오류가 났다면 이 비교를 중단할 조건이었습니다.

저장과 복구는 모의 계산입니다. 두 오류 조건에 같은 저장 목록 `1, 3, 5, 5`를 대입했습니다. 예상대로 2번 송신이 실패하면 4번, 4번 송신이 실패하면 2번만 보충 대상입니다. 각각 그 번호를 추가하면 다섯 건 중 고유 ID가 네 개가 되고 5번의 중복 문서는 남습니다. 실제 저장소에 재전송하지는 않았습니다.

## 순번이 없을 때: 건수 대조

순번도 고유 ID도 없으면 양쪽에서 같은 단위로 셀 수 있는 건수를 비교합니다. 이 결과는 조사할 구간을 좁히는 데 씁니다. 총건수가 같아도 개별 이벤트의 도착 여부는 미확인입니다.

```sql
FROM logs-*
| WHERE @timestamp >= "2026-11-25T00:00:00+09:00" AND @timestamp < "2026-11-26T00:00:00+09:00"
| STATS docs = COUNT(*) BY data_stream.dataset, host.name, hour = BUCKET(@timestamp, 1 hour)
| SORT data_stream.dataset, host.name, hour
```

- 예시는 한국 시각 기준 하루입니다. `data_stream.dataset`, `host.name` 조합에 여러 namespace가 섞이면 범위를 좁히세요. 여러 줄짜리 로그에서는 `wc -l`과 이벤트 수가 다릅니다.
- 허용 오차는 소스 통계의 정밀도와 계약에 맞춰 미리 정합니다. 송신 기록이 없으면 미확인, 송신이 0건이면 비율 계산 제외로 표시합니다. 송신이 있었는데 해당 시간대의 행이 없으면 수신 0건인지 query 실패인지부터 구분하세요.
- 시간대별로 보면 특정 시각에만 모자라는지, 특정 호스트만 모자라는지가 드러납니다. 특정 시각이면 수집기 재시작이나 피크, 특정 호스트면 그 소스의 설정을 의심합니다.

## 중복 찾기와 막기

at-least-once 구성에서는 중복이 생길 수 있습니다. Agent가 ack를 받지 못해 다시 보낸 이벤트, Logstash 한 대가 멈춘 뒤 다른 노드로 다시 보낸 batch, 이중 송신이 대표적입니다.

재전송 때 같은 이벤트에 같은 `_id`를 쓰려면 최초 색인부터 적용하세요. 일반 로그 data stream에서는 같은 write index와 같은 routing을 전제로 합니다. 기존 문서가 자동 생성 ID로 저장됐다면 재처리 때 새로 만든 fingerprint로는 중복을 막지 못합니다.

- [Filebeat 중복 제거 문서](https://www.elastic.co/docs/reference/beats/filebeat/filebeat-deduplication)는 fingerprint 결과를 `@metadata._id`에 넣어 문서 ID로 쓰는 예를 보여 줍니다. [Agent의 fingerprint processor](https://www.elastic.co/docs/reference/fleet/fingerprint-processor) 문서에는 이 예가 없고 기본 대상 필드는 `fingerprint`입니다. Agent에서 `@metadata._id`로 지정했을 때 그 값이 문서 ID로 쓰이는지는 확인하지 않았습니다. [Agent processor](https://www.elastic.co/docs/reference/fleet/agent-processors)는 Logstash와 ingest pipeline보다 먼저 실행됩니다. 그 시점에 세 필드가 있고 재전송해도 값이 같은지 확인하세요.
- `beat.stats.libbeat.output.events.duplicates`가 늘면 원본 ID와 실제 출력 대상을 대조합니다. 수집기가 중복으로 본 건수와 저장소에 남은 초과 복사본 수는 따로 기록합니다.
- Agent에서 fingerprint를 만들고 Logstash를 거쳐 보낸다면, Logstash Elasticsearch output에 `document_id => "%{[@metadata][_id]}"`를 넣어야 그 값이 문서 ID가 됩니다. 공식 Logstash output 예시도 `[@metadata][_id]`가 있을 때만 `document_id`를 넘기는 분기를 둡니다([Logstash output](https://www.elastic.co/docs/reference/fleet/logstash-output), [03](../03-no-gap-ingest/#패턴-1-agent에서-logstash-여러-대로)). [03의 Kafka 예제](../03-no-gap-ingest/#뒷단-소비-agent)에서는 메시지에 `@metadata._id`가 있을 때만 수신 쪽 ingest pipeline이 그 값을 `_id`로 [복사합니다](https://www.elastic.co/docs/reference/ingest-processor/set-processor). 실제 메시지에 그 값이 남아 있는지 먼저 확인하세요.
- Logstash에서 직접 ID를 만들 때는 [fingerprint filter](https://www.elastic.co/docs/reference/logstash/plugins/plugins-filters-fingerprint)의 `concatenate_sources => true`로 세 필드를 모두 씁니다. 아래 두 설정은 대안입니다. 두 방식의 해시가 같다고 가정하지 마세요. data stream의 [create 요청](https://www.elastic.co/docs/api/elasticsearch/operation/operation-index)이 충돌하면 [Logstash Elasticsearch output](https://www.elastic.co/docs/reference/logstash/plugins/plugins-outputs-elasticsearch)은 문서별 409를 경고로 남기고 재시도하지 않습니다.

[2026년 12월 25일 로컬 시험의 계획과 두 회차 기록](https://github.com/Munsik/engineering-notes/tree/f48e1853867dfe8d494be6361a6287fcd8bb970e/labs/editorial-103/ledger-and-migration)에서는 합성 이벤트 5건을 같은 Logstash 9.5.5(output 12.1.6)에서 Elasticsearch 9.6.0의 일반 로그 data stream 두 곳으로 보냈습니다. 두 회차는 각각 격리된 단일 노드에서 보안 기능을 끄고 실행했습니다. e2와 e3은 `message`, `host.name`, `@timestamp`가 같고 `seq`와 `event_id`가 다릅니다. 한쪽만 세 필드에 `seq`를 더해 ID를 만들었습니다.

| 단계 | 세 필드로 만든 ID의 저장 건수 | `seq`까지 넣은 ID의 저장 건수 | 두 대상에서 이번 단계에 남긴 409 경고 줄 수 |
| --- | ---: | ---: | ---: |
| 5건 전송 | 4 | 5 | 1 |
| 같은 e1 재전송 | 4 | 5 | 2 |
| 양쪽 rollover 후 e1 재전송 | 5 | 6 | 0 |

두 회차 모두 계획과 같았습니다. 첫 단계에서 Logstash가 코드 0으로 종료해도 세 필드만 쓴 쪽에 e3이 없었습니다. 마지막 단계의 두 대상에는 각각 같은 ID의 e1이 두 세대에 한 건씩 있었습니다. 같은 쓰기 대상에서 409 뒤 재시도나 문서 증가가 확인되면 이 조건의 재전송 판단을 다시 검토하세요. 원본에서 구분 값까지 같은 정상 이벤트가 있다면 ID 설계부터 바꾸세요.

```yaml
# Agent integration의 processors(고급 설정). 문서 ID 연결은 이 글에서 시험하지 않음
- fingerprint:
    fields: ["message", "host.name", "@timestamp"]
    target_field: "@metadata._id"
    method: "sha256"
```

```ruby
filter {
  fingerprint {
    source => ["message", "[host][name]", "@timestamp"]
    concatenate_sources => true
    method => "SHA256"
    target => "[@metadata][_id]"
  }
}
output {
  elasticsearch {
    data_stream => "true"
    document_id => "%{[@metadata][_id]}"
  }
}
```

비용과 주의할 점입니다.

- `_id`를 직접 정하면 Elasticsearch가 같은 ID가 이미 있는지 확인해야 해서 indexing이 느려집니다. 공식 문서도 가능하면 자동 생성 ID를 쓰라고 권합니다([Tune for indexing speed](https://www.elastic.co/docs/deploy-manage/production-guidance/optimize-performance/indexing-speed)).
- 서로 다른 이벤트라도 fingerprint 대상 필드의 값이 같으면 같은 ID가 나옵니다. 같은 write index와 routing으로 `create`하면 두 번째 이벤트가 충돌로 거부될 수 있습니다. 같은 초에 같은 메시지가 여러 번 찍히는 로그는 소스의 순번, 파일 offset 같은 구분 값을 대상에 넣습니다.
- [시계열 data stream(TSDS)](https://www.elastic.co/docs/manage-data/data-store/data-streams/time-series-data-stream-tsds)은 사용자 지정 `_id`를 받지 않습니다. dimension과 `@timestamp`가 같으면 409로 거부합니다([데이터 설계 07](../../data/07-time-series/#중복과-문서-id)).
- 일반 [data stream](https://www.elastic.co/docs/manage-data/data-store/data-streams)은 새 문서를 현재 write index에 씁니다. rollover 뒤에는 같은 `_id`도 새 backing index에 들어갈 수 있습니다. 재전송이 rollover와 겹치면 두 세대를 함께 조회하세요. rollover 뒤 재기록은 위 로컬 fingerprint 시험에서만 확인했고, DLQ 재처리 실험은 rollover를 다루지 않았습니다. 처리량 비용은 어느 시험에서도 측정하지 않았습니다.

정상 이벤트까지 합칠 위험이 크면 fingerprint를 `fp` 필드에 저장하고 중복 후보를 먼저 셉니다. `STATS copies = COUNT(*) BY fp | WHERE copies > 1`을 적용하기 전에 `fp`가 없는 문서는 따로 분리하세요.

## 저장되지 않은 문서 세기

`_ignored`가 있는 문서는 이미 저장됐습니다. 실패 기록, 저장 문서, 재처리 완료 ID를 구분하세요. 한 이벤트가 실패 후 복구되면 두 곳에 기록이 남을 수 있습니다.

| 종류 | 세는 방법 |
| --- | --- |
| failure store로 간 문서 | `FROM <data stream>::failures \| STATS COUNT(*) BY document.index, error.type` |
| 일부 필드가 무시된 문서 | `_ignored`가 있는 문서 수. Data Set Quality의 degraded documents와 [Streams의 Data quality](https://www.elastic.co/docs/solutions/observability/streams/manage-data-quality)에서 확인 |
| Logstash DLQ | 별도 읽기 위치로 보관 중인 이벤트를 셈. 디스크 사용량은 용량 지표이며 이미 버린 이벤트는 제외됨 |
| 수집기에서 버린 이벤트 | Agent `beat.stats.libbeat.pipeline.events.dropped`와 필터 설정, Logstash plugin별 입출력과 [drop 조건](https://www.elastic.co/docs/reference/logstash/plugins/plugins-filters-drop)을 대조 |
| 출력에서 버린 이벤트 | Agent `beat.stats.libbeat.output.events.dropped`를 출력 로그와 [처리 실패 경로](../02-where-to-parse/#처리-실패-후-문서의-경로)에 대조 |

Stack 9.2부터 기본 `logs` index template으로 새로 만든 `logs-*-*` data stream에는 [failure store](https://www.elastic.co/docs/manage-data/data-store/data-streams/failure-store)가 켜집니다. 다른 template을 쓰거나 기존 stream이라면 실제 설정을 확인하세요. 새 stream은 template의 `data_stream_options.failure_store.enabled`로 지정합니다. 처리되지 않은 ingest pipeline 예외나 mapping 충돌은 보관 대상이지만 과부하, 권한 오류, 버전 충돌은 제외됩니다.

[공식 bulk 예제](https://www.elastic.co/docs/manage-data/data-store/data-streams/failure-store)에서는 두 항목 모두 상태가 201이지만 두 번째 항목에만 `"failure_store": "used"`가 표시됩니다. 이 항목은 실패 보관 건으로 세고, 원래 대상에서 해당 이벤트를 확인한 뒤에만 복구 완료로 기록하세요. 값이 `failed`라면 실패 문서 보관도 실패했으므로 송신 원본부터 확보하세요.

```sql
FROM logs-*::failures
| WHERE @timestamp >= NOW() - 1 day
| STATS failed = COUNT(*) BY document.index, error.type
| SORT failed DESC
```

여기서 `@timestamp`는 실패 시각이고 `document.index`는 실패 당시 쓰려던 대상입니다. 최근 하루의 실패 건수를 어제 발생한 이벤트 수에 더하지 마세요. `read_failure_store` 등 조회 권한과 대상 필드를 먼저 확인합니다. 빈 대상이나 `Unknown column` 등으로 조회에 실패하면 알림에서 미확인으로 처리하세요.

## Logstash DLQ를 다시 넣기

재처리 목록을 만들 때는 [Elasticsearch 출력 플러그인 12.1.6의 재시도 정책](https://www.elastic.co/docs/reference/logstash/plugins/plugins-outputs-elasticsearch)에 따라 요청과 개별 항목을 구분하세요.

- **요청 전체가 HTTP 413으로 거절됐다면** 기본 설정에서는 요청을 계속 재시도합니다. DLQ가 비어 있어도 출력 로그와 요청 크기를 확인하세요. DLQ를 켜고 출력에 `dlq_custom_codes => [413]`을 지정하면 해당 이벤트를 DLQ로 보낼 수 있습니다.
- **HTTP 200 응답에서 개별 항목이 400·404라면** [Logstash DLQ](https://www.elastic.co/docs/reference/logstash/dead-letter-queues)를 켠 경우 기본 정책으로 보관합니다. 꺼져 있으면 로그를 남기고 해당 이벤트를 버립니다. 조건식 평가 오류도 DLQ를 켜면 보관 대상입니다.

원인을 고친 뒤 별도 pipeline에서 DLQ를 읽어 재처리하세요. 아래 실험에 사용한 Logstash 버전과 설치된 플러그인의 버전은 별도로 확인해야 합니다.

[Logstash 설정](https://www.elastic.co/docs/reference/logstash/logstash-settings-file)과 [DLQ input](https://www.elastic.co/docs/reference/logstash/plugins/plugins-inputs-dead_letter_queue)의 기본값입니다.

| 설정 | 기본값 | 의미 |
| --- | --- | --- |
| `dead_letter_queue.enable` | `false` | 켜야 쌓임 |
| `dead_letter_queue.max_bytes` | 1024mb | pipeline마다 최대 크기 |
| `dead_letter_queue.storage_policy` | `drop_newer` | 가득 차면 새로 거부된 이벤트를 버림. `drop_older`는 오래된 것부터 버림 |
| `dead_letter_queue.retain.age` | 없음 | 쓰기 시점과 pipeline 종료 시점에 만료 여부를 확인하므로 기한이 지난 이벤트도 읽힐 수 있음 |
| input의 `commit_offsets` | `true` | 읽은 위치를 저장함 |
| input의 `clean_consumed` | `false` | `true`면 다 읽은 segment를 지움. `commit_offsets => true` 필요 |

[DLQ 입력이 읽을 수 있는 시점](https://www.elastic.co/docs/reference/logstash/dead-letter-queues)도 고려하세요. 임시 파일이 가득 차거나 마지막 기록 뒤 `dead_letter_queue.flush_interval`(기본 5,000ms)이 지나 segment로 전환돼야 읽을 수 있습니다. 오류가 난 직후 조회한 0건은 마감 수치로 쓰지 마세요.

아래 구성은 단위가 붙은 `qty`만 [변환](https://www.elastic.co/docs/reference/logstash/plugins/plugins-filters-mutate)하고 [세 필드로 ID를 만드는](#중복-찾기와-막기) 예시입니다. 이 조합이 실제 이벤트를 구분하는지 먼저 확인하세요. `drop`으로 이번 처리에서 제외한 이벤트도 읽기 위치는 전진합니다. 다른 오류의 원본과 복구할 ID 목록을 먼저 보존하세요. 아래 실험의 `dlq.py`는 모든 항목을 기록하고 대상만 출력으로 보냅니다. 경로와 인증도 이 예시와 다릅니다.

```ruby
input {
  dead_letter_queue {
    path           => "/var/lib/logstash/dead_letter_queue"
    pipeline_id    => "main"
    commit_offsets => true
    clean_consumed => false
    sincedb_path   => "/var/lib/logstash/dlq-replay-main.sincedb"
  }
}
filter {
  # 이번에 고친 오류만 다시 넣는다
  if [@metadata][dead_letter_queue][reason] !~ /failed to parse field .qty./ or [qty] !~ /^[0-9]+ units$/ {
    drop { }
  }
  mutate { gsub => ["qty", " units$", ""] }
  mutate { convert => { "qty" => "integer" } }
  fingerprint {
    source              => ["message", "[host][name]", "@timestamp"]
    concatenate_sources => true
    method              => "SHA256"
    target              => "[@metadata][replay_id]"
  }
}
output {
  elasticsearch {
    hosts       => ["https://es01:9200"]
    api_key     => "${ES_API_KEY}"
    data_stream => true
    document_id => "%{[@metadata][replay_id]}"
  }
}
```

재처리 전후에 다음 항목을 확인합니다.

- **`sincedb_path`를 따로 둡니다.** 다른 DLQ 소비 pipeline과 읽은 위치가 섞이지 않습니다.
- **검증할 때까지 `clean_consumed => false`로 둡니다.** 읽기 위치 저장과 색인 성공을 구분하세요. DLQ input에서 읽은 이벤트는 다시 실패해도 [DLQ에 재등록되지 않습니다](https://www.elastic.co/docs/reference/logstash/dead-letter-queues). 같은 자료를 다시 읽으려면 보존 기간과 용량을 확인하고 새 읽기 위치를 씁니다.
- **재시도해도 같은 문서 ID를 씁니다.** ID가 같아 409를 받았다면 기존 문서가 기대한 이벤트인지 원본과 대조하세요.
- **재처리 전후의 write index를 기록합니다.** rollover가 끼면 두 backing index에서 같은 ID를 찾아 중복을 따로 셉니다. 위 로컬 시험에서도 rollover 뒤 다시 보낸 이벤트는 409 없이 새 backing index에 한 건 더 저장됐습니다.
- **metrics(TSDS) data stream에는 이 방법을 쓸 수 없습니다.** TSDS는 문서 ID를 dimension과 `@timestamp`로 직접 만들고 사용자가 정한 `_id`를 거부합니다. 기본 설정에서는 시각이 쓰기 가능한 backing index의 범위를 벗어난 문서도 거부합니다([데이터 설계 07](../../data/07-time-series/)).

failure store에 쌓인 문서를 재처리하는 방법은 [02](../02-where-to-parse/#실패한-문서-재처리)에 있습니다.

## 자동 대조와 알림

다음은 일일 대조를 자동화하는 구성 예시입니다.

1. 외부 스케줄러에서 전날 같은 이벤트 구간의 data stream·호스트별 건수를 집계하고 `recon-daily`에 남깁니다. 첫 집계와 마감 집계의 실행 시각을 구분합니다.
2. 소스 쪽 건수를 같은 index에 넣습니다. 소스가 API를 제공하면 같은 작업에서, 아니면 소스 담당자가 파일로 올립니다.
3. [Elasticsearch query rule](https://www.elastic.co/docs/explore-analyze/alerting/alerts/rule-type-es-query)에서 ES|QL로 허용 오차를 넘기거나 새 실패가 있는 행만 반환합니다. 여러 행을 알림 하나로 묶을지 행마다 알림을 만들지 정하세요. 대조 작업 자체가 실행되지 않거나 실패한 경우는 따로 감시합니다. [Kibana 커넥터](https://www.elastic.co/docs/reference/kibana/connectors-kibana)를 고를 때 [자체 관리형](https://www.elastic.co/subscriptions)과 [Hosted](https://www.elastic.co/subscriptions/cloud) 구독표에서 Server Log·Index와 이메일·웹훅의 적용 등급을 구분해 확인하세요.
4. 소스별 무수신은 실시간으로 봅니다. 기준 시간 이상 들어오지 않은 dataset, 호스트를 찾는 rule은 [06](../06-flow-dashboard/#끊김-알림)에 있습니다.

## DLQ가 비어 있어도 필드가 빠질 수 있습니다

문서 8건을 모두 찾으면 필드도 모두 검색할 수 있을까요? 2026년 12월 18일 로컬 Elasticsearch 9.6.0과 Logstash 9.5.5의 기록을 다시 집계했습니다. 각 입력은 정상 2건, 정수 `qty`에 단위가 붙은 4건, `code`가 잘못된 2건입니다. `logs-ops.dlq-default` 전용 template과 Logstash DLQ를 사용했습니다. [`ignore_malformed`](https://www.elastic.co/docs/reference/elasticsearch/mapping-reference/ignore-malformed) 설정별로 새 data stream과 빈 DLQ에서 시작한 두 회차의 건수는 같았습니다. 다음 표는 회차당 건수입니다. 기본 `logs` template의 failure store 동작은 확인하지 않았습니다.

| 8건을 보낸 뒤 실측 | 실험 index에서 조회한 설정값(`true`) | `ignore_malformed: false` |
| --- | ---: | ---: |
| 최초 저장 문서 | 8 | 2 |
| `_ignored`에 잘못된 필드가 남은 문서 | 6 | 별도 조회 안 함 |
| DLQ에서 읽은 문서 | 0 | 6 |
| 첫 재처리 후 → 같은 DLQ를 다시 읽은 후 | 8 → 8 | 6 → 6 |

`true`가 기록된 index에서는 문서 기준으로 8/8건(100%)을 찾았지만 6/8건(75%)에서 정수 필드 하나가 검색 대상에서 빠졌습니다. [무시된 필드](https://www.elastic.co/docs/reference/elasticsearch/mapping-reference/mapping-ignored-field)를 원본 형식과 mapping에 대조하세요. DLQ가 받지 않은 문서는 DLQ를 다시 읽어도 복구되지 않습니다.

`false` 쪽의 DLQ `TRACE` 6건은 모두 상태가 400이었고 기존 `cannot be changed from type` 조건과 일치한 건은 없었습니다. 단위를 제거한 `qty` 네 건이 재처리 뒤 저장 목록에 있었습니다. 수정 대상만 세면 4/4건이지만 전체 실패를 분모로 삼으면 4/6건입니다. `code` 오류 두 건은 남아 있었습니다.

읽기 위치를 바꿔 같은 DLQ를 다시 읽은 뒤에도 SHA-256 ID 네 개가 그대로였고 추가 문서는 0건이었습니다. 같은 실패 건을 다시 처리했으므로 독립 실행 횟수에 더하지 않습니다. 이 집계로 409 응답 수나 다른 오류의 복구율을 추정할 수 없습니다.

[환경·재현 절차·계산식](https://github.com/Munsik/engineering-notes/tree/main/labs/ops-checks) · [dlq.py](https://github.com/Munsik/engineering-notes/blob/main/labs/ops-checks/dlq.py) · [strict.py](https://github.com/Munsik/engineering-notes/blob/main/labs/ops-checks/strict.py) · [dlq-1/ignored.json](https://github.com/Munsik/engineering-notes/blob/main/labs/ops-checks/results/dlq-1/ignored.json) · [dlq-1/dlq-retry1.json](https://github.com/Munsik/engineering-notes/blob/main/labs/ops-checks/results/dlq-1/dlq-retry1.json) · [dlq-2/dlq-retry2.json](https://github.com/Munsik/engineering-notes/blob/main/labs/ops-checks/results/dlq-2/dlq-retry2.json)

## 판단 기준

[앞선 10건 예제](https://github.com/Munsik/engineering-notes/tree/13c63002f80f364fa4bc7b86290696b5eff3948b/labs/editorial-103)와 [복구 시험](https://github.com/Munsik/engineering-notes/tree/e1df2540c1b63e2195ee8ce43b4b65078ccdc96b/labs/editorial-103/first-value-and-counts)에서 구분할 것은 도착과 정리입니다. 빠진 1번과 10번을 보충하면 송신 목록의 열 번호를 모두 찾을 수 있습니다. 그래도 4번이 세 건 남으므로 순번마다 한 건을 요구하는 경로라면 아직 마감할 수 없습니다. 시험에서는 어떤 복사본이 초과분인지 미리 표시했습니다. 운영에서는 원문과 재처리 이력을 대조하기 전에 복사본을 지우지 마세요.

<aside id="key-takeaway" aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">핵심 판단</p>

**전체 건수가 같을 때도 수집 담당자는 송신에 성공한 순번별로 누락과 중복을 확인하세요.** 열 건을 보내고 열 건을 찾은 예에서 4번은 세 번 저장됐고 1번과 10번은 없었습니다.

한 이벤트를 한 문서로 저장하는 경로라면 원문과 대조해 문서마다 순번이 하나인지 먼저 확인하세요. 같은 소스와 실행에서 성공한 순번별로 저장 건수를 셉니다. 0건은 누락 후보, 두 건 이상은 중복입니다. 송신 성공 목록이나 검색 결과가 불완전하거나 순번이 모호하면 수집률과 복구 대상 확정을 미루세요.

마감 때 다시 조회해 늦게 도착한 순번을 빼세요. 나머지는 원문과 재처리 이력을 대조해 재전송 여부를 정합니다. 복구 후에는 모든 성공 순번을 다시 찾고 중복 문서를 어떻게 처리했는지 기록하세요.

</aside>

| 상황 | 권장 |
| --- | --- |
| 수집률을 증빙해야 함 | 송신에 성공한 고유 ID 목록, 집계 구간과 시각, 누락 ID 및 초과 복사본 수를 기록. 목록을 모르면 증빙 보류 |
| 소스가 순번을 줄 수 있음 | 소스와 실행을 구분해 송신 범위 안의 고유 순번 대조. 불연속이면 성공 목록 사용 |
| 중복이 업무에 문제 | fingerprint `_id`. 구분 값이 있는 필드를 대상으로 |
| 실패 문서를 잃으면 안 됨 | 단계별로 failure store와 DLQ의 적용 범위·보관 한도를 확인하고 원본을 보존 |
| 수집 지연이 큼 | p99로 첫 집계 시각을 정하고 마감 때 같은 구간을 재집계 |

## 참고 문서

- [Deduplicate data](https://www.elastic.co/docs/reference/beats/filebeat/filebeat-deduplication)
- [Failure store](https://www.elastic.co/docs/manage-data/data-store/data-streams/failure-store)
- [Data set quality](https://www.elastic.co/docs/solutions/observability/data-set-quality-monitoring)
- [Monitor Elastic Agents](https://www.elastic.co/docs/reference/fleet/monitor-elastic-agent)
- [Logstash node stats API](https://www.elastic.co/docs/api/logstash/operation/operation-nodestats)
- [Logstash dead letter queues](https://www.elastic.co/docs/reference/logstash/dead-letter-queues)
- [Tune for indexing speed](https://www.elastic.co/docs/deploy-manage/production-guidance/optimize-performance/indexing-speed)
