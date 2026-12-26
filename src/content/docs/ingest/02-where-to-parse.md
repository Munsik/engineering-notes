---
title: "Elasticsearch ingest pipeline과 Logstash의 파싱 역할 나누기"
description: "integration의 기본 처리를 확인한 뒤 추가 변환을 어디서 할지 정합니다. 실패한 문서는 처리 단계에 따라 failure store, DLQ, _ignored를 구분해 추적합니다."
related:
  - change/03-managed-assets
  - data/06-mappings-and-fields
  - ingest/05-count-reconciliation
sidebar:
  label: 02. 파싱 위치
  order: 2
---

같은 장비에서 보낸 로그 두 건 중 하나는 검색되지만 필드가 비어 있고, 다른 하나는 문서 자체가 없습니다. 운영 데이터와 분리한 시험용 스트림에서 원문을 한 건씩 다시 보내고, 변환 전후의 값과 색인 결과를 대조하세요.

:::note[기준]
- Elasticsearch, Fleet, Logstash 9.x 기준입니다. 2026년 12월 22일에 Logstash의 재시도와 Fleet 업그레이드 조건을 다시 확인했습니다.
- failure store는 Stack 9.1부터 GA입니다. 9.2부터는 기본 `logs` 템플릿으로 새로 만드는 `logs-*-*` data stream에 기본으로 켜져 있습니다([Failure store](https://www.elastic.co/docs/manage-data/data-store/data-streams/failure-store)).
- Stack 9.2부터 Streams 화면은 정식 기능입니다. 여기서는 기존 데이터 스트림(classic)의 품질을 확인합니다. [wired streams로 새 로그를 받는 기능](https://www.elastic.co/docs/solutions/observability/streams/get-data-in)은 같은 버전에서 preview로 표시됩니다.
- 같은 입력과 자원으로 파서별 처리량을 비교하지 않았으므로 속도 순위는 판단할 수 없습니다. 직접 측정하는 방법은 [07](../07-collector-sizing/)에 정리했습니다.
- 로컬 Elasticsearch 9.6.0 환경에서 실패 문서 60건의 재처리도 두 차례 확인했습니다.

[파이프라인 경계 시험 2회](https://github.com/Munsik/engineering-notes/tree/467ce033e1b897274413319211a114fd6ede762d/labs/editorial-103/boundaries)
:::

[핵심 판단](#key-takeaway)

## 세 가지 위치

| 위치 | 잘하는 것 | 비용과 제약 |
| --- | --- | --- |
| Agent integration의 ingest pipeline | 설치만 하면 파싱, ECS mapping, dashboard가 같이 옴. 업그레이드하면 파싱도 갱신 | Elasticsearch ingest 노드의 CPU를 씀. integration을 직접 고치면 업그레이드 때 덮어씀 |
| `@custom` ingest pipeline | integration 파싱을 업그레이드해도 남는 방식으로 보완 | 위와 같이 Elasticsearch CPU를 씀 |
| Logstash | 외부 조회로 enrich, 조건별로 여러 출력, 무거운 변환을 Elasticsearch 밖에서 | 별도 노드 운영. 이중화는 직접 구성([03](../03-no-gap-ingest/)) |

Logstash에서 integration의 ingest pipeline을 그대로 실행하는 `elastic_integration` filter도 있습니다([Using Logstash with Elastic integrations](https://www.elastic.co/docs/reference/logstash/using-logstash-with-elastic-integrations)). 이벤트의 data stream을 보고 Elasticsearch에서 pipeline 정의를 받아 와 Logstash 안에서 실행합니다. 처리에 성공한 이벤트에는 Elasticsearch에서 기본 pipeline을 다시 돌리지 않도록 표시가 붙습니다. 쓰기 전에 확인할 조건은 다음과 같습니다([Elastic Integration filter plugin](https://www.elastic.co/docs/reference/logstash/plugins/plugins-filters-elastic_integration)).

- 활성 Enterprise 구독이 필요합니다.
- Logstash 9.x는 Java 21 이상이 필요합니다.
- 연결 계정에 `monitor`, `read_pipeline`, `manage_index_templates` 권한이 필요합니다.
- Elasticsearch 9.2에서 추가된 `created_date_millis`와 `modified_date_millis`가 pipeline 정의에 들어 있으면 9.2 이전 Elasticsearch용 plugin이 이를 해석하지 못해 pipeline 생성에 실패할 수 있습니다. Stack을 올리기 전에는 Logstash나 이 plugin을 Kibana보다 먼저 업그레이드하세요.
- 지원하는 processor는 일부입니다. `inference`처럼 목록에 없는 processor가 든 pipeline은 실행하지 못합니다. `geoip`는 Logstash 쪽에 GeoIP 데이터베이스가 있어야 합니다.
- 첫 번째 filter로 둡니다. 그 앞에서 이벤트를 많이 바꿀수록 Elasticsearch에서 처리한 결과와 달라질 위험이 커집니다.

## `@custom` pipeline으로 보완하기

요청에서 지정한 pipeline과 index의 [기본·최종 pipeline](https://www.elastic.co/docs/reference/elasticsearch/index-settings/index-modules)을 구분하세요. [9.6.0 두 회차](https://github.com/Munsik/engineering-notes/tree/467ce033e1b897274413319211a114fd6ede762d/labs/editorial-103/boundaries)에서 빈 문서에 단계별로 이름을 추가했습니다. 요청에 지정하지 않으면 `base → last`, `pipeline=override`는 `override → last`, `pipeline=_none`은 `last`만 남았습니다. 기본 pipeline을 건너뛰어도 최종 처리에서 필드가 바뀔 수 있습니다.

Fleet이 설치하는 기본 ingest pipeline은 8.4부터 존재하지 않는 `@custom` pipeline을 호출합니다. 만들지 않으면 아무 일도 하지 않고, 만들면 그 안의 처리가 실행됩니다. 8.12부터는 범위별로 여러 단계가 있습니다([Elastic Agent data streams](https://www.elastic.co/docs/reference/fleet/data-streams)).

| 이름 | 적용 범위 |
| --- | --- |
| `global@custom` | 모든 이벤트 |
| `logs@custom` | 모든 logs 타입 이벤트 |
| `logs-nginx.integration@custom` | 한 integration의 모든 logs 이벤트 |
| `logs-nginx.access@custom` | 한 dataset |

```console
PUT _ingest/pipeline/logs-nginx.access@custom
{
  "processors": [
    {
      "set": {
        "field": "labels.site",
        "value": "dc1",
        "ignore_failure": true
      }
    }
  ]
}
```

integration을 업그레이드하면 관리형 pipeline을 직접 수정한 내용은 덮어씁니다. 위 예시는 `labels.site`가 없어도 되는 경우에만 쓰세요. 사이트별로 장애를 집계한다면 이 필드는 필수입니다. `set`이 실패해도 `ignore_failure: true`이면 다음 단계로 넘어가므로, 일부 장애가 집계에서 빠질 수 있습니다.

### 파싱에 실패해도 다음 단계를 실행할까?

`dissect`로 사용자명을 추출한 뒤 로그인 이벤트를 분류한다고 가정해 보세요. [Elastic의 오류 처리 예제](https://www.elastic.co/docs/manage-data/ingest/transform-enrich/error-handling)에서는 같은 파싱 오류라도 [`on_failure`를 두는 위치](https://www.elastic.co/docs/manage-data/ingest/transform-enrich/ingest-pipelines)에 따라 분류 결과가 달라집니다.

- 원문에서 로그인 여부를 따로 확인할 수 있다면 `dissect`의 `on_failure`에서 `event.kind`를 `pipeline_error`로 표시하세요. 오류 처리가 성공하면 뒤의 분류 단계도 실행됩니다.
- 분류에 파싱 결과가 꼭 필요하다면 processor에서 예외를 처리하지 않고 pipeline의 `on_failure`에서 표시하세요. 해당 pipeline의 나머지 단계는 실행되지 않습니다.

두 경우 모두 예외를 처리하고 색인에 성공하면 그 오류는 failure store에 남지 않습니다. 파서가 만들지 못한 필드도 [`_ignored`](https://www.elastic.co/docs/reference/elasticsearch/mapping-reference/mapping-ignored-field)에 기록되지 않습니다. 이 필드는 색인 과정에서 제외된 필드 이름을 담습니다. 색인 단계에서 생긴 매핑 충돌은 ingest의 `on_failure`로 처리할 수 없습니다.

[별도 모의 실험](https://github.com/Munsik/engineering-notes/tree/4cf6815698da8f344f784ed2fb2b49beec938d00/labs/editorial-103/lines-and-handlers)에서는 Elasticsearch 9.6.0 체험판의 `_simulate` API로 `grok` 뒤에 `continued` 표시를 넣었습니다. 정상 입력에서는 오류 처리 위치와 관계없이 사용자명과 후속 표시가 모두 남았습니다. 형식이 틀린 메시지의 결과는 두 번 모두 다음과 같았습니다.

| 오류 처리 위치 | 후속 표시 `continued` | 사용자명 복원 |
| --- | --- | --- |
| `grok` 처리기 | 있음 | 실패 |
| 파이프라인 | 없음 | 실패 |

후속 표시가 있어도 사용자명은 복원되지 않았습니다. 이 표시는 다음 단계가 실행됐다는 뜻입니다. 모의 응답으로는 색인 성공 여부를 알 수 없습니다.

시험용 스트림에 정상 입력과 패턴이 맞지 않는 입력을 한 건씩 보내세요. 두 입력 모두 처음에는 `event.category`가 없다고 가정합니다. 오류가 난 ID에서 `event.kind`가 `pipeline_error`인지, 뒤의 분류 단계가 `event.category`에 `authentication`을 추가했는지 확인하면 어느 경로를 거쳤는지 구분할 수 있습니다.

<span id="실패한-문서는-어디로-가나"></span>

## 처리 실패 후 문서의 경로

| 실패 지점 | 기본 동작 | 남기는 방법 |
| --- | --- | --- |
| ingest pipeline에서 처리하지 못한 오류 | failure store가 꺼져 있으면 문서를 거부합니다. 수집기의 후속 조치는 문서별 응답에 따라 달라집니다. | failure store가 켜진 데이터 스트림에서 항목 응답의 `"failure_store": "used"`를 확인합니다. |
| 객체 필드에 문자열 입력 | 문서 거부. 이 구조 오류에는 `ignore_malformed`가 적용되지 않음 | failure store에서 원문과 필드 타입 확인 |
| 색인에서 일부 값을 제외한 경우(`ignore_above`, `ignore_malformed`) | 문서는 저장되지만 제외한 값으로는 검색할 수 없음 | `_ignored` 필드에 기록. Data Set Quality(beta)의 degraded document |
| Logstash Elasticsearch output의 문서별 400, 404 | DLQ가 켜져 있으면 DLQ, 아니면 경고 로그만 남기고 버림 | Logstash DLQ |
| Logstash Elasticsearch output의 문서별 409 | 경고 로그를 남기고 버림 | 중복 제거 목적이면 의도한 동작([05](../05-count-reconciliation/)) |

근거는 다음과 같습니다.

- failure store가 켜지면, pipeline 예외나 mapping 충돌로 실패할 문서를 별도 index에 저장하고 클라이언트에는 성공 응답과 함께 redirect 표시를 돌려줍니다([Failure store](https://www.elastic.co/docs/manage-data/data-store/data-streams/failure-store)). 실패 문서는 `FROM <data stream>::failures`로 조회합니다.
- failure store는 backpressure(429 등), 보안 오류, version conflict(409)로 실패한 문서는 담지 않습니다. 이런 실패는 클라이언트가 대응해야 하므로 그대로 응답에 돌려줍니다(같은 문서).
- Agent(Beats)의 Elasticsearch output은 문서별 응답 중 409를 중복(`events.duplicates`)으로, 429를 재시도 대상으로 구분합니다. 나머지 4xx에는 `non_indexable_policy`를 적용하고, 기본값은 버리는 것(`drop`)입니다. 거부된 문서를 다른 index에 남기던 `dead_letter_index`는 9.0에서 9.4까지 beta였고 9.5에서 deprecated됐습니다. 공식 문서는 대신 failure store를 쓰라고 안내합니다. 429는 버리지 않고 다시 보내며 `events.toomany`로 셉니다([Elasticsearch output](https://www.elastic.co/docs/reference/beats/filebeat/elasticsearch-output)). failure store가 없는 data stream에서 mapping 충돌이 나면 문서가 Agent 쪽에서 버려진다는 뜻입니다. 버린 건수는 출력 지표 `output.events.dropped`에, failure store로 간 건수는 `output.events.failure_store`에 쌓입니다(beats 소스 `libbeat/outputs/metrics.go` 기준).
- Logstash Elasticsearch output은 400, 404를 DLQ로 보내고, DLQ가 없으면 로그만 남기고 버립니다. 409는 경고 로그를 남기고 버립니다. 이 규칙은 문서별 상태에 적용됩니다. bulk 요청 자체가 HTTP 200 이외의 응답을 받으면 기본적으로 계속 재시도합니다. 요청이 너무 커서 413이 반복된다면 DLQ를 켜고 [출력 설정](https://www.elastic.co/docs/reference/logstash/plugins/plugins-outputs-elasticsearch)에 `dlq_custom_codes => [413]`을 지정해 별도로 처리할 수 있습니다.
- Data Set Quality 페이지는 `_ignored`가 있는 문서를 degraded document로 세어 data set별 품질을 보여 줍니다. Stack과 Serverless 모두 beta입니다([Data set quality](https://www.elastic.co/docs/solutions/observability/data-set-quality-monitoring)).

### failure store를 켤 때 알아 둘 것

[Failure store](https://www.elastic.co/docs/manage-data/data-store/data-streams/failure-store) 문서 기준입니다.

| 항목 | 내용 | 대응 |
| --- | --- | --- |
| 원본이 그대로 남음 | ingest pipeline에서 실패한 문서는 pipeline을 거치기 전 원래 모습으로 저장됨. pipeline이 개인정보를 가리고 있었다면 failure store에는 가려지지 않은 값이 남음 | failure store 조회 권한을 따로 관리. `read_failure_store` index 권한이 있어야 조회됨 |
| 보존 기간 | 기본 30일(`data_streams.lifecycle.retention.failures_default`). 클러스터에 최대 보존 기간이 30일보다 짧게 잡혀 있으면 그 값 | 실제 보존 기한 안에 원인을 찾고 재처리. data stream별로 `data_stream_options`에서 바꿀 수 있음 |
| 기존 data stream | index template의 `data_stream_options`는 새로 만드는 data stream에만 적용. 기존 스트림은 업그레이드만으로 활성화를 가정할 수 없음 | `PUT _data_stream/<이름>/_options`로 직접 켬 |
| 저장마저 실패 | failure store에도 쓰지 못하면(예: shard를 쓸 수 없음) 응답의 `failure_store`가 `failed`이고 원래 오류가 그대로 돌아옴 | 클라이언트 쪽 재시도와 오류 로그로 봄 |

### 실패한 문서 재처리

원인을 고친 뒤 failure store에 남은 문서를 꺼내 원래 data stream으로 다시 넣을 수 있습니다. 공식 문서의 절차를 따라 로컬 Elasticsearch 9.5.5에서 해 봤습니다([Using failure stores to address ingestion issues](https://www.elastic.co/docs/manage-data/data-store/data-streams/failure-store-recipes)).

1. **failure store를 rollover합니다.** `POST <data stream>::failures/_rollover`. 재처리하는 동안 새로 생기는 실패가 다른 index에 쌓여 섞이지 않습니다.
2. **실패 종류를 나눕니다.** `error.pipeline`이 있으면 ingest pipeline에서 실패한 문서이고, pipeline을 거치기 전 원본이 남아 있습니다. 없으면 색인(mapping) 단계에서 실패한 문서이고, pipeline을 거친 뒤의 모습이 남아 있습니다. 공식 문서는 앞의 것은 pipeline을 다시 돌리고 뒤의 것은 pipeline을 건너뛰라고 권합니다.
3. **재처리 pipeline을 만듭니다.** `document.source`를 최상위로 옮기고 `error`, `document`를 제거한 뒤 값을 고칩니다. 기본 pipeline을 다시 실행해야 할 때만 `reroute`로 원래 스트림에 보냅니다. 이미 변환한 문서라면 기본 pipeline을 다시 거치지 않게 하고 최종 pipeline이 같은 값을 두 번 추가하지 않는지도 확인하세요.
4. **`_ingest/_simulate`로 먼저 확인합니다.** 결과 형태와, 이어서 실행되는 default pipeline까지(`executed_pipelines`) 다시 실패하지 않는지 봅니다.
5. **`_reindex`로 되돌립니다.** source는 `<data stream>::failures`와 시간 범위 query, dest는 원래 data stream과 `op_type: create`, `pipeline`입니다.

| 단계 | 결과 |
| --- | --- |
| 보낸 문서 | 300건(정상 240, 객체 자리에 문자열이 온 mapping 실패 30, dissect 패턴이 맞지 않는 pipeline 실패 30) |
| 적재 직후 | data stream 정상 예상 240건(직후 실측값 없음). failure store 60건(`document_parsing_exception` 30, `find_match` 30). 30건은 `error.pipeline` 없음 |
| 재처리 설정 | default pipeline의 dissect에 `ignore_failure`, 재처리 pipeline에서 문자열 `response`를 `labels.response_raw`로 이름 변경 |
| reindex | 60건 모두 `created`, 실패 0 |
| 재처리 뒤 | data stream 300건 |

실측 결과입니다.

- 이 시험의 대상 인덱스는 `logsdb`였습니다. 숫자 필드에서 `ignore_malformed`가 켜져 있으면 `"12kb"`처럼 변환할 수 없는 값은 색인에서 빠지고 필드 이름이 `_ignored`에 남습니다. 이 시험에서 mapping 실패를 일으킨 값은 객체 자리에 들어온 문자열입니다.
- 여기서는 두 종류를 한꺼번에 처리했습니다. 보관한 모의 실행 예시에서 `lab-remedy-restore` 다음에 `lab-remedy-default`가 실행됐습니다. 문서별로 변환 전후의 값이 모두 같았는지는 확인할 수 없습니다. `append`처럼 같은 값을 다시 추가할 수 있는 처리가 있다면 실패 단계별로 나눠 시험하세요.
- 재처리한 뒤에도 failure store의 60건은 그대로 남습니다. [05](../05-count-reconciliation/#저장되지-않은-문서-세기)처럼 failure store 건수로 유실을 셀 때 이미 재처리한 문서를 빼지 않으면 두 번 셉니다. 1번의 rollover로 재처리한 범위를 index 단위로 구분해 두면 셀 때도 나누기 쉽습니다.

절차는 [`labs/ingest/failure-remediation/`](https://github.com/Munsik/engineering-notes/tree/main/labs/ingest/failure-remediation)에 있습니다.

Streams(9.2 GA)의 Data quality 탭은 failure store에 쌓인 실패 문서의 건수, 오류 종류, 예시를 보여 주고, Processing 탭에서 그 문서로 처리 규칙을 고쳐 볼 수 있습니다([Manage data quality with Streams](https://www.elastic.co/docs/solutions/observability/streams/manage-data-quality)).

![Streams의 Data quality 탭. 실패 문서 120건과 필드 일부가 버려진 문서 35건이 따로 세어지고, 아래 Issues 표에 "Documents indexing failed"와 "Field ignored"가 나뉘어 보입니다.](../../../assets/ingest/ingest-streams-data-quality.jpg)

화면의 최근 24시간 동안 `logs-lab.syslog-default`에서 색인에 실패한 문서는 120건이고 `labels.seq`가 색인에서 빠진 문서는 35건입니다. 화면만으로는 각 문서의 쓰기 응답을 알 수 없습니다.

위에서 인용한 Failure store 문서의 bulk 예시를 보면 정상 저장과 실패 저장소로 보낸 항목 모두 상태가 `201`입니다. `failure_store`가 `used`인 항목은 실패 저장소에서 `document.index`와 `error.type`, `error.message`를 확인하세요. 필드만 빠졌다면 원래 스트림에서 `_ignored`를 조회합니다.

```sql
FROM logs-*::failures
| WHERE @timestamp >= NOW() - 1 day
| STATS failed = COUNT(*) BY document.index, error.type
| SORT failed DESC
```

[배열을 넣어 확인한 두 회차](https://github.com/Munsik/engineering-notes/tree/8a613d0c803ce6225110dd9a980a1715031deb5e/labs/editorial-103/field-visibility)에서 `keyword` 필드의 `ignore_above`를 4로 정했습니다. 문서 a에는 `ABCD`, b에는 `ABCDE`, c에는 두 값을 모두 넣었고 d에는 필드를 생략했습니다. `exists`로 찾을 수 없는 문서는 b와 d였습니다. 반면 `_ignored`에 이 필드가 남은 문서는 b와 c였습니다. c에서는 짧은 값만 검색됐습니다. 한도를 5로 바꾼 새 인덱스에 같은 입력을 넣자 `ABCDE`로 b와 c가 모두 검색됐습니다. 필드가 없는 문서 목록만으로 재처리 대상을 고르면 c를 놓칩니다.

재처리할 ID를 정했다면 [핵심 판단](#key-takeaway)에서 복구를 확인할 조건을 보세요.

## 자주 깨지는 지점

| 증상 | 원인 | 대응 |
| --- | --- | --- |
| syslog 시각이 1년 어긋남 | RFC 3164 timestamp에 연도가 없음. 연말연시에 수신 시각의 연도를 붙이면 틀어짐 | 수신 시각과 비교해 미래면 연도를 하나 빼는 처리, 가능하면 장비를 RFC 5424로 |
| 시각이 9시간 어긋남 | 예를 들어 서울 현지 시각을 UTC로 해석한 경우 | 장비의 시간대와 시계부터 확인한 뒤 integration이나 `date` processor의 `timezone` 설정을 점검 |
| 다중 행 stack trace가 여러 문서로 쪼개짐 | 수집 단계에서 다중 행을 묶지 않음 | Agent filestream의 multiline 설정. 파싱 단계에서는 되돌릴 수 없음 |
| 숫자 필드가 비어 있음 | 일부 값이 숫자가 아니라 `ignore_malformed`로 버려짐 | `_ignored`로 찾고 소스 형식 확인 |
| 긴 값이 검색되지 않음 | logsdb의 [명시적 keyword 기본 한도](https://www.elastic.co/docs/reference/elasticsearch/mapping-reference/keyword)는 8,191자입니다. [9.6.0 trial 두 회차](https://github.com/Munsik/engineering-notes/tree/acd6b036fee784d923cd377ab7210b1ece3028dd/labs/editorial-103/defaults)에서 ASCII 8,191자는 검색됐고 8,192자는 문서만 저장됐습니다. | 실제 필드 설정과 `_ignored`를 확인하세요. |

Filebeat syslog input은 8.14에서 deprecated됐고, syslog processor로 바꾸라고 안내합니다([Filebeat syslog input](https://www.elastic.co/docs/reference/beats/filebeat/filebeat-input-syslog)).

## 운영

- integration을 업그레이드하기 전에, 바뀐 pipeline이 우리 데이터에서 같은 필드를 만드는지 `_simulate`로 확인합니다.
- integration 업그레이드는 mapping을 바꿀 수 있습니다. 새 버전에서 필드 타입이 바뀌면 업그레이드 직후 만들어지는 backing index부터 새 타입이 적용되고, 같은 data stream 안에서 backing index끼리 타입이 달라집니다. 새 타입에 맞지 않는 값은 failure store가 켜져 있으면 그곳으로 갑니다. 여러 backing index를 함께 조회하면 같은 필드의 타입이 서로 다를 수 있습니다. 업그레이드 직후 하루는 failure store 건수와 `_ignored` 비율을 data stream별로 봅니다. 필드 수가 한도(`index.mapping.total_fields.limit`)에 가까운 data stream은 새 버전이 추가하는 필드로 한도를 넘으면 `Limit of total fields` 오류가 날 수 있습니다([데이터 설계 06](../../data/06-mappings-and-fields/)).
- Fleet에서 **Keep integration policies up to date automatically**를 지원하면 기본으로 켜져 있습니다. 충돌 시 직접 업그레이드해야 합니다. Cloud Asset Inventory, Cloud Security Posture Management, Elastic APM은 자동 정책 갱신을 끌 수 없습니다([업그레이드 조건](https://www.elastic.co/docs/reference/fleet/upgrade-integration)).
- [통합 패키지 롤백](https://www.elastic.co/docs/reference/fleet/roll-back-integration)은 패키지와 관련 정책·설정을 업그레이드 직전 버전으로 되돌립니다. Elastic Agent 실행 파일의 롤백은 별도 작업입니다. Kibana 9.6.0의 Fleet 코드는 [단건](https://github.com/elastic/kibana/blob/7cd2c77d4e30b20bab895da66b523614d1df4931/x-pack/platform/plugins/shared/fleet/server/routes/epm/handlers.ts#L927-L945)과 [일괄](https://github.com/elastic/kibana/blob/7cd2c77d4e30b20bab895da66b523614d1df4931/x-pack/platform/plugins/shared/fleet/server/routes/epm/bulk_handler.ts#L242-L258) 롤백 모두 [활성 라이선스가 Enterprise 이상인지](https://github.com/elastic/kibana/blob/7cd2c77d4e30b20bab895da66b523614d1df4931/x-pack/platform/plugins/shared/fleet/common/services/license.ts#L50-L58) 확인합니다. 사용 중인 배포의 구독에 이 기능이 포함되는지 확인하세요. 모든 Space의 관련 통합 정책에 접근할 권한도 필요합니다. 롤백 기간은 업그레이드 후 기본 7일이며, Hosted와 자체 구축에서는 `xpack.fleet.integrationRollbackTTL`로 바꿀 수 있습니다.
- failure store 건수와 `_ignored` 비율을 data stream별로 매일 봅니다. [06](../06-flow-dashboard/)의 dashboard에 패널로 넣습니다.
- Logstash를 쓰면 DLQ를 켜고, DLQ 크기와 증가 추세를 모니터링합니다. DLQ는 pipeline마다 기본 1024mb까지만 쌓이고, 차면 새로 거부된 이벤트를 버립니다(`dead_letter_queue.storage_policy: drop_newer`)([Dead letter queues](https://www.elastic.co/docs/reference/logstash/dead-letter-queues)). 다시 넣는 절차는 [05](../05-count-reconciliation/#logstash-dlq를-다시-넣기)에 있습니다.

## 복구 후에도 failure store에 60건이 남은 이유

로컬 9.6.0에서 300건 중 pipeline 실패 30건과 mapping 실패 30건을 만들었습니다. 두 차례 모두 수정 후 reindex의 `created ÷ total`은 60/60, 충돌과 실패는 0건, 데이터 스트림은 최종 300건이었습니다. 원문을 `labels.response_raw`에 둔 30건과 `user.name`이 있는 270건도 확인했습니다.

[`exists` 쿼리](https://www.elastic.co/docs/reference/query-languages/query-dsl/query-dsl-exists-query)로 `user.name`을 찾은 비율은 270/300(90%)입니다. [입력 생성 코드](https://github.com/Munsik/engineering-notes/blob/ac83bfa770d747e9d510d3cc81a7216d834e983d/labs/ingest/failure-remediation/run.py)를 보면 `broken line 7` 같은 메시지 30건에는 처음부터 사용자명이 없었습니다. `ignore_failure`로 이 줄을 저장할 수는 있어도 같은 원문을 다시 파싱해서 사용자명을 알아낼 수는 없습니다.

사용자명이 필수라면 집계 승인을 보류하세요. 원문에 이름이 있으면 추출 규칙을 고쳐 해당 ID에서 기대한 이름이 검색되는지 확인합니다. 원문에도 없으면 송신 측에서 보완한 기록을 받거나 집계에서 제외한 건수를 보고합니다. 두 회차의 집계값만으로는 각 ID의 이름이 맞았는지, 재실행 때 중복이 없을지 알 수 없습니다.

두 회차 모두 과거 실패 기록 60건이 남았습니다. 복구 후 새로 생긴 오류를 셀 때는 rollover 전후의 인덱스와 실패 시각을 구분하세요.

[일반 인덱스에 합성 로그 네 건을 보낸 별도 시험](https://github.com/Munsik/engineering-notes/tree/7d1aadec8d643ef0941cca76a15b4ff3a19f7264/labs/editorial-103/partial-results)에서도 요청 상태만 보면 실패를 놓칩니다. Elasticsearch 9.6.0 Trial에서 두 번 모두 [Bulk 요청](https://www.elastic.co/docs/api/elasticsearch/operation/operation-bulk)은 HTTP 200이었지만 항목별 상태는 201, 400, 201, 201이었습니다. 정수 필드에 `pending`을 보낸 ID가 1인 항목만 정수로 고쳐 다시 넣고 네 ID와 값을 확인했습니다. 이 시험에서는 failure store를 쓰지 않았습니다.

[환경과 재현 방법](https://github.com/Munsik/engineering-notes/tree/main/labs/replay) · [failure1.json](https://github.com/Munsik/engineering-notes/blob/main/labs/replay/results/failure1.json) · [failure2.json](https://github.com/Munsik/engineering-notes/blob/main/labs/replay/results/failure2.json)

## 판단 기준

숫자 필드에 pipeline이 `pending`을 넣자 문서 전체가 거절됐습니다. 반면 필드 한도를 넘긴 값을 무시하도록 한 별도 시험에서는 원문만 남고 그 필드로는 검색되지 않았습니다. 두 증상은 재처리 대상이 다릅니다. [로컬 9.6.0에서 두 번 확인한 결과](https://github.com/Munsik/engineering-notes/tree/13c63002f80f364fa4bc7b86290696b5eff3948b/labs/editorial-103)

<aside id="key-takeaway" aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">핵심 판단</p>

**필수 값으로 문서를 찾지 못하면 적재 완료 판정을 보류하세요.**

수집 담당자는 같은 문서 ID로 원문, 변환 결과, 저장된 값을 대조하세요. 배열에서 짧은 값만 색인돼도 필드는 있는 것으로 보입니다. 처음 값이 빠진 단계를 고치고 같은 입력을 다시 보낸 뒤, 빠졌던 값으로 해당 ID를 찾을 수 있을 때 검사를 통과시킵니다.

</aside>

| 상황 | 권장 |
| --- | --- |
| integration이 있는 소스 | integration 그대로, 보완은 `@custom` |
| integration이 없고 변환이 단순 | ingest pipeline(dissect 우선, 필요할 때만 grok) |
| 외부 조회 enrich, 여러 출력 | Logstash |
| 실패 문서를 보존해야 함 | `on_failure`에서 남긴 표시는 대상 스트림에서 조회합니다. 미처리 예외와 매핑 오류는 활성화한 failure store에서, Logstash의 문서별 400·404는 활성화한 DLQ에서 확인합니다. 409·429는 쓰기 응답을 따로 확인하세요. |

## 참고 문서

- [Ingest pipelines](https://www.elastic.co/docs/manage-data/ingest/transform-enrich/ingest-pipelines)
- [Elastic Agent data streams: @custom pipelines](https://www.elastic.co/docs/reference/fleet/data-streams)
- [Failure store](https://www.elastic.co/docs/manage-data/data-store/data-streams/failure-store)
- [Manage data quality with Streams](https://www.elastic.co/docs/solutions/observability/streams/manage-data-quality)
- [Data set quality](https://www.elastic.co/docs/solutions/observability/data-set-quality-monitoring)
- [Logstash dead letter queues](https://www.elastic.co/docs/reference/logstash/dead-letter-queues)
- [Using Logstash with Elastic integrations](https://www.elastic.co/docs/reference/logstash/using-logstash-with-elastic-integrations)
