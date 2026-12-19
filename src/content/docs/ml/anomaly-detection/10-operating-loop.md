---
title: "Elasticsearch 이상 탐지 오탐 기록과 개선 효과 측정"
description: "담당자가 alert를 판정한 결과를 집계 가능한 형태로 남깁니다. 같은 기준으로 변경 전후를 비교해 예외 처리 후 확인해야 할 알림이 얼마나 줄었는지 봅니다."
related:
  - ml/anomaly-detection/05-noise-and-exceptions
  - ml/anomaly-detection/04-reading-results
  - ml/anomaly-detection/06-operations
sidebar:
  label: 10. 운영 루프
  order: 10
---

경보 임계값을 올리자 당직자에게 오는 알림이 줄었습니다. 그중 실제 장애는 없었을까요? 제외된 사례를 이전 조사 기록과 맞춰야 임계값을 유지할지 되돌릴지 정할 수 있습니다. [작업 중단](../06-operations/)으로 생긴 공백은 따로 표시하고, [제조 업무의 승인 기록](../09-manufacturing-aiops/)처럼 실제 조치와 연결할 수 있는 근거를 남기세요.

:::note[정정 · 2026년 12월 19일]
완료율을 계산하기 전에 경보 하나에 판정이 한 건만 붙는지 확인하는 절차를 추가했습니다.
:::

:::note[기준]
- Elasticsearch, Kibana 9.x 기준입니다. 공식 문서와 API reference는 2026년 11월에 다시 확인했습니다.
- 실측은 Elastic Cloud Hosted 9.5.5에서 했습니다. 데이터 생성기와 요청은 [`labs/anomaly-detection/operating-loop/`](https://github.com/Munsik/engineering-notes/tree/main/labs/anomaly-detection/operating-loop)에 있습니다.
- Kibana의 Stack Management **Alerts** 페이지는 9.5.5 화면에 **Technical preview**로 표시됩니다. [공식 문서](https://www.elastic.co/docs/explore-analyze/alerting/alerts/view-alerts)에서 technical preview는 목록 필터 기능이고, **Acknowledge**는 Stack 9.4, alert tag는 9.3, alert 단위 snooze는 9.5부터 GA입니다.
- 소스 코드로 확인한 내용은 Elasticsearch main 브랜치 기준이고, 본문에 파일 이름을 적었습니다.
- 9.6에 들어간 기능은 9.6.0(2026년 12월 출시) 공식 문서 기준으로 적었습니다. Agent Builder로 job을 만드는 기능은 2026년 12월 14일 Elastic Cloud Hosted 9.6.0에서 직접 실행했고, 만든 job과 datafeed는 확인 뒤 지웠습니다.
- 로컬 Elasticsearch 9.6.0 환경에서 미판정 경보가 포함된 정탐 비율 계산도 두 차례 확인했습니다.

이상 탐지 작업은 [자체 구축](https://www.elastic.co/subscriptions)과 [Elastic Cloud Hosted](https://www.elastic.co/subscriptions/cloud) 구독표의 Platinum과 Enterprise에 표시됩니다. 조사 결과를 집계하는 쿼리만 실행해서는 탐지 작업의 실행 가능 여부를 확인할 수 없습니다. (2026-12-19)
:::

[핵심 판단](#key-takeaway)

## 운영 루프

아래 순서를 한 바퀴로 봅니다. 판정을 남기는 단계와 반영하는 단계가 빠지면 나머지 단계는 같은 일을 반복할 뿐입니다.

```mermaid
flowchart LR
  A["탐지<br/>job, alert rule"] --> B["triage<br/>등급과 담당"]
  B --> C["판정 기록<br/>진짜 이상, 오탐, 계획 작업"]
  C --> D["반영<br/>custom rule, filter list,<br/>calendar, job 재설계"]
  D --> A
  C --> E["효과 측정<br/>ES|QL 집계"]
  E --> F["분기 점검<br/>재설계 신호"]
  F --> D
```

| 단계 | 하는 일 | 다룬 곳 |
| --- | --- | --- |
| 탐지 | job과 anomaly detection rule이 이상을 alert로 만듭니다 | [01](../01-job-design/)에서 [06](../06-operations/) |
| triage | 등급을 매기고 담당자와 처리 시간을 정합니다 | 이 글 |
| 판정 기록 | 진짜 이상인지, 오탐인지, 계획된 작업인지 남깁니다 | 이 글 |
| 반영 | 판정 결과를 job 설정으로 되돌립니다 | 이 글, [05](../05-noise-and-exceptions/) |
| 효과 측정 | alert 수, 확인된 이상 비율, 판정까지 걸린 시간을 봅니다 | 이 글 |
| 분기 점검 | 데이터와 job이 여전히 맞는지 봅니다 | 이 글 |

## triage 기준표

alert가 뜨면 누가 언제까지 볼지부터 정해야 합니다. 기준 없이 "score 75 이상이면 본다"로 시작하면, 중요도가 낮은 장비의 짧은 튐과 핵심 장비의 긴 이상이 같은 무게로 쌓입니다.
저는 세 가지를 같이 봅니다. score, entity 중요도, 이상이 이어진 bucket 수입니다.

| 등급 | 조건 (예시 값) | 처리 시간 목표 | 담당 |
| --- | --- | --- | --- |
| 1 | record score 90 이상이고 중요도 높은 entity, 또는 2개 이상 job에서 같은 시간대에 이상 | 30분 안에 확인 | 당직 |
| 2 | record score 75 이상이고 이상이 2 bucket 넘게 이어짐 | 업무 시간 4시간 안에 확인 | 담당 팀 |
| 3 | 그 밖에 alert가 된 것 | 다음 영업일, 주간 검토에서 몰아서 판정 | 담당 팀 |

표의 숫자는 시작점입니다. 실제 값은 [06의 알림 양 세기](../06-operations/#4-알림-양-세기)에서 정한 "감당할 수 있는 건수"에 맞춰 조정합니다.

entity 중요도는 job 설정 안에 두지 말고 따로 둡니다. 장비 목록이 바뀔 때마다 job을 고칠 수는 없기 때문입니다. lookup index에 두면 ES|QL `LOOKUP JOIN`(Stack GA 9.1+)으로 결과에 붙일 수 있습니다.

```json
PUT lab-asset-criticality
{
  "settings": { "index.mode": "lookup" },
  "mappings": {
    "properties": {
      "host.name": { "type": "keyword" },
      "criticality": { "type": "keyword" },
      "owner_team": { "type": "keyword" }
    }
  }
}

POST lab-asset-criticality/_bulk?refresh=true
{ "index": {} }
{ "host.name": "h12", "criticality": "high", "owner_team": "payments" }
{ "index": {} }
{ "host.name": "h07", "criticality": "low", "owner_team": "batch" }
```

최근 24시간의 record 결과에 중요도를 붙이고, entity마다 최고 score와 이상이 나온 bucket 수를 셉니다. 등급을 매길 재료가 한 번에 나옵니다.

```sql
FROM .ml-anomalies-*
| WHERE job_id == "lab-loop-latency" AND result_type == "record"
    AND record_score >= 50 AND timestamp > NOW() - 24 hours
| RENAME partition_field_value AS host.name
| LOOKUP JOIN lab-asset-criticality ON host.name
| STATS max_score = MAX(record_score), buckets = COUNT_DISTINCT(timestamp)
    BY host.name, criticality, owner_team
| SORT max_score DESC
```

lab 데이터에서는 두 줄이 나왔습니다.

| host.name | max_score | buckets | criticality | 등급 |
| --- | --- | --- | --- | --- |
| h12 | 99 | 6 | high | 1 |
| h27 | 94 | 1 | (없음) | 3 |

`h12`는 진짜 장애로 넣은 host라 1등급입니다. `h27`은 잡음만 있는 host인데 한 bucket에서 score 94가 나왔습니다. score만 보면 1등급과 비슷하지만 한 bucket으로 끝났고 중요도 정보도 없어 3등급으로 둡니다. 중요도가 비어 있는 줄은 lookup index에 빠진 장비를 찾는 데도 씁니다.

<span id="판정을-어디에-남기나"></span>

## 판정 기록의 저장 위치

판정은 나중에 집계할 수 있어야 의미가 있습니다. "이 job의 alert 중 몇 %가 오탐이었나"에 답할 수 없으면 반영할 곳도 정하지 못합니다.
Elastic 안에서 판정을 남길 수 있는 곳은 네 군데입니다.

| 남기는 곳 | 장점 | 한계 |
| --- | --- | --- |
| alert의 workflow status와 workflow tags | Alerts 페이지에서 바로 **Acknowledge**, **Edit tags**. alert 문서의 `kibana.alert.workflow_status`, `kibana.alert.workflow_tags`에 남아 ES\|QL로 셀 수 있음 | Alerts 페이지 화면은 9.5.5에서 technical preview 표시(Acknowledge와 tag 기능 자체는 GA). lab에서 Acknowledge는 됐지만 누가 바꿨는지는 문서에 남지 않았고, Edit tags는 "Failed to update tags for alert"로 실패함. ML alert의 status와 tags를 바꾸는 공개 API는 찾지 못함(Security detection alert용 API만 있음) |
| Case | 조사 내용, 여러 alert, 첨부를 한곳에 모음 | 판정 값을 정해진 필드로 집계하기 어려움 |
| 판정 index | 필드를 정해 두므로 집계가 쉬움. alert와 `LOOKUP JOIN` 가능 | 쓰는 방법을 만들어야 함 |
| annotation | Single Metric Viewer와 Anomaly Explorer 차트에 보임 | Elasticsearch, Kibana 공개 API reference에서 annotation을 만드는 API를 찾지 못함. Kibana 화면에서 만듦 |

![Stack Management Alerts 페이지에서 anomaly detection alert의 행 메뉴를 연 화면. 이미 확인 처리한 alert라 Unacknowledge가 보이고, Mark as untracked, Snooze, Edit tags가 있습니다. 페이지 제목 옆에 Technical preview 표시가 있습니다.](../../../../assets/ml-ad/loop-alert-row-actions.jpg)

제가 쓰는 방법은 이렇습니다. 판정은 판정 index에 정해진 값으로 남기고, 조사 과정은 Case에, 차트에서 다시 볼 메모는 annotation에 남깁니다. alert의 workflow status는 "누가 보고 있는지" 표시하는 용도로만 씁니다.

판정 index는 lookup 모드로 만듭니다. alert 문서와 붙여 보려면 `LOOKUP JOIN`의 오른쪽에 와야 하기 때문입니다.

```json
PUT lab-ad-verdicts
{
  "settings": { "index.mode": "lookup" },
  "mappings": {
    "properties": {
      "kibana.alert.uuid": { "type": "keyword" },
      "verdict": { "type": "keyword" },
      "cause": { "type": "keyword" },
      "action": { "type": "keyword" },
      "decided_by": { "type": "keyword" },
      "decided_at": { "type": "date" },
      "note": { "type": "text" }
    }
  }
}
```

| 필드 | 값 | 정하는 기준 |
| --- | --- | --- |
| `verdict` | `true_positive`, `false_positive`, `planned`, `unknown` | `unknown`을 꼭 둡니다. 판단할 근거가 없는 것을 억지로 오탐으로 분류하면 반영 단계에서 잘못된 예외가 생깁니다 |
| `cause` | 미리 정한 원인 코드 | 자유 입력으로 두면 같은 원인이 여러 이름으로 흩어집니다 |
| `action` | `none`, `rule_added`, `calendar_added`, `job_redesign`, `incident` | 반영 단계에서 무엇을 했는지 남깁니다 |

판정을 사람에게 받는 부분은 [09의 Workflow](../09-manufacturing-aiops/#69단계-분기-사람의-판단-후속-조치)가 이미 `waitForInput`으로 하고 있습니다. 09는 그 결과를 Case 댓글로만 남겼는데, 같은 위치에 판정 index에 쓰는 step을 하나 더 두면 됩니다.

```yaml
      - name: record_verdict
        type: elasticsearch.request
        with:
          method: POST
          path: /lab-ad-verdicts/_doc
          body:
            kibana.alert.uuid: "{{ event.alerts[0].kibana.alert.uuid }}"
            verdict: "{{ steps.review.output.response.decision }}"
            decided_by: "{{ steps.review.output.respondedBy }}"
            decided_at: "{{ 'now' | date: '%Y-%m-%dT%H:%M:%S' }}.000Z"
            note: "{{ steps.review.output.response.notes | default: '' }}"
```

`decided_at`은 사람이 응답한 뒤의 시각이어야 판정까지 걸린 시간을 잴 수 있습니다. workflow 시작 시각(`execution.startedAt`)을 쓰면 안 됩니다. 시각 형식은 09의 `resolve` step과 같은 방식입니다.

09의 결정 값(`escalate`, `monitor`, `false_positive`, `planned_maintenance`)을 그대로 쓰려면 위 표의 `verdict` 값을 그 이름에 맞춥니다. 한 번 정한 값은 바꾸지 않는 게 좋습니다. 값이 바뀌면 과거 판정과 비교할 수 없게 됩니다.

## 판정을 job으로 되돌리기

판정 결과에 따라 고칠 곳이 다릅니다. [05](../05-noise-and-exceptions/)에서 다룬 도구를 판정 유형에 맞춰 고릅니다.

| 판정 | 반영 | 비고 |
| --- | --- | --- |
| 정해진 entity의 반복 오탐 | filter list에 entity 추가 (custom rule의 `scope`) | 목록만 바꾸면 되므로 운영 중 변경이 가장 쉬움 |
| 값이 작아서 의미 없는 이상 | custom rule `conditions` (`actual`, `diff_from_typical`) | 기준 값은 판정 기록을 보고 정함 |
| 날짜가 정해진 작업 | calendar scheduled event | 반복 작업이면 [05의 calendar](../05-noise-and-exceptions/#calendar와-scheduled-event) |
| 같은 종류의 오탐이 여러 entity에서 계속 | job 재설계 (detector, bucket span, datafeed query) | clone으로 새 job을 만들어 나란히 돌린 뒤 바꿈 |

<span id="바꾸면-언제부터-반영되나"></span>

### 변경 반영 시점

lab에서 직접 확인했습니다. `h07`은 매일 02:00에 지연이 4배가 되는 host입니다. 계획된 야간 배치라고 가정했고, 아무 예외 없이 돌리면 첫날과 둘째 날 모두 이상으로 잡힙니다.

1. job 두 개를 만들었습니다. `lab-loop-latency`는 처음부터 filter list를 `scope`로 쓰는 custom rule이 있고, 목록에는 `h07`이 없습니다. `lab-loop-latency-rule`은 custom rule 없이 시작합니다.
2. 둘째 날 배치까지 datafeed로 돌리고 job을 다시 열었습니다.
3. job이 열린 상태에서 filter list에 `h07`을 추가하고, 두 번째 job에는 같은 filter list를 쓰는 custom rule을 `_update`로 넣었습니다.
4. 나머지 데이터를 이어서 돌렸습니다.

```json
POST _ml/filters/lab-loop-planned-hosts/_update
{ "add_items": ["h07"], "remove_items": ["h99"] }

POST _ml/anomaly_detectors/lab-loop-latency-rule/_update
{
  "detectors": [
    {
      "detector_index": 0,
      "custom_rules": [
        {
          "actions": ["skip_result"],
          "scope": { "host.name": { "filter_id": "lab-loop-planned-hosts", "filter_type": "include" } },
          "conditions": [{ "applies_to": "actual", "operator": "gt", "value": 0 }]
        }
      ]
    }
  ]
}
```

| 배치 날짜 (KST) | 변경 전후 | `h07` record score (두 job 같음) |
| --- | --- | --- |
| 11-28 02:00, 02:15 | 변경 전 | 100, 99 |
| 11-29 02:00, 02:15 | 변경 전 | 71, 51 |
| 11-30 02:00 | 변경 후 | record 없음 |

![lab-loop-latency job의 Anomaly Explorer. h07 줄에는 11-28과 11-29 새벽에만 이상이 있고, filter list에 h07을 넣은 뒤인 11-30에는 없습니다. h12 줄 끝에 실제 장애 구간이 보입니다.](../../../../assets/ml-ad/loop-explorer-h07.jpg)

두 방법 모두 열린 job에 그대로 반영됐고, 변경 뒤에 처리한 bucket부터 결과가 빠졌습니다. 이미 만들어진 11-28, 11-29 결과는 그대로 남았습니다. 과거 결과까지 지우려면 job을 해당 시점의 model snapshot으로 되돌리고 다시 돌려야 합니다([05의 모델 복구](../05-noise-and-exceptions/#모델-복구와-재실행)).

Elasticsearch 소스에서도 같은 동작을 확인할 수 있습니다. filter list가 바뀌면 그 목록을 쓰는 열린 job에 process 업데이트를 보내고(`JobManager.notifyFilterChanged`), detector의 custom rule이 바뀌는 job 업데이트도 열린 process로 전달합니다(`UpdateJobProcessNotifier`).

변경은 job 메시지에 남습니다. 반영 기록을 따로 관리하지 않아도 `.ml-notifications-*`에서 "언제 무엇을 바꿨는지"를 조회할 수 있습니다.

```text
Filter [lab-loop-planned-hosts] has been modified; added items: ['h07'], removed items: ['h99']
Job updated: [detectors]
```

둘째 날 score가 100에서 71로 내려간 것도 볼 만합니다. 같은 패턴이 반복되자 모델이 그 패턴을 학습하기 시작했습니다. `skip_result`는 결과만 남기지 않고 모델 학습은 그대로 합니다. 계획 작업 구간을 모델이 배우지 않게 하려면 `skip_model_update`를 같이 씁니다. 차이는 [05의 custom rule](../05-noise-and-exceptions/#custom-rule)에 있습니다.

## 효과 측정

AD가 도움이 되는지는 판정 기록이 있어야 잴 수 있습니다. 아래 세 가지를 job별로 봅니다.

| 지표 | 뜻 | 나빠질 때 의심할 것 |
| --- | --- | --- |
| 확인된 이상 비율 | 판정 완료 중 `true_positive` 비율 | 기준 score가 낮거나, noise를 걸러 내지 않음 |
| 판정 없는 alert 비율 | 전체 중 판정이 없거나 `unknown`인 비율 | 판정 적체나 근거 부족을 확인 |
| 판정까지 걸린 시간 | alert 시작부터 판정까지 | 등급 기준이 현실과 안 맞음 |

alert 문서와 판정 index를 붙여서 한 번에 셉니다. anomaly detection rule이 만든 alert는 `.alerts-ml.anomaly-detection.alerts-default`에 있습니다.

```sql
FROM .alerts-ml.anomaly-detection.alerts-default
| WHERE kibana.alert.start > NOW() - 90 days
| LOOKUP JOIN lab-ad-verdicts ON kibana.alert.uuid
| EVAL decided = CASE(verdict IN ("true_positive", "false_positive", "planned"), 1, 0),
       tp = CASE(verdict == "true_positive", 1, 0),
       wait_min = CASE(verdict IN ("true_positive", "false_positive", "planned"), DATE_DIFF("minute", kibana.alert.start, decided_at), null)
| STATS alerts = COUNT(*), decided = SUM(decided), tp = SUM(tp),
        median_wait_min = MEDIAN(wait_min)
    BY kibana.alert.job_id
| EVAL decided_ratio = ROUND(decided * 100.0 / alerts, 1),
       tp_ratio = CASE(decided > 0, ROUND(tp * 100.0 / decided, 1), null),
       undecided_ratio = ROUND((alerts - decided) * 100.0 / alerts, 1)
```

분모가 경보 수와 같은지 먼저 확인하세요. [9.6.0에서 합성 경보 3건에 판정 2건을 연결](https://github.com/Munsik/engineering-notes/tree/a20f199b7ceb5ad15bfe1b7b6d373e23b530c830/labs/editorial-103/counting)하고 판정 하나를 중복 저장했습니다. 두 번 모두 조인 결과는 3행에서 4행으로, 판정이 붙은 행은 2행에서 3행으로 늘었습니다. 실제로 판정한 경보는 여전히 2건인데 완료율은 2/3에서 3/4로 보입니다. 조인 전후 행 수를 비교하고, 판정 이력이 여러 건이면 경보 ID별로 집계 시점에 유효한 판정 하나만 남기세요.

alert 문서의 `kibana.alert.anomaly_score`는 alert가 갱신될 때마다 값이 쌓여 배열이 됩니다. lab에서는 alert 하나에 같은 값이 네 개 들어 있었습니다. score로 정렬하거나 거를 때는 `MV_MAX(kibana.alert.anomaly_score)`를 씁니다.

alert 문서는 Kibana가 관리하는 `.alerts-ilm-policy`를 따릅니다. lab에서 본 policy는 hot phase에서 30일이나 primary shard 50GB에 rollover만 하고 지우지 않습니다. 장기 추세를 볼 데이터는 남지만, managed policy는 직접 고치지 않습니다([변경 관리 03](../../../change/03-managed-assets/)).

## 분기 점검

분기마다 아래를 봅니다. 대부분 이미 있는 API로 조회할 수 있습니다.

| 점검 | 보는 곳 | 재설계를 생각할 신호 |
| --- | --- | --- |
| 판정 분포 | 위 ES\|QL | 같은 `cause`의 오탐이 분기마다 반복됨 |
| 반영 이력 | `.ml-notifications-*`의 "Filter ... modified", "Job updated" | 같은 filter list에 entity가 계속 늘어남. 예외가 규칙이 된 상태 |
| 메모리 상태 | `_ml/anomaly_detectors/<job>/_stats`의 `model_size_stats.memory_status` | `soft_limit`, `hard_limit`([03](../03-memory-and-scale/#메모리-상태-읽기)) |
| 새 entity 비율 | record 결과의 entity 수 추이 | 장비가 계속 늘고 줄어 대부분이 학습 초기 상태 |
| 데이터 변화 | datafeed 대상 index의 필드, 수집 주기 | 수집 방식이나 필드 이름이 바뀜 |
| 꼭 잡아야 할 사건 | [06의 사건 목록](../06-operations/#3-알려진-사건과-맞춰-보기) | 지난 분기의 장애를 job이 놓침 |

마지막 항목이 가장 중요합니다. 지난 분기에 실제로 난 장애를 사건 목록에 더하고, job이 그 구간에서 이상을 냈는지 확인합니다. 놓쳤다면 기준 score를 내리기 전에 detector와 bucket span이 그 장애를 볼 수 있는 구조인지 먼저 봅니다.

### Agent Builder로 후보 job 만들기

Elastic Stack 9.6부터 Agent Builder에서 대화로 anomaly detection job을 만들 수 있습니다. 9.6.0에서는 experimental이고, Kibana Advanced Settings의 `agentBuilder:experimentalFeatures`를 켜야 anomaly-detection skill이 보입니다([Create anomaly detection jobs with AI in chat](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-jobs-from-agent-builder)). 9.5에서는 쓸 수 없습니다. 분기 점검에서 job을 다시 설계해야 할 때 후보 job을 빠르게 만들어 보는 데 쓸 만합니다.

2026년 12월 14일 ECH 9.6.0의 Kibana AI Agent 패널에서 직접 돌려 봤습니다. lab에는 이 설정이 이미 켜져 있었습니다. 요청은 한 번에 했습니다. `metrics-system.cpu-*`에서 host별 CPU 사용률이 평소와 다르게 튀는 것을 찾는 job을 `notes-96-`로 시작하는 ID로 만들고, 과거 데이터로 먼저 테스트하고, 실제 job은 확인 뒤에 만들고, 기존 index와 job은 건드리지 말라는 내용입니다. 데이터는 host 1대에서 2026년 9월 11일부터 23일까지 들어온 72,631건입니다.

agent는 아래 순서로 진행했습니다.

1. anomaly-detection skill을 불러오고 권한을 확인했습니다.
2. 맞는 module(`metricbeat_system_ecs`)이 있다고 알린 뒤, 요청이 host별 CPU 하나라서 custom job으로 만들겠다고 했습니다.
3. 필드, host 수, 기간, `system.cpu.total.norm.pct`의 분포를 조회했습니다.
4. job 설정을 validate했습니다. 메모리 추정은 cardinality 입력이 필요하다며 쓰지 않고 `model_memory_limit`을 32MB로 정했습니다.
5. job과 datafeed의 `PUT` 요청 전체를 보여 주고 과거 데이터 테스트를 할지 물었습니다. 여기까지 약 55초 걸렸습니다.
6. 승인하자 `ml-agent-scratch` group에 `notes-96-cpu-by-host`를 만들고 datafeed를 과거 구간으로 돌렸습니다. job stats로 72,631건을 다 처리했고 memory status가 `ok`이며 빠지거나 순서가 어긋난 데이터가 없음을 확인한 뒤, 이상 1건(score 약 21)을 swim lane과 Single Metric Viewer 차트로 대화에 붙였습니다.
7. 실시간 job을 만들지 물었고, 승인하자 `notes-96-cpu-by-host-realtime`을 group 없이 새로 만들었습니다. datafeed는 데이터 시작 시점부터 끝 시간 없이 시작했습니다. 과거 데이터로 모델을 다시 학습한 뒤 실시간으로 넘어가는 방식입니다.

제안한 설정은 bucket span 15분, `system.cpu.total.norm.pct`의 `high_mean`, `host.name`을 partition field와 influencer로 쓰는 job이었습니다. 승인 전에 아무것도 만들지 않았고, 요청한 ID 접두어와 "기존 job을 건드리지 말라"는 조건도 지켰습니다.

써 보니 사람이 챙길 것이 세 가지 있었습니다.

- 시험용 job은 실시간 job을 만든 뒤에도 남습니다. agent가 정리를 제안하지만, 답하지 않으면 `ml-agent-scratch` group에 그대로 쌓입니다. 분기 점검 끝에 이 group의 job과 datafeed를 지웁니다.
- 메모리 한도는 추정 없이 정해졌습니다. agent는 실시간 job이 32MB 한도 중 약 27MB를 쓴다고 보고했습니다. 만든 job은 [03](../03-memory-and-scale/#메모리-상태-읽기)처럼 memory status를 다시 봅니다.
- 데이터가 9월 23일 이후 들어오지 않았는데, 실시간 job을 만들 때 이 점을 짚지 않고 새 데이터가 들어오는 대로 탐지한다고만 했습니다. 대상 index에 최근 데이터가 계속 들어오는지는 위 표의 "데이터 변화" 항목으로 사람이 확인합니다.

alert rule은 요청에서 만들지 말라고 했기 때문에 만들지 않았습니다. 시험이 끝난 뒤 두 job과 datafeed, 대화는 지웠습니다.

<span id="미판정이-섞이면-어떤-비율을-봐야-할까"></span>

## 미판정 경보가 있을 때의 분모

9.6.0에서 동일한 합성 경보와 판정 index를 두 번 새로 만들고 위 LOOKUP JOIN을 실행했습니다. 정탐 2건, 오탐 1건, unknown 1건, 판정 누락 1건에서 완료율은 3/5(60%), 완료 중 정탐은 2/3(66.7%), 미완료는 2/5(40%)로 두 번 모두 같았습니다. 완료까지의 중앙값은 2분이었습니다.

기존의 2/5는 전체 경보 중 확인된 정탐의 몫입니다. 완료 분모에는 planned도 넣고 unknown은 보류합니다. 두 건 모두 미완료인 별도 그룹의 정탐 비율과 대기시간 중앙값은 두 번 모두 null입니다. 완료율이 낮으면 판정 적체부터 해소하고, 한 경보 UUID에 최신 판정 한 건만 남겨 행이 늘지 않게 하세요. 실제 분석가의 대응 시간을 잰 실험은 아닙니다.

[환경과 재현 방법](https://github.com/Munsik/engineering-notes/tree/main/labs/replay) · [verdict1.json](https://github.com/Munsik/engineering-notes/blob/main/labs/replay/results/verdict1.json) · [verdict2.json](https://github.com/Munsik/engineering-notes/blob/main/labs/replay/results/verdict2.json)

## 판단 기준 요약

이 다섯 건에서 미완료 두 건이 모두 오탐이라면 전체 정탐 비중은 2/5, 모두 정탐이라면 4/5입니다. 이 범위에는 애초에 경보가 없던 장애가 들어가지 않습니다. 탐지 누락을 알고 싶다면 별도 장애 원장과 대조하세요.

<aside id="key-takeaway" aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">핵심 판단</p>

**예외 처리의 효과는 담당자의 판정 기록으로 확인하세요.**

알림이 줄어도 중요한 사례가 함께 빠질 수 있습니다. 같은 기준으로 전후를 채점하고 놓친 사례가 늘면 예외를 재검토하세요.

</aside>

- triage는 score 하나로 하지 않습니다. entity 중요도와 이상이 이어진 시간을 같이 봅니다. 중요도는 job 밖의 lookup index에 둡니다.
- 판정은 정해진 값으로, 집계할 수 있는 곳에 남깁니다. 저는 판정 index를 쓰고, Case와 annotation은 조사와 메모 용도로 씁니다.
- custom rule과 filter list는 열린 job에서 바꿔도 다음 bucket부터 반영됩니다. 이미 만들어진 결과는 남습니다.
- `skip_result`만 걸면 모델은 계속 학습합니다. 계획 작업을 학습시키지 않으려면 `skip_model_update`를 같이 씁니다.
- 판정 없는 alert 비율이 오르면 기준 score부터 올리지 말고, 알림 양과 등급 기준을 먼저 봅니다.

## 참고 문서

- [Customizing detectors with custom rules](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-configuring-detector-custom-rules)
- [Generating alerts for anomaly detection jobs](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-configuring-alerts)
- [Update a filter API](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-update-filter), [Update an anomaly detection job API](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-update-job)
- [ES|QL LOOKUP JOIN](https://www.elastic.co/docs/reference/query-languages/esql/commands/lookup-join)
- [Workflows: Elasticsearch steps](https://www.elastic.co/docs/explore-analyze/workflows/steps/elasticsearch)
- [Create anomaly detection jobs with AI in chat](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-jobs-from-agent-builder) (Stack experimental 9.6)
