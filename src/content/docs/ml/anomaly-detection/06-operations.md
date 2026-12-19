---
title: "Elasticsearch ML job과 datafeed 상태 점검 체크리스트"
description: "이상 탐지 알림과 별도로 job health를 감시합니다. 결과가 없을 때는 datafeed 상태, 누락된 데이터와 모델 메모리 한도를 먼저 확인합니다."
related:
  - detection/01-trustworthy-alerting
  - ml/anomaly-detection/03-memory-and-scale
  - ml/anomaly-detection/10-operating-loop
sidebar:
  label: 06. 운영 체크리스트
  order: 6
---

어제부터 이상 점수가 한 건도 없습니다. 서비스가 안정된 걸까요? 마지막으로 처리한 분석 구간과 원본의 최신 시각을 맞춰 보면 데이터 공급이 멈춘 경우부터 가려낼 수 있습니다.

:::note[기준]
Elasticsearch, Kibana 9.x 기준입니다. 공식 문서는 2026년 11월에 다시 확인했습니다. 기능마다 GA 버전이 다른 경우는 본문에 따로 적었습니다. 9.6에 들어간 기능은 9.6.0(2026년 12월 출시) 공식 문서 기준으로 적었습니다. 9.6에서 바뀐 rule의 결과 평가 방식과 Alert delay는 2026년 12월 14일 Elastic Cloud Hosted 9.6.0에서 직접 재 봤습니다. 요청은 [`labs/anomaly-detection/alert-ingested/`](https://github.com/Munsik/engineering-notes/tree/main/labs/anomaly-detection/alert-ingested)에 있습니다.
- 로컬 Elasticsearch 9.6.0 환경에서 동일한 급증 입력에 대한 예약 룰의 반응도 두 차례 확인했습니다.

이상 탐지 작업은 [자체 구축](https://www.elastic.co/subscriptions)과 [Elastic Cloud Hosted](https://www.elastic.co/subscriptions/cloud) 구독표의 Platinum과 Enterprise에 표시됩니다. ML 경보 유형에도 같은 두 등급이 표시됩니다. 실제 통지에 쓸 커넥터는 별도로 확인하세요. (2026-12-19)
:::

[핵심 판단](#key-takeaway)

## Alert를 켜기 전에 검증하기

job을 만들자마자 alert를 걸면, 학습 초반의 결과와 아직 정리하지 않은 noise가 그대로 알림이 됩니다. 알림을 몇 번 무시하기 시작하면 나중에 진짜 이상이 와도 묻힙니다.
그래서 alert를 켜기 전에 "이 job이 쓸 만한가"를 먼저 확인합니다.
아래 순서는 제가 쓰는 방법입니다. 각 단계에서 쓰는 기능은 모두 공식 기능입니다.

### 1. 성공 기준을 먼저 적기

job을 돌리기 전에 아래 세 가지를 적어 둡니다. 결과를 보고 나서 기준을 정하면, 나온 결과에 기준을 맞추게 됩니다.

| 기준 | 적을 내용 |
| --- | --- |
| 꼭 잡아야 할 사건 | 과거 장애나 보안 사건 중 이 job이 잡았어야 하는 것. 날짜와 구간까지 |
| 받을 수 있는 알림 양 | 받는 팀이 하루나 일주일에 실제로 확인할 수 있는 건수 |
| 얼마나 빨리 알아야 하는지 | bucket span보다 빨리 알 수는 없습니다([02](../02-bucket-span-and-data/#bucket-span)). 이 기준이 bucket span보다 짧다면 설계부터 다시 봅니다. |

### 2. 과거 데이터로 돌려 보기

datafeed를 시작할 때 `start`를 과거 시점으로 주면, 그 시점부터 데이터를 순서대로 학습하면서 결과를 만듭니다. `end`를 주면 그 시점까지만 분석하고, datafeed와 job이 자동으로 멈추고 닫힙니다.
`start`는 사건 구간보다 충분히 앞에 둡니다. 주기성이 있는 데이터라면 사건 전에 3주 이상 학습할 기간이 있어야 합니다([02](../02-bucket-span-and-data/#학습에-필요한-데이터-양)).

```json
POST _ml/anomaly_detectors/<job_id>/_open

POST _ml/datafeeds/datafeed-<job_id>/_start
{ "start": "2026-08-01T00:00:00+09:00", "end": "2026-11-01T00:00:00+09:00" }
```

학습 초반 구간의 결과는 평가에서 뺍니다. 그리고 과거 데이터로 돌린 결과는 실시간 결과와 완전히 같지는 않습니다. 실시간에서는 늦게 들어오는 데이터([02](../02-bucket-span-and-data/#늦게-들어오는-데이터))와 확정 전 결과(interim)가 더해지기 때문입니다.

### 3. 알려진 사건과 맞춰 보기

Single Metric Viewer에서 사건 구간을 드래그해 설명을 달면 user annotation으로 남습니다. 이 annotation은 Anomaly Explorer의 timeline 아래에도 나와서, 사건과 이상을 나란히 볼 수 있습니다.

사건마다 확인할 것은 네 가지입니다.

- 사건 구간에 이상이 나왔는가
- score는 얼마였는가. renormalization 때문에 지금 score는 내려가 있을 수 있으니 처음 매겨진 score를 봅니다([04](../04-reading-results/#renormalization)).
- 사건보다 먼저 나왔는가, 늦게 나왔는가
- 실제 원인 entity가 influencer 상위에 있었는가

```json
GET .ml-anomalies-*/_search
{
  "size": 20,
  "sort": [{ "initial_record_score": "desc" }],
  "_source": ["timestamp", "detector_index", "partition_field_value", "by_field_value",
              "over_field_value", "actual", "typical", "initial_record_score", "record_score"],
  "query": {
    "bool": {
      "filter": [
        { "term": { "job_id": "<job_id>" } },
        { "term": { "result_type": "record" } },
        { "range": { "timestamp": { "gte": "2026-10-12T21:00:00+09:00", "lt": "2026-10-13T03:00:00+09:00" } } }
      ]
    }
  }
}
```

### 4. 알림 양 세기

alert rule을 만드는 화면에서 Test를 누르면, 고른 기간 동안 alert가 몇 건 났을지 미리 볼 수 있습니다. 기간별 분포를 보고 싶다면 결과 index를 직접 집계합니다.
아래는 Bucket result type, 기본 임계값 75를 기준으로 주별 건수를 세는 예입니다. Record나 Influencer로 alert를 만들 거라면 `result_type`과 score field를 그에 맞게 바꿉니다.

```json
GET .ml-anomalies-*/_search
{
  "size": 0,
  "query": {
    "bool": {
      "filter": [
        { "term": { "job_id": "<job_id>" } },
        { "term": { "result_type": "bucket" } },
        { "term": { "is_interim": false } },
        { "range": { "initial_anomaly_score": { "gte": 75 } } },
        { "range": { "timestamp": { "gte": "2026-08-22T00:00:00+09:00" } } }
      ]
    }
  },
  "aggs": {
    "per_week": { "date_histogram": { "field": "timestamp", "calendar_interval": "week", "time_zone": "Asia/Seoul" } }
  }
}
```

이 건수는 rule 조건이 그대로 걸렸을 때의 상한에 가깝습니다. 실제 alert 수는 Alert delay, Flapping Detection, check interval 설정에 따라 줄어듭니다.

### 5. 판단하고 고치기

| 결과 | 먼저 볼 것 |
| --- | --- |
| 사건을 못 잡았다 | function 방향과 split이 맞는지, 사건이 bucket span보다 짧지 않았는지([01](../01-job-design/#판단-기준), [02](../02-bucket-span-and-data/#bucket-span)). [실습](../08-hands-on-lab/)의 `low_request_rate`처럼, 줄어드는 쪽만 보는 `low_count`는 요청이 크게 튄 구간을 표시하지 않습니다. |
| 사건은 잡았지만 알림이 너무 많다 | noise 원인부터 나누고([05](../05-noise-and-exceptions/#noise-유형별-대응)), 그다음에 severity와 Alert delay를 조정 |
| 사건은 잡았지만 score가 낮다 | 같은 시각 다른 job에도 이상이 있었는지 overall buckets로 확인. 여러 job이 함께 낮게 튀는 패턴이라면 job 하나의 임계값보다 묶어서 보는 쪽이 맞습니다([묶어 보기](#job을-나눴을-때-묶어-보기)). |
| 학습 초반에만 오탐이 몰린다 | 정상입니다. 평가 기간을 학습 기간 이후로 옮깁니다. |

detector 구성이나 bucket span을 바꿔야 한다면 job을 clone해서 새로 만들고, 같은 기간으로 다시 돌려 앞의 결과와 비교합니다. 기존 job을 계속 쓸 거라면 [모델 복구와 재실행](../05-noise-and-exceptions/#모델-복구와-재실행)의 reset으로 처음부터 다시 돌릴 수 있습니다.

검증이 끝나면 datafeed를 실시간(`end` 없이)으로 다시 시작하고, 아래 alert rule을 겁니다.

## Alert 설계

Kibana의 Stack Management → Rules에서 **Anomaly detection** rule과 **Anomaly detection jobs health** rule을 같이 만드세요.
alert를 받은 뒤 조사와 판단까지 Workflow로 이어 가는 구성은 [09장 Alert에서 Workflow로](../09-manufacturing-aiops/#alert에서-workflow로-ai-분석과-사람의-판단)에 있습니다.
alert rule 하나만 있으면 datafeed가 멈추거나 메모리 한도에 걸려도, 결과가 안 나오니 "이상 없음"처럼 조용해 보입니다.

### Anomaly detection rule

| 항목 | 권장 |
| --- | --- |
| Result type | 전체 요약 alert는 Bucket. 원인까지 담고 싶다면 Record나 Influencer를 씁니다. |
| Anomaly filter(KQL) | Record와 Influencer에서 특정 partition 값이나 `actual` / `typical` 조건으로 범위를 좁힙니다. 예: `partition_field_value: "404"`. Elastic Stack 9.3부터 GA입니다. |
| Severity | 기본 75. 학습이 끝난 뒤 alert 건수를 보면서 조정합니다. |
| Check interval | job의 bucket span과 같게 둡니다. Alert delay를 쓴다면 꼭 맞춥니다([아래](#96에서-바뀐-결과-평가-방식)). |
| Lookback interval | 기본값은 bucket span과 datafeed query delay로 계산됩니다. 기본값보다 줄이면 이상을 놓칠 수 있습니다. |
| Alert delay | rule 실행이 N번 이어서 이상을 찾아야 alert를 보냅니다. 한 번 튀고 마는 spike를 거르는 데 씁니다. 9.6부터는 check interval이 bucket span보다 짧으면 동작하지 않을 수 있습니다. |
| Flapping Detection | 상태가 자주 바뀌는 alert를 줄여 줍니다. |
| Include interim results | 빨리 알아야 한다면 켭니다. datafeed `frequency`가 bucket span보다 짧으면 마지막 bucket의 interim 결과가 먼저 나오고, 나중에 확정 결과로 바뀝니다. 확정된 결과로만 alert를 받고 싶다면 끄세요. |
| 메시지 변수 | `context.topInfluencers`, `context.topRecords`, `context.anomalyExplorerUrl`을 넣어 두면 받는 사람이 바로 조사를 시작할 수 있습니다. |

![Create rule 화면. job으로 lab-weblogs-advanced를 고르고 Result type은 Record, Severity 75, Anomaly filter 입력란과 Include interim results 토글이 보입니다. 위쪽에 datafeed가 시작되지 않았다는 경고가 떠 있습니다.](../../../../assets/ml-ad/alert-rule.jpg)

위 화면 맨 위에 "The datafeed is not started"라는 경고가 보입니다. rule을 만들 때 대상 job의 datafeed가 멈춰 있으면 Kibana가 이렇게 알려 줍니다. 실습처럼 과거 데이터만 분석하고 멈춘 job이라면 무시해도 되지만, 실시간 job에서 이 경고가 보인다면 rule보다 datafeed부터 살펴보세요.

rule을 저장하기 전에 Test 버튼을 누르면, 고른 기간 동안 alert가 몇 건 났을지 미리 볼 수 있습니다.

### 9.6에서 바뀐 결과 평가 방식

Elastic Stack 9.6부터 rule은 결과에 `event.ingested`(결과가 기록된 시각)가 있으면, 지난 실행 뒤에 새로 기록된 결과만 평가합니다.
rule의 첫 실행과 `event.ingested`가 없는 예전 결과에는 lookback interval이 쓰입니다. Kibana 소스 코드(`buildAnomalyAlertTimeFilter`) 기준입니다.
Elastic Cloud Hosted 9.6.0에서 bucket span 5분 job에 Bucket rule을 붙여 확인했습니다. lookback은 6시간, check interval은 1분, severity는 50입니다. 이 lab에서는 9.6으로 올리기 전(2026년 11월)에 기록된 bucket 결과에도 `event.ingested`가 있었습니다.

- 첫 실행은 lookback으로 3시간 넘게 지난 bucket(score 53.1)을 잡아 alert를 열었습니다. 1분 뒤 다음 실행에서 alert는 recovered 됐고, 그 bucket은 6시간 lookback 안에 있었지만 다시 잡히지 않았습니다.
- 새 spike bucket(score 56.2)은 결과가 기록되고 13초 뒤 실행에서 alert가 열렸고, 1분 뒤 다음 실행에서 recovered 됐습니다. 이상 bucket이 하나면 alert는 실행 한 번 동안만 active입니다.
- renormalization으로 지난 bucket score가 53.1에서 35.7로 바뀌었지만 `event.ingested`는 처음 기록된 시각 그대로였습니다. 바뀐 score로 alert가 다시 나지 않았습니다.
- 첫 몇 분 동안 실패만 하던 rule도 처음 성공한 실행에서 lookback을 썼습니다. 실패한 실행은 지난 실행으로 치지 않습니다(Kibana alerting `get_state.ts`).

alert가 금방 recovered 되므로, recovered 알림을 "문제가 풀렸다"로 읽지 않게 받는 팀에 미리 알려 둡니다.

Alert delay는 이 방식과 같이 볼 때 조심해야 합니다. Alert delay는 이상을 찾은 rule 실행이 몇 번 이어졌는지 셉니다.
실행마다 새 결과만 보므로, check interval이 bucket span보다 짧으면 이상 bucket이 이어져도 그 사이 실행은 아무것도 찾지 못하고 횟수가 처음부터 다시 시작됩니다.
같은 job에 severity 25, Alert delay 2인 rule을 check interval만 바꿔 두 개 걸었습니다. 이어진 두 bucket이 score 56.2와 35.7로 둘 다 조건을 넘었습니다.

| Check interval | 이상을 찾은 실행 | 그 사이 실행 | 결과 |
| --- | --- | --- | --- |
| 1분 | 12:25:55, 12:30:56 | 4번, 모두 새 결과 없음 | alert 없음 |
| 5분 | 12:25:42, 12:30:44 | 없음 | 12:30:44에 alert, 12:35:43에 recovered |

1분 rule이 alert를 연 것은 만든 직후 한 번뿐입니다. lookback을 쓴 첫 실행과 바로 다음 실행이 각각 이상 bucket을 찾은 경우로 봅니다.
그래서 Alert delay를 쓰는 rule은 check interval을 bucket span과 같게 둡니다. 실행 시각과 결과가 기록되는 시각이 어긋나면 한 실행이 결과를 둘 보거나 하나도 못 볼 수 있다고 봅니다. 이번 실측에서는 5분 rule의 실행마다 bucket 결과가 하나씩 들어왔습니다.

ES API로 job을 만든 직후에 rule을 걸면, Kibana의 ML saved object가 아직 없어 매 실행이 `No known job with id` 에러로 실패했습니다.
Kibana는 1시간마다 ML saved object를 동기화합니다(소스 `sync_task.ts`). 실측에서는 빠진 saved object만 만드는 internal API를 부른 뒤 다음 실행부터 성공했습니다. rule을 걸기 전에 Machine Learning 화면에서 job이 보이는지 먼저 확인합니다.

### Anomaly detection jobs health rule

| 점검 | 알려 주는 상황 |
| --- | --- |
| Datafeed is not started | job은 열려 있는데 datafeed가 시작되지 않았을 때 |
| Model memory limit reached | 메모리 상태가 `soft_limit`(한도의 60% 초과)나 `hard_limit`(한도 초과)이 됐을 때 |
| Data delay has occurred | 빠진 문서 수가 정해 둔 임계값을 넘었을 때 |
| Errors in job messages | job 메시지에 에러가 찍혔을 때. rule을 만든 뒤에 생긴 에러만 봅니다. |

대상은 job group이나 `*`로 지정할 수 있습니다. group으로 지정하면 나중에 그 group에 들어온 job도 자동으로 포함됩니다.

## Job을 나눴을 때 묶어 보기

job을 여러 개로 나눴더라도 overall buckets API로 묶어 볼 수 있습니다.
job ID 목록이나 job group을 주면, 시간 구간마다 job별 최고 bucket score 중 상위 `top_n`개를 평균 내서 `overall_score`로 돌려줍니다.

`top_n`을 1로 두면 job 하나만 크게 튀어도 score가 높게 나옵니다. job 수와 같게 두면 모든 job이 동시에 이상할 때만 높게 나옵니다.
[실습](../08-hands-on-lab/#lab-3-결과-조회와-비교)에서 샘플 job 3개로 해 보면, `overall_score` 50 이상인 구간이 `top_n` 1일 때 3개, 2일 때 2개, 3일 때 1개로 줄어듭니다.

```json
GET _ml/anomaly_detectors/web-jobs/results/overall_buckets
{ "top_n": 2, "overall_score": 50, "exclude_interim": true }
```

job에는 `groups`를 붙여 두세요. calendar 연결, health rule 대상, overall buckets 조회를 group 단위로 할 수 있습니다.

job과 detector의 `description`에는 무엇을 왜 보는지 자세히 적어 두세요. Elastic도 제공 job에 description, groups, `custom_settings`(누가 만들었는지, 설정 개정 번호)를 꼭 넣어 둡니다.

## Datafeed 운영

| 설정 | 내용 |
| --- | --- |
| `query_delay` | 기본 60~120초 사이 임의 값. 같은 node의 job들이 한꺼번에 조회하지 않게 흩어 놓은 것입니다. ingest 지연이 길면 늘립니다. |
| `frequency` | 실시간으로 조회하는 주기. 기본은 bucket span(짧을 때)이나 그 일부입니다. aggregation을 쓰면 interval로 나누어떨어져야 합니다. |
| `delayed_data_check_config` | 늦게 들어온 데이터 검사. 기본 `check_window`는 2시간과 bucket span 8배 중 큰 값입니다. |
| `max_empty_searches` | 데이터를 한 번도 못 본 실시간 datafeed를 빈 조회 N번 뒤 자동으로 멈추고 job도 닫습니다. 기본값은 없어서, 지정하지 않으면 계속 돕니다. Elastic Security 제공 job은 10입니다. |
| `chunking_config` | 긴 기간을 나눠서 조회합니다. 기본은 `auto`입니다. aggregation을 쓰는 datafeed의 검색 속도를 조정해야 할 때 `manual`로 두고 `time_span`을 바꿔 가며 시험합니다. Elastic APM 제공 job은 aggregation datafeed에 `off`를 씁니다. |
| `runtime_mappings` | datafeed 안에서만 쓰는 계산 field. influencer용 field를 만들 때 편합니다. |
| 권한 | datafeed는 만들거나 마지막으로 고친 사용자의 role을 저장해 두고 그 role의 권한으로 조회합니다. 저장된 role 자체의 권한이 바뀌면 바뀐 권한으로 돌지만, 그 사용자에게 다른 role을 붙이거나 떼는 건 반영되지 않습니다. 저장된 role을 갱신하려면 update datafeed API에 빈 JSON(`{}`)을 보냅니다. API key로 만들었다면 그 key의 권한을 따릅니다. |

## 설정을 바꾸는 순서

메모리 한도나 datafeed 설정을 바꿀 때는 아래 순서를 따르는 게 안전합니다. 열린 job에는 바로 적용되지 않거나 거부되는 설정이 있기 때문입니다. custom rule, filter list, calendar event는 예외입니다. 열린 job에 바로 반영되므로 job을 닫지 않아도 됩니다([05](../05-noise-and-exceptions/#custom-rule), [10](../10-operating-loop/#변경-반영-시점)).

```json
POST _ml/datafeeds/datafeed-<job_id>/_stop
POST _ml/anomaly_detectors/<job_id>/_close

POST _ml/anomaly_detectors/<job_id>/_update
{ "analysis_limits": { "model_memory_limit": "2gb" } }

POST _ml/datafeeds/datafeed-<job_id>/_preview   // 바꾼 datafeed가 원하는 데이터를 읽는지 먼저 확인

POST _ml/anomaly_detectors/<job_id>/_open
POST _ml/datafeeds/datafeed-<job_id>/_start
```

## 장애와 복구

메모리부터 보세요. `memory_status`가 `hard_limit`이면 그 뒤에 보이는 증상(datafeed 정지, 데이터 누락 경고)은 대부분 그 결과입니다. 한도를 올리거나 cardinality를 줄인 다음에 `query_delay` 같은 설정을 봅니다. 자세한 건 [메모리와 규모](../03-memory-and-scale/#메모리-상태-읽기)에 있습니다.

job이 failed 상태가 되면 datafeed를 force 옵션으로 멈추고, job도 force close한 뒤 다시 시작합니다.
다시 시작하자마자 또 실패한다면 일시적인 문제가 아닙니다. job stats에서 job이 올라간 node를 확인하고, 그 node 로그에서 job ID가 들어간 예외를 찾아보세요. job 메시지는 `.ml-notifications-*` index에서도 볼 수 있습니다.

모델이 망가졌다면 snapshot을 되돌리거나(revert) job을 reset합니다. [모델 복구와 재실행](../05-noise-and-exceptions/#모델-복구와-재실행)을 참고하세요.

운영 중에도 탐지 품질은 [Alert를 켜기 전에 검증하기](#alert를-켜기-전에-검증하기)와 같은 방식으로 다시 점검합니다. 새로 생긴 장애를 사건 목록에 더해 가면 됩니다.

## 알아 둘 제약사항

| 구분 | 내용 |
| --- | --- |
| split field 이름 | `by`, `count`, `over`라는 이름의 field는 `by_field_name`이나 `over_field_name`에 쓸 수 없습니다. |
| 배열 field | 분석할 때 쉼표로 이은 문자열 하나로 바뀝니다. 정렬과 중복 제거는 aggregatable field에만 적용되고, `_source`에서 읽는 non-aggregatable 배열은 그대로 이어 붙입니다. 큰 배열은 자원을 많이 쓰니 datafeed query로 걸러 내세요. |
| 시간 field | runtime field면 성능이 크게 떨어집니다. 색인된 field를 쓰세요. |
| forecast | job당 동시에 3개까지. population 전용 job은 에러가 납니다. `lat_long`, `rare`, `freq_rare`, `time_of_day`, `time_of_week`도 forecast를 만들 수 없습니다. population detector가 섞인 job은 [01장](../01-job-design/#판단-기준) 참고. |
| Kibana 차트 | `freq_rare`, `time_of_day`, `time_of_week`는 Single Metric Viewer와 Anomaly Explorer에 차트가 안 나와서 목록과 표로 봅니다. `lat_long`은 차트 대신 Anomaly Explorer에 지도가 나옵니다. `info_content` 계열과 `varp` 계열은 model plot을 켜야 차트가 나옵니다. |
| frozen tier, rollup | frozen tier 데이터로는 Kibana wizard에서 job을 만들 수 없어 API를 써야 합니다. rollup index와 rollup index를 포함한 data view는 Kibana의 job과 datafeed에 쓸 수 없습니다. |
| categorization | 기본 tokenizer(`ml_standard`)와 사전은 영어 로그를 기준으로 만들어졌습니다. 한국어 로그라면 `categorization_analyzer`를 따로 정의하고 결과를 확인해 보세요. |
| `multivariate_by_fields` | API 문서에 내부용으로 적혀 있어 쓰지 않습니다. |

## 도입 단계별 확인 항목

| 단계 | 확인할 것 |
| --- | --- |
| 1. 데이터 | 시간 field가 색인돼 있는지, ingest 지연 분포, split field cardinality, 학습에 쓸 기간, datafeed에서 뺄 데이터 |
| 2. Job 설계 | job과 detector를 나누는 기준([01](../01-job-design/#판단-기준)), function과 split, bucket span, influencer, estimate API로 메모리 가늠 |
| 3. 학습 | 최소 데이터 양, 주기성이 있으면 3주 이상, 학습 중에는 alert 끄기 |
| 4. 결과 검토 | [과거 데이터로 검증](#alert를-켜기-전에-검증하기): 알려진 사건과 대조, 임계값을 넘는 이상 건수, 최대 메모리 사용량, noise 유형 분류 |
| 5. 튜닝 | datafeed query, filter list, custom rule, calendar, 방향을 정한 function, `exclude_frequent` 적용 후 다시 평가. detector를 바꿔야 하면 clone |
| 6. Alert | severity, Alert delay, check interval, job health rule을 함께 설정 |
| 7. 운영 | 메모리 상태 점검, 결과와 snapshot retention, 이벤트와 DST calendar 갱신, 설정 변경 이력 관리 |

:::note
Elastic Agent Builder와 대화하면서 anomaly detection job을 만드는 기능이 있습니다. Elastic Cloud Serverless와 Elastic Stack 9.6 모두 experimental입니다. 공식 문서 설명으로는 agent가 데이터를 살펴보고, 과거 데이터로 설정을 시험해 본 뒤, 사용자가 결과를 승인하면 실시간 job을 만듭니다.
:::

<span id="한-번의-급증이-연속-조건을-통과할까"></span>

## 한 번의 급증과 연속 조건

로컬 9.6.0에서 같은 24시간 입력 1,440건으로 새 job 두 개를 돌렸습니다. 5분 버킷, high_mean, 15분간 900ms 급증입니다. 시작 전에 1분 간격, 6시간 조회, 확정 bucket 점수 25 이상의 룰을 등록하고 필요한 연속 횟수만 1과 2로 바꿨습니다.

두 job 모두 기준을 넘긴 버킷은 3개, 최고 점수는 53.99였습니다. 첫 `event.ingested`에서 `new-instance`까지 한 번 조건은 41.23 / 47.26초, 두 번 조건은 관측 중 두 회차 모두 신규 경보가 없었습니다. 여러 버킷이 한 번에 들어오면 연속 평가 두 번을 보장하지 않습니다. 첫 통지가 중요하면 지연 조건을 낮추고 실행 이력을 확인하세요. 과거 데이터를 일괄 분석했으므로 원래 사건부터의 실시간 지연은 알 수 없습니다.

[환경과 재현 방법](https://github.com/Munsik/engineering-notes/tree/main/labs/replay) · [spike.json](https://github.com/Munsik/engineering-notes/blob/main/labs/replay/results/spike.json) · [timing.json](https://github.com/Munsik/engineering-notes/blob/main/labs/replay/results/timing.json)

## 판단 기준 요약

<aside id="key-takeaway" aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">핵심 판단</p>

**이상 점수가 없을 때는 job이 해당 구간을 처리했는지 먼저 확인하세요.**

Datafeed가 멈춰도 조용한 구간처럼 보일 수 있습니다. 마지막 처리 시각과 입력 공백, 메모리 상태를 확인하기 전에는 정상 판정을 보류하세요.

</aside>

| 결정 | 기준 |
| --- | --- |
| alert 켜기 전 | 성공 기준을 먼저 적고, 과거 데이터로 돌려 알려진 사건과 맞춰 보고, 알림 양을 셈 |
| alert rule | Anomaly detection rule과 jobs health rule을 함께 |
| job을 나눴을 때 | overall buckets API와 `top_n`으로 묶어 봄. job에는 `groups` |
| 설정 변경 순서 | 메모리 한도와 datafeed는 datafeed를 멈추고 job을 닫은 뒤 바꾸고, `_preview`로 확인한 다음 다시 엶. custom rule, filter list, calendar event는 열린 채로 바꿈 |
| 장애 | `memory_status`부터. failed면 force stop, force close 뒤 재시작, 반복되면 node 로그 |
| 모델이 망가졌을 때 | snapshot revert나 reset |
| 운영 중 품질 | 같은 검증 방법으로 새 장애를 사건 목록에 더해 다시 점검 |

## 참고 문서

- [Generating alerts for anomaly detection jobs](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-configuring-alerts)
- [Get overall bucket results (API)](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-get-overall-buckets)
- [Create an anomaly detection job (API)](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-put-job)
- [Predict future behavior of a time series (forecast API)](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-forecast)
- [Troubleshooting and FAQ](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-ad-troubleshooting)
- [Anomaly detection limitations](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-limitations)
