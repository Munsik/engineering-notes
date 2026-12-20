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
---

송신 측과 저장 측이 각각 10건을 기록했습니다. 이 숫자로 수집률 100%를 보고해도 될까요? 송신 순번을 기준으로 도착한 횟수와 서로 다른 이벤트 수를 따로 세면 답이 달라집니다.

:::note[정정 · 2026년 12월 19일]
과거 UDP 시험의 송수신 원본을 확인할 수 없어 해당 손실률과 손실 지점에 대한 추정을 뺐습니다. 순번을 대조할 수 있는 실험으로 계산 근거를 바꿨습니다.
:::

:::note[기준]
- Elastic Agent, Fleet, Logstash, Elasticsearch 9.x 기준입니다. 공식 문서는 2026년 11월에 다시 확인했습니다.
- failure store는 Stack 9.1 GA, Data Set Quality는 beta입니다.
- ES|QL 예시와 대조 스크립트는 [`labs/ingest/reconciliation/`](https://github.com/Munsik/engineering-notes/tree/main/labs/ingest/reconciliation)에 있습니다.

2026년 12월 18일 추가 실측 · [환경·데이터·재현 절차](https://github.com/Munsik/engineering-notes/tree/main/labs/repeat-96)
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
| ③ 수집기 출력 | Agent output events acked, dropped, failed, duplicates, toomany, failure_store. Logstash events `out`, `filtered`, DLQ | 위와 같음 |
| ④ Elasticsearch | bulk 실패, failure store로 redirect된 문서 | failure store, 수집기 로그 |
| ⑤ 저장 | data stream별 문서 수 | `_count`, ES\|QL |

두 구간 사이에서 건수가 어긋나면 그 사이가 원인 위치입니다.

- ①과 ② 사이: 네트워크, UDP drop([04](../04-syslog-udp/)), 수집기가 멈춘 구간([03](../03-no-gap-ingest/))
- ②와 ③ 사이: 수집기의 drop processor, 조건부 버림, Logstash filter의 `drop`, memory queue 유실
- ③과 ⑤ 사이: 파싱 실패, mapping 충돌, 400/404로 DLQ나 버림([02](../02-where-to-parse/#처리-실패-후-문서의-경로))
- ⑤가 ①보다 많음: 중복

수집기 카운터 위치는 다음과 같습니다.

- Agent는 내부 지표를 `metrics-elastic_agent.*` data stream으로 보냅니다. pipeline 이벤트는 `beat.stats.libbeat.pipeline.events.*`(`published`, `filtered`, `dropped`, `failed`, `total`), 출력 이벤트는 `beat.stats.libbeat.output.events.*`(`acked` 등)입니다(elastic/integrations `elastic_agent` 패키지 필드 정의 기준). 누적 카운터라 구간의 차이를 계산해 씁니다.
- Logstash는 `GET _node/stats/pipelines`가 pipeline과 plugin별 events `in`, `filtered`, `out`을 돌려줍니다([Logstash node stats API](https://www.elastic.co/docs/api/logstash/operation/operation-nodestats)).

## 시간 기준과 대조 범위

| 필드 | 의미 | 대조에 쓰는 곳 |
| --- | --- | --- |
| `@timestamp` | 이벤트가 생긴 시각(파싱 결과) | 소스 기준 건수와 비교 |
| `event.ingested` | Elasticsearch가 받은 시각 | 수집 지연, 늦게 도착한 데이터 판단 |

Fleet이 관리하는 data stream은 `.fleet_event_ingested_pipeline-1` final pipeline이 `event.ingested`를 넣습니다. 저장 효율을 위해 초 아래는 버립니다(Kibana 소스 `fleet_es_assets.ts` 기준). Fleet을 거치지 않는 경로는 ingest pipeline에서 직접 넣어야 합니다.

```console
PUT _ingest/pipeline/add-event-ingested
{
  "processors": [
    { "set": { "field": "event.ingested", "value": "{{{_ingest.timestamp}}}" } }
  ]
}
```

대조 범위는 수집 지연보다 넉넉하게 잡습니다. 예를 들어 "어제 00시부터 24시까지의 `@timestamp`"를 오늘 아침에 세면, 늦게 도착한 데이터까지 포함됩니다. 직전 몇 분을 세면 아직 도착하지 않은 데이터 때문에 항상 모자라게 나옵니다. 지연 분포는 [06](../06-flow-dashboard/)의 패널로 보고 창을 정합니다.

## 순번으로 유실 구간 찾기

소스가 순번이나 고유 ID를 넣어 준다면 가장 정확하게 셀 수 있습니다. 시험 송신기([`labs/ingest/_sender/`](https://github.com/Munsik/engineering-notes/tree/main/labs/ingest/_sender))는 `labels.seq`에 순번, `labels.run`에 시험 이름을 넣습니다.

첫 순번과 마지막 순번을 모두 받았을 때만 다음 식으로 전체 유실을 셀 수 있습니다.

```sql
FROM logs-lab.syslog-*
| WHERE labels.run == "run-01"
| STATS copies = COUNT(*) BY labels.seq
| STATS received = COUNT(*), duplicated = SUM(CASE(copies > 1, 1, 0)), min_seq = MIN(labels.seq), max_seq = MAX(labels.seq)
| EVAL expected = max_seq - min_seq + 1, missing = expected - received
```

기존 예제를 [9.6.0 trial 단일 노드에서 두 번](https://github.com/Munsik/engineering-notes/tree/7a268fe8be8a352391ad1cf95bbfe08c18ed358a/labs/editorial-103/reconciliation) 다시 실행했습니다. 1~20,000 중 5,001~5,300을 빼고 12,001~12,050은 두 번 넣었습니다. 저장된 문서는 19,750건, 고유 순번은 19,700개, 중복된 순번은 50개, 누락은 300개였습니다. `duplicated`는 여러 번 온 순번의 수입니다. 같은 순번이 세 번 오면 이 값은 1이고 초과 사본은 2개입니다.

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

| ECH 9.6.0에서 새 index로 두 번 실행 | 관측 범위 기준 누락 | 송신 범위 기준 누락 | 초과 사본 |
| --- | ---: | ---: | ---: |
| 정상 | 0 | 0 | 0 |
| 양끝 누락, 4가 세 번 | 0 | 2 | 2 |
| 5와 9 누락, 4가 세 번 | 2 | 2 | 2 |
| 양끝 누락 사례에 11 추가 | 1 | 2 | 2 |

두 회차의 모든 건수가 같았습니다. `received`는 범위 안에서 받은 고유 순번 수, `duplicated`는 두 번 이상 온 순번의 수(여기서는 1), `extra`는 저장 건수에서 고유 순번 수를 뺀 값입니다. 양끝 누락 사례의 실제 수집률은 8/10, **80%**입니다. 누락이 크면 구간별 카운터를, 초과 사본이 많으면 재전송과 ID 생성을 확인합니다. 11처럼 범위 밖인 값은 별도로 조사합니다. 이 실험은 색인된 데이터로 계산식을 검증했습니다. 네트워크 유실은 주입하지 않았습니다. [원본 결과](https://github.com/Munsik/engineering-notes/blob/main/labs/repeat-96/ech-sequence.json)

### 수집 경로에서 확인한 예

[Logstash 두 대 중 한 대를 멈춘 두 번째 시험](https://github.com/Munsik/engineering-notes/blob/main/labs/controlled/results/path-2-stop-256.json)에서는 64,000건을 보냈고 53,306건이 저장됐습니다. 단순히 빼면 10,694건이 부족합니다. 하지만 고유 ID는 51,706개여서 실제 누락은 12,294건입니다. 중복으로 들어온 1,600건이 그만큼의 누락을 가렸습니다. 다른 경로와 두 회차의 차이는 [04](../04-syslog-udp/#lab에서-본-것)에서 비교합니다.

아래는 순번과 시각이 있는 별도 예시입니다. 분별로 조사할 구간을 좁힌 뒤 송신한 순번 목록과 다시 대조합니다.

```sql
FROM logs-lab.syslog-*
| WHERE labels.run == "run-01"
| STATS got = COUNT(*), lo = MIN(labels.seq), hi = MAX(labels.seq) BY m = BUCKET(@timestamp, 1 minute)
| EVAL span = hi - lo + 1, miss = span - got, pct = ROUND(100.0 * miss / span, 1)
| KEEP m, got, miss, pct
| SORT m
```

분별 식은 중복이 없을 때 각 분에 관측된 양끝 사이의 빈자리만 셉니다. 통째로 사라진 분이나 경계 누락은 송신 기록과 대조하세요. 1,000건 묶음도 전부 빠지면 행 자체가 없습니다.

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

두 번째 시험에서는 1~7,000에서 2,001~3,000과 5,001~5,300을 빼고 5,301을 한 번 더 넣었습니다. 양 끝이 있어도 문서 수만 빼면 1,299건으로 한 건 적게 셉니다. 위 query에는 또 5번만 나옵니다. 2번 구간에는 집계할 행 자체가 없습니다. 송신 원장과 대조해야 실제 누락 1,300건이 드러납니다.

누락이 있어도 이 query의 결과가 비어 있을 수 있습니다. [9.6.0에서 묶음 크기를 3으로 줄인 두 번의 시험](https://github.com/Munsik/engineering-notes/tree/a20f199b7ceb5ad15bfe1b7b6d373e23b530c830/labs/editorial-103/counting)에서 송신 범위를 1~12로 정하고 2를 한 번 더 넣은 뒤 7~9를 뺐습니다. 중복을 제거하면 0번, 1번, 3번 묶음만 각각 3건입니다. `present < 3`으로는 빠진 2번 묶음을 찾을 수 없습니다. 송신 기록에서 예상 묶음 번호와 건수를 먼저 만들고, 수신 결과에 없는 번호를 0건으로 채워 비교하세요.

`COUNT_DISTINCT`는 근사값이라 값이 많으면 오차가 생깁니다. 그래서 위 query는 순번별로 먼저 묶은 뒤 행 수(`COUNT(*)`)와 `SUM(CASE(...))`로 셉니다. 순번 단위로 묶는 query는 시험 규모에서 쓰고, 운영 데이터에는 아래의 건수 대조를 씁니다.

## 순번이 없을 때: 건수 대조

운영 데이터에는 대개 순번이 없습니다. 이때는 소스가 셀 수 있는 단위로 묶어 비교합니다.

```sql
FROM logs-*
| WHERE @timestamp >= "2026-11-25T00:00:00+09:00" AND @timestamp < "2026-11-26T00:00:00+09:00"
| STATS docs = COUNT(*) BY data_stream.dataset, host.name, hour = BUCKET(@timestamp, 1 hour)
| SORT data_stream.dataset, host.name, hour
```

- 소스 쪽 건수는 장비 통계, 파일 줄 수(`wc -l`), 소스 DB의 건수 등으로 같은 단위로 뽑습니다.
- 허용 오차를 미리 정합니다. 장비 통계는 대개 정확한 송신 건수가 아니라서 0.1% 같은 오차를 둡니다.
- 시간대별로 보면 특정 시각에만 모자라는지, 특정 호스트만 모자라는지가 드러납니다. 특정 시각이면 수집기 재시작이나 피크, 특정 호스트면 그 소스의 설정을 의심합니다.

## 중복 찾기와 막기

at-least-once 구성에서는 중복이 생길 수 있습니다. Agent가 ack를 받지 못해 다시 보낸 이벤트, Logstash 한 대가 멈춘 뒤 다른 노드로 다시 보낸 batch, 이중 송신이 대표적입니다.

막는 방법은 이벤트마다 같은 `_id`를 정해 주는 것입니다. 같은 `_id`로 다시 들어오면 덮어쓰거나 거부되어 문서가 하나만 남습니다.

- Beats와 Agent는 `fingerprint` processor 결과를 `@metadata._id`에 넣으면 그 값을 문서 ID로 씁니다([Deduplicate data](https://www.elastic.co/docs/reference/beats/filebeat/filebeat-deduplication)).
- Beats와 Agent의 Elasticsearch output은 같은 ID로 create하다 409를 받으면 다시 보내지 않고 `duplicates`로 셉니다(beats 소스 `libbeat/outputs/elasticsearch/client.go`). 이 값은 Agent 모니터링의 `beat.stats.libbeat.output.events.duplicates`로 보이고, 기본 `[Elastic Agent]` dashboard에도 패널이 있습니다(elastic/integrations `elastic_agent` 패키지). 중복이 얼마나 막혔는지 세는 데 씁니다.
- Agent에서 fingerprint를 만들고 Logstash를 거쳐 보낸다면, Logstash Elasticsearch output에 `document_id => "%{[@metadata][_id]}"`를 넣어야 그 값이 문서 ID가 됩니다. 공식 Logstash output 예시도 `[@metadata][_id]`가 있을 때만 `document_id`를 넘기는 분기를 둡니다([Logstash output](https://www.elastic.co/docs/reference/fleet/logstash-output), [03](../03-no-gap-ingest/#패턴-1-agent에서-logstash-여러-대로)). Kafka를 거치는 경로는 Elasticsearch ingest pipeline에서 `_id`를 다시 정합니다([03](../03-no-gap-ingest/#뒷단-소비-agent)).
- Logstash는 `fingerprint` filter로 만든 값을 Elasticsearch output의 `document_id`로 넘깁니다. data stream은 create만 허용하므로 같은 ID가 다시 오면 409가 나고, Logstash Elasticsearch output은 409를 경고 로그만 남기고 버립니다(logstash-output-elasticsearch 문서의 Retry policy). 중복 제거 목적이라면 이 동작이 맞습니다.

```yaml
# Agent integration의 processors(고급 설정)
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
- fingerprint 대상 필드가 같으면 정당한 다른 이벤트도 하나로 합쳐집니다. 같은 초에 같은 메시지가 여러 번 찍히는 로그는 소스의 순번, 파일 offset 같은 구분 값을 대상에 넣습니다.
- metrics(TSDS) data stream은 사용자가 정한 `_id`를 받지 않습니다. 대신 dimension과 `@timestamp`가 같은 문서를 409로 거부합니다([데이터 설계 07](../../data/07-time-series/#중복과-문서-id)).
- 중복 검사는 같은 backing index 안에서만 됩니다. data stream은 새 문서를 write index에만 넣기 때문입니다([Data streams](https://www.elastic.co/docs/manage-data/data-store/data-streams)). lab에서 같은 `_id`로 `_create`를 두 번 보내면 두 번째는 409였지만, 그 사이에 rollover를 하면 두 번째도 성공해 backing index 두 곳에 같은 `_id` 문서가 하나씩 남았습니다. 재전송이 rollover 직후에 겹치면 중복이 남을 수 있습니다.

중복 비용이 크면 막지 않고 세기만 하는 선택지도 있습니다. 위의 순번 query나 fingerprint 필드를 따로 저장해 `STATS COUNT(*) BY fp | WHERE count > 1`로 셉니다.

## 저장되지 않은 문서 세기

| 종류 | 세는 방법 |
| --- | --- |
| failure store로 간 문서 | `FROM <data stream>::failures \| STATS COUNT(*) BY document.index, error.type` |
| 필드 일부가 버려진 문서 | `_ignored`가 있는 문서 수. Data Set Quality(beta) 페이지의 degraded document |
| Logstash DLQ | DLQ 디렉터리 크기와 이벤트 수. DLQ input으로 다시 읽어 셈. 가득 찬 뒤 버려진 건수는 남지 않음 |
| 수집기에서 drop | Agent `beat.stats.libbeat.pipeline.events.dropped`, Logstash filter 단계의 차이(`in` - `out`) |
| Elasticsearch가 거부해 Agent가 버린 문서 | Agent `beat.stats.libbeat.output.events.dropped`. failure store가 없는 data stream의 mapping 충돌이 여기로 옴([02](../02-where-to-parse/#처리-실패-후-문서의-경로)) |

failure store는 9.2부터 새로 만드는 `logs-*-*` data stream에 기본으로 켜져 있고, 다른 data stream은 index template의 `data_stream_options`로 켭니다([Failure store](https://www.elastic.co/docs/manage-data/data-store/data-streams/failure-store)).

```sql
FROM logs-*::failures
| WHERE @timestamp >= NOW() - 1 day
| STATS failed = COUNT(*) BY document.index, error.type
| SORT failed DESC
```

failure store 문서에는 `data_stream.dataset`이 없어서, 실패한 data stream은 `document.index`로 묶습니다(lab 9.5.5 확인). 실패가 한 번도 없었던 환경에서는 `::failures` 대상이 비어 있어 이 query가 `Unknown column` 오류를 냅니다. 알림 rule로 쓸 때는 이 점을 감안합니다.

## Logstash DLQ를 다시 넣기

DLQ는 실패한 이벤트를 잃지 않게 붙잡아 둘 뿐, Logstash가 알아서 다시 보내지 않습니다. 원인을 고친 뒤 `dead_letter_queue` input으로 읽어 다시 넣어야 합니다. 이때 생기는 문제는 두 가지입니다. DLQ가 이미 차서 일부가 버려졌을 수 있고, 다시 넣는 과정에서 중복이 생길 수 있습니다.

DLQ 설정의 기본값입니다([Dead letter queues](https://www.elastic.co/docs/reference/logstash/dead-letter-queues)).

| 설정 | 기본값 | 의미 |
| --- | --- | --- |
| `dead_letter_queue.enable` | `false` | 켜야 쌓임 |
| `dead_letter_queue.max_bytes` | 1024mb | pipeline마다 최대 크기 |
| `dead_letter_queue.storage_policy` | `drop_newer` | 가득 차면 새로 거부된 이벤트를 버림. `drop_older`는 오래된 것부터 버림 |
| `dead_letter_queue.retain.age` | 없음 | 지정한 시간보다 오래된 이벤트를 지움 |
| input의 `clean_consumed` | `false` | `true`면 다 읽은 segment를 지움 |

mapping 오류가 며칠 이어지면 1024mb는 금방 찹니다. 그 뒤의 거부분은 DLQ에도 남지 않습니다. 매일 DLQ 크기를 보고, 크기가 한도에 가까우면 원인부터 고칩니다. 한도를 키우려면 디스크도 같이 잡습니다.

다시 넣는 pipeline은 원래 pipeline과 따로 둡니다. 아래 설정은 공식 문서의 input 옵션과 [중복 찾기와 막기](#중복-찾기와-막기)의 방법을 조합했습니다. 단위가 붙은 `qty`만 고칩니다. 실험에 사용한 컨테이너 경로와 출력 대상, 인증 설정은 아래 `dlq.py`에 있습니다.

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

지켜야 할 점입니다.

- **`sincedb_path`를 따로 둡니다.** 다른 DLQ 소비 pipeline과 읽은 위치가 섞이지 않습니다.
- **다 넣고 확인할 때까지 `clean_consumed => false`로 둡니다.** 다시 넣다 실패해도 DLQ가 남아 있어야 다시 시도할 수 있습니다. 다시 넣은 이벤트가 또 실패하면 DLQ에 다시 들어가지 않고 로그만 남습니다.
- **fingerprint를 문서 ID로 씁니다.** Logstash가 도중에 다시 시작하면 처음부터 다시 읽을 수 있습니다. 같은 ID는 409로 막힙니다.
- **다시 넣는 동안 rollover하지 않습니다.** 같은 `_id`를 막는 것은 같은 backing index 안에서만 됩니다. 위에서 본 것처럼 rollover를 넘으면 중복이 남습니다.
- **metrics(TSDS) data stream에는 이 방법을 쓸 수 없습니다.** TSDS는 문서 ID를 dimension과 `@timestamp`로 직접 만들고 사용자가 정한 `_id`를 거부합니다. 시각이 쓰기 가능한 backing index의 범위를 벗어난 문서도 거부합니다([데이터 설계 07](../../data/07-time-series/)).

failure store에 쌓인 문서를 재처리하는 방법은 [02](../02-where-to-parse/#실패한-문서-재처리)에 있습니다.

## 자동 대조와 알림

아래 구성은 제가 쓰는 방법입니다.

1. 매일 아침 전날 하루의 data stream, 호스트별 건수를 ES|QL로 뽑아 별도 index(`recon-daily`)에 기록합니다. Workflows나 외부 스케줄러를 씁니다.
2. 소스 쪽 건수를 같은 index에 넣습니다. 소스가 API를 제공하면 같은 작업에서, 아니면 소스 담당자가 파일로 올립니다.
3. 차이가 허용 오차를 넘거나 failure store 건수가 0이 아니면 알림을 보냅니다. ES|QL 기반 alerting rule을 씁니다.
4. 소스별 무수신은 실시간으로 봅니다. 기준 시간 이상 들어오지 않은 dataset, 호스트를 찾는 rule은 [06](../06-flow-dashboard/#끊김-알림)에 있습니다.

## DLQ가 비어 있어도 필드가 빠질 수 있습니다

2026년 12월 18일 로컬 Elasticsearch 9.6.0과 Logstash 9.5.5에서 정상 2건, 정수 `qty`에 단위가 붙은 4건, `code`가 잘못된 2건을 넣었습니다. 설정마다 새 data stream과 빈 DLQ로 시작해 전체 절차를 두 번 반복했습니다.

| 8건을 보낸 뒤 | 기본 logsdb | `ignore_malformed: false` |
| --- | ---: | ---: |
| 최초 저장 문서 | 8 | 2 |
| `_ignored`에 잘못된 필드가 남은 문서 | 6 | 0 |
| DLQ에서 읽은 문서 | 0 | 6 |
| 첫 재처리 후 → 같은 DLQ를 다시 읽은 후 | 8 → 8 | 6 → 6 |

두 회차의 건수 차이는 모두 0이었습니다. 기본값에서는 문서 수만 대조하면 100%지만 6/8건(75%)에서 정수 필드 하나가 검색 대상에서 빠졌습니다. [무시된 필드](https://www.elastic.co/docs/reference/elasticsearch/mapping-reference/mapping-ignored-field)가 많으면 입력 형식과 mapping을 대조하세요. 이미 저장된 문서는 DLQ로 복구할 수 없습니다.

엄격한 설정에서는 6건 모두 400이었지만 기존 `cannot be changed from type` 조건과 일치한 건은 0건이었습니다. 실제 오류 문구와 값 형식을 함께 확인해 단위를 제거하자 복구 대상 중 4/4건이 저장됐습니다. 전체 실패 기준으로는 4/6건입니다. `code` 오류 2건은 별도 조치가 필요합니다. 읽기 위치를 바꿔 한 번 더 처리해도 같은 SHA-256 ID 네 개가 유지됐습니다. 추가 문서 수는 0건이었습니다. rollover를 거쳐 다른 backing index에 쓰는 경우까지 검증한 결과는 아닙니다.

[환경·재현 절차·계산식](https://github.com/Munsik/engineering-notes/tree/main/labs/ops-checks) · [dlq.py](https://github.com/Munsik/engineering-notes/blob/main/labs/ops-checks/dlq.py) · [strict.py](https://github.com/Munsik/engineering-notes/blob/main/labs/ops-checks/strict.py) · [dlq-1/ignored.json](https://github.com/Munsik/engineering-notes/blob/main/labs/ops-checks/results/dlq-1/ignored.json) · [dlq-1/dlq-retry1.json](https://github.com/Munsik/engineering-notes/blob/main/labs/ops-checks/results/dlq-1/dlq-retry1.json) · [dlq-2/dlq-retry2.json](https://github.com/Munsik/engineering-notes/blob/main/labs/ops-checks/results/dlq-2/dlq-retry2.json)

## 판단 기준

순번 1부터 10까지를 기대하고 문서 10건을 실제로 색인했습니다. ES|QL로 순번별 건수를 세니 고유 순번은 8개였고 4번은 3건이었습니다. 여기서는 누락과 중복을 입력에 넣었습니다. 전송 중에 실제로 잃은 양을 잰 값은 아닙니다. [로컬 9.6.0에서 두 번 확인한 결과](https://github.com/Munsik/engineering-notes/tree/13c63002f80f364fa4bc7b86290696b5eff3948b/labs/editorial-103)

<aside id="key-takeaway" aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">핵심 판단</p>

**송신과 저장 건수가 같아도 순번을 대조하세요.**

예제에서는 4번이 세 번 들어와 1번과 10번이 빠진 채로 총 10건이 됐습니다. 수집 담당자는 송신 범위를 확보하고 재처리 뒤 고유 순번 10개가 모두 있는지 확인하세요.

</aside>

| 상황 | 권장 |
| --- | --- |
| 수집률을 증빙해야 함 | 소스, 수집기, 저장 세 지점의 카운터를 매일 같은 시간 범위로 대조해 기록 |
| 소스가 순번을 줄 수 있음 | 순번을 필드로 받아 유실, 중복을 정확히 셈 |
| 중복이 업무에 문제 | fingerprint `_id`. 구분 값이 있는 필드를 대상으로 |
| 실패 문서를 잃으면 안 됨 | failure store, Logstash DLQ. 건수를 매일 확인 |
| 수집 지연이 큼 | 대조 범위를 지연의 p99보다 길게 |

## 참고 문서

- [Deduplicate data](https://www.elastic.co/docs/reference/beats/filebeat/filebeat-deduplication)
- [Failure store](https://www.elastic.co/docs/manage-data/data-store/data-streams/failure-store)
- [Data set quality](https://www.elastic.co/docs/solutions/observability/data-set-quality-monitoring)
- [Monitor Elastic Agents](https://www.elastic.co/docs/reference/fleet/monitor-elastic-agent)
- [Logstash node stats API](https://www.elastic.co/docs/api/logstash/operation/operation-nodestats)
- [Logstash dead letter queues](https://www.elastic.co/docs/reference/logstash/dead-letter-queues)
- [Tune for indexing speed](https://www.elastic.co/docs/deploy-manage/production-guidance/optimize-performance/indexing-speed)
