---
title: "Elasticsearch 이상 탐지 오탐과 점검 시간 예외 처리"
description: "반복되는 특정 값의 예외에는 custom rule과 filter list를, 예정된 점검 시간에는 calendar를 검토합니다. 결과 표시와 모델 학습에 미치는 영향을 따로 확인합니다."
related:
  - ml/anomaly-detection/04-reading-results
  - detection/03-silencing
  - ml/anomaly-detection/10-operating-loop
sidebar:
  label: 05. Noise와 예외 처리
  order: 5
---

매주 같은 시간에 점검을 하고, 특정 호스트에서는 평소에도 큰 값이 나옵니다. 이 두 경우에 같은 예외를 쓰면 그 시간대의 다른 장애나 이후의 학습에는 어떤 영향이 있을까요?

:::note[기준]
Elasticsearch, Kibana 9.x 기준입니다. 공식 문서와 API reference는 2026년 11월에 다시 확인했습니다.

2026년 12월 18일 추가 실측 · [환경·데이터·재현 절차](https://github.com/Munsik/engineering-notes/tree/main/labs/repeat-96)

이상 탐지 작업은 [자체 구축](https://www.elastic.co/subscriptions)과 [Elastic Cloud Hosted](https://www.elastic.co/subscriptions/cloud) 구독표의 Platinum과 Enterprise에 표시됩니다. 필터를 적용할 작업의 구성을 내보내고 아래 예제와 비교하세요. (2026-12-19)
:::

[핵심 판단](#key-takeaway)

## Noise 유형별 대응

흔히 noise라고 뭉뚱그려 부르지만, 원인은 제각각입니다. 원인부터 나누면 쓸 방법이 정해집니다.
알고리즘 자체도 빠진 값이나 noise에 어느 정도 견디도록 만들어져 있고, 아래는 그 위에 운영자가 더하는 방법들입니다.

| 유형 | 먼저 해 볼 것 | 어디서 |
| --- | --- | --- |
| 애초에 분석할 필요가 없는 데이터(수집기 자신의 로그, health check 요청) | datafeed query에서 `must_not`으로 빼기 | datafeed |
| 한 번 튀고 마는 spike | 알고리즘이 원래 긴 이상을 더 높게 봅니다. alert는 임계값(기본 75)과 Alert delay로 N번 연속 맞을 때만 보내기 | alert rule |
| 한쪽 방향만 궁금한데 양쪽이 다 잡힘 | `high_*`, `low_*`처럼 방향을 정한 function | detector(만들 때) |
| 통계적으로는 의미가 있지만 업무상 별것 아닌 작은 변동 | custom rule condition으로 `actual`, `typical`, `diff_from_typical`에 하한 두기 | detector rule |
| 원래 그런 줄 아는 entity(배치 서버, crawler, 관리 도구) | filter list + custom rule scope | detector rule |
| 늘 자주 나오는 entity가 결과를 다 차지함 | `exclude_frequent`(`all`, `none`, `by`, `over`). rare 계열에는 쓰지 않습니다. | detector(만들 때) |
| 계속 이상한 값이 모델을 망가뜨림 | `skip_model_update` action. API 문서에 이 용도가 그대로 나와 있습니다. | detector rule |
| 성격이 다른 entity가 한 population에 섞여 있음 | datafeed query로 job을 나누거나 `partition`을 같이 쓰기 | job 설계 |
| 미리 알고 있는 이벤트(점검, 행사) | calendar에 scheduled event 등록 | calendar |
| alert가 켜졌다 꺼졌다를 반복함, 확정 전 결과로 오탐이 남 | Flapping Detection, Include interim results 끄기 | alert rule |

:::caution["보기 싫은 것"과 "배우면 안 되는 것"은 다릅니다]
noise는 결과 화면뿐 아니라 모델 학습에도 영향을 줍니다.
`skip_result`는 결과만 지우고 그 값은 계속 모델에 반영합니다. 반대로 `skip_model_update`는 결과는 남기되 모델에서는 뺍니다.
어느 쪽이 필요한지부터 정하세요.
:::

## Custom rule

custom rule(Kibana에서는 job rule)은 조건이 맞으면 detector가 평소대로 하지 않고 지정한 action을 하게 만듭니다.
rule은 detector마다 따로 붙습니다. 그리고 운영 중에 update API나 Kibana에서 바꿀 수 있는 몇 안 되는 detector 설정이기도 합니다.

| 구성 | 내용(9.x API 기준) |
| --- | --- |
| `actions` | `skip_result`(기본값)는 결과를 만들지 않습니다. `skip_model_update`를 같이 주지 않으면 모델은 평소처럼 그 값으로 갱신됩니다.<br/>`skip_model_update`는 그 값을 모델 갱신에 쓰지 않습니다. `skip_result`를 같이 주지 않으면 결과는 평소처럼 나옵니다. 늘 이상한 값이 모델을 흐트러뜨려 다른 결과까지 나빠질 때 씁니다.<br/>둘 다 주면 둘 다 적용됩니다. |
| `scope` | rule을 적용할 시계열을 filter list로 고릅니다. `filter_type`은 `include`(기본) 또는 `exclude`입니다. scope에 쓸 수 있는 field는 그 detector의 `by`, `over`, `partition` field뿐입니다. |
| `conditions` | `applies_to`(`actual`, `typical`, `diff_from_typical`, `time`)를 `gt`, `gte`, `lt`, `lte`로 비교합니다. condition이 여러 개면 AND로 묶입니다. rule에는 scope나 condition이 적어도 하나는 있어야 합니다. |
| function별 제약 | API 문서는 `lat_long`, `metric`, `rare`, `freq_rare` detector에는 `time` condition만 쓸 수 있다고 하고, rare function 문서는 condition rule을 아예 넣을 수 없다고 합니다. 두 문서의 말이 달라서, rare 계열은 scope rule로만 다루는 게 안전합니다. |

Kibana에서는 Anomalies 표 행의 Actions → Configure job rules에서 rule을 만들거나 고칠 수 있습니다. 선택한 이상의 actual과 typical 값이 같이 보여서 임계값을 정하기 편합니다.

![Edit job rule 화면. Skip result와 Skip model update 체크박스, "WHEN actual IS LESS THAN 20" condition이 보입니다.](../../../../assets/ml-ad/job-rule.jpg)

### 급증을 숨겨도 다음 구간에 점수가 남습니다

ECH 9.6.0에서 [15분 급증](../02-bucket-span-and-data/)에 `actual > 120`이면 [`skip_result`](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-put-job)를 적용했습니다. 15분 `high_mean` job을 새로 만들어 두 번씩 비교했습니다.

| 같은 한 시간 | 기본 | 예외 적용 |
| --- | ---: | ---: |
| 급증 bucket의 record_score | 94.89 | record 없음 |
| 다음 bucket의 record_score (평균 56ms) | 25.21 | 94.85 |
| 점수 75 이상인 record 수 | 1 | 2 |

두 회차가 같았습니다. 예상과 달리 첫 구간이 사라져도 높은 점수의 record는 늘었습니다. 왜 그만큼 올랐는지는 분리해 검증하지 못했습니다. `skip_result`만 쓰면 모델 갱신은 계속됩니다. 예외 전후를 포함한 전체 구간에서 기준 이상 건수와 실제 장애를 놓친 건수를 함께 비교하세요. 이 표는 확정 record를 센 것으로 rule 실행 횟수나 발송 건수는 알 수 없습니다. [원본 결과](https://github.com/Munsik/engineering-notes/blob/main/labs/repeat-96/ech-ml.json)

### 상황별 rule 예

| 상황 | rule |
| --- | --- |
| CPU iowait가 아주 낮은 수준에서 오르내림 | condition `actual lt 0.25`, `skip_result` ([Kibana 9.6.0 · `high_mean_cpu_iowait_ecs`](https://github.com/elastic/kibana/blob/v9.6.0/x-pack/platform/plugins/shared/ml/server/models/data_recognizer/modules/metricbeat_system_ecs/ml/high_mean_cpu_iowait_ecs.json)) |
| DNS 질의의 정보량이 낮은 결과 | condition `actual lt 350`, `skip_result` ([Kibana 9.6.0 · `dns_tunneling_ea`](https://github.com/elastic/kibana/blob/v9.6.0/x-pack/platform/plugins/shared/ml/server/models/data_recognizer/modules/security_network/ml/dns_tunneling_ea.json)) |
| 하우스키핑 process가 가끔 실행됨 | process 이름 filter list를 scope에 연결, `skip_result` (Elastic Security 문서의 예) |
| 건수가 적은 응답코드가 조금 흔들림 | condition `actual lt N`, `skip_result` |
| 부하 테스트 서버가 늘 이상하게 보여 다른 결과까지 흐려짐 | 해당 host filter list를 scope에 연결, `skip_result`와 `skip_model_update` |
| 폐기했거나 장기 정지한 장비의 수집 단절 | 장비 이름 filter list를 scope에 연결, `skip_result`. [09장 H6](../09-manufacturing-aiops/#h6-수집-단절-mes-host-telemetry-gap)의 예 |

```json
POST _ml/anomaly_detectors/<job_id>/_update
{
  "detectors": [
    {
      "detector_index": 0,
      "custom_rules": [
        {
          "actions": ["skip_result"],
          "conditions": [ { "applies_to": "actual", "operator": "lt", "value": 20 } ]
        }
      ]
    }
  ]
}
```

rule은 앞으로 나올 결과에만 적용됩니다. 이미 만들어진 anomaly는 그대로 남습니다. 과거 결과까지 정리하고 싶다면 job을 clone해서 다시 돌리세요.

job을 닫지 않아도 됩니다. 열린 job에서 custom rule이나 rule이 쓰는 filter list를 바꾸면, 변경 뒤에 처리하는 bucket부터 반영됩니다. Elasticsearch는 바뀐 rule과 filter를 열린 job의 process에 바로 보냅니다(소스 `AutodetectCommunicator`의 `writeUpdateDetectorRulesMessage`, `writeUpdateFiltersMessage`). [10장](../10-operating-loop/#변경-반영-시점)에서 lab으로 확인한 결과도 같습니다. 반면 update API 문서는 `background_persist_interval`은 job을 닫았다 다시 열어야 반영된다고 적고 있습니다.

`time` condition은 직접 쓸 일이 거의 없습니다. API 문서에는 값으로만 나와 있고 단위 설명이 없는데, 소스를 보면 epoch 초입니다. 비교 대상은 하루 중 시각이 아니라 절대 시각이라서, "매일 새벽 2시에서 3시"처럼 반복되는 시간대는 표현할 수 없습니다. 비교하는 시각은 count와 sum 계열이 bucket 중간 시각이고, mean, min, max 같은 metric 계열은 bucket 값이 가진 시각입니다(ml-cpp 소스 `CRuleCondition.cc`, `ModelTypes.cc`의 `sampleTime`).
calendar의 scheduled event가 바로 이 condition으로 동작합니다. Elasticsearch는 event 하나를 bucket 경계에 맞춘 `time` condition 두 개(시작 이상, 끝 미만)로 바꿔 job에 보냅니다(Elasticsearch 소스 `ScheduledEvent.java`의 `toDetectionRule`). 특정 구간을 빼고 싶다면 calendar를 씁니다. 이름과 기간이 남아서 나중에 왜 결과가 없는지 설명하기도 쉽습니다.

## Calendar와 scheduled event

점검, 행사, 공휴일처럼 미리 아는 이벤트 구간은 calendar에 scheduled event로 넣습니다.
calendar는 job이나 job group에 연결하고, event는 연결된 job의 모든 detector에 걸립니다.

event에는 시작 시각, 끝 시각, 설명이 필요합니다. 보통 몇 시간에서 하루 정도의 드문 이벤트에 씁니다.

event 구간에도 bucket 결과는 만들어지지만 anomaly score는 0입니다.
event마다 `skip_result`, `skip_model_update`, `force_time_shift`(초 단위)를 줄 수 있고, `skip_result`와 `skip_model_update`는 둘 다 기본값이 true입니다. 따로 지정하지 않으면 그 구간은 결과도 안 만들고 모델도 갱신하지 않습니다.

calendar는 소급되지 않습니다. job이 그 구간을 분석하기 전에 등록해 둬야 합니다.

매주 하는 정기 점검처럼 반복되는 패턴은 알고리즘이 이미 배우기 때문에 event로 넣을 필요가 없습니다. 길거나 잦은 event를 많이 넣으면 오히려 학습이 늦어지고, 놓치는 이상이 생길 수 있다고 공식 문서도 설명합니다.

iCalendar(`.ics`) 파일을 가져오면 반복 이벤트는 첫 번째 것만 들어옵니다. 그리고 calendar와 filter list는 Kibana의 모든 space에서 보입니다.

```json
PUT _ml/calendars/planned-maintenance
{ "description": "계획된 점검", "job_ids": ["web-jobs"] }

POST _ml/calendars/planned-maintenance/events
{
  "events": [
    { "description": "DB 점검", "start_time": "2026-12-01T01:00:00Z", "end_time": "2026-12-01T03:00:00Z" }
  ]
}
```

calendar 하나를 job group에 연결해 두면, 나중에 그 group에 들어온 job에도 같은 event가 걸립니다. [09장](../09-manufacturing-aiops/#계획-정지-calendar)은 job 13개를 group 하나로 묶어 calendar를 연결하고, 담당자가 "계획 정지"라고 판단하면 workflow가 이 calendar에 event를 자동으로 넣게 만들었습니다.

Kibana에서는 Machine Learning → Anomaly Detection → Settings에서 Calendars, DST Calendars, Filter Lists를 관리합니다.

![Anomaly Detection Settings 화면. Calendars, DST Calendars, Filter Lists 패널이 나란히 있습니다.](../../../../assets/ml-ad/settings.jpg)

## DST

시계가 한 시간 앞뒤로 바뀌면 모델이 적응하는 데 며칠이 걸리고, 그동안 오탐이 몰릴 수 있습니다.
DST calendar는 데이터가 만들어진 지역의 시간대를 고르면, 그 시간대의 전환 일정에 맞춘 `force_time_shift` event를 알아서 만들어 줍니다. Elasticsearch 8.16부터 들어간 기능입니다.

여기서 고르는 시간대는 내가 있는 곳이 아니라 **데이터가 만들어진 곳**의 시간대입니다.
미국이나 호주처럼 한 나라 안에 시간대와 규칙이 여럿이면, 시간대별로 job을 나누고 datafeed query로 데이터를 갈라 보내야 합니다.

한국은 DST가 없어서 국내 데이터만 본다면 신경 쓸 일이 없습니다. 해외 법인 데이터를 같이 보거나, [평소와 다른 시각의 로그인](../07-scenarios/#평소와-다른-시각의-로그인)처럼 시각 자체를 분석하는 경우에 검토하면 됩니다.

## 모델 복구와 재실행

| 방법 | 언제 쓰나 | 소급 여부와 주의할 점 |
| --- | --- | --- |
| custom rule | 특정 조건의 결과나 모델 갱신 건너뛰기 | 앞으로 나올 결과에만 적용. 과거 anomaly는 남음 |
| calendar event | 미리 아는 이벤트 구간 빼기 | 분석 전에 등록해야 함 |
| model snapshot revert | 한 번의 사건으로 망가진 모델을 예전 시점으로 되돌리기 | job을 닫고 실행. snapshot은 기본 10일 보관(하루가 지나면 그날 첫 snapshot만 남음). 필요하면 retain |
| job reset | 설정은 그대로 두고 처음부터 다시 학습 | 결과와 모델 상태가 지워짐. 실습 데이터를 다시 돌릴 때 편함 |
| clone 후 재실행 | 설정을 바꿔서 새로 학습(detector 추가, bucket span 변경 포함) | 학습 기간이 다시 필요함. rule을 다 정한 다음에 돌리기 |

## 판단 기준 요약

<aside id="key-takeaway" aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">핵심 판단</p>

**특정 값만 제외하려면 같은 시간대의 다른 이상이 계속 잡히는지 시험하세요.**

점검 시간 전체를 제외하면 같은 시간에 발생한 다른 이상도 놓칠 수 있습니다. 특정 값만 제외하려면 그 값과 같은 시각의 다른 이상을 함께 재생하세요. 두 결과가 모두 사라지면 적용 범위를 좁히세요.

</aside>

| 결정 | 기준 |
| --- | --- |
| noise 대응 | 원인부터 나눔. 결과만 지울지(`skip_result`), 학습에서 뺄지(`skip_model_update`)를 먼저 정함 |
| custom rule | detector마다 붙고 앞으로의 결과에만 적용. 열린 job에서 바꿔도 다음 bucket부터 반영됨 |
| 미리 아는 이벤트 | calendar의 scheduled event. 분석 전에 등록. 반복되는 패턴은 넣지 않음 |
| 특정 시간대 제외 | custom rule의 `time` condition보다 calendar |
| DST | 데이터가 만들어진 곳의 시간대로 DST calendar. 한국 데이터만 보면 필요 없음 |
| 과거 결과 정리 | job을 clone해서 다시 돌림 |

## 참고 문서

- [Customizing detectors with custom rules](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-configuring-detector-custom-rules)
- [Update an anomaly detection job (API)](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-update-job)
- [Add scheduled events to the calendar (API)](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-post-calendar-events)
- [Optimizing anomaly results (Elastic Security)](https://www.elastic.co/docs/solutions/security/advanced-entity-analytics/optimizing-anomaly-results)
- [Daylight saving time calendars](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-ad-dst-calendars)
- [Manage seasonal time changes smoothly in Elasticsearch (Elastic Blog)](https://www.elastic.co/blog/daylight-saving-time-calendar-elasticsearch)
- [Anomaly detection limitations](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-limitations)
