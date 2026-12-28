---
title: "Elasticsearch 이상 탐지 오탐 기록과 개선 효과 측정"
description: "야간 배치 예외를 유지할지 결정하려면 당직자의 판정과 장애 기록을 대조하세요. 마감까지 판정이 없는 경보를 따로 세고, 같은 호스트의 낮 장애를 여전히 알리는지 확인합니다."
related:
  - ml/anomaly-detection/05-noise-and-exceptions
  - ml/anomaly-detection/04-reading-results
  - ml/anomaly-detection/06-operations
sidebar:
  label: 10. 운영 루프
  order: 10
tags: [anomalies, alerts, incidents]
measuredVersions: ["9.5.5", "9.6.0"]
lastReviewed: '2026-12-27'
---

매일 새벽 2시 배치 때마다 같은 호스트에서 지연 경보가 울립니다. 당직자가 이 호스트를 예외 목록에 넣자고 합니다. 배치 시간에만 경보를 줄이면서 낮에 같은 호스트에서 나는 장애는 계속 알릴 수 있을까요? [제조 업무의 승인 기록](../09-manufacturing-aiops/)에서 작업 시간과 대상을 찾고, [작업 중단](../06-operations/)으로 관측이 끊긴 구간을 표시하세요.

:::note[정정 · 2026년 12월 19일]
완료율을 계산하기 전에 경보 하나에 판정이 한 건만 붙는지 확인하는 절차를 추가했습니다.
:::

:::note[기준]
- Elasticsearch와 Kibana 9.x 기준입니다. 2026년 12월 25일 공식 문서와 API를 대조했습니다.
- 주된 근거는 2026년 12월 27일 [사전 계획](https://github.com/Munsik/engineering-notes/blob/e13efccda2b21604d5e0e6fdb1e24c6dac3f77e9/labs/anomaly-detection/operating-loop/rerun-local/PLAN.md)에 따라 새로 만든 로컬 환경 두 곳에서 한 번씩 실행한 결과입니다. 두 환경 모두 Elasticsearch와 Kibana 9.6.0, Trial을 썼습니다. [1회 기록](https://github.com/Munsik/engineering-notes/tree/e13efccda2b21604d5e0e6fdb1e24c6dac3f77e9/labs/anomaly-detection/operating-loop/rerun-local/results/run1)과 [2회 기록](https://github.com/Munsik/engineering-notes/tree/e13efccda2b21604d5e0e6fdb1e24c6dac3f77e9/labs/anomaly-detection/operating-loop/rerun-local/results/run2)에서 작업별 입력과 처리 건수, 이상 기록, 경보 문서와 판정 집계를 대조했습니다.
- [생성기](https://github.com/Munsik/engineering-notes/tree/28869e7a0bbbf1ba76a3c1954fbdc9417f1100f5/labs/anomaly-detection/operating-loop)로 50대의 14일치 데이터를 5분 간격으로 만들었습니다. 두 회차 모두 seed 42와 종료 시각 2026년 12월 27일 10:10(KST)을 고정했습니다. 네 작업의 최종 입력·처리 건수는 작업별로 각각 201,600건이었습니다.
- 격리된 실습 환경을 사용하세요. 생성기는 기존 `lab-loop-metrics`를 삭제하고, 정리 요청은 접두어가 같은 다른 작업까지 중지할 수 있습니다. 이전 실습 파일의 7번 안내를 정정합니다. Kibana 기동 시와 이후 주기적으로 ML 저장 객체를 동기화합니다. 직접 확인하려면 Machine Learning의 All 권한으로 [Console](https://www.elastic.co/docs/explore-analyze/query-filter/tools/console)에서 `GET kbn:/api/ml/saved_objects/sync?simulate=true`를 사용하세요. 기본 공간에서 [실행할 변경 목록](https://www.elastic.co/docs/api/kibana/operation/operation-mlsync)만 확인하는 요청입니다. 실제 동기화는 사라진 작업이나 모델에 연결된 저장 객체를 삭제할 수 있습니다.
- Agent Builder의 이상 탐지 작업 생성은 Stack 9.6의 실험 기능입니다. 아래 판정 집계에서는 Agent Builder나 워크플로를 실행하지 않았습니다.
- 이전 Elastic Cloud Hosted 9.5.5 실습은 한 번의 요약만 남았습니다. 버전과 데이터의 종료 시각이 달라 로컬 결과와 점수 차이의 원인을 분리할 수 없습니다.
- [로컬 실험](https://github.com/Munsik/engineering-notes/tree/e13efccda2b21604d5e0e6fdb1e24c6dac3f77e9/labs/anomaly-detection/operating-loop/rerun-local)은 Bulk 요청의 원문과 항목별 응답을 보존하지 않았습니다. 경보 규칙에 외부 통지 동작도 연결하지 않았습니다.

[자체 구축](https://www.elastic.co/subscriptions)과 [Elastic Cloud Hosted](https://www.elastic.co/subscriptions/cloud)에서 이상 탐지 기반 경보 규칙을 쓰려면 Platinum 또는 Enterprise가 필요합니다. 자체 구축 Platinum은 기존 고객의 갱신과 확장만 가능합니다. 이 실습의 [사용자 정의 워크플로](https://www.elastic.co/docs/explore-analyze/workflows/authoring-techniques/troubleshooting)는 두 배포 형태 모두 Enterprise가 필요합니다. 판정 집계에 성공해도 ML 작업과 경보 규칙을 실행할 권한은 따로 확인하세요. 두 배포 형태 모두 Kibana에서 Agent Builder의 기본 채팅을 사용하려면 Enterprise가 필요합니다.
:::

[핵심 판단](#key-takeaway)

## 운영 루프

변경 기록 한 건에 담당자, 승인된 호스트와 시간대, 변경 전후 설정, 판정 완료 건수와 놓친 장애를 적습니다. 경보 한 건이 여러 번 통지돼도 판정은 경보 UUID별로 셉니다.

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
점수, 대상의 중요도, 이상이 이어진 구간 수를 함께 보세요. 여러 등급에 해당하면 가장 긴급한 등급을 적용합니다.

| 등급 | 조건 (예시 값) | 처리 시간 목표 | 담당 |
| --- | --- | --- | --- |
| 1 | record score 90 이상이고 중요도 높은 entity, 또는 2개 이상 job에서 같은 시간대에 이상 | 30분 안에 확인 | 당직 |
| 2 | record score 75 이상이고 이상이 2 bucket 넘게 이어짐 | 업무 시간 4시간 안에 확인 | 담당 팀 |
| 3 | 중요도 확인을 마친 나머지 경보 | 다음 영업일까지 확인하고 주간 검토 때 판정 | 담당 팀 |

표의 숫자는 시작점입니다. 실제 값은 [06의 알림 양 세기](../06-operations/#4-알림-양-세기)에서 정한 "감당할 수 있는 건수"에 맞춰 조정합니다.

entity 중요도는 job 설정 안에 두지 말고 따로 둡니다. 장비 목록이 바뀔 때마다 job을 고칠 수는 없기 때문입니다. lookup index에 두면 ES|QL `LOOKUP JOIN`으로 결과에 붙일 수 있습니다.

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

최근 24시간에 record score가 50 이상인 구간을 호스트별로 모아 최고 점수를 구합니다. [`COUNT_DISTINCT`](https://www.elastic.co/docs/reference/query-languages/esql/functions-operators/aggregation-functions/count_distinct)가 반환하는 구간 수는 근삿값입니다. 한 작업의 집계이므로 여러 작업에서 동시에 발생했는지는 따로 조회하세요. 시각이 세 개여도 연속이라는 보장은 없습니다. 2등급을 정할 때는 원본에서 75 이상인 시각이 15분 간격으로 세 번 이상 이어지는지 확인합니다.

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

실습에서는 위 query의 `NOW()`를 데이터 종료 시각으로 고정했습니다. 두 회차 모두 한 행이 나왔습니다. 예시 기준표에 따라 등급을 붙였습니다.

| host.name | max_score | buckets | criticality | 등급 |
| --- | --- | --- | --- | --- |
| h12 | 99.27 | 4 | high | 1 |

사전에는 `h12`의 점수가 50 이상인 구간을 5개 이상으로 예상했지만 두 회차 모두 4개였습니다. 원래 이상 기록에서도 서로 다른 시각 4개를 확인했습니다. 중요도가 높고 최고 점수가 90 이상이라 1등급입니다. [이전 Hosted 요약](https://github.com/Munsik/engineering-notes/blob/28869e7a0bbbf1ba76a3c1954fbdc9417f1100f5/labs/anomaly-detection/operating-loop/results/ech-9.5.5.json)에는 `h27`도 있었지만 이번에는 없었습니다. 여러 작업에서 같은 시각의 이상이 확인되면 1등급으로 대응합니다. 한 작업의 점수만 있고 중요도가 비어 있다면 자산과 담당자를 확인할 때까지 등급을 보류하세요.

<span id="판정을-어디에-남기나"></span>

## 판정 기록의 저장 위치

판정은 나중에 집계할 수 있어야 의미가 있습니다. "이 job의 alert 중 몇 %가 오탐이었나"에 답할 수 없으면 반영할 곳도 정하지 못합니다.
Elastic 안에서 판정을 남길 수 있는 곳은 네 군데입니다.

| 남기는 곳 | 장점 | 한계 |
| --- | --- | --- |
| [경보 확인 상태와 태그](https://www.elastic.co/docs/explore-analyze/alerting/alerts/view-alerts) | **Acknowledge**(Stack 9.4 이상)는 조사 중임을 표시하고 **Edit tags**(Stack 9.3 이상)는 검색할 때 쓸 분류를 추가합니다. | `kibana.alert.workflow_status`의 `acknowledged`만으로는 최종 판정과 응답자를 알 수 없습니다. 확인 처리 뒤에도 통지는 계속될 수 있습니다. |
| Case | 조사 내용, 여러 alert, 첨부를 한곳에 모음 | 판정 값을 정해진 필드로 집계하기 어려움 |
| 판정 index | 필드를 정해 두므로 집계가 쉬움. alert와 `LOOKUP JOIN` 가능 | 쓰는 방법을 만들어야 함 |
| annotation | Single Metric Viewer와 Anomaly Explorer 차트에 보임 | Elasticsearch, Kibana 공개 API reference에서 annotation을 만드는 API를 찾지 못함. Kibana 화면에서 만듦 |

판정 index에는 판정과 응답자를, Case에는 조사 과정을, annotation에는 차트 메모를 남기세요. 로컬 실험은 합성 판정을 직접 저장했습니다. 화면에서 담당자를 기록하거나 태그를 편집하는 과정은 시험하지 않았습니다. 이전 Hosted 9.5.5 요약에서는 확인 처리 뒤 조사 상태가 바뀌었지만 태그 편집 요청은 HTTP 404로 실패했습니다.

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

[09의 워크플로](../09-manufacturing-aiops/#69단계-분기-사람의-판단-후속-조치)는 후속 조치를 묻습니다. 여기서는 당직자에게 판정 네 가지 중 하나를 받습니다. `verdict-workflow.yaml`에 `type: alert`를 선언한 뒤 [경보 규칙의 **Run Workflow** 동작](https://www.elastic.co/docs/explore-analyze/workflows/triggers/alert-triggers)에도 이 워크플로를 연결하세요. 아래 저장 단계는 `alerts[0]`만 읽으므로 한 번에 경보를 한 건씩 넘겨야 합니다.

[`waitForInput`의 출력 형식](https://www.elastic.co/docs/explore-analyze/workflows/steps/wait-for-input)은 버전에 따라 다릅니다. 아래 예시는 Stack 9.5 이상과 Serverless에서 미리보기로 제공하는 형식을 씁니다. 판정은 `output.response.decision`에서, 응답자는 `output.respondedBy`에서 읽습니다. Stack 9.4에서는 판정이 `output.decision`에 있으므로 이 예시를 그대로 쓰지 마세요.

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

이 예시의 `decided_at`은 응답 뒤 저장 단계를 실행할 때의 시각입니다. 초까지만 기록하고 뒤에 `.000Z`를 붙입니다. 예를 들어 초가 시작되는 순간부터 1,000ms까지 받은 응답을 센다고 가정해 보세요. 응답 직후 저장 단계가 실행돼도 1,000ms와 1,001ms는 같은 시각으로 기록될 수 있습니다. 반대로 기한 안에 응답해도 저장 단계에서 재시도 때 시각을 다시 계산하면 마감 뒤 시각이 찍힐 수 있습니다.

저장 지연과 별개로, 시각의 정밀도만 바꿔 봤습니다. [자체 관리형 Elasticsearch 9.6.0 Trial](https://github.com/Munsik/engineering-notes/tree/5ed47408e4e1d74cf407abd0744e7ad09005becb/labs/editorial-103/vector-and-deadline)에서 합성 경보 다섯 건의 응답 시각을 각각 999ms, 1,000ms, 1,001ms, 1,000ms, 미기록으로 두었습니다. 밀리초를 보존하면 세 건이 기한 안에 들었고, 초 아래를 버리면 네 건이었습니다. 두 번 모두 미기록 한 건은 따로 셌습니다. 이 시험에서는 Workflow를 실행하지 않았습니다.

당직자의 응답 기한을 확인하려면 경보 UUID와 함께 원래 응답 시각을 필요한 정밀도로 보존하세요. 기록만으로 기한을 지켰는지 알 수 없는 건은 따로 세고, 해당 기간의 기한 준수율 비교는 보류하세요.

09의 `escalate`와 `monitor`는 조치입니다. 장애 여부가 확인될 때까지 판정은 `unknown`으로 두세요. 계획 작업으로 확인한 `planned_maintenance`는 `planned`로 저장하고, 오탐은 `false_positive`로 남깁니다. 이 예시에는 `cause`와 `action`을 쓰는 단계가 없습니다. 원인별 분석이 필요하면 두 필드도 수집하세요.

[문서 저장 API](https://www.elastic.co/docs/api/elasticsearch/operation/operation-index)에 위처럼 ID 없이 POST하면 재시도로 같은 경보에 판정 문서가 여러 개 생길 수 있습니다. 이력과 집계용 목록을 분리하고 집계 시각까지 승인된 마지막 판정 한 건만 UUID별로 남기세요. 순서를 가릴 수 없으면 해당 집계를 보류합니다.

## 판정을 job으로 되돌리기

판정 결과에 따라 고칠 곳이 다릅니다. [05](../05-noise-and-exceptions/)에서 다룬 도구를 판정 유형에 맞춰 고릅니다.

| 판정 | 반영 | 비고 |
| --- | --- | --- |
| 정해진 entity의 반복 오탐 | filter list에 entity 추가 (custom rule의 `scope`) | 목록을 공유하는 모든 규칙의 대상과 적용 시간을 먼저 확인 |
| 값이 작아서 의미 없는 이상 | custom rule `conditions` (`actual`, `diff_from_typical`) | 기준 값은 판정 기록을 보고 정함 |
| 날짜가 정해진 작업 | calendar scheduled event | 반복 작업이면 [05의 calendar](../05-noise-and-exceptions/#calendar와-scheduled-event) |
| 같은 종류의 오탐이 여러 entity에서 계속 | job 재설계 (detector, bucket span, datafeed query) | clone으로 새 job을 만들어 나란히 돌린 뒤 바꿈 |

<span id="바꾸면-언제부터-반영되나"></span>

### 변경 반영 시점

15분 구간별로 지연을 분석했습니다. 마지막 사흘간 `h07`의 지연을 매일 02:00 이상 02:30 미만(KST)에 4배로 늘렸습니다. 앞선 두 밤에는 예외를 적용하지 않았습니다. 아래 두 설정 중 어느 쪽에 배치 시간만 지정하는 조건이 있는지 찾아보세요.

1. `lab-loop-latency`는 처음부터 필터 목록을 쓰는 규칙을 뒀습니다. 처음 목록에는 입력에 없는 `h99`만 넣었습니다. `lab-loop-latency-rule`은 규칙 없이 시작했습니다.
2. 비교를 위해 끝까지 예외가 없는 작업과 나중에 호스트 조건만 추가할 작업도 만들었습니다. 처음 13일을 처리한 뒤 네 작업을 다시 열었습니다.
3. 네 작업이 열린 상태에서 목록의 `h99`를 `h07`로 바꿨습니다. 둘째 작업에는 이 목록과 `actual > 0`을 함께 쓰는 규칙을 추가했습니다. 호스트만 비교할 작업에는 같은 규칙에서 값 조건을 뺐습니다.
4. 마지막 24시간의 입력을 처리했습니다. 아래 요청은 목록 변경과 둘째 작업의 규칙 추가에 해당합니다.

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

| 배치 날짜와 시각(KST) | 대조 작업의 `h07` 점수 | 예외를 적용할 세 작업의 `h07` 점수 |
| --- | --- | --- |
| 12-25 02:00, 02:15 | 99.9, 99.0 | 변경 전 99.9, 99.0 |
| 12-26 02:00, 02:15 | 51.2, 41.8 | 변경 전 51.2, 41.8 |
| 12-27 02:00, 02:15 | 30.7, 26.0 | 변경 후 두 구간 모두 기록 없음 |

두 회차에서 표의 값은 소수 첫째 자리까지 같았습니다. 변경 전 기록은 그대로 남았습니다. 변경 직후 첫 구간에 얼마나 빨리 반영됐는지는 이 비교로 알 수 없습니다. 이전 기간을 다시 시험하려면 [05의 모델 복구와 재실행](../05-noise-and-exceptions/#모델-복구와-재실행)을 참고하세요.

**배치 경보까지 줄었다고 볼 수 있을까요?** [로컬 실험](https://github.com/Munsik/engineering-notes/tree/e13efccda2b21604d5e0e6fdb1e24c6dac3f77e9/labs/anomaly-detection/operating-loop/rerun-local)에서 대조 작업에는 셋째 밤에도 두 기록이 남았습니다. 예외를 적용한 세 작업에는 두 기록이 모두 없었습니다. 하지만 대조 작업의 두 점수도 아래 경보 기준 75에 못 미쳤고 대조 작업에는 경보 규칙을 연결하지 않았습니다. 이 비교로 확인한 차이는 이상 기록의 유무입니다.

어느 설정에도 시간 제한은 없습니다. 이 입력에서는 `actual > 0`을 추가하거나 규칙을 넣은 시점을 바꿔도 표의 결과가 같았습니다. 낮에 `h07`의 지연이 급증해도 두 설정 모두 결과를 숨길 수 있습니다. 별도로 장애를 넣은 `h12`는 다른 호스트이며 장애 시각도 배치 밖입니다.

배치 시간만 승인받았다면 이 설정을 그대로 적용하지 마세요. [calendar](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-ad-run-jobs)도 구독한 작업의 다른 호스트에 영향을 줄 수 있습니다. 배치 중 다른 호스트와 배치 밖 같은 호스트의 장애를 각각 시험하세요. 호스트를 별도 작업으로 분리할 때는 [노드별 작업 수와 메모리 여유](../11-many-jobs/)도 확인하세요.

변경 직후의 시간 범위로 조회한 `.ml-notifications-*`에는 두 회차 모두 결과가 없었습니다. 같은 작업들의 전체 기록을 다시 조회해 아래 메시지를 확인했습니다. 둘째 메시지에는 조건이 없으므로 승인 기록에 변경 전후 설정도 첨부하세요.

```text
Filter [lab-loop-planned-hosts] has been modified; added items: ['h07'], removed items: ['h99']
Job updated: [detectors]
```

예외를 적용하기 전부터 02:00 점수가 99.9에서 51.2로 낮아졌습니다. 두 값만으로 원인을 가릴 수 없습니다. [규칙 동작](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-update-job) 중 `skip_result`만 쓰면 모델은 계속 학습합니다. 학습에서도 제외하려면 `skip_model_update`를 함께 지정합니다([05의 사용자 정의 규칙](../05-noise-and-exceptions/#custom-rule)).

## 효과 측정

변경 전후에 같은 길이의 기간과 같은 판정 기한을 적용합니다. 경보 시작 시각을 기준으로 기간을 나누고, 판정 기한이 지난 뒤 각 기간의 결과를 비교합니다.

| 지표 | 뜻 | 나빠질 때 의심할 것 |
| --- | --- | --- |
| 확인된 이상 비율 | 판정 완료 중 `true_positive` 비율 | 기준 score가 낮거나, noise를 걸러 내지 않음 |
| 판정 없는 alert 비율 | 전체 중 판정이 없거나 `unknown`인 비율 | 판정 적체나 근거 부족을 확인 |
| 판정까지 걸린 시간 | alert 시작부터 판정까지 | 등급 기준이 현실과 안 맞음 |

아래는 실습의 기본 Space에서 최근 90일을 한 번에 집계하는 예입니다. 전후 비교 때는 `WHERE`에 각 기간의 시작 시각 이상, 종료 시각 미만을 지정하고, 판정 목록도 각 마감 시각 기준으로 고정하세요. 원본에 UUID가 빠졌거나 중복된 경보가 있는지, 조인 전후 행 수가 같은지 먼저 확인합니다.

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

로컬 두 회차에서 `lab-loop-latency`의 `h12` 기록 중 75 이상인 구간은 12월 27일 04:15, 04:30, 04:45, 05:00(KST)이었습니다. 기록 단위 경보 규칙은 기준 75, 조회 범위 12시간, `topNBuckets` 48로 설정하고 중간 결과를 제외했습니다. 이전 Hosted 규칙의 요청 본문은 없어 요약을 바탕으로 구성했습니다.

회차마다 `h12` 경보 하나가 열렸다가 복구 상태가 됐습니다. `kibana.alert.anomaly_score`에 담긴 점수는 99.27 하나였고 `kibana.alert.top_records`의 구간 시각은 04:15였습니다. 이는 15분 구간의 시작입니다. 실제로 경보가 열린 시각은 두 회차에서 각각 11:39와 11:45(KST)였습니다. 약 1분 뒤 경보 상태는 `recovered`로 바뀌었지만 조사 상태는 두 번 모두 `open`으로 남았습니다. 과거 데이터를 재생했으므로 두 시각의 차이로 탐지 지연을 계산할 수 없습니다. [규칙이 최고 점수를 고르는 방식](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-configuring-alerts)을 확인하세요. 점수가 한 개라는 이유로 장애 세 건을 놓쳤다고 볼 수 없습니다.

[이전 Hosted 9.5.5 요약](https://github.com/Munsik/engineering-notes/blob/28869e7a0bbbf1ba76a3c1954fbdc9417f1100f5/labs/anomaly-detection/operating-loop/results/ech-9.5.5.json)에는 점수별 구간 시각이 없습니다. 운영에서는 규칙의 조회 범위와 실행 이력을 확인하고 장애 원장의 사건별로 경보 UUID와 통지 내역을 대조하세요. 경보 문서에 점수가 여러 개라면 `MV_MAX(kibana.alert.anomaly_score)`로 최고 점수를 구합니다.

로컬 두 회차 모두 `.alerts-ilm-policy`의 hot 단계에는 30일 또는 primary shard 50GB에 도달하면 rollover하는 조건이 있었고 삭제 단계는 없었습니다. 대상 환경의 보존 정책을 따로 확인하고 관리형 정책은 직접 수정하지 마세요([변경 관리 03](../../../change/03-managed-assets/)).

마감 뒤에 들어온 판정도 확인하세요. [별도 합성 실험](https://github.com/Munsik/engineering-notes/tree/28869e7a0bbbf1ba76a3c1954fbdc9417f1100f5/labs/editorial-103/review-denominators)에서 경보 세 건의 ID는 A, B, C입니다. 같은 기준점에서 1,000ms까지 접수한 판정만 센다면, 정확히 1,000ms에 정탐으로 판정한 A, 1,001ms에 오탐으로 판정한 B, 응답 없는 C 중 몇 건이 완료일까요?

로컬 Elasticsearch 9.6.0 Basic에서 두 번 모두 현재 판정으로는 A와 B가 완료됐고, 마감 시각까지는 A만 완료됐습니다. 조인 전후 행 수는 세 건으로 같았습니다. 이 비교는 경보마다 판정이 최대 한 건입니다. 판정을 덮어썼다면 시각 조건만으로 이전 상태를 복원할 수 없습니다.

판정 이력이 남아 있어도 같은 시각에 서로 다른 값이 들어올 수 있습니다. [9.6.0 Trial에서 경보 한 건의 판정 두 개](https://github.com/Munsik/engineering-notes/tree/b597961440bf76c03b82abb9248b81ac1a9d956e/labs/editorial-103/ties-and-copies)를 비교했습니다. 마감은 1,000ms까지이고 정탐 판정은 1,000ms에 고정했습니다. 오탐 판정이 999ms라면 정탐이 더 늦고, 1,001ms라면 오탐은 마감 뒤입니다. 오탐도 1,000ms에 들어오자 두 번 모두 최신 시각에 두 값이 남았습니다. 이때는 조회 순서로 하나를 고르지 말고 당직 책임자가 어느 판정이 유효한지 확인할 때까지 미확정으로 남기세요.

## 분기 점검

분기마다 아래 항목을 확인하세요. 대부분 기존 API로 조회할 수 있습니다.

| 점검 | 보는 곳 | 재설계를 생각할 신호 |
| --- | --- | --- |
| 판정 분포 | 판정 목록에서 오탐을 골라 `cause`별로 집계 | 같은 원인의 오탐이 분기마다 반복됨 |
| 반영 이력 | `.ml-notifications-*`의 "Filter ... modified", "Job updated" | 같은 filter list에 entity가 계속 늘어남. 예외가 규칙이 된 상태 |
| 메모리 상태 | `_ml/anomaly_detectors/<job>/_stats`의 `model_size_stats.memory_status` | `soft_limit`, `hard_limit`([03](../03-memory-and-scale/#메모리-상태-읽기)) |
| 새 호스트 비율 | 이번 분기 원본에만 있는 호스트 수를 이번 분기 전체 호스트 수로 나눔. 직전 분기와 비교 | 교체가 잦아 기준을 학습할 기간이 짧음 |
| 데이터 변화 | datafeed 대상 index의 필드, 수집 주기 | 수집 방식이나 필드 이름이 바뀜 |
| 꼭 잡아야 할 사건 | [06의 사건 목록](../06-operations/#3-알려진-사건과-맞춰-보기) | 지난 분기의 장애를 job이 놓침 |

마지막 항목이 가장 중요합니다. 지난 분기에 실제로 난 장애를 사건 목록에 더하고, job이 그 구간에서 이상을 냈는지 확인합니다. 놓쳤다면 기준 score를 내리기 전에 detector와 bucket span이 그 장애를 볼 수 있는 구조인지 먼저 봅니다.

### Agent Builder로 후보 job 만들기

Stack 9.6과 Serverless에서 [Agent Builder로 이상 탐지 작업을 만드는 기능](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-jobs-from-agent-builder)은 실험 단계입니다. Stack 9.5에서는 사용할 수 없습니다. Kibana 고급 설정에서 `agentBuilder:experimentalFeatures`를 켜고, 에이전트에 `anomaly-detection` 스킬이 있는지 확인하세요. 사용자에게도 Kibana와 Elasticsearch에서 작업을 만들고 실행할 권한이 필요합니다.

예를 들어 호스트별 CPU 급증을 찾고 싶다면 이렇게 요청할 수 있습니다.

> `metrics-system.cpu-*`에서 호스트별로 CPU 사용률이 평소보다 높았던 구간을 찾고 싶습니다. 먼저 과거 데이터로 시험할 설정을 보여 주세요. 기존 index와 작업은 변경하지 말고, 실시간 전환과 시험 작업 삭제는 각각 확인을 받아 주세요.

과거에 이상이 잘 보였더라도 지금 데이터가 들어오지 않으면 실시간 전환을 보류하세요. 다음 세 시점에 확인할 자료가 다릅니다.

1. **시험 전**에는 대상 호스트 수와 최신 이벤트 시각을 확인합니다. `system.cpu.total.norm.pct`의 15분 평균 급증을 보는 `high_mean`과 `host.name`별 분리는 설정 예입니다. 짧은 급증이 중요하면 더 짧은 버킷과 비교합니다. 제안에 메모리 추정 근거가 없으면 [작업 크기](../03-memory-and-scale/#메모리-상태-읽기)를 먼저 확인합니다.
2. **실시간 전환 전**에는 시험 구간의 원본 건수와 [작업 통계](https://www.elastic.co/docs/api/doc/elasticsearch/operation/operation-ml-get-job-stats)의 입력·처리 건수를 대조합니다. 필드 누락과 순서 오류가 0이어도 수집 전에 빠진 이벤트는 알 수 없습니다. 최근 데이터가 계속 들어오는지 확인하고, 입력이 끊겼다면 전환을 보류합니다.
3. **정리 전**에는 이번에 만든 시험 작업과 datafeed ID를 실시간 작업 ID와 대조합니다. `ml-agent-scratch`는 시험 작업을 모으는 그룹입니다. 같은 그룹의 다른 시험을 지우지 않도록 이번에 승인한 ID만 정리합니다.

2026년 12월 14일 Elastic Cloud Hosted 9.6.0 시험의 처리 건수와 점수는 확인할 수 없습니다. [12월 20일 재조회 요약](https://github.com/Munsik/engineering-notes/blob/13c63002f80f364fa4bc7b86290696b5eff3948b/labs/anomaly-detection/operating-loop/results/agent-recheck.json)에는 두 ID를 지정한 요청이 HTTP 404, 접두어 조회가 HTTP 200에 작업 0건으로 남았습니다. 이 조회만으로 datafeed와 대화의 삭제 여부를 알 수 없습니다. 정리 전에 승인한 ID, 대상 기간, 작업 통계와 원본 건수를 보존하세요.

<span id="미판정이-섞이면-어떤-비율을-봐야-할까"></span>

## 미판정 경보가 있을 때의 분모

판정 완료율은 전체 경보 중 `true_positive`, `false_positive`, `planned`의 비율입니다. `unknown`과 판정 누락은 미완료입니다. 완료 중 정탐 비율은 완료 건수만 분모로 씁니다. 완료가 한 건도 없으면 정탐 비율과 판정 시간 중앙값은 모두 `null`입니다.

[독립된 로컬 두 회차](https://github.com/Munsik/engineering-notes/tree/e13efccda2b21604d5e0e6fdb1e24c6dac3f77e9/labs/anomaly-detection/operating-loop/rerun-local)에서 조회 시각을 고정하고 합성 경보 5건에 정탐 2건, 오탐 1건, `unknown` 1건, 판정 누락 1건을 넣었습니다. 두 번 모두 완료율은 3/5(60%), 완료 중 정탐 비율은 2/3(66.7%), 미완료율은 2/5(40%)였습니다. 완료까지 걸린 1분, 2분, 3분의 중앙값은 2분입니다.

`unknown`을 지우거나 누락 건에 `unknown`을 넣어도 지표는 같았습니다. 정탐 하나를 `planned`로 바꾸면 완료율은 60% 그대로이고 완료 중 정탐 비율은 33.3%였습니다. 별도로 미완료 경보만 2건인 그룹에서는 정탐 비율과 중앙값이 모두 `null`이었습니다. 여기에 1분 뒤 정탐 판정을 받은 **새 경보 한 건**을 추가하자 3건 중 1건이 완료됐습니다. 완료 중 정탐 비율은 100%, 중앙값은 1분입니다. 시각도 합성한 값이라 실제 대응 속도는 알 수 없습니다.

경보가 생기지 않은 장애는 이 집계에 들어오지 않습니다. 장애 원장과 대조한 뒤 [핵심 판단](#key-takeaway)으로 돌아가세요.

이전의 단일 노드 시험은 별도 기록입니다. [환경과 재현 방법](https://github.com/Munsik/engineering-notes/tree/main/labs/replay) · [verdict1.json](https://github.com/Munsik/engineering-notes/blob/28869e7a0bbbf1ba76a3c1954fbdc9417f1100f5/labs/replay/results/verdict1.json) · [verdict2.json](https://github.com/Munsik/engineering-notes/blob/28869e7a0bbbf1ba76a3c1954fbdc9417f1100f5/labs/replay/results/verdict2.json)

### 마감 직전의 두 판정

[합성 판정 두 건](https://github.com/Munsik/engineering-notes/tree/2a406dcb2b5a21a7234d29dc59284c7180a54fdc/labs/editorial-103/verdict-and-rank)으로 마감 경계를 확인했습니다. 경보 a와 b를 처음 10분 동안 판정해야 하고, 정확히 10분이 되면 마감합니다. a는 0분, b는 9분에 판정돼 둘 다 조회됐습니다. b의 판정을 10분으로 늦추고 a의 판정을 1분에 한 번 더 기록하니 두 행 모두 a였습니다. 기한 내 판정한 경보는 하나뿐입니다. 중복을 지우고 b를 9분으로 되돌리자 두 ID가 다시 나왔습니다. 자체 구축 Elasticsearch 9.6.0 Basic에서 두 번 모두 같았습니다. 실제 경보 통지는 시험하지 않았습니다.

## 판단 기준 요약

앞에서 살펴본 합성 경보 5건 중 판정을 마치지 못한 2건이 모두 오탐이라면 전체 정탐 비중은 2/5, 모두 정탐이라면 4/5입니다. 이 범위에는 애초에 경보가 없던 장애가 들어가지 않습니다. 탐지 누락을 알고 싶다면 별도 장애 원장과 대조하세요.

<aside id="key-takeaway" aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">핵심 판단</p>

**경보 수만 보고 오탐이 줄었다고 판단하거나 야간 배치 예외를 유지하지 마세요.**

실습에서 예외를 적용한 뒤 `h07`의 새벽 2시 이상 기록은 없었습니다. 장애 경보를 확인한 호스트는 `h12`였습니다. 낮에 `h07`에서 장애가 나도 경보가 울릴지는 확인하지 못했습니다.

당직 책임자는 변경 전후의 경보 ID별 판정을 장애 원장과 대조하세요. 마감까지 판정이 없는 건은 따로 셉니다. 같은 입력으로 배치 중 다른 호스트의 장애와 배치 밖 같은 호스트의 장애를 시험하세요. 배치 경보만 줄고 필수 경보가 모두 남을 때만 예외를 유지합니다. 하나라도 빠지면 이전 설정으로 되돌리고 경보가 다시 오는지 확인하세요.

</aside>

## 참고 문서

- [Customizing detectors with custom rules](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-configuring-detector-custom-rules)
- [Generating alerts for anomaly detection jobs](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-configuring-alerts)
- [Update a filter API](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-update-filter), [Update an anomaly detection job API](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-update-job)
- [ES|QL LOOKUP JOIN](https://www.elastic.co/docs/reference/query-languages/esql/commands/lookup-join)
- [Workflows: Elasticsearch steps](https://www.elastic.co/docs/explore-analyze/workflows/steps/elasticsearch)
- [Create anomaly detection jobs with AI in chat](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-jobs-from-agent-builder) (Stack experimental 9.6)
