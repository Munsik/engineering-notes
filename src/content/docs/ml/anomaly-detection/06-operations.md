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

어제부터 새 경보가 없습니다. 야간 당직자는 교대 전에 원본 수집이 끊겼는지, 이상 점수가 나왔는데도 알림이 없었는지 가려야 합니다. 어느 기록을 먼저 볼까요?

:::note[기준]
Elasticsearch와 Kibana 9.x의 실시간 job을 다룹니다. 2026년 12월 22일 공식 문서와 [자체 구축](https://www.elastic.co/subscriptions) 및 [Elastic Cloud Hosted](https://www.elastic.co/subscriptions/cloud) 구독표를 확인했습니다. ML 이상 탐지 기반 경보는 Platinum과 Enterprise 등급에서 제공합니다. 통지에 쓸 커넥터의 조건도 따로 확인하세요.

규칙 실행 사례는 [Elastic Cloud Hosted 9.6.0 실습](https://github.com/Munsik/engineering-notes/tree/cf2ffcc63b89d813a6712932a6f779096b3069e9/labs/anomaly-detection/alert-ingested)과 로컬 9.6.0 합성 데이터 재생 기록에서 가져왔습니다.
:::

[핵심 판단](#key-takeaway)

## 새 경보가 없을 때 확인할 기록

인계할 구간을 시간대와 함께 적고 아래 요청에 실제 ID를 넣으세요. 5분 단위라면 최근 확정 버킷 12개의 시작 시각을 확인하세요. 예를 들어 09:00부터 10:00 직전까지 분석을 마쳤어야 하는데 08:55부터 09:50까지 12개가 이어져 있다면, 09:55 버킷은 아직 확인하지 못한 상태입니다. 오래된 사건은 해당 구간을 지정해 조회하세요.

```json
GET _ml/anomaly_detectors/<job_id>/_stats
GET _ml/datafeeds/<datafeed_id>/_stats
GET _ml/anomaly_detectors/<job_id>/results/buckets?exclude_interim=true&sort=timestamp&desc=true&size=12
```

[5분 버킷을 직접 비교한 시험](https://github.com/Munsik/engineering-notes/tree/9faa1b9253be9eaff6c6753a564e6001c6c63fe6/labs/editorial-103/restart-and-tools)에서는 00:00부터 01:00 직전까지 매 구간 한 건씩을 기대했습니다(UTC). 최신 확정 12개의 시작 시각은 00:05부터 01:00까지였습니다. 위 요청에 `&start=1704067200000&end=1704070800000`을 붙여 2024년 1월 1일의 해당 시간만 조회했습니다. 두 작업 모두 합계는 12건이었지만, 한 건의 시각을 옮긴 작업은 00:15에 0건, 00:20에 2건이었습니다. 자체 구축 Elasticsearch 9.6.0 Trial에서 합성 입력을 작업에 직접 보낸 두 회차 모두 같았습니다. datafeed를 통한 수집 여부는 별도로 확인하세요.

1. [job 통계](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-get-job-stats)의 `state`와 [datafeed 통계](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-get-datafeed-stats)의 `state`를 봅니다. 실시간 분석이 예정된 시간에 datafeed가 `stopped`라면 중단 사유부터 확인합니다. 반면 과거 분석이 지정한 `end`에 도달했다면 정지는 예상한 결과입니다.
2. 원본에서 datafeed와 같은 필터와 시간 필드로 해당 구간의 건수와 최신 시각을 구합니다. job의 `data_counts.latest_record_timestamp`와 [확정 버킷](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-get-buckets)의 시작 시각, `event_count`를 대조하세요. 최신 시각 하나로 중간 공백까지 배제할 수 없습니다. 집계 입력이면 원본 문서와 분석 레코드의 단위부터 맞춥니다.
3. `query_delay`와 조회 주기를 감안해도 예상한 입력이 비거나 `model_size_stats.memory_status`가 `hard_limit`이면 정상 판정을 보류합니다. 입력과 확정 결과가 이어지고 점수가 기준을 넘었다면 같은 시각의 규칙 실행 성공 여부와 연속 일치 횟수를 확인하세요.
4. 새 경보가 열렸다면 커넥터 실행과 수신처 기록을 확인합니다. 인계 기록에는 구간, job ID, 마지막 확정 버킷, 점수와 임계값, 규칙 실행 시각, 경보 생성과 수신 여부를 따로 적고 증거가 없는 항목은 미확인으로 남깁니다.

[5분 구간을 나눈 검색 시험](https://github.com/Munsik/engineering-notes/tree/cf2ffcc63b89d813a6712932a6f779096b3069e9/labs/editorial-103/arrival-and-delivery)에서 합성 문서 B는 첫 구간이 끝나기 1ms 전에 발생했고 다음 구간이 시작할 때 도착했습니다. 각 구간의 시작은 포함하고 끝은 제외했습니다. 발생 시각으로 나누면 A·B와 C, 도착 시각으로 나누면 A와 B·C였습니다. 자체 관리형 Elasticsearch 9.6.0 Basic에서 두 번 모두 같았습니다. 첫 구간의 한 건 차이를 유실로 판단하기 전에 같은 ID를 다음 구간에서 찾아보세요. 이 시험에서는 datafeed를 실행하지 않았습니다.

## Alert를 켜기 전에 검증하기

과거 장애를 놓치지 않으면서 당직자가 감당할 수 있는 알림 양을 정하려면, 학습 초기와 그 이후를 나눠 같은 기준으로 비교하세요.

### 1. 성공 기준을 먼저 적기

job을 돌리기 전에 아래 세 가지를 적어 둡니다. 결과를 보고 나서 기준을 정하면, 나온 결과에 기준을 맞추게 됩니다.

| 기준 | 적을 내용 |
| --- | --- |
| 꼭 잡아야 할 사건 | 과거 장애나 보안 사건 중 이 job이 잡았어야 하는 것. 날짜와 구간까지 |
| 받을 수 있는 알림 양 | 받는 팀이 하루나 일주일에 실제로 확인할 수 있는 건수 |
| 얼마나 빨리 알아야 하는지 | 확정 결과를 기다린다면 [버킷](../02-bucket-span-and-data/#bucket-span)이 끝날 때까지 남은 시간과 수집·조회·규칙 실행 지연을 고려합니다. 임시 결과는 더 이르지만 사라질 수 있습니다. |

### 2. 과거 데이터로 돌려 보기

[datafeed 시작 API](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-start-datafeed)에서 새 job에 과거 구간을 주면 `start`부터 `end` 직전까지 분석합니다. 종료 시 datafeed는 멈추고 job은 닫힙니다.
`start`는 사건 구간보다 충분히 앞에 둡니다. 주기성이 있다면 사건 전 이력을 3주 넘게 확보해 시험하세요. 이 기간에 학습이 끝난다는 보장은 없습니다([02](../02-bucket-span-and-data/#학습에-필요한-데이터-양)).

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
- 최초 점수와 현재 점수는 어떻게 다른가? [재정규화](../04-reading-results/#renormalization)로 점수가 바뀔 수 있습니다. 규칙이 평가한 값은 당시 기록으로 확인하세요.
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

<span id="4-알림-양-세기"></span>

### 4. 임계값을 넘긴 버킷 수 세기

alert rule을 만드는 화면에서 Test를 누르면, 고른 기간 동안 alert가 몇 건 났을지 미리 볼 수 있습니다. 기간별 분포를 보고 싶다면 결과 index를 직접 집계합니다.
아래는 Bucket result type, 최초 점수 75 이상인 확정 버킷을 주별로 세는 예입니다. Record나 Influencer로 alert를 만들 거라면 `result_type`과 score field를 그에 맞게 바꿉니다.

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
        { "range": { "timestamp": { "gte": "2026-08-23T00:00:00+09:00", "lt": "2026-11-01T00:00:00+09:00" } } }
      ]
    }
  },
  "aggs": {
    "per_week": { "date_histogram": { "field": "timestamp", "calendar_interval": "week", "time_zone": "Asia/Seoul" } }
  }
}
```

예시의 평가 기간은 서울 시각 8월 23일 0시부터 11월 1일 0시 직전까지입니다. 첫 주와 마지막 주는 일부 날짜만 포함합니다. 이 집계는 최초 점수가 75 이상인 확정 버킷 수입니다. 규칙이 평가한 점수나 실행 간격에 따라 새 경보 수가 달라지므로 실제 경보 수의 상한으로 쓰지 마세요.

### 5. 판단하고 고치기

| 결과 | 먼저 볼 것 |
| --- | --- |
| 사건을 못 잡았다 | function 방향과 split이 맞는지, 사건이 bucket span보다 짧지 않았는지([01](../01-job-design/#판단-기준), [02](../02-bucket-span-and-data/#bucket-span)). [실습](../08-hands-on-lab/)의 `low_request_rate`처럼, 줄어드는 쪽만 보는 `low_count`는 요청이 크게 튄 구간을 표시하지 않습니다. |
| 사건은 잡았지만 알림이 너무 많다 | noise 원인부터 나누고([05](../05-noise-and-exceptions/#noise-유형별-대응)), 그다음에 severity와 Alert delay를 조정 |
| 사건은 잡았지만 score가 낮다 | 같은 시각의 다른 job 점수도 확인합니다. 여러 job을 묶어 볼 때는 개별 기준과 비교해 놓치는 사건이 있는지 확인하세요([묶어 보기](#job을-나눴을-때-묶어-보기)). |
| 학습 초반에만 오탐이 몰린다 | 초기 입력의 공백과 구성 변경을 확인하고 학습 후에도 오탐이 이어지는지 봅니다. |

detector 구성이나 bucket span을 바꿔야 한다면 job을 clone해서 새로 만들고, 같은 기간으로 다시 돌려 앞의 결과와 비교합니다. 기존 job을 계속 쓸 거라면 [모델 복구와 재실행](../05-noise-and-exceptions/#모델-복구와-재실행)의 reset으로 처음부터 다시 돌릴 수 있습니다.

기존 job의 [reset](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-reset-job)은 닫힌 job의 모델 상태와 결과를 모두 지웁니다. 이력을 보존하려면 복제본에서 검증하세요. 검증이 끝나면 대상 job을 열고 datafeed를 `end` 없이 시작한 뒤 아래 규칙을 설정합니다.

## Alert 설계

Kibana의 Stack Management → Rules에서 **Anomaly detection** rule과 **Anomaly detection jobs health** rule을 같이 만드세요.
alert를 받은 뒤 조사와 판단까지 Workflow로 이어 가는 구성은 [09장 Alert에서 Workflow로](../09-manufacturing-aiops/#alert에서-workflow로-ai-분석과-사람의-판단)에 있습니다.
이상 점수만 감시하면 datafeed가 멈추거나 메모리 부족으로 일부 데이터가 빠져도 알아채기 어렵습니다.

### Anomaly detection rule

| 항목 | 권장 |
| --- | --- |
| Result type | 전체 요약은 Bucket, 조사할 대상과 단서는 Record나 Influencer로 확인합니다. |
| Anomaly filter(KQL) | Record와 Influencer에서 필터를 쓸 수 있습니다. Record의 특정 partition만 보려면 `partition_field_value: "404"`처럼 입력합니다. |
| Severity | 기본 75. 학습이 끝난 뒤 alert 건수를 보면서 조정합니다. |
| Check interval | Alert delay를 쓴다면 bucket span과 같은 간격부터 [시험](#96에서-바뀐-결과-평가-방식)합니다. |
| Lookback interval | 기본값은 bucket span과 datafeed query delay로 계산됩니다. 기본값보다 줄이면 이상을 놓칠 수 있습니다. |
| Alert delay | 조건이 연속 N회 일치해야 경보를 엽니다. 기준을 넘긴 버킷 수와 구분하세요. |
| Flapping Detection | 상태가 자주 바뀌는 alert를 줄여 줍니다. |
| Include interim results | 빨리 알아야 한다면 켭니다. datafeed `frequency`가 bucket span보다 짧으면 마지막 bucket의 interim 결과가 먼저 나오고, 나중에 확정 결과로 바뀝니다. 확정된 결과로만 alert를 받고 싶다면 끄세요. |
| 메시지 변수 | `context.topInfluencers`, `context.topRecords`, `context.anomalyExplorerUrl`을 넣어 두면 받는 사람이 바로 조사를 시작할 수 있습니다. |

![Create rule 화면. job으로 lab-weblogs-advanced를 고르고 Result type은 Record, Severity 75, Anomaly filter 입력란과 Include interim results 토글이 보입니다. 위쪽에 datafeed가 시작되지 않았다는 경고가 떠 있습니다.](../../../../assets/ml-ad/alert-rule.jpg)

위 화면 맨 위에 "The datafeed is not started"라는 경고가 보입니다. rule을 만들 때 대상 job의 datafeed가 멈춰 있으면 Kibana가 이렇게 알려 줍니다. 실습처럼 과거 데이터만 분석하고 멈춘 job이라면 무시해도 되지만, 실시간 job에서 이 경고가 보인다면 rule보다 datafeed부터 살펴보세요.

rule을 저장하기 전에 Test 버튼을 누르면, 고른 기간 동안 alert가 몇 건 났을지 미리 볼 수 있습니다.

<span id="96에서-바뀐-결과-평가-방식"></span>

### 9.6.0에서 확인한 결과 평가 방식

[규칙의 고급 설정](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-configuring-alerts)에 따르면 `timestamp`는 이상이 발생한 버킷의 시작 시각이고 `event.ingested`는 결과가 색인된 시각입니다. 후자가 있으면 지난 실행 이후 색인된 결과를 평가합니다. 이 필드가 없는 예전 결과에는 lookback interval을 적용합니다.

[2026년 12월 14일 ECH 9.6.0 기록](https://github.com/Munsik/engineering-notes/blob/cf2ffcc63b89d813a6712932a6f779096b3069e9/labs/anomaly-detection/alert-ingested/results/ech-9.6.0.json)은 모두 UTC입니다. 5분 버킷과 6시간 lookback을 쓰고 임시 결과를 제외했습니다. 먼저 1분 간격, severity 50인 규칙 두 개를 봅니다.

- 첫 실행은 lookback으로 3시간 넘게 지난 bucket(score 53.1)을 잡아 alert를 열었습니다. 1분 뒤 다음 실행에서 alert는 recovered 됐고, 그 bucket은 6시간 lookback 안에 있었지만 다시 잡히지 않았습니다.
- 12:00 버킷(56.2점)은 12:05:30에 기록됐습니다. rule1은 13초 뒤인 12:05:43에 경보를 열었고 12:06:46에 recovered로 바뀌었습니다.
- renormalization으로 지난 bucket score가 53.1에서 35.7로 바뀌었지만 `event.ingested`는 처음 기록된 시각 그대로였습니다. 바뀐 score로 alert가 다시 나지 않았습니다.
- 처음 몇 분 동안 실패한 rule1도 첫 성공 시각인 11:24:44에 08:00 버킷으로 경보를 열었습니다.

`recovered`는 해당 경보의 상태입니다. 서비스가 복구됐는지는 장애가 발생한 경로에서 요청이 다시 성공했는지 확인하세요.

Alert delay는 이 방식과 같이 볼 때 조심해야 합니다. Alert delay는 이상을 찾은 rule 실행이 몇 번 이어졌는지 셉니다.
같은 job에서 severity 25와 Alert delay 2를 적용한 두 규칙을 비교했습니다. 12:20과 12:25 버킷은 각각 56.2점과 35.7점이었습니다. 두 결과가 기록된 시각은 12:25:30과 12:30:30입니다.

| Check interval | 결과 기록 직후의 실행 | 그 사이 실행 | 해당 구간의 결과 |
| --- | --- | --- | --- |
| 1분 | 12:25:55, 12:30:56 | 중간 실행별 시각 미기록 | 새 경보 없음 |
| 5분 | 12:25:42, 12:30:44 | 없음 | 12:30:44에 alert, 12:35:43에 recovered |

1분 규칙도 앞서 12:10:55에 경보를 열었습니다. 짧은 간격에서도 연속 조건을 충족할 수 있습니다. 결과 기록 시각과 실행 시각이 어긋날 수 있으므로 5분으로 맞춘 뒤에도 실행 이력을 검토하세요.

실습에서 Elasticsearch API로 만든 job이 Kibana에 동기화되기 전에는 규칙이 `No known job with id`로 실패했습니다. [11장](../11-many-jobs/)을 따라 해당 Space에서 job이 보이는지 확인하세요.

### Anomaly detection jobs health rule

| 점검 | 알려 주는 상황 |
| --- | --- |
| Datafeed is not started | job은 열려 있는데 datafeed가 시작되지 않았을 때 |
| Model memory limit reached | 메모리 상태가 `soft_limit`(한도의 60% 초과)나 `hard_limit`(한도 초과)이 됐을 때. 분류 작업은 `soft_limit`부터 새 범주 예시를 저장하지 않습니다. |
| Data delay has occurred | 빠진 문서 수가 정해 둔 임계값을 넘었을 때 |
| Errors in job messages | job 메시지에 에러가 찍혔을 때. rule을 만든 뒤에 생긴 에러만 봅니다. |

대상은 job group이나 `*`로 지정할 수 있습니다. group으로 지정하면 나중에 그 group에 들어온 job도 자동으로 포함됩니다.

## Job을 나눴을 때 묶어 보기

job을 여러 개로 나눴더라도 overall buckets API로 묶어 볼 수 있습니다.
기본 집계 구간은 대상 job 중 가장 긴 버킷 길이입니다. 이 구간에서 job별 최고 점수 중 상위 `top_n`개를 평균한 값이 `overall_score`입니다. `bucket_span`을 더 길게 지정하면 그 안의 기본 구간별 `overall_score` 중 최댓값이 반환됩니다. 긴 구간 전체에서 job별 최고점을 다시 모아 평균하면 서로 다른 시각의 급증이 섞일 수 있습니다.

`top_n`이 1이면 최댓값입니다. job 수와 같으면 모든 job의 점수를 평균합니다. 예를 들어 90점과 10점의 평균은 50점입니다. 평균이 50점 이상이어도 각 job이 모두 50점 이상이라는 뜻은 아닙니다.
[실습](../08-hands-on-lab/#lab-3-결과-조회와-비교)의 같은 작업 세 개에 같은 시간 범위를 지정하고 `top_n`만 1, 2, 3으로 바꿔 보세요. 각 응답에서 `overall_score`가 50 이상인 구간의 시작 시각과 개별 점수를 기록하세요. 작업마다 기준을 넘었는지는 이 내역으로 판단하세요.

```json
GET _ml/anomaly_detectors/web-jobs/results/overall_buckets
{ "top_n": 2, "overall_score": 50, "exclude_interim": true }
```

job에는 `groups`를 붙여 두세요. calendar 연결, health rule 대상, overall buckets 조회를 group 단위로 할 수 있습니다.

job과 detector의 `description`에는 무엇을 왜 감시하는지 적어 두세요.

## Datafeed 운영

| 설정 | 내용 |
| --- | --- |
| `query_delay` | 기본 60~120초 사이 임의 값. 같은 node의 job들이 한꺼번에 조회하지 않게 흩어 놓은 것입니다. ingest 지연이 길면 늘립니다. |
| `frequency` | 실시간으로 조회하는 주기. 기본은 bucket span(짧을 때)이나 그 일부입니다. aggregation을 쓰면 interval로 나누어떨어져야 합니다. |
| `delayed_data_check_config` | 늦게 들어온 데이터 검사. 기본 `check_window`는 2시간과 bucket span 8배 중 큰 값입니다. |
| `max_empty_searches` | 초기 학습을 포함해 데이터를 한 번도 못 본 실시간 datafeed는 지정한 횟수만큼 빈 조회가 이어지면 멈추고 job도 닫힙니다. 기본은 미설정입니다. |
| `chunking_config` | 긴 구간을 나눠 조회합니다. [datafeed API](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-put-datafeed)는 집계가 없으면 `auto`, 집계가 있으면 `manual`과 `time_span`을 권장합니다. |
| `runtime_mappings` | datafeed 안에서만 쓰는 계산 field. influencer용 field를 만들 때 편합니다. |
| 권한 | 보안 기능을 켜면 [미리보기](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-preview-datafeed)는 호출자의 자격 증명을, 실제 실행은 마지막으로 만들거나 수정한 사용자의 역할을 사용합니다. 별도 인증 헤더를 지정했다면 그 자격 증명을 확인하세요. 미리보기 성공만으로 실행 권한을 판단하지 마세요. |

## 설정을 바꾸는 순서

메모리 한도나 datafeed 설정을 바꿀 때는 아래 순서를 따르는 게 안전합니다. 열린 job에는 바로 적용되지 않거나 거부되는 설정이 있기 때문입니다. custom rule, filter list, calendar event는 예외입니다. 열린 job에 바로 반영되므로 job을 닫지 않아도 됩니다([05](../05-noise-and-exceptions/#custom-rule), [10](../10-operating-loop/#변경-반영-시점)).

```json
POST _ml/datafeeds/datafeed-<job_id>/_stop
POST _ml/anomaly_detectors/<job_id>/_close

POST _ml/anomaly_detectors/<job_id>/_update
{ "analysis_limits": { "model_memory_limit": "2gb" } }

POST _ml/datafeeds/datafeed-<job_id>/_preview

POST _ml/anomaly_detectors/<job_id>/_open
POST _ml/datafeeds/datafeed-<job_id>/_start
```

## 장애와 복구

`memory_status`가 `hard_limit`이면 일부 입력을 처리하지 못한 상태입니다. [메모리와 규모](../03-memory-and-scale/#메모리-상태-읽기)에서 한도와 cardinality를 점검하세요. datafeed가 멈춘 이유와 원본 지연은 별도로 확인합니다.

job이 failed 상태가 되면 datafeed를 force 옵션으로 멈추고, job도 force close한 뒤 다시 시작합니다.
같은 실패가 반복되면 재시작을 멈추고 원인을 조사하세요. job stats에서 job이 올라간 node를 확인하고, 그 node 로그에서 job ID가 들어간 예외를 찾아보세요. job 메시지는 `.ml-notifications-*` index에서도 볼 수 있습니다.

모델이 망가졌다면 snapshot을 되돌리거나(revert) job을 reset합니다. [모델 복구와 재실행](../05-noise-and-exceptions/#모델-복구와-재실행)을 참고하세요.

운영 중에도 탐지 품질은 [Alert를 켜기 전에 검증하기](#alert를-켜기-전에-검증하기)와 같은 방식으로 다시 점검합니다. 새로 생긴 장애를 사건 목록에 더해 가면 됩니다.

## 알아 둘 제약사항

| 구분 | 내용 |
| --- | --- |
| split field 이름 | `by`, `count`, `over`라는 이름의 field는 `by_field_name`이나 `over_field_name`에 쓸 수 없습니다. |
| 배열 field | 분석할 때 쉼표로 이은 문자열 하나로 바뀝니다. 정렬과 중복 제거는 aggregatable field에만 적용되고, `_source`에서 읽는 non-aggregatable 배열은 그대로 이어 붙입니다. 큰 배열은 자원을 많이 쓰니 datafeed query로 걸러 내세요. |
| 시간 field | runtime field면 성능이 크게 떨어집니다. 색인된 field를 쓰세요. |
| forecast | job당 동시에 3개까지. 공식 API는 `over_field_name`을 쓰는 작업의 예측을 지원하지 않습니다. `lat_long`, `rare`, `freq_rare`, `time_of_day`, `time_of_week`도 forecast를 만들 수 없습니다. population detector가 섞인 job은 [01장](../01-job-design/#판단-기준) 참고. |
| Kibana 차트 | `freq_rare`, `time_of_day`, `time_of_week`는 Single Metric Viewer와 Anomaly Explorer에 차트가 안 나와서 목록과 표로 봅니다. `lat_long`은 차트 대신 Anomaly Explorer에 지도가 나옵니다. `info_content` 계열과 `varp` 계열은 model plot을 켜야 차트가 나옵니다. |
| frozen tier, rollup | frozen tier 데이터로는 Kibana wizard에서 job을 만들 수 없어 API를 써야 합니다. rollup index와 rollup index를 포함한 data view는 Kibana의 job과 datafeed에 쓸 수 없습니다. |
| categorization | 기본 tokenizer(`ml_standard`)와 사전은 영어 로그를 기준으로 만들어졌습니다. 한국어 로그라면 `categorization_analyzer`를 따로 정의하고 결과를 확인해 보세요. |
| `multivariate_by_fields` | API 문서에 내부용으로 적혀 있어 쓰지 않습니다. |

## 도입 단계별 확인 항목

| 단계 | 확인할 것 |
| --- | --- |
| 1. 데이터 | 시간 field가 색인돼 있는지, ingest 지연 분포, split field cardinality, 학습에 쓸 기간, datafeed에서 뺄 데이터 |
| 2. Job 설계 | job과 detector를 나누는 기준([01](../01-job-design/#판단-기준)), function과 split, bucket span, influencer, estimate API로 메모리 가늠 |
| 3. 학습 | 최소 데이터 양, 주기성이 있으면 3주를 넘는 이력부터 시험, 학습 중에는 alert 끄기 |
| 4. 결과 검토 | [과거 데이터로 검증](#alert를-켜기-전에-검증하기): 알려진 사건과 대조, 임계값을 넘는 이상 건수, 최대 메모리 사용량, noise 유형 분류 |
| 5. 튜닝 | datafeed query, filter list, custom rule, calendar, 방향을 정한 function, `exclude_frequent` 적용 후 다시 평가. detector를 바꿔야 하면 clone |
| 6. Alert | severity, Alert delay, check interval, job health rule을 함께 설정 |
| 7. 운영 | 메모리 상태 점검, 결과와 snapshot retention, 이벤트와 DST calendar 갱신, 설정 변경 이력 관리 |


<span id="한-번의-급증이-연속-조건을-통과할까"></span>

## 한 번의 급증과 연속 조건

로컬 9.6.0에서 같은 24시간 입력 1,440건으로 새 job 두 개를 돌렸습니다. 5분 버킷, high_mean, 15분간 900ms 급증입니다. 시작 전에 1분 간격, 6시간 조회, 확정 bucket 점수 25 이상의 룰을 등록하고 필요한 연속 횟수만 1과 2로 바꿨습니다.

두 job에서 각각 버킷 3개가 기준을 넘었고 최고 점수는 53.99였습니다. 각 규칙은 첫 결과 기록 뒤 세 번씩 실행됐습니다. 연속 1회 조건에서는 두 job 모두 새 경보가 열렸습니다. job별 첫 `event.ingested`부터 해당 규칙의 첫 `new-instance`까지 각각 41.23초와 47.26초였습니다. 연속 2회 조건에서는 두 job 모두 관측 중 새 경보가 없었습니다.

같은 실행에서 버킷을 여러 개 읽어도 연속 일치 횟수는 한 번입니다. 첫 이상부터 대응해야 한다면 1회 조건의 경보량을 먼저 시험하세요. 과거 입력을 한꺼번에 분석했고 규칙에 통지 작업을 설정하지 않았습니다. 실제 장애부터 수신까지 걸리는 시간은 알 수 없습니다.

[환경과 재현 방법](https://github.com/Munsik/engineering-notes/tree/main/labs/replay) · [spike.json](https://github.com/Munsik/engineering-notes/blob/main/labs/replay/results/spike.json) · [timing.json](https://github.com/Munsik/engineering-notes/blob/main/labs/replay/results/timing.json)

[핵심 판단](#key-takeaway)

## 판단 기준 요약

<aside id="key-takeaway" aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">핵심 판단</p>

**입력 처리 여부를 확인할 수 없으면 정상으로 인계하지 마세요.**

당직자는 먼저 예정된 구간의 원본과 확정 버킷을 버킷별로 대조하세요. 입력이 빠졌다면 datafeed와 수집 경로를 점검하고 복구 후 같은 구간을 다시 확인하세요. 처리 내역이 맞고 점수가 기준 이상이면 규칙 실행 이력에서 연속 일치 횟수를 확인하세요. 로컬 실습에서는 job마다 버킷 3개가 기준을 넘었지만 연속 2회 조건으로 열린 새 경보는 없었습니다. 경보가 열렸어도 수신 기록은 따로 확인하세요.

</aside>

| 결정 | 기준 |
| --- | --- |
| alert 켜기 전 | 성공 기준을 먼저 적고, 과거 데이터로 돌려 알려진 사건과 맞춰 보고, 알림 양을 셈 |
| alert rule | Anomaly detection rule과 jobs health rule을 함께 |
| job을 나눴을 때 | overall buckets API와 `top_n`으로 묶어 봄. job에는 `groups` |
| 설정 변경 순서 | 메모리 한도와 datafeed는 datafeed를 멈추고 job을 닫은 뒤 바꾸고, `_preview`로 확인한 다음 다시 엶. custom rule, filter list, calendar event는 열린 채로 바꿈 |
| 장애 | `memory_status`와 입력 확인. `failed` 상태라면 강제 중지와 강제 종료 후 재시작하고 재발 시 노드 로그 점검 |
| 모델이 망가졌을 때 | snapshot revert나 reset |
| 운영 중 품질 | 같은 검증 방법으로 새 장애를 사건 목록에 더해 다시 점검 |

## 참고 문서

- [Generating alerts for anomaly detection jobs](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-configuring-alerts)
- [Get overall bucket results (API)](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-get-overall-buckets)
- [Create an anomaly detection job (API)](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-put-job)
- [Predict future behavior of a time series (forecast API)](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-forecast)
- [Troubleshooting and FAQ](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-ad-troubleshooting)
- [Anomaly detection limitations](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-limitations)
