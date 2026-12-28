---
title: "제조 AIOps 설계 예시와 Elastic Workflows 승인 절차"
description: "MES 로그, APM과 호스트 메트릭을 대상으로 job 13개를 설계한 예시입니다. AI가 이상 징후를 분석하고 담당자가 후속 조치를 승인하는 단계를 구분했습니다."
related:
  - ml/anomaly-detection/07-scenarios
  - search/09-agents-in-production
  - search/11-agent-traces
sidebar:
  label: "09. Use case: 공장 생산망 AIOps"
  order: 9
tags: [anomalies, automation]
measuredVersions: ["9.6.0"]
lastReviewed: '2026-12-27'
---

2라인에서 생산 완료를 알리는 Track-out 로그가 끊겼습니다. 야간 당직자는 설비 인터페이스 재시작을 요청하기 전에 제조 실행 시스템(MES) 원장부터 엽니다. 같은 시간에 2라인의 생산 실적은 계속 들어왔을까요?

:::note[기준]
- 승인 절차는 Elasticsearch와 Kibana 9.5~9.6을 기준으로 설계했습니다. 9.6.0에서 시험한 범위와 [기능별 상태](#기능별-상태)를 구분하세요. Workflows가 정식 버전이어도 여기서 쓴 승인 단계는 미리보기입니다.
- 2026년 11월에 공식 문서와 API를 대조하고, 12월 25일에 APM 탐지기와 워크플로의 제공 단계 및 실행 권한을 다시 확인했습니다. Kibana 제공 job과 alert 문서 구조는 [elastic/kibana](https://github.com/elastic/kibana) main 브랜치를, workflow 작성 관례는 [elastic/workflows](https://github.com/elastic/workflows) 예제를 참고했습니다.
- 가상의 생산망을 대상으로 만든 설계 예시입니다. index와 필드 이름, 임계값은 예시이며 실제 시험한 범위는 아래에 표시했습니다.
- Workflow 전체 YAML은 저장소 [`labs/anomaly-detection/manufacturing/`](https://github.com/Munsik/engineering-notes/tree/89735c400ca5f95de6626bb5f440d62c6199f261/labs/anomaly-detection/manufacturing)에 있습니다.
- Elastic Cloud Hosted(ECH) 9.6.0 배포 한 곳에서 A2 detector 네 개를 넣은 같은 설정의 job 두 개를 시험했습니다. 두 job의 결과를 축약한 승인 workflow에 총 여섯 번 전달했습니다.

이상 탐지 작업은 [자체 구축](https://www.elastic.co/subscriptions)과 [Elastic Cloud Hosted](https://www.elastic.co/subscriptions/cloud) 구독표의 Platinum과 Enterprise에 표시됩니다. 승인에 쓰는 [Elastic Workflows](https://www.elastic.co/docs/explore-analyze/workflows/authoring-techniques/troubleshooting)는 두 배포 형태에서 Enterprise가 필요합니다. 자체 구축형 Platinum은 기존 Platinum 구독의 갱신과 확장만 가능합니다. (2026-12-25)
:::

[핵심 판단](#key-takeaway)

## 이 글이 답하는 질문

- Track-out 건수가 줄면 어느 기록부터 대조할까요?
- 로그와 트레이스를 연결할 때 `trace.id`와 `transaction.id` 중 어느 값을 쓸까요?
- 1라인 정비를 전체 작업에 예외로 등록해도 될까요?
- 승인 단계가 완료되면 재시작 요청과 생산 재개는 각각 어디서 확인할까요?

[08장](../08-hands-on-lab/)에서 다룬 웹 로그는 탐지 결과를 읽는 연습에 쓰입니다. 여기서는 별도의 제조 예시로 조치 여부를 결정합니다.

## 문제 정의

CPU 사용률이 90%를 넘을 때만 당직자를 부르면 다음 상황을 놓칠 수 있습니다.

- 에러 로그 하나 없이 설비 인터페이스가 조용히 멈추는 경우
- 평소 40%로 운영하던 서버가 75%까지 올라왔지만 임계값에는 닿지 않는 경우
- 배포 직후 처음 보는 예외가 몇 건씩 나타나기 시작하는 경우
- DB 지연이 생산 트랜잭션 지연으로 번져 나가는 경우

Anomaly Explorer에서 조사할 시간대를 고르고 Discover에서 같은 설비의 수신 로그를 찾습니다. 애플리케이션 성능 모니터링(APM) 화면에서 해당 요청이 어느 서비스까지 도달했는지 확인하세요.

아래 설계에서는 Elastic Workflows가 관련 기록을 모으고 AI가 요약합니다. 현장 책임자와 자동화 범위를 먼저 정하세요. 도식의 조치 API는 재시작 요청만 받습니다.

```mermaid
---
config:
  layout: elk
---
flowchart LR
  subgraph SRC["데이터"]
    LOG["MES 로그<br/>logs-mes-*"]
    APM["APM<br/>traces, metrics"]
    HOST["호스트 metrics<br/>metrics-system.*"]
  end
  subgraph ML["Anomaly detection job 13개 (group: mes-all)"]
    HJ["Host job 6개"]
    LJ["Log job 3개"]
    AJ["APM job 4개"]
  end
  LOG --> LJ
  APM --> AJ
  HOST --> HJ
  HJ & LJ & AJ --> RES[(".ml-anomalies-*")]
  RES --> RULE["Anomaly detection rule<br/>Bucket, severity 75"]
  RULE -- "Run Workflow" --> WF["Workflow<br/>mfg-anomaly-triage"]
  WF -- "근거 수집" --> RES
  WF --> AI["ai.prompt<br/>1차 분류와 요약"]
  WF --> CASE["Case"]
  WF --> SLACK["Slack 알림"]
  SLACK --> HUMAN(["당직자"])
  HUMAN -- "waitForInput 응답" --> WF
  WF -- "계획 정지" --> CAL["ML calendar"]
  CAL -. "기본 설정에서 해당 버킷 점수 0" .-> ML
  WF -- "waitForApproval 승인 후" --> OPS["조치 API"]
```

## 대표 시나리오

| # | 상황 | 놓치기 쉬운 점 | 확인할 job | 당직자 판단 |
| --- | --- | --- | --- | --- |
| 1 | 금요일 22시, 2라인 설비 I/F의 수신 스레드가 멈춤. 프로세스, CPU, 메모리 정상, ERROR 로그 없음. 다음 날 아침에야 Track-out 9시간 0건을 발견 | 오류 건수와 CPU 상한만으로는 수신 중단을 놓칠 수 있습니다. | L3, A2(서비스별 Track-out 건수), H6 | MES 원장에 2라인의 완료 실적이 있으면 수집 경로부터 확인합니다. |
| 2 | 배포 직후 특정 Lot의 Track-in 요청 하나가 DB 락 재시도를 반복. 15분 동안 같은 WARN 수천 건, APM에 처음 보는 `LockTimeoutException` | 로그량 알림은 울리지만, 전체 장애인지 요청 하나의 문제인지 가리려면 로그를 직접 뒤져야 합니다. | L1, A3 | 같은 `trace.id`가 보이면 다른 요청의 실패율도 확인한 뒤 단일 요청 문제인지 판단합니다. |
| 3 | 오전 10시 DB 스토리지 응답 저하. 10분 뒤 Track-in 평균 응답이 0.3초에서 2초로, DB 서버 iowait 상승 | 알림이 화면마다 따로 울려 원인 판단이 늦습니다. | A4, A2, H3 | overall score로 조사할 구간을 고르고 작업별 시각을 대조합니다. |
| 4 | AP 서버 12대 중 1대의 메모리가 매일 2%씩 상승, 2주 뒤 OOM | 고정 임계값에 닿기 전까지 신호가 없습니다. | H1, H5 | 개별 추세와 동료 편차를 확인합니다. 완만한 상승을 모델이 학습할 수도 있습니다. |

## 결정 기록

2라인처럼 수신이 끊겨도 CPU가 정상이라면 건수 급감부터 조사합니다. 정비로 한 라인만 멈출 때는 16번의 calendar 범위를 먼저 확인하세요.

| # | 결정할 것 | 선택지 | 이 글의 선택 | 이유 | 다시 볼 조건 |
| --- | --- | --- | --- | --- | --- |
| 1 | 무엇부터 탐지할까 | 리소스 급증 / 에러 급증 / 건수 급감 | 건수 급감(`low_count`)부터 | Track-out이 끊겨도 오류 로그가 없을 수 있습니다. | 수집이 이미 별도로 감시되고 있을 때 |
| 2 | 사용률을 어떻게 넘길까 | 원본 비율 / runtime field로 % 정수 / ingest pipeline | runtime field로 % 정수 | 원본 index를 건드리지 않고 바로 적용됩니다. [사용률 변환](#사용률-변환) | 같은 % field를 dashboard와 알림에서도 쓸 때는 ingest pipeline |
| 3 | job을 어떤 단위로 나눌까 | 하나로 크게 / 영역별 / 역할별 | 영역과 서버 역할별로 나누고 group으로 묶음 | job마다 bucket span, datafeed, 메모리 한도를 다르게 가져갈 수 있고, group으로 calendar와 rule을 한 번에 겁니다. [01장](../01-job-design/#판단-기준) | 한 job의 메모리가 한도에 닿을 때 더 나눔 |
| 4 | bucket span | 5m / 15m / 1h | 15m | 탐지 지연과 noise의 균형. Elastic APM 제공 job도 15m입니다. [02장](../02-bucket-span-and-data/#bucket-span) | 라인 정지를 5분 안에 알아야 하는 job(L3 등)은 5m 검토 |
| 5 | 로그와 트레이스를 잇는 키 | 없음 / `trace.id` / `transaction.id` | 개별 이벤트 job(L1, A3)에만 `trace.id` | 여러 서비스에 걸친 요청을 추적합니다. 집계 입력 job에는 field 자체가 없습니다. [Influencer와 상관 분석](#influencer와-상관-분석) | trace 하나가 몇 시간씩 이어지는 구조라면 `transaction.id` |
| 6 | Alert의 result type | Bucket / Record / Influencer | Bucket | anomaly detection rule은 실행 한 번에 alert를 하나만 만들고 상위 record와 influencer를 담습니다. 원인 entity는 workflow가 결과 index에서 다시 찾습니다. [1단계](#1단계-anomaly-detection-rule) | entity별로 따로 alert를 받아야 할 때는 별도 방식 필요 |
| 7 | Workflow에 넘길 alert 범위 | 묶어서 / alert마다 | alert마다, 상태는 new | alert별로 분석 결과와 Case, 승인 여부를 대조합니다. [실행 단위와 크기](#실행-단위와-크기) | 동시에 많은 job이 이상해져 실행 수가 부담될 때 |
| 8 | AI를 어디까지 쓸까 | 안 씀 / 분류와 요약(`ai.prompt`) / agent 조사(`ai.agent`) / 자동 조치 | `ai.prompt`로 분류와 요약까지 | workflow가 수집한 근거와 AI의 해석을 따로 확인할 수 있습니다. [4단계](#4단계-ai-1차-분석) | 분류가 안정된 뒤, 더 깊은 조사가 필요하면 `ai.agent` |
| 9 | AI가 실패하면 | workflow 실패 / 계속 진행 | 계속 진행하고 `needs_review`로 사람에게 | AI 장애 때문에 탐지 자체가 묻히면 안 됩니다. [4단계](#4단계-ai-1차-분석) | 없음 |
| 10 | 누구를 언제 부를까 | 항상 / AI 분류 기준 / 안 부름 | AI 분류가 `service_degradation`, `line_stop_risk`, `needs_review`일 때만 | 사람을 부르는 횟수를 줄이되 애매하면 사람에게 넘깁니다. [6~9단계](#69단계-분기-사람의-판단-후속-조치) | AI 분류와 사람 결정의 불일치가 많을 때는 항상 부름 |
| 11 | 판단을 받는 방식 | `waitForInput` / `waitForApproval` | 판단은 `waitForInput`, 영향 큰 조치만 `waitForApproval` | 선택지가 넷이고 메모와 종료 시각이 필요합니다. 예/아니오만 필요한 조치에는 approval이 단순합니다. | 9.4에서는 승인자와 대상 확인 전까지 재시작 보류 |
| 12 | 승인 링크를 밖으로 보낼까 | Slack 링크 / Kibana 안에서만 | 판단 요청 알림은 Slack, 승인 응답은 Kibana 안에서만 | 외부 응답 링크는 로그인 없이 누를 수 있어서, 공식 문서도 영향이 큰 조치에는 쓰지 말라고 안내합니다. | 알림만 필요한 단계 |
| 13 | 응답이 없으면 | 무한 대기 / timeout 후 실패 | 판단 4h, 승인 1h, 전체 8h | 대기 중인 실행이 쌓이지 않게 합니다. 실패는 별도 workflow로 알립니다. [응답이 없을 때](#응답이-없을-때) | 교대 근무 주기에 맞춰 조정 |
| 14 | 누구 권한으로 돌까 | 규칙 저장자 / 지정한 서비스 계정 | 이 예제는 운영용 사용자로 규칙을 저장 | 서비스 계정을 지정하지 않은 경보 실행에는 규칙을 마지막으로 저장한 사용자의 권한이 적용됩니다. [권한](#권한) | 담당자 교체나 권한 변경 시 실행 계정 확인 |
| 15 | 동시 실행 제한 | 없음 / per job / 전체 | 걸지 않음 | 사람 응답을 기다리는 workflow에 동시 실행 제한을 걸면, 대기 중인 실행이 어떻게 계산되는지에 따라 다음 alert가 밀리거나 버려질 수 있습니다. [동시 실행](#동시-실행) | 같은 job에서 alert가 짧은 간격으로 반복될 때 |
| 16 | 계획 정지 등록 | 공통 calendar / 전용 calendar | 모든 대상이 멈출 때만 공통 등록 | 이벤트 설명에 라인 이름을 적어도 적용 범위는 좁아지지 않습니다. | 일부 라인만 정비하면 공통 등록을 보류 |

## 전체 구성

| 영역 | Job ID | 탐지 대상 | 시나리오 |
| --- | --- | --- | --- |
| Host | `mes-host-memory-pct` | 호스트별 메모리 지속 상승, 순간 피크 | 4 |
| Host | `mes-host-cpu-pct` | 호스트별 CPU 지속 상승, 순간 피크 | |
| Host | `mes-host-iowait-pct` | 디스크 I/O 병목 | 3 |
| Host | `mes-host-disk-used-pct` | 마운트 포인트별 디스크 사용률 급증 | |
| Host | `mes-host-peer-outlier` | 같은 역할 서버 중 혼자 다른 장비 | 4 |
| Host | `mes-host-telemetry-gap` | 수집 단절(Agent, 호스트, 네트워크) | 1 |
| Log | `mes-log-we-patterns` | W/E 로그 패턴 급증, 처음 보는 패턴 | 2 |
| Log | `mes-log-rate-by-level` | 서비스별, 레벨별 로그량 급증과 급감 | |
| Log | `mes-log-heartbeat-drop` | 핵심 INFO 메시지 끊김 | 1 |
| APM | APM 기본 job(UI에서 생성) | 서비스 전체 Latency, Throughput, 실패율 | |
| APM | `mes-apm-key-tx` | 핵심 트랜잭션 Latency, 실패율, 건수 급감 | 1, 3 |
| APM | `mes-apm-error-groups` | 에러 그룹 급증, 처음 보는 에러 | 2 |
| APM | `mes-apm-dependency-latency` | DB, 외부 I/F 호출 지연 | 3 |

모든 job은 영역별 group(`mes-host-metrics`, `mes-logs`, `mes-apm`)과 공통 group `mes-all`에 속합니다. calendar 연결, overall buckets, alert rule 대상을 group 단위로 지정하기 위해서입니다([06장](../06-operations/#job을-나눴을-때-묶어-보기)).

어떤 신호에 어떤 function을 쓸지는 아래 기준으로 골랐습니다. function별 동작은 [07장](../07-scenarios/)에 있습니다.

```mermaid
flowchart TD
  Q{"무엇이 평소와 다른가"}
  Q -->|"와야 할 것이 안 온다"| LOW["low_count<br/>H6, L3, A2"]
  Q -->|"건수가 평소보다 많거나 적다"| CNT["high_count, low_count<br/>L2, A3"]
  Q -->|"값이 평소보다 높다"| MET["high_mean + max<br/>H1~H4, A2, A4"]
  Q -->|"처음 보는 패턴이 나왔다"| RARE["rare<br/>L1 mlcategory, A3 error group"]
  Q -->|"같은 역할 동료와 다르다"| POP["population, over_field_name<br/>H5"]
  MET --> RULE["낮은 구간은 custom rule로 결과 제외"]
```

### 환경에 맞게 바꿀 값

JSON 본문에는 주석이 없어서 Kibana Dev Tools에 그대로 붙여 넣을 수 있습니다. 아래 값만 각자 환경에 맞게 바꾸세요.

| 항목 | 이 글의 예시 값 |
| --- | --- |
| 호스트 metrics index | `metrics-system.memory-*`, `metrics-system.cpu-*`, `metrics-system.filesystem-*`(Elastic Agent System integration) |
| MES 로그 index | `logs-mes-*` |
| 로그 레벨 field / 값 | `log.level` / `W`, `E`, `I` |
| MES 모듈 구분 field | `event.dataset` |
| 서버 역할 구분 | `host.name` 접두어 `mesap` |
| 설비 ID field | `labels.eqp_id` |
| APM 환경 | `service.environment: production` |
| 핵심 트랜잭션 | `TrackIn`, `TrackOut`, `LotStart` |
| 핵심 INFO 메시지 | `TRACK_OUT COMPLETED`, `HEARTBEAT RECEIVED` |

## 설계 원칙

### 사용률 변환

CPU, 메모리, 디스크 사용률은 원본에 `0.8123`처럼 0에서 1 사이 비율로 저장됩니다. 이 예시에서는 결과와 알림을 정수 백분율로 표시하기 위해 datafeed의 runtime field로 0에서 100 사이 정수로 바꿔 분석합니다. 소수점 첫째 자리에서 반올림하므로 `0.8123`은 `81`, `0.8150`은 `82`가 됩니다. 원본 index는 바뀌지 않습니다([runtime fields in datafeeds](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-configuring-transform)).

```java
if (!doc.containsKey('SOURCE_FIELD') || doc['SOURCE_FIELD'].size() == 0) { return; }
double v = doc['SOURCE_FIELD'].value;
emit(Math.round(v * 100.0));
```

- 메모리는 page cache를 뺀 `system.memory.actual.used.pct`를 씁니다. Kibana Infrastructure UI의 Memory Usage(%)와 같은 기준입니다([Host metrics](https://www.elastic.co/docs/reference/observability/observability-host-metrics)).
- System integration의 사용률 field는 `scaled_float`이고([field 정의](https://github.com/elastic/integrations/tree/main/packages/system/data_stream)), Fleet의 기본 `scaling_factor`는 1000입니다([mappings.ts](https://github.com/elastic/kibana/blob/main/x-pack/platform/plugins/shared/fleet/server/services/epm/elasticsearch/template/mappings.ts)). scaled_float은 값에 scaling factor를 곱해 가장 가까운 정수로 저장합니다([numeric field types](https://www.elastic.co/docs/reference/elasticsearch/mapping-reference/number)). 그래서 원본이 소수 넷째 자리까지 있으면 경계값에서 반올림이 두 번 일어납니다. `0.8149`는 `0.815`로 저장된 뒤 `82`가 됩니다.

```
GET metrics-system.memory-*/_mapping/field/system.memory.actual.used.pct
```

- **표시가 81에서 82로 바뀌어도 실제 사용률이 1%p 오른 것은 아닙니다.** [Elasticsearch 9.6.0에서 두 번 확인했습니다](https://github.com/Munsik/engineering-notes/tree/13c63002f80f364fa4bc7b86290696b5eff3948b/labs/editorial-103/rounding). 같은 입력 `0.8144`와 `0.8145`를 `double`에서 정수 백분율로 바꾸면 둘 다 81입니다. 배율이 1,000인 `scaled_float`에서는 문서 값이 각각 0.814와 0.815가 돼 81과 82로 갈렸습니다. 실제 차이는 0.01%p입니다.
- 0.8123과 0.8132는 차이가 0.09%p로 더 크지만 둘 다 81로 보였습니다. 작은 변화가 중요한 설비라면 원래 정밀도를 유지해 분석하고 화면에서만 반올림하세요. 이 시험으로 [결과 필터](#결과-필터)의 오탐 감소 효과나 anomaly score 변화를 판단할 수는 없습니다.
- metric function은 double로 바꿀 수 없는 값만 무시하므로, `long` runtime field도 그대로 분석됩니다([metric functions](https://www.elastic.co/docs/reference/machine-learning/ml-metric-functions)).

### Influencer와 상관 분석

influencer는 이상에 기여한 대상을 좁혀 보는 필드입니다([01장](../01-job-design/#influencer)). 이상에 기여한 influencer 값은 record 결과의 `influencers` 배열에 함께 저장됩니다([get records API](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-get-records)). 그래서 그 값으로 Anomaly Explorer에서 필터를 걸고, custom URL에 넣어 Discover나 APM으로 바로 넘길 수 있습니다([custom URLs](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-configuring-url)).

APM agent에서 log correlation을 켠 뒤 로그에 `trace.id`와 `transaction.id`가 남는지 확인하세요.

| 구분 | `trace.id` | `transaction.id` |
| --- | --- | --- |
| 범위 | 요청 하나가 여러 서비스를 거치는 전체 흐름([Traces](https://www.elastic.co/docs/solutions/observability/apm/traces)) | 한 서비스 안의 최상위 작업 단위. 요청 처리, 배치, 백그라운드 작업([Transactions](https://www.elastic.co/docs/solutions/observability/apm/transactions)) |
| 서비스 간 연결 | MES AP, DB 연동 서비스, 설비 I/F 서비스로 이어지는 로그와 에러를 값 하나로 묶습니다. | 서비스마다 값이 달라서 같은 요청이라도 서비스별로 나뉩니다. |
| 한 서비스 안에서 | 요청 하나를 트랜잭션 하나로 처리하면 transaction.id와 1:1입니다. | 요청 하나를 트랜잭션 하나로 처리하면 trace.id와 1:1입니다. |
| 조사 화면 | APM에서 전체 호출 흐름(waterfall)을 바로 봅니다. | 해당 서비스의 트랜잭션 하나를 봅니다. |

시나리오 2에서 재시도가 같은 trace에 속하면 L1 로그와 A3 에러를 `trace.id`로 연결합니다. 한 trace에 여러 트랜잭션이 있을 수 있으므로 어느 시도가 실패했는지는 `transaction.id`와 시각으로 구분하세요.

몇 시간씩 이어지는 배치라면 트랜잭션 하나로 범위를 좁히세요. 미들웨어가 trace context를 전달하지 않으면 다음 서비스가 새 trace를 시작할 수 있습니다([Traces](https://www.elastic.co/docs/solutions/observability/apm/traces)). 아래 query로 서비스별 ID 분포를 확인하세요.

```sql
FROM logs-mes-*, traces-apm*
| WHERE @timestamp >= NOW() - 1 day AND trace.id IS NOT NULL
| STATS tx = COUNT_DISTINCT(transaction.id), svc = COUNT_DISTINCT(service.name) BY trace.id
| STATS traces = COUNT(*), avg_tx = AVG(tx), max_tx = MAX(tx), avg_svc = AVG(svc), max_svc = MAX(svc)
```

```mermaid
flowchart TD
  S["위 ES|QL로 trace 구조 확인"] --> A{"job 입력이 개별 이벤트인가<br/>로그 한 줄, 에러 한 건"}
  A -->|"아니오: 집계 metrics, 호스트 metrics"| N["influencer에 넣지 않음<br/>이상 구간을 ES|QL로 조회"]
  A -->|예| B{"max_tx가 수백 이상인<br/>장시간 trace가 많은가"}
  B -->|예| T["transaction.id"]
  B -->|"아니오"| R["trace.id"]
  R --> M["bucket당 고유값 수로<br/>메모리 추정 후 생성"]
  T --> M
```

| 구분 | 대상 job | 처리 | 이유 |
| --- | --- | --- | --- |
| influencer로 포함 | L1 W/E 로그 패턴, A3 APM 에러 그룹 | `trace.id` 지정 | 로그 한 줄, 에러 한 건 단위로 분석합니다. 15분마다 서로 다른 ID가 몇 개인지 확인해 메모리를 추정하세요. |
| 조회로 연결 | Host 전체, L2, L3, A2, A4 | 이상 구간에서 trace.id를 따로 조회([ES\|QL](#이상-구간의-traceid-찾기)) | A2, A4는 1분 단위로 미리 집계된 APM metrics를 쓰는데 여기에는 trace.id가 없습니다([APM metrics](https://www.elastic.co/docs/solutions/observability/apm/metrics)). aggregation 입력 job은 집계 결과에 없는 influencer를 분석할 수 없습니다([aggregations](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-configuring-aggregation)). |

결과에서 `trace.id`를 찾을 때는 다음 제약을 고려하세요.

- influencer score는 특정 값을 가진 데이터를 빼고도 bucket이 여전히 이상한지를 따져서 정해지고, 통계적으로 의미 있는 값만 결과에 남습니다([View the results](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-ad-view-results), [04장](../04-reading-results/)). 결과에 `trace.id`가 있으면 해당 요청부터 살펴봅니다. 장애 원인을 판단하려면 그 요청의 span과 로그를 확인해야 합니다. 두드러진 trace가 없다면 서비스와 시간대로 범위를 좁힙니다.
- bucket 안의 influencer 값 종류가 많을수록 메모리가 늘어납니다([anomaly detection at scale](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/anomaly-detection-scale)). 만들기 전에 [메모리를 추정](#메모리-추정)하세요.
- influencer는 보통 3개면 충분하다고 안내되어 있는데([Run a job](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-ad-run-jobs)), L1과 A3는 4개가 됩니다. 이 두 job에만 예외로 둡니다.

| Job | influencers |
| --- | --- |
| H1~H6 Host | `host.name` |
| L1 W/E 로그 패턴 | `mlcategory`, `service.name`, `host.name`, `trace.id` |
| L2 로그량 | `service.name`, `log.level` |
| L3 Heartbeat | `labels.eqp_id`, `host.name`, `service.name` |
| A2 핵심 트랜잭션 | `service.name`, `transaction.name` |
| A3 APM 에러 | `service.name`, `error.grouping_key`, `host.name`, `trace.id` |
| A4 의존성 지연 | `service.name`, `span.destination.service.resource` |

`host.name`과 `service.name`은 모든 job에서 같은 field 이름을 씁니다. 여러 job을 함께 볼 때 같은 서버, 같은 서비스의 이상이 한 줄로 모이게 하기 위해서입니다. MES 로그의 `service.name` 값이 APM의 값과 같아야 이어지므로 먼저 확인하세요. A2에 `host.name`을 넣지 않은 건, composite aggregation source에 host.name을 더하면 throughput이 "서비스 전체"가 아니라 "호스트별" 값으로 바뀌기 때문입니다.

### 분할 방식과 bucket span

| 원칙 | 내용 |
| --- | --- |
| 대상별 독립 baseline | `partition_field_name` 값마다 완전히 따로 baseline을 만듭니다([create job API](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-put-job)). |
| 집단 비교 | `over_field_name`(population)은 집단의 전형적인 모습과 다른 개체를 찾고, 개체별 분석보다 메모리 효율이 좋습니다. 개체가 10개 미만이면 맞지 않습니다([at scale](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/anomaly-detection-scale), [Run a job](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-ad-run-jobs)). |
| bucket span | 대부분 15분입니다. 고르는 기준은 [02장](../02-bucket-span-and-data/#bucket-span)을 보세요. |
| 역할별 분리 | 서버 역할이나 데이터 성격이 다르면 datafeed query로 job을 나눕니다([at scale](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/anomaly-detection-scale)). |

### 결과 필터

CPU 사용률이 5%에서 15%로 바뀌었다는 사실만으로 작업을 중단할 이유는 없습니다. 같은 시간의 처리 지연과 대기열을 확인하세요. Kibana 9.6.0의 [CPU 대기 비율 작업](https://github.com/elastic/kibana/blob/v9.6.0/x-pack/platform/plugins/shared/ml/server/models/data_recognizer/modules/metricbeat_system_ecs/ml/high_mean_cpu_iowait_ecs.json)은 `high_mean`의 실제 값이 0.25 미만일 때, [파일 시스템 사용률 작업](https://github.com/elastic/kibana/blob/v9.6.0/x-pack/platform/plugins/shared/ml/server/models/data_recognizer/modules/metricbeat_system_ecs/ml/max_disk_utilization_ecs.json)은 `max`가 0.75 미만일 때 `skip_result`를 적용합니다. 각각의 작업에 들어 있는 예입니다. [05의 예외 처리](../05-noise-and-exceptions/#custom-rule)를 참고해 현장의 지연 기준으로 다시 시험하세요.

### 학습 기간과 계획 정지

- APM 기본 job도 최근 4주 데이터로 학습을 시작합니다([APM과 ML](https://www.elastic.co/docs/solutions/observability/apm/machine-learning)). 이 글도 4~8주 전부터 학습을 시작하고, alert 임계 score는 학습 결과를 본 뒤 정합니다. 학습 기간 기준은 [02장](../02-bucket-span-and-data/#학습에-필요한-데이터-양)을 보세요.
- 정기 PM, 휴무, 셧다운처럼 미리 아는 정지는 calendar에 등록합니다([05장](../05-noise-and-exceptions/#calendar와-scheduled-event)). 뒤의 workflow는 담당자가 "계획 정지"라고 답하면 이 calendar에 이벤트를 자동으로 넣습니다.

## Host metrics job

### H1. 메모리 사용률 `mes-host-memory-pct`

시나리오 4의 서버가 메모리 부족으로 멈추기 전에 다른 서버보다 먼저 사용률이 올랐는지 확인합니다.

`high_mean`으로 15분 평균이 평소보다 높게 유지되는 경우를, `max`로 15분 안의 순간 피크를 봅니다. 두 function을 한 job에 두는 예는 공식 문서에도 있습니다([metric functions](https://www.elastic.co/docs/reference/machine-learning/ml-metric-functions)). `max`는 낮은 값도 이상으로 보므로 결과 필터로 낮은 구간을 뺍니다.

```json
PUT _ml/anomaly_detectors/mes-host-memory-pct
{
  "description": "[Host] 메모리 사용률(%, 정수 반올림) 이상: 지속 상승(high_mean) + 순간 피크(max)",
  "groups": ["mes-host-metrics", "mes-all"],
  "analysis_config": {
    "bucket_span": "15m",
    "detectors": [
      {
        "detector_description": "지속 상승: high_mean(memory_used_pct) partition host.name",
        "function": "high_mean",
        "field_name": "memory_used_pct",
        "partition_field_name": "host.name",
        "custom_rules": [
          { "actions": ["skip_result"], "conditions": [{ "applies_to": "actual", "operator": "lt", "value": 70 }] }
        ]
      },
      {
        "detector_description": "순간 피크: max(memory_used_pct) partition host.name",
        "function": "max",
        "field_name": "memory_used_pct",
        "partition_field_name": "host.name",
        "custom_rules": [
          { "actions": ["skip_result"], "conditions": [{ "applies_to": "actual", "operator": "lt", "value": 80 }] }
        ]
      }
    ],
    "influencers": ["host.name"]
  },
  "analysis_limits": { "model_memory_limit": "128mb" },
  "data_description": { "time_field": "@timestamp" },
  "model_plot_config": { "enabled": true, "annotations_enabled": true },
  "results_retention_days": 60,
  "custom_settings": { "unit": "percent 0-100, rounded to integer" },
  "datafeed_config": {
    "datafeed_id": "datafeed-mes-host-memory-pct",
    "indices": ["metrics-system.memory-*"],
    "query": { "bool": { "filter": [{ "exists": { "field": "system.memory.actual.used.pct" } }] } },
    "runtime_mappings": {
      "memory_used_pct": {
        "type": "long",
        "script": {
          "source": "if (!doc.containsKey('system.memory.actual.used.pct') || doc['system.memory.actual.used.pct'].size() == 0) { return; } double v = doc['system.memory.actual.used.pct'].value; emit(Math.round(v * 100.0));"
        }
      }
    },
    "query_delay": "120s",
    "delayed_data_check_config": { "enabled": true }
  }
}
```

- API로 만들면 model plot은 기본으로 꺼져 있습니다([create job API](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-put-job)). 이 job은 켜 두었지만, 호스트가 많다면 끄세요. model plot은 대상마다 결과 문서를 추가로 만듭니다([at scale](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/anomaly-detection-scale)).
- `query_delay` 기본값은 60~120초입니다. 늦게 들어오는 데이터는 [02장](../02-bucket-span-and-data/#늦게-들어오는-데이터)을 보세요.

### H2. CPU 사용률 `mes-host-cpu-pct`

Lot 처리와 보고서 배치가 겹칠 때는 같은 요일과 시간대에 CPU 사용률이 얼마나 올랐는지 비교하세요.

`system.cpu.total.norm.pct`는 Idle과 IOWait를 뺀 CPU 사용 비율을 코어 수로 정규화한 값입니다([Host metrics](https://www.elastic.co/docs/reference/observability/observability-host-metrics)).

```json
PUT _ml/anomaly_detectors/mes-host-cpu-pct
{
  "description": "[Host] CPU 사용률(%, 정수 반올림) 이상: 지속 상승(high_mean) + 순간 피크(max)",
  "groups": ["mes-host-metrics", "mes-all"],
  "analysis_config": {
    "bucket_span": "15m",
    "detectors": [
      {
        "detector_description": "지속 상승: high_mean(cpu_used_pct) partition host.name",
        "function": "high_mean",
        "field_name": "cpu_used_pct",
        "partition_field_name": "host.name",
        "custom_rules": [
          { "actions": ["skip_result"], "conditions": [{ "applies_to": "actual", "operator": "lt", "value": 50 }] }
        ]
      },
      {
        "detector_description": "순간 피크: max(cpu_used_pct) partition host.name",
        "function": "max",
        "field_name": "cpu_used_pct",
        "partition_field_name": "host.name",
        "custom_rules": [
          { "actions": ["skip_result"], "conditions": [{ "applies_to": "actual", "operator": "lt", "value": 80 }] }
        ]
      }
    ],
    "influencers": ["host.name"]
  },
  "analysis_limits": { "model_memory_limit": "128mb" },
  "data_description": { "time_field": "@timestamp" },
  "model_plot_config": { "enabled": true, "annotations_enabled": true },
  "results_retention_days": 60,
  "custom_settings": { "unit": "percent 0-100, rounded to integer" },
  "datafeed_config": {
    "datafeed_id": "datafeed-mes-host-cpu-pct",
    "indices": ["metrics-system.cpu-*"],
    "query": { "bool": { "filter": [{ "exists": { "field": "system.cpu.total.norm.pct" } }] } },
    "runtime_mappings": {
      "cpu_used_pct": {
        "type": "long",
        "script": {
          "source": "if (!doc.containsKey('system.cpu.total.norm.pct') || doc['system.cpu.total.norm.pct'].size() == 0) { return; } double v = doc['system.cpu.total.norm.pct'].value; emit(Math.round(v * 100.0));"
        }
      }
    },
    "query_delay": "120s",
    "delayed_data_check_config": { "enabled": true }
  }
}
```

### H3. CPU iowait `mes-host-iowait-pct`

시나리오 3에서는 DB 서버의 I/O 대기 비율(iowait)이 오른 시각을 Track-in 지연이 시작된 시각과 비교합니다.

Elastic 제공 job `high_mean_cpu_iowait_ecs`와 같은 구조입니다([Metricbeat 제공 job](https://www.elastic.co/docs/reference/machine-learning/ootb-ml-jobs-metricbeat)). % 표시를 위해 코어 수로 정규화된 `system.cpu.iowait.norm.pct`를 씁니다.

```json
PUT _ml/anomaly_detectors/mes-host-iowait-pct
{
  "description": "[Host] CPU iowait(%, 정수 반올림) 이상 상승: 디스크 I/O 병목",
  "groups": ["mes-host-metrics", "mes-all"],
  "analysis_config": {
    "bucket_span": "10m",
    "detectors": [
      {
        "detector_description": "high_mean(iowait_pct) partition host.name",
        "function": "high_mean",
        "field_name": "iowait_pct",
        "partition_field_name": "host.name",
        "custom_rules": [
          { "actions": ["skip_result"], "conditions": [{ "applies_to": "actual", "operator": "lt", "value": 10 }] }
        ]
      }
    ],
    "influencers": ["host.name"]
  },
  "analysis_limits": { "model_memory_limit": "64mb" },
  "data_description": { "time_field": "@timestamp" },
  "model_plot_config": { "enabled": true, "annotations_enabled": true },
  "results_retention_days": 60,
  "datafeed_config": {
    "datafeed_id": "datafeed-mes-host-iowait-pct",
    "indices": ["metrics-system.cpu-*"],
    "query": { "bool": { "filter": [{ "exists": { "field": "system.cpu.iowait.norm.pct" } }] } },
    "runtime_mappings": {
      "iowait_pct": {
        "type": "long",
        "script": {
          "source": "if (!doc.containsKey('system.cpu.iowait.norm.pct') || doc['system.cpu.iowait.norm.pct'].size() == 0) { return; } double v = doc['system.cpu.iowait.norm.pct'].value; emit(Math.round(v * 100.0));"
        }
      }
    },
    "query_delay": "120s"
  }
}
```

`system.cpu.iowait.norm.pct`가 수집되지 않는다면 아래 script로 바꾸고, query의 `exists` 대상을 `system.cpu.iowait.pct`로 바꿉니다. Kibana도 iowait %를 `iowait.pct ÷ 코어 수`로 계산합니다([Host metrics](https://www.elastic.co/docs/reference/observability/observability-host-metrics)).

```java
if (!doc.containsKey('system.cpu.iowait.pct') || doc['system.cpu.iowait.pct'].size() == 0 || doc['system.cpu.cores'].size() == 0) { return; }
double v = doc['system.cpu.iowait.pct'].value / doc['system.cpu.cores'].value;
emit(Math.round(v * 100.0));
```

### H4. 디스크 사용률 `mes-host-disk-used-pct`

로그나 덤프 파일이 갑자기 늘면 어느 마운트 포인트가 먼저 차는지 확인합니다.

Elastic 제공 job `max_disk_utilization_ecs`와 같은 구조에 마운트 포인트 분할을 더했습니다. 서서히 차오르는 추세는 모델이 새로운 정상으로 학습할 수 있으므로, 용량 관리는 고정 임계값 알림이나 forecast와 같이 운영하세요([07장 용량 추세 예측](../07-scenarios/#용량-추세-예측)).

```json
PUT _ml/anomaly_detectors/mes-host-disk-used-pct
{
  "description": "[Host] 디스크 사용률(%, 정수 반올림) 급증: host + mount point별",
  "groups": ["mes-host-metrics", "mes-all"],
  "analysis_config": {
    "bucket_span": "15m",
    "detectors": [
      {
        "detector_description": "max(fs_used_pct) by mount_point partition host.name",
        "function": "max",
        "field_name": "fs_used_pct",
        "by_field_name": "system.filesystem.mount_point",
        "partition_field_name": "host.name",
        "custom_rules": [
          { "actions": ["skip_result"], "conditions": [{ "applies_to": "actual", "operator": "lt", "value": 75 }] }
        ]
      }
    ],
    "influencers": ["host.name", "system.filesystem.mount_point"]
  },
  "analysis_limits": { "model_memory_limit": "128mb" },
  "data_description": { "time_field": "@timestamp" },
  "model_plot_config": { "enabled": false },
  "results_retention_days": 60,
  "datafeed_config": {
    "datafeed_id": "datafeed-mes-host-disk-used-pct",
    "indices": ["metrics-system.filesystem-*"],
    "query": {
      "bool": {
        "filter": [{ "exists": { "field": "system.filesystem.used.pct" } }],
        "must_not": [{ "terms": { "system.filesystem.type": ["tmpfs", "devtmpfs", "overlay", "squashfs"] } }]
      }
    },
    "runtime_mappings": {
      "fs_used_pct": {
        "type": "long",
        "script": {
          "source": "if (!doc.containsKey('system.filesystem.used.pct') || doc['system.filesystem.used.pct'].size() == 0) { return; } double v = doc['system.filesystem.used.pct'].value; emit(Math.round(v * 100.0));"
        }
      }
    },
    "query_delay": "120s"
  }
}
```

### H5. 같은 역할 서버 중 다른 장비 `mes-host-peer-outlier`

시나리오 4처럼 한 서버만 평소에도 사용률이 높다면 그 서버의 이력만으로는 차이가 드러나지 않습니다. 같은 역할의 서버와 비교한 뒤 설정과 세션 분포를 확인하세요.

이 예시에서는 같은 역할의 장비가 10대 이상이면 population 분석을 적용합니다([01장](../01-job-design/#partition-by-over)).

```json
PUT _ml/anomaly_detectors/mes-host-peer-outlier
{
  "description": "[Host] 같은 역할 서버 집단 대비 CPU/메모리 이상 장비 (population)",
  "groups": ["mes-host-metrics", "mes-all"],
  "analysis_config": {
    "bucket_span": "15m",
    "detectors": [
      {
        "detector_description": "high_mean(cpu_used_pct) over host.name",
        "function": "high_mean",
        "field_name": "cpu_used_pct",
        "over_field_name": "host.name",
        "custom_rules": [
          { "actions": ["skip_result"], "conditions": [{ "applies_to": "actual", "operator": "lt", "value": 50 }] }
        ]
      },
      {
        "detector_description": "high_mean(memory_used_pct) over host.name",
        "function": "high_mean",
        "field_name": "memory_used_pct",
        "over_field_name": "host.name",
        "custom_rules": [
          { "actions": ["skip_result"], "conditions": [{ "applies_to": "actual", "operator": "lt", "value": 70 }] }
        ]
      }
    ],
    "influencers": ["host.name"]
  },
  "analysis_limits": { "model_memory_limit": "64mb" },
  "data_description": { "time_field": "@timestamp" },
  "model_plot_config": { "enabled": false },
  "results_retention_days": 60,
  "datafeed_config": {
    "datafeed_id": "datafeed-mes-host-peer-outlier",
    "indices": ["metrics-system.cpu-*", "metrics-system.memory-*"],
    "query": { "bool": { "filter": [{ "prefix": { "host.name": "mesap" } }] } },
    "runtime_mappings": {
      "cpu_used_pct": {
        "type": "long",
        "script": {
          "source": "if (!doc.containsKey('system.cpu.total.norm.pct') || doc['system.cpu.total.norm.pct'].size() == 0) { return; } double v = doc['system.cpu.total.norm.pct'].value; emit(Math.round(v * 100.0));"
        }
      },
      "memory_used_pct": {
        "type": "long",
        "script": {
          "source": "if (!doc.containsKey('system.memory.actual.used.pct') || doc['system.memory.actual.used.pct'].size() == 0) { return; } double v = doc['system.memory.actual.used.pct'].value; emit(Math.round(v * 100.0));"
        }
      }
    },
    "query_delay": "120s"
  }
}
```

### H6. 수집 단절 `mes-host-telemetry-gap`

시나리오 1에서 CPU 사용률이 평소와 같아도 마지막 측정 시각이 Track-out 중단 전이라면 지금 상태를 알 수 없습니다.

호스트별 metrics 문서 수의 급감을 `low_count`로 봅니다([count functions](https://www.elastic.co/docs/reference/machine-learning/ml-count-functions)). 폐기한 호스트는 model prune window(기본 30일) 동안 계속 이상으로 나올 수 있어서([create job API](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-put-job)), filter list로 뺍니다.

```json
PUT _ml/filters/mes_retired_hosts
{
  "description": "폐기 또는 장기 정지 호스트 (수집 단절 알림 제외)",
  "items": ["placeholder-host-01"]
}
```

```json
PUT _ml/anomaly_detectors/mes-host-telemetry-gap
{
  "description": "[Host] 수집 단절: host별 metrics 문서 수 급감",
  "groups": ["mes-host-metrics", "mes-all"],
  "analysis_config": {
    "bucket_span": "10m",
    "detectors": [
      {
        "detector_description": "low_count partition host.name",
        "function": "low_count",
        "partition_field_name": "host.name",
        "custom_rules": [
          { "actions": ["skip_result"], "scope": { "host.name": { "filter_id": "mes_retired_hosts", "filter_type": "include" } } }
        ]
      }
    ],
    "influencers": ["host.name"]
  },
  "analysis_limits": { "model_memory_limit": "64mb" },
  "data_description": { "time_field": "@timestamp" },
  "model_plot_config": { "enabled": false },
  "results_retention_days": 60,
  "datafeed_config": {
    "datafeed_id": "datafeed-mes-host-telemetry-gap",
    "indices": ["metrics-system.cpu-*"],
    "query": { "match_all": {} },
    "query_delay": "120s"
  }
}
```

호스트를 폐기하면 filter에 추가합니다.

```json
POST _ml/filters/mes_retired_hosts/_update
{ "add_items": ["retired-host-02"] }
```

## MES 로그 job

### L1. W/E 로그 패턴 `mes-log-we-patterns`

시나리오 2에서 같은 경고가 수천 번 반복되면 새로 나타난 에러가 묻히기 쉽습니다. 반복 횟수와 드문 패턴을 따로 봅니다.


- 비슷한 메시지를 묶은 category(`mlcategory`)별로 `high_count`(급증)와 `rare`(처음 보거나 드문 패턴)를 봅니다([categorization](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-configuring-categories)).
- Kibana Logs 제공 job처럼 모듈(`event.dataset`)별로 category를 따로 만들고, 분류가 잘 안 되는 모듈은 `stop_on_warn`으로 뺍니다([logs_ui_categories](https://github.com/elastic/kibana/tree/main/x-pack/platform/plugins/shared/ml/server/models/data_recognizer/modules/logs_ui_categories/ml), [07장](../07-scenarios/#로그-메시지-패턴-급증)).
- Lot ID처럼 매번 바뀌는 값은 `categorization_filters`로 지워야 category가 쓸데없이 늘지 않습니다. 정규식은 예시입니다.
- 기본 tokenizer는 영어 로그 기준입니다. 한국어가 섞인 로그라면 `categorization_analyzer`를 따로 정의하고 결과를 확인하세요([06장 제약사항](../06-operations/#알아-둘-제약사항)).
- `rare`는 최소 20 bucket의 학습 기간이 필요합니다([rare functions](https://www.elastic.co/docs/reference/machine-learning/ml-rare-functions)).

```json
PUT _ml/anomaly_detectors/mes-log-we-patterns
{
  "description": "[Log] MES W/E 로그 패턴 급증(high_count) + 신규/희귀 패턴(rare), 모듈별 categorization",
  "groups": ["mes-logs", "mes-all"],
  "analysis_config": {
    "bucket_span": "15m",
    "categorization_field_name": "message",
    "categorization_filters": [
      "\\b[A-Z]{2,4}\\d{6,}\\b",
      "\\b\\d{4}-\\d{2}-\\d{2}[ T]\\d{2}:\\d{2}:\\d{2}(\\.\\d+)?\\b"
    ],
    "per_partition_categorization": { "enabled": true, "stop_on_warn": true },
    "detectors": [
      {
        "detector_description": "패턴 급증: high_count by mlcategory partition event.dataset",
        "function": "high_count",
        "by_field_name": "mlcategory",
        "partition_field_name": "event.dataset",
        "use_null": true,
        "custom_rules": [
          { "actions": ["skip_result"], "conditions": [{ "applies_to": "actual", "operator": "lt", "value": 5 }] }
        ]
      },
      {
        "detector_description": "신규/희귀 패턴: rare by mlcategory partition event.dataset",
        "function": "rare",
        "by_field_name": "mlcategory",
        "partition_field_name": "event.dataset",
        "use_null": true
      }
    ],
    "influencers": ["mlcategory", "service.name", "host.name", "trace.id"]
  },
  "analysis_limits": { "model_memory_limit": "256mb", "categorization_examples_limit": 4 },
  "data_description": { "time_field": "@timestamp" },
  "model_plot_config": { "enabled": false },
  "results_index_name": "mes-log-we-patterns",
  "results_retention_days": 60,
  "datafeed_config": {
    "datafeed_id": "datafeed-mes-log-we-patterns",
    "indices": ["logs-mes-*"],
    "query": { "bool": { "filter": [{ "terms": { "log.level": ["W", "E"] } }] } },
    "query_delay": "120s",
    "delayed_data_check_config": { "enabled": true }
  }
}
```

### L2. 서비스별, 레벨별 로그량 `mes-log-rate-by-level`

INFO 로그가 끊기면 같은 서비스의 다른 레벨과 H6 수집 기록을 대조하세요. 모든 레벨의 로그가 끊겨도 수집 지연과 프로세스 종료를 구분해야 합니다.

건수만 필요하므로 composite aggregation으로 미리 집계해 읽습니다([aggregations](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-configuring-aggregation), [02장](../02-bucket-span-and-data/#sparse-데이터와-aggregation-입력)). 이 설정에서는 W/E 급감을 탐지 대상에서 뺍니다. 오류가 줄었는지는 처리량과 함께 확인하세요. aggregation 입력 datafeed의 `frequency`는 date_histogram 간격으로 나누어떨어져야 합니다([create job API](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-put-job)).

```json
PUT _ml/filters/mes_warn_error_levels
{
  "description": "W/E 레벨: 로그량 급감 알림에서 제외",
  "items": ["W", "E"]
}
```

```json
PUT _ml/anomaly_detectors/mes-log-rate-by-level
{
  "description": "[Log] 서비스별, 레벨별 로그량 급증(high_count) / 급감(low_count)",
  "groups": ["mes-logs", "mes-all"],
  "analysis_config": {
    "bucket_span": "15m",
    "summary_count_field_name": "doc_count",
    "detectors": [
      {
        "detector_description": "급증: high_count by log.level partition service.name",
        "function": "high_count",
        "by_field_name": "log.level",
        "partition_field_name": "service.name"
      },
      {
        "detector_description": "급감: low_count by log.level partition service.name (W/E 제외)",
        "function": "low_count",
        "by_field_name": "log.level",
        "partition_field_name": "service.name",
        "custom_rules": [
          { "actions": ["skip_result"], "scope": { "log.level": { "filter_id": "mes_warn_error_levels", "filter_type": "include" } } }
        ]
      }
    ],
    "influencers": ["service.name", "log.level"]
  },
  "analysis_limits": { "model_memory_limit": "64mb" },
  "data_description": { "time_field": "@timestamp" },
  "model_plot_config": { "enabled": false },
  "results_retention_days": 60,
  "datafeed_config": {
    "datafeed_id": "datafeed-mes-log-rate-by-level",
    "indices": ["logs-mes-*"],
    "query": { "match_all": {} },
    "aggregations": {
      "buckets": {
        "composite": {
          "size": 1000,
          "sources": [
            { "time_bucket": { "date_histogram": { "field": "@timestamp", "fixed_interval": "15m", "time_zone": "UTC" } } },
            { "service.name": { "terms": { "field": "service.name" } } },
            { "log.level": { "terms": { "field": "log.level" } } }
          ]
        },
        "aggregations": {
          "@timestamp": { "max": { "field": "@timestamp" } }
        }
      }
    },
    "frequency": "15m",
    "chunking_config": { "mode": "manual", "time_span": "1d" },
    "query_delay": "120s"
  }
}
```

### L3. 핵심 INFO 메시지 끊김 `mes-log-heartbeat-drop`

정상 가동 중에도 수집이 늦으면 Track-out 기록이 끊겨 보입니다. 같은 15분의 MES 원장과 설비별 수신 기록, 호스트 수집 상태(H6)를 대조하세요. 원장에 생산 실적이 계속 쌓이면 재시작을 보류하고 로그 전달 경로부터 확인합니다.

이 설정은 설비별로 두 메시지를 합쳐 `low_count`를 계산합니다. Heartbeat가 계속 오면 Track-out만 끊긴 사실을 놓칠 수 있습니다. 두 신호를 따로 확인하려면 메시지별로 작업을 나누세요.

```json
PUT _ml/anomaly_detectors/mes-log-heartbeat-drop
{
  "description": "[Log] 핵심 INFO 메시지(Track-out 완료 등) 설비별 급감/끊김",
  "groups": ["mes-logs", "mes-all"],
  "analysis_config": {
    "bucket_span": "15m",
    "detectors": [
      { "detector_description": "low_count partition labels.eqp_id", "function": "low_count", "partition_field_name": "labels.eqp_id" }
    ],
    "influencers": ["labels.eqp_id", "host.name", "service.name"]
  },
  "analysis_limits": { "model_memory_limit": "64mb" },
  "data_description": { "time_field": "@timestamp" },
  "model_plot_config": { "enabled": false },
  "results_retention_days": 60,
  "datafeed_config": {
    "datafeed_id": "datafeed-mes-log-heartbeat-drop",
    "indices": ["logs-mes-*"],
    "query": {
      "bool": {
        "filter": [{ "term": { "log.level": "I" } }],
        "should": [
          { "match_phrase": { "message": "TRACK_OUT COMPLETED" } },
          { "match_phrase": { "message": "HEARTBEAT RECEIVED" } }
        ],
        "minimum_should_match": 1
      }
    },
    "query_delay": "120s"
  }
}
```

## APM job

### A1. APM 기본 job

- Kibana **Applications**에서 **Anomaly detection** → **Create Job** → 환경 선택 순서로 만듭니다. job은 환경 단위로 생기고 최근 4주 데이터로 학습을 시작합니다([APM과 ML](https://www.elastic.co/docs/solutions/observability/apm/machine-learning)).
- 서비스 상태 표시는 트랜잭션 유형이 `request`나 `page-load`일 때만 나옵니다.
- Elastic Stack 9.6부터 새 APM 트랜잭션 작업에는 건수 급감을 찾는 `low_count`가 포함됩니다(GA). 기존 작업은 업그레이드해도 바뀌지 않습니다. 먼저 `analysis_config.detectors`를 확인하세요. 이미 있다면 작업을 유지하세요. 빠진 탐지기를 추가하려면 해당 환경의 작업을 삭제하고 다시 만들어야 합니다. 기존 결과와 모델은 사라집니다. 기존 경보 규칙 중 급감도 감지할 규칙에서 **Detector types**의 low transaction count를 선택하고 저장하세요. 9.5 이하이거나 기존 모델을 보존해야 한다면 아래 A2로 주요 트랜잭션을 따로 조사할 수 있습니다([Detect low transaction counts](https://www.elastic.co/docs/solutions/observability/apm/machine-learning#apm-ml-low-transaction-count)).

### A2. 핵심 MES 트랜잭션 `mes-apm-key-tx`

시나리오 1과 3에서 A2는 서비스별로 Track-in, Track-out, Lot Start를 따로 봅니다. 아래 [`composite` 집계](https://www.elastic.co/docs/reference/aggregations/search-aggregations-bucket-composite-aggregation)는 1분 단위로 `service.name`과 `transaction.name`이 같은 APM 메트릭 문서를 묶습니다. 두 라인이 모두 `mes-core`에서 `TrackOut`을 처리한다면 1라인의 요청이 늘어 2라인의 감소분을 가릴 수 있습니다.

**A2에서 건수 급감 경보가 없어도 2라인을 확인하세요.** 같은 15분 동안 MES 원장에 남은 2라인의 완료 실적과 해당 설비의 `labels.eqp_id`로 찾은 `TRACK_OUT COMPLETED` 수신 기록을 대조하세요. L3는 설비별로 Heartbeat까지 합산하므로 이때는 원본 로그에서 완료 메시지만 골라 봅니다.

[집계 키를 확인한 합성 실험](https://github.com/Munsik/engineering-notes/tree/4cf6815698da8f344f784ed2fb2b49beec938d00/labs/editorial-103/lines-and-handlers)에서는 완료 한 건을 문서 하나로 두고 15분 동안 매분 두 라인에 한 건씩 배정했습니다. 2라인의 표지만 모두 1라인으로 바꾸면 2라인의 기록은 15건에서 0건으로 줄어듭니다. 그런데 서비스와 거래 이름으로 묶은 결과는 매분 두 건으로 같았습니다. Elasticsearch 9.6.0 체험판에서 두 번 확인한 집계 결과입니다. 실제 생산 중단이나 ML 경보 발생 여부는 시험하지 않았습니다.

Elastic APM 제공 job의 detector 4종(Latency, Throughput, 실패율, 건수 급감)을 트랜잭션 이름 단위로 적용했습니다([apm_transaction](https://github.com/elastic/kibana/tree/main/x-pack/platform/plugins/shared/ml/server/models/data_recognizer/modules/apm_transaction/ml), [07장](../07-scenarios/#apm-서비스-핵심-지표-4종)). 원본은 1분 단위로 미리 집계된 APM transaction metrics이고, Latency 단위는 마이크로초입니다. 트랜잭션 종류가 APM Server 한도를 넘으면 초과분이 `_other`로 묶이므로([APM metrics](https://www.elastic.co/docs/solutions/observability/apm/metrics)), 핵심 트랜잭션 이름이 그대로 남아 있는지 먼저 확인하세요.

아래 `bucket_script`는 서비스와 트랜잭션 이름별로 매분 실패 건수를 성공과 실패 건수의 합으로 나눠 백분율로 표시합니다. `unknown`과 결과 필드가 없는 문서는 분모에서 빠집니다. 분모가 0이면 스크립트는 0을 반환합니다. 이때 실패율은 계산할 수 없습니다.

분모를 확인할 때는 아래 `bucket_script`의 [`_count` 경로](https://www.elastic.co/docs/reference/aggregations/pipeline)를 따라가세요. `error_count>_count`는 실패 조건에 일치하는 버킷의 `doc_count`입니다. 이름이 비슷한 `actual_error_count`는 [`value_count`](https://www.elastic.co/docs/reference/aggregations/search-aggregations-metrics-valuecount-aggregation)로 `event.outcome`의 값 개수를 세며, 이 계산식에는 쓰이지 않습니다.

집계 문서에 [`_doc_count`](https://www.elastic.co/docs/reference/elasticsearch/mapping-reference/mapping-doc-count-field)가 있으면 버킷에는 그 값만큼 더해지고, 없으면 문서당 1이 더해집니다. 실패율을 요청 기준으로 읽으려면 각 문서가 한 가지 결과만 담고 그 건수가 실제 요청 수와 맞는지 먼저 대조하세요.

[Elasticsearch 9.6.0 체험판에서 실패율 계산만 따로 시험했습니다](https://github.com/Munsik/engineering-notes/blob/7bc4d8445d27ec9348af8d4511ab7f31762d1642/labs/editorial-103/weights-and-windows/compare.py). 실패 문서와 성공 문서를 한 건씩 두고 각 문서가 나타내는 요청 수를 1건과 9건에서 9건과 1건으로 바꾼 뒤 복원했습니다. 두 번 모두 실패 필드 값은 하나였지만 실패율은 10% → 90% → 10%로 바뀌었습니다. 합성 문서 두 건을 집계한 결과입니다. 실제 APM 데이터가 요청 수를 보존하는지는 수집 전 기록과 대조해야 합니다.

[계산식만 따로 시험한 두 회차](https://github.com/Munsik/engineering-notes/tree/f95f59832597db5931dca9d899a0a9f044f76af4/labs/editorial-103/pipeline-and-outcomes)에는 2라인의 합성 문서 두 건을 썼습니다. 두 건 모두 성공하면 0/2로 0%입니다. 같은 ID 두 건을 모두 `unknown`으로 바꾸면 분모가 0인데도 스크립트는 0을 반환했습니다. 성공과 실패가 한 건씩이면 50%, 두 건 모두 성공으로 되돌리면 0%였습니다. Elasticsearch 9.6.0에서 두 번 모두 같았습니다. 정상으로 판정하기 전에 원본에서 성공·실패 건수와 결과 미상 건수를 확인하세요.

1분마다 계산한 실패율을 단순 평균하면 요청이 적은 분도 같은 비중을 갖습니다. [별도 합성 실험](https://github.com/Munsik/engineering-notes/blob/2df7877487338cc697b3b181bab662732e551894/labs/editorial-103/versions-and-rates/compare.py)에서 한 거래 유형의 요청 103건을 Elasticsearch 9.6.0으로 두 번 집계했습니다. 처음 4분은 매분 한 건씩 실패했고 나머지 11분은 매분 아홉 건씩 모두 성공했습니다. 두 번 모두 분별 실패율의 평균은 26.67%(4/15), 전체 요청 중 실패율은 3.88%(4/103)였습니다. 20%를 넘는 쪽은 분별 평균뿐입니다. 요청 기준으로 판단하려면 같은 구간의 총 실패 건수를 결과가 확인된 전체 요청 수로 나누세요. 이 비교에서는 ML 작업을 실행하지 않았습니다.

```json
PUT _ml/anomaly_detectors/mes-apm-key-tx
{
  "description": "[APM] 핵심 MES 트랜잭션: Latency 상승, Throughput 변화, 실패율 상승, 건수 급감",
  "groups": ["mes-apm", "mes-all"],
  "analysis_config": {
    "bucket_span": "15m",
    "summary_count_field_name": "doc_count",
    "detectors": [
      {
        "detector_description": "Latency 상승 (us): high_mean by transaction.name partition service.name",
        "function": "high_mean",
        "field_name": "transaction_latency",
        "by_field_name": "transaction.name",
        "partition_field_name": "service.name"
      },
      {
        "detector_description": "Throughput 변화 (tpm): mean by transaction.name partition service.name",
        "function": "mean",
        "field_name": "transaction_throughput",
        "by_field_name": "transaction.name",
        "partition_field_name": "service.name"
      },
      {
        "detector_description": "실패율 상승 (%): high_mean by transaction.name partition service.name",
        "function": "high_mean",
        "field_name": "failed_transaction_rate",
        "by_field_name": "transaction.name",
        "partition_field_name": "service.name"
      },
      {
        "detector_description": "건수 급감: low_count by transaction.name partition service.name",
        "function": "low_count",
        "by_field_name": "transaction.name",
        "partition_field_name": "service.name"
      }
    ],
    "influencers": ["service.name", "transaction.name"]
  },
  "analysis_limits": { "model_memory_limit": "64mb" },
  "data_description": { "time_field": "@timestamp" },
  "model_plot_config": { "enabled": true, "annotations_enabled": true },
  "results_retention_days": 60,
  "datafeed_config": {
    "datafeed_id": "datafeed-mes-apm-key-tx",
    "indices": ["metrics-apm.transaction.1m-*"],
    "query": {
      "bool": {
        "filter": [
          { "term": { "processor.event": "metric" } },
          { "term": { "metricset.name": "transaction" } },
          { "term": { "service.environment": "production" } },
          { "terms": { "transaction.name": ["TrackIn", "TrackOut", "LotStart"] } }
        ]
      }
    },
    "chunking_config": { "mode": "off" },
    "frequency": "5m",
    "query_delay": "120s",
    "aggregations": {
      "buckets": {
        "composite": {
          "size": 5000,
          "sources": [
            { "date": { "date_histogram": { "field": "@timestamp", "fixed_interval": "60s" } } },
            { "service.name": { "terms": { "field": "service.name" } } },
            { "transaction.name": { "terms": { "field": "transaction.name" } } }
          ]
        },
        "aggs": {
          "@timestamp": { "max": { "field": "@timestamp" } },
          "transaction_throughput": { "rate": { "unit": "minute" } },
          "transaction_latency": { "avg": { "field": "transaction.duration.histogram" } },
          "error_count": {
            "filter": { "term": { "event.outcome": "failure" } },
            "aggs": { "actual_error_count": { "value_count": { "field": "event.outcome" } } }
          },
          "success_count": { "filter": { "term": { "event.outcome": "success" } } },
          "failed_transaction_rate": {
            "bucket_script": {
              "buckets_path": { "failure_count": "error_count>_count", "success_count": "success_count>_count" },
              "script": "if ((params.failure_count + params.success_count)==0){return 0;}else{return 100 * (params.failure_count/(params.failure_count + params.success_count));}"
            }
          }
        }
      }
    },
    "indices_options": { "ignore_unavailable": true }
  }
}
```

### A3. APM 에러 그룹 `mes-apm-error-groups`

시나리오 2에서는 배포 전에도 같은 에러 그룹이 있었는지 확인합니다.

APM 에러 문서에는 `error.grouping_key`와 `error.grouping_name`이 들어 있습니다([APM errors](https://www.elastic.co/docs/solutions/observability/apm/errors)). 이 키별로 `high_count`로 급증을, `rare`로 드문 그룹을 찾습니다. L1과 A3에 같은 `trace.id`가 나오면 그 trace에서 실패한 호출과 재시도를 구분하세요.

```json
PUT _ml/anomaly_detectors/mes-apm-error-groups
{
  "description": "[APM] 에러 그룹 급증(high_count) + 신규/희귀 에러 그룹(rare), 서비스별",
  "groups": ["mes-apm", "mes-all"],
  "analysis_config": {
    "bucket_span": "15m",
    "detectors": [
      {
        "detector_description": "에러 그룹 급증: high_count by error.grouping_key partition service.name",
        "function": "high_count",
        "by_field_name": "error.grouping_key",
        "partition_field_name": "service.name",
        "custom_rules": [
          { "actions": ["skip_result"], "conditions": [{ "applies_to": "actual", "operator": "lt", "value": 5 }] }
        ]
      },
      {
        "detector_description": "신규 에러 그룹: rare by error.grouping_key partition service.name",
        "function": "rare",
        "by_field_name": "error.grouping_key",
        "partition_field_name": "service.name"
      }
    ],
    "influencers": ["service.name", "error.grouping_key", "host.name", "trace.id"]
  },
  "analysis_limits": { "model_memory_limit": "128mb" },
  "data_description": { "time_field": "@timestamp" },
  "model_plot_config": { "enabled": false },
  "results_retention_days": 60,
  "datafeed_config": {
    "datafeed_id": "datafeed-mes-apm-error-groups",
    "indices": ["logs-apm.error-*"],
    "query": {
      "bool": {
        "filter": [
          { "term": { "processor.event": "error" } },
          { "term": { "service.environment": "production" } }
        ]
      }
    },
    "query_delay": "120s",
    "indices_options": { "ignore_unavailable": true }
  }
}
```

### A4. DB, 외부 I/F 호출 지연 `mes-apm-dependency-latency`

시나리오 3처럼 MES 응답이 늦어지면 DB와 설비 인터페이스 중 어디에서 호출 시간이 늘었는지 비교하세요.

APM은 서비스가 호출하는 대상별 호출 수와 총 응답 시간을 1분 단위로 집계합니다([APM metrics](https://www.elastic.co/docs/solutions/observability/apm/metrics)). 이걸로 평균 호출 지연(ms)을 계산해 분석합니다.

```json
PUT _ml/anomaly_detectors/mes-apm-dependency-latency
{
  "description": "[APM] 서비스별 하위 의존성(DB, 외부 I/F) 평균 호출 지연(ms) 상승",
  "groups": ["mes-apm", "mes-all"],
  "analysis_config": {
    "bucket_span": "15m",
    "summary_count_field_name": "doc_count",
    "detectors": [
      {
        "detector_description": "high_mean(dependency_latency_ms) by destination resource partition service.name",
        "function": "high_mean",
        "field_name": "dependency_latency_ms",
        "by_field_name": "span.destination.service.resource",
        "partition_field_name": "service.name"
      }
    ],
    "influencers": ["service.name", "span.destination.service.resource"]
  },
  "analysis_limits": { "model_memory_limit": "64mb" },
  "data_description": { "time_field": "@timestamp" },
  "model_plot_config": { "enabled": true, "annotations_enabled": true },
  "results_retention_days": 60,
  "datafeed_config": {
    "datafeed_id": "datafeed-mes-apm-dependency-latency",
    "indices": ["metrics-apm.service_destination.1m-*"],
    "query": {
      "bool": {
        "filter": [
          { "term": { "metricset.name": "service_destination" } },
          { "term": { "service.environment": "production" } }
        ]
      }
    },
    "chunking_config": { "mode": "off" },
    "frequency": "5m",
    "query_delay": "120s",
    "aggregations": {
      "buckets": {
        "composite": {
          "size": 5000,
          "sources": [
            { "date": { "date_histogram": { "field": "@timestamp", "fixed_interval": "60s" } } },
            { "service.name": { "terms": { "field": "service.name" } } },
            { "span.destination.service.resource": { "terms": { "field": "span.destination.service.resource" } } }
          ]
        },
        "aggs": {
          "@timestamp": { "max": { "field": "@timestamp" } },
          "dest_sum_us": { "sum": { "field": "span.destination.service.response_time.sum.us" } },
          "dest_count": { "sum": { "field": "span.destination.service.response_time.count" } },
          "dependency_latency_ms": {
            "bucket_script": {
              "buckets_path": { "s": "dest_sum_us", "c": "dest_count" },
              "script": "if (params.c == 0) { return 0; } return params.s / params.c / 1000.0;"
            }
          }
        }
      }
    },
    "indices_options": { "ignore_unavailable": true }
  }
}
```

## 상관 분석과 원인 추적

### 여러 영역의 동시 이상: overall score

overall buckets API는 job마다 가장 높은 bucket score를 골라 상위 `top_n`개의 평균을 구합니다([overall buckets API](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-get-overall-buckets), [06장](../06-operations/#job을-나눴을-때-묶어-보기)). `top_n: 2`일 때 상위 두 job이 모두 APM일 수 있습니다. 여러 영역에 걸친 장애인지 판단하려면 두 job의 ID와 시간대를 대조하세요.

```json
POST _ml/anomaly_detectors/mes-all/results/overall_buckets
{
  "top_n": 2,
  "bucket_span": "15m",
  "overall_score": 50,
  "exclude_interim": true,
  "start": "2026-11-17T00:00:00+09:00"
}
```

### 이상에서 원본 로그와 트랜잭션으로 이동

이상 목록 항목마다 custom URL을 붙일 수 있습니다. URL에는 이상 시간대(`$earliest$`, `$latest$`), 분석 대상 값, influencer 값, 로그 category(`$mlcategoryterms$`)를 넣을 수 있습니다. 유의미한 influencer가 없는 이상에서는 influencer 값을 쓴 URL이 동작하지 않으므로([custom URLs](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-configuring-url)), ①은 로그 카테고리 또는 서비스와 오류 그룹으로 연결합니다. 이 링크에는 `trace.id`가 필요 없습니다. ②는 해당 값이 influencer로 남은 경우에만 사용합니다. `<LOG_DATA_VIEW_ID>`와 `<APM_ERROR_DATA_VIEW_ID>`를 실제 data view ID로 바꾸고 조사 담당자의 권한으로 Kibana에서 두 링크를 시험하세요. 결과가 비었을 때는 먼저 시간 범위, 치환된 값과 대상 데이터의 조회 권한을 확인합니다.

```json
POST _ml/anomaly_detectors/mes-log-we-patterns/_update
{
  "custom_settings": {
    "custom_urls": [
      {
        "url_name": "① 해당 패턴 원본 로그 (trace ID 불필요)",
        "time_range": "auto",
        "url_value": "discover#/?_g=(time:(from:'$earliest$',mode:absolute,to:'$latest$'))&_a=(index:'<LOG_DATA_VIEW_ID>',query:(language:lucene,query:'$mlcategoryterms$'))"
      },
      {
        "url_name": "② 선택한 trace의 로그 (trace.id influencer가 있을 때)",
        "time_range": "auto",
        "url_value": "discover#/?_g=(time:(from:'$earliest$',mode:absolute,to:'$latest$'))&_a=(index:'<LOG_DATA_VIEW_ID>',query:(language:kuery,query:'trace.id:\"$trace.id$\"'))"
      }
    ]
  }
}
```

```json
POST _ml/anomaly_detectors/mes-apm-error-groups/_update
{
  "custom_settings": {
    "custom_urls": [
      {
        "url_name": "① APM 에러 그룹 상세 (trace ID 불필요)",
        "time_range": "auto",
        "url_value": "apm/services/$service.name$/errors/$error.grouping_key$?rangeFrom=$earliest$&rangeTo=$latest$"
      },
      {
        "url_name": "② 선택한 trace의 오류 문서 (trace.id influencer가 있을 때)",
        "time_range": "auto",
        "url_value": "discover#/?_g=(time:(from:'$earliest$',mode:absolute,to:'$latest$'))&_a=(index:'<APM_ERROR_DATA_VIEW_ID>',query:(language:kuery,query:'trace.id:\"$trace.id$\"'))"
      }
    ]
  }
}
```

### 이상 구간의 trace.id 찾기

trace.id를 influencer로 쓰지 않는 job도 이상 시간대가 정해지면 원본에서 trace.id를 바로 찾을 수 있습니다. Discover의 ES|QL 모드에서 실행합니다. A2에서 Latency 이상이 나면 해당 구간의 가장 느린 요청을 찾습니다.

```sql
FROM traces-apm*
| WHERE @timestamp >= "2026-11-24T10:00:00+09:00" AND @timestamp < "2026-11-24T10:15:00+09:00"
| WHERE service.name == "mes-core" AND transaction.name == "TrackOut"
| SORT transaction.duration.us DESC
| KEEP @timestamp, trace.id, transaction.id, transaction.duration.us, event.outcome, host.name
| LIMIT 20
```

L2에서 로그량이 급증하면 상위 trace의 재시도 기록을 찾습니다. 한두 trace에 로그가 몰려도 다른 요청의 실패율과 지연을 확인한 뒤에 영향 범위를 정하세요.

```sql
FROM logs-mes-*
| WHERE @timestamp >= "2026-11-24T10:00:00+09:00" AND @timestamp < "2026-11-24T10:15:00+09:00"
| WHERE service.name == "mes-core" AND log.level IN ("W", "E")
| STATS events = COUNT(*) BY trace.id
| SORT events DESC
| LIMIT 20
```

### 같은 trace.id가 여러 job에 나왔는지 확인

influencer 결과는 결과 index에 field 이름과 값으로 저장됩니다. 여러 job에서 같은 시각에 나타난 `trace.id`를 찾아 관련 요청부터 확인하세요. 어느 서비스에서 지연이 시작됐는지는 해당 트레이스의 span을 시간순으로 대조해야 합니다. `.ml-anomalies-*`는 시스템 index이므로 조회 권한을 확인하세요.

```json
GET .ml-anomalies-*/_search
{
  "size": 50,
  "sort": [{ "influencer_score": "desc" }],
  "query": {
    "bool": {
      "filter": [
        { "term": { "result_type": "influencer" } },
        { "term": { "influencer_field_name": "trace.id" } },
        { "range": { "influencer_score": { "gte": 50 } } },
        { "range": { "timestamp": { "gte": "now-24h" } } }
      ]
    }
  },
  "_source": ["job_id", "timestamp", "influencer_field_value", "influencer_score"]
}
```

## Alert에서 Workflow로: AI 분석과 사람의 판단

새벽 3시에 당직자를 부를 때는 영향을 받은 라인과 의심되는 요청, 아직 확인하지 못한 사실을 함께 전달하세요. Kibana에서 YAML로 작성한 workflow를 alert rule의 action으로 호출합니다([Workflows](https://www.elastic.co/docs/explore-analyze/workflows)).

### 전체 흐름

```mermaid
sequenceDiagram
  autonumber
  participant R as AD rule
  participant W as Workflow
  participant E as Elasticsearch
  participant L as LLM
  participant C as Cases
  participant S as Slack
  actor H as 당직자
  R->>W: alert 1건 (event.alerts[0])
  W->>W: resolve: 필요한 field만 추출
  W->>E: 상위 record, overall buckets, trace.id 후보, W/E 로그
  E-->>W: 근거
  W->>L: ai.prompt (근거 + JSON Schema)
  L-->>W: category, summary, evidence
  W->>C: Case 생성, alert 첨부, AI 분석 기록
  alt planned_or_benign 또는 single_request
    W->>S: single_request만 정보 알림
  else service_degradation, line_stop_risk, needs_review
    W->>S: 판단 요청과 실행 화면 링크
    W->>W: waitForInput (최대 4h)
    H->>W: escalate, monitor, false_positive, planned_maintenance 중 선택
    W->>C: 결정 기록
    opt planned_maintenance
      W->>E: ML calendar에 이벤트 등록
    end
    opt escalate이고 line_stop_risk
      W->>W: waitForApproval (최대 1h, Kibana 안에서만)
      H->>W: 승인
      W->>W: 조치 API 호출 (http)
    end
  end
```

| 단계 | 하는 일 | 사용하는 것 |
| --- | --- | --- |
| 1. 감지 | anomaly detection rule이 `mes-all` group의 이상을 평가하고 alert를 만듭니다. | Anomaly detection rule |
| 2. 호출 | rule action으로 workflow를 실행합니다. alert 문서가 `event.alerts`로 넘어갑니다. | Run Workflow action, `type: alert` trigger |
| 3. 근거 수집 | 필요한 field만 고르고, 같은 시간대의 상위 record, overall score, trace.id 후보, 서비스별 W/E 로그 건수를 모읍니다. | `data.set`, `elasticsearch.search`, `elasticsearch.request`, `elasticsearch.esql.query` |
| 4. AI 1차 분석 | 근거만으로 영향 범위를 분류하고, 요약, 근거, 권장 조치를 JSON으로 만듭니다. 실패하면 `needs_review`로 내립니다. | `ai.prompt`, `data.set` |
| 5. 기록 | Case를 열고 alert와 AI 분석을 붙입니다. | `cases.createCase`, `cases.addAlerts`, `cases.addComment` |
| 6. 분기 | AI 분류에 따라 사람을 부를지 정합니다. | `switch`, `slack` |
| 7. 사람의 판단 | 당직자가 넷 중 하나를 고르고 메모를 남길 때까지 기다립니다. | `waitForInput` |
| 8. 후속 조치 | 에스컬레이션, ML calendar 등록, 승인 후 조치를 실행합니다. | `if`, `elasticsearch.request`, `waitForApproval`, `http` |
| 9. 감사 기록 | 누가 무엇을 결정했는지, AI 분류와 같았는지 Case에 남깁니다. | `cases.addComment` |

- AI는 판단을 돕고, 결정은 사람이 합니다. HITL(human-in-the-loop)을 쓸 상황으로 공식 문서가 꼽는 것도 영향이 있는 조치, AI 분류가 애매한 경우, 에스컬레이션 지점입니다([Human-in-the-loop](https://www.elastic.co/docs/explore-analyze/workflows/authoring-techniques/human-in-the-loop)).
- AI에는 workflow가 모은 근거만 넘깁니다. 근거가 없으면 "근거 없음"이라고 쓰게 합니다.
- 담당자가 계획 정지로 판단하면 [이벤트를 등록합니다](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-post-calendar-events). 예시의 기본 설정에서는 해당 구간의 모델 업데이트를 건너뛰고 [버킷 결과에 anomaly score 0을 남깁니다](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-ad-run-jobs). 이미 분석한 구간은 바뀌지 않습니다.

### 기능별 상태

2026년 12월 25일에 대조한 공식 문서의 제공 단계입니다. 표의 GA는 정식 제공을, preview는 미리보기를 뜻합니다. Serverless에서 이 설계를 실행하지는 않았습니다.

| 기능 | Elastic Stack | Elastic Cloud Serverless | 출처 |
| --- | --- | --- | --- |
| Workflows, alert trigger, workflow settings | 9.4부터 GA | GA | [Workflows](https://www.elastic.co/docs/explore-analyze/workflows), [Alert triggers](https://www.elastic.co/docs/explore-analyze/workflows/triggers/alert-triggers) |
| `ai.prompt`, `ai.agent` | 9.4부터 GA | GA | [AI steps](https://www.elastic.co/docs/explore-analyze/workflows/steps/ai-steps) |
| `ai.classify`, `ai.summarize` | 9.4부터 GA | GA | [AI steps](https://www.elastic.co/docs/explore-analyze/workflows/steps/ai-steps) |
| `waitForInput` | 9.4부터 GA. step의 `timeout`, `channels`는 9.5부터 preview | GA(`timeout`, `channels`는 preview) | [waitForInput](https://www.elastic.co/docs/explore-analyze/workflows/steps/wait-for-input) |
| `waitForApproval` | 9.5부터 preview | preview | [waitForApproval](https://www.elastic.co/docs/explore-analyze/workflows/steps/wait-for-approval) |
| HITL 외부 채널(Slack 응답 링크) | 9.5부터 preview | preview | [Human-in-the-loop](https://www.elastic.co/docs/explore-analyze/workflows/authoring-techniques/human-in-the-loop) |
| 동시 실행 `queue` 전략 | 9.5부터 GA | GA | [Workflow settings](https://www.elastic.co/docs/explore-analyze/workflows/authoring-techniques/settings) |
| `workflows.failed` trigger | 9.5부터 GA | GA | [Event-driven triggers](https://www.elastic.co/docs/explore-analyze/workflows/triggers/event-driven-triggers) |

| 항목 | 9.4 | 9.5 이상 |
| --- | --- | --- |
| wait step 기본 timeout | `waitForInput`은 기본 timeout이 없고 `settings.timeout`으로 제한합니다. | `waitForInput` 72시간, `waitForApproval` 24시간. 응답이 없으면 step이 실패합니다. |
| `waitForInput` 응답 경로 | `steps.review.output.decision` | `steps.review.output.response.decision`, 응답자는 `output.respondedBy` |
| AI step의 top-level field(`connector-id` 등)에 Liquid | 평가되지 않으므로 값을 직접 씁니다. | 평가됩니다. |
| `connector-id`를 생략했을 때 모델 | 기본 AI connector | Feature Settings에서 해당 단계에 지정한 모델 중 처음으로 사용 가능한 모델, 없으면 기본 AI connector |

9.4에서는 `waitForInput`의 응답 경로와 대기 시간 설정이 다릅니다. 승인 여부를 불리언으로 받아도 예제의 응답자 필드가 생기지 않습니다. 승인자의 신원과 대상 설비를 별도로 확인할 수 없다면 재시작 단계를 연결하지 마세요.
9.5부터 Generative AI connector는 deprecated로 표시돼 있습니다. 다만 `ai.prompt`, `ai.classify`, `ai.summarize`는 여전히 `connector-id`만 받습니다. inference endpoint(`inference-id`)를 받는 건 `ai.agent`뿐입니다([AI steps](https://www.elastic.co/docs/explore-analyze/workflows/steps/ai-steps)). Workflows와 ML 기능은 구독 등급에 따라 쓸 수 있는 범위가 다릅니다([Elastic subscriptions](https://www.elastic.co/subscriptions)).

### 1단계: Anomaly detection rule

rule 설정 항목 자체는 [06장 Alert 설계](../06-operations/#alert-설계)에 정리했습니다. 이 흐름에서 정할 값만 적습니다.

| 항목 | 값 | 이유 |
| --- | --- | --- |
| 대상 job | group `mes-all` | 영역에 상관없이 workflow 하나로 받아 분류합니다. 영역마다 다르게 처리하려면 group별로 rule을 나눕니다. |
| Result type | Bucket | "이 시간대가 이상한가"를 요약한 값이라 alert 기준으로 맞습니다. |
| Severity | 75로 시작 | 4주 이상 학습한 뒤 실제로 의미 있었던 이상의 score를 보고 조정합니다. |
| Check interval | bucket span(15m)과 비슷하게 | [06장](../06-operations/#anomaly-detection-rule) 권장과 같습니다. |
| Action | Workflows → `mfg-anomaly-triage` | `type: alert` trigger만 선언해서는 실행되지 않습니다. rule의 Actions에서 Workflows를 골라 붙여야 합니다([Alert triggers](https://www.elastic.co/docs/explore-analyze/workflows/triggers/alert-triggers)). enabled 상태인 workflow만 고를 수 있습니다. |
| Action frequency, 상태 | alert마다 실행, new만 | 같은 이상이 계속되는 동안 workflow가 반복 실행되지 않게 합니다. recovered 상태에 별도 workflow를 붙이면 복구 알림을 보낼 수 있습니다. |

anomaly detection rule이 만드는 alert 문서에는 다음 field가 들어갑니다([register_anomaly_detection_alert_type.ts](https://github.com/elastic/kibana/blob/main/x-pack/platform/plugins/shared/ml/server/lib/alerts/register_anomaly_detection_alert_type.ts), [alerts.ts](https://github.com/elastic/kibana/blob/main/x-pack/platform/plugins/shared/ml/common/constants/alerts.ts)).

| field | 내용 |
| --- | --- |
| `kibana.alert.job_id` | 이상이 난 job |
| `kibana.alert.anomaly_score` | score 이력(배열) |
| `kibana.alert.anomaly_timestamp` | 이상 bucket 시각 |
| `kibana.alert.is_interim` | interim 결과 여부 |
| `kibana.alert.top_records` | 상위 record. `partition_field_value`, `by_field_value`, `function`, `actual`, `typical`, `record_score` 등 |
| `kibana.alert.top_influencers` | 상위 influencer. `influencer_field_name`, `influencer_field_value`, `influencer_score` |
| `kibana.alert.reason`, `kibana.alert.url` | 사람이 읽는 설명, Anomaly Explorer 링크 |

workflow에서는 이 값을 `event.alerts[0].kibana.alert.job_id`처럼 점으로 이어 읽습니다. Elastic의 observability 예제도 같은 방식입니다([RCA 예제](https://www.elastic.co/docs/explore-analyze/workflows/use-cases/observability/root-cause-analysis), [elastic/workflows](https://github.com/elastic/workflows)). alert 문서의 구조는 rule 유형과 원본 데이터에 따라 다르므로([Alert triggers](https://www.elastic.co/docs/explore-analyze/workflows/triggers/alert-triggers)), 처음 붙일 때는 테스트 alert로 받은 `event.alerts`에서 경로를 확인하세요.

소스 코드를 보면 이 rule은 실행 한 번에 alert를 하나만 보고하고, 그 안에 상위 record와 influencer 목록을 담습니다. 그래서 "호스트마다 alert 하나"처럼 entity 단위로 따로 받으려는 설계와는 맞지 않습니다. 이 글의 workflow는 alert 하나를 출발점으로 삼고, 관련 이상은 결과 index에서 다시 찾는 구조로 짰습니다.

### 2단계: Workflow 기본 설정

전체 YAML은 [`labs/anomaly-detection/manufacturing/mfg-anomaly-triage.yaml`](https://github.com/Munsik/engineering-notes/tree/89735c400ca5f95de6626bb5f440d62c6199f261/labs/anomaly-detection/manufacturing)에 있습니다.

```yaml
name: mfg-anomaly-triage
description: >-
  생산망 anomaly detection alert를 받아 같은 시간대의 관련 이상을 모으고,
  AI로 영향 범위를 1차 분류한 뒤, 담당자 판단을 받아 후속 조치까지 이어 갑니다.
enabled: true
tags: ["anomaly-detection", "aiops", "manufacturing", "hitl"]

consts:
  results_index: ".ml-anomalies-*"
  job_group: "mes-all"
  calendar_id: "mes-planned-downtime"
  log_index: "logs-mes-*"

settings:
  # waitForInput(4h)과 waitForApproval(1h) 대기 시간까지 포함한 전체 상한입니다.
  timeout: "8h"

triggers:
  - type: alert

steps:
```

- `settings.timeout`은 workflow 전체의 상한이고, `waitForInput` 대기 시간도 포함합니다([Workflow settings](https://www.elastic.co/docs/explore-analyze/workflows/authoring-techniques/settings)). 판단 4h와 승인 1h를 더한 값보다 넉넉하게 8h로 두었습니다.
- AI step의 `connector-id`에는 9.4까지 Liquid가 평가되지 않습니다([AI steps](https://www.elastic.co/docs/explore-analyze/workflows/steps/ai-steps)). 그래서 connector ID는 `consts`가 아니라 각 step에 직접 씁니다.

#### 권한

| 확인할 것 | 내용 |
| --- | --- |
| 누구 권한으로 도는가 | 이 예제는 서비스 계정을 지정하지 않았습니다. 경보가 워크플로를 시작하면 **규칙을 마지막으로 저장한 사용자**의 권한을 씁니다([Workflow authorization](https://www.elastic.co/docs/explore-analyze/workflows/authorization)). |
| 필요한 권한 | `.ml-anomalies-*`, `logs-mes-*` 읽기, ML calendar 수정(`manage_ml`), Cases(Observability), Workflows, 사용하는 connector |
| 단계별 자격 증명 | `elasticsearch.*`와 `kibana.*`는 같은 계정으로 실행합니다. 커넥터는 외부 서비스에 접속할 때 자체 저장 자격 증명을 씁니다. |
| 권한이 바뀌었을 때 | 사용자를 비활성화하거나 역할을 바꿔도 저장된 API 키는 자동 갱신되지 않습니다. 이 예제에서는 인수할 운영용 사용자로 규칙을 다시 저장한 뒤 시험하세요. |

Stack 9.6 이상에서 [서비스 계정](https://www.elastic.co/docs/explore-analyze/workflows/authoring-techniques/run-workflow-as-service-account)을 `settings.run_as`로 지정하면 경보로 시작해도 그 계정의 권한을 씁니다. 실행 상세의 **Triggered by**와 **Run as**를 대조하세요. 계정이 비활성화되면 다음 실행은 실패합니다. 역할 변경은 Kibana가 다음 자격 증명을 발급받을 때 반영됩니다.

#### 실행 단위와 크기

- 새 alert마다 workflow를 한 번 호출합니다. 한 alert에 여러 이상 레코드가 담길 수 있으므로 Case에 어떤 설비와 요청을 조사했는지 적으세요.
- alert 문서에는 rule 파라미터 같은 `kibana.*` 메타데이터가 많이 들어 있어서 생각보다 큽니다. workflow는 step 출력마다 크기 한도(`max-step-size`)를 두고, 넘으면 그 step이 실패합니다([Workflow settings](https://www.elastic.co/docs/explore-analyze/workflows/authoring-techniques/settings)). 그래서 첫 step(`resolve`)에서 필요한 field만 고르고, 이후 step과 AI 프롬프트는 alert 전체가 아니라 이 값만 씁니다. 실행 기록 문서도 작아집니다.

#### 동시 실행

`settings.concurrency`로 같은 key의 동시 실행 수를 제한하고, 넘치면 `queue`(9.5부터), `drop`, `cancel-in-progress` 중 하나로 처리할 수 있습니다([Workflow settings](https://www.elastic.co/docs/explore-analyze/workflows/authoring-techniques/settings)). 이 workflow에는 걸지 않았습니다. 공식 문서는 앞선 실행이 종료 상태가 된 뒤에 대기열의 다음 실행을 시작한다고 설명합니다. 사람 응답을 기다리는 실행도 종료 전이므로, 걸어 두면 대기 중인 판단 때문에 다음 alert가 밀리거나 버려질 수 있습니다. rule에서는 새 alert만 처리합니다. 같은 설비에 새 alert가 반복되면 재시작 요청도 중복될 수 있습니다. 같은 job에서 alert가 짧은 간격으로 반복된다면, 사람의 판단이 없는 짧은 workflow를 따로 두고 거기에만 동시 실행 제한을 거는 구성을 검토하세요.

#### Kibana Task Manager

Alert rule은 Kibana Task Manager에서 실행됩니다. 직접 구축한 환경에서 alert rule과 다른 task가 많아 Task Manager가 바쁘면, rule의 action으로 시작하는 workflow도 늦어질 수 있습니다. Workflow 실행 자체가 Task Manager를 거치는지는 공식 문서에서 확인하지 못했습니다. 실행 화면의 step 시간은 정상인데 시작이 늦다면 [Task Manager health API](https://www.elastic.co/docs/deploy-manage/monitor/kibana-task-manager-health-monitoring)(`GET api/task_manager/_health`)부터 확인하세요.

### 3단계: alert에서 필요한 값만 고르고 근거 수집

```yaml
  # -------------------------------------------------------------------------
  # 3단계: alert에서 필요한 값만 고르고 근거 수집
  # -------------------------------------------------------------------------
  - name: resolve
    type: data.set
    with:
      job_id: "{{ event.alerts[0].kibana.alert.job_id | default: 'unknown' }}"
      anomaly_time: "{{ event.alerts[0].kibana.alert.anomaly_timestamp | default: event.alerts[0].kibana.alert.start }}"
      reason: "{{ event.alerts[0].kibana.alert.reason | default: '' }}"
      explorer_url: "{{ event.alerts[0].kibana.alert.url | default: '' }}"
      top_records: "${{ event.alerts[0].kibana.alert.top_records }}"
      top_influencers: "${{ event.alerts[0].kibana.alert.top_influencers }}"
      window_start: "{{ 'now' | date: '%s' | minus: 7200 | date: '%Y-%m-%dT%H:%M:%S' }}.000Z"
      execution_url: "{{ kibanaUrl }}/app/workflows/{{ workflow.id }}?executionId={{ execution.id }}&tab=executions"

  - name: related_records
    type: elasticsearch.search
    with:
      index: "{{ consts.results_index }}"
      size: 20
      sort:
        - record_score: desc
      _source:
        - job_id
        - timestamp
        - record_score
        - function
        - field_name
        - partition_field_value
        - by_field_value
        - over_field_value
        - actual
        - typical
      query:
        bool:
          filter:
            - term:
                result_type: record
            - range:
                record_score:
                  gte: 25
            - range:
                timestamp:
                  gte: "now-2h"

  - name: cross_domain
    type: elasticsearch.request
    with:
      method: POST
      path: "/_ml/anomaly_detectors/{{ consts.job_group }}/results/overall_buckets"
      body:
        top_n: 2
        bucket_span: "15m"
        overall_score: 50
        exclude_interim: true
        start: "{{ steps.resolve.output.window_start }}"

  - name: trace_candidates
    type: elasticsearch.search
    with:
      index: "{{ consts.results_index }}"
      size: 10
      sort:
        - influencer_score: desc
      _source:
        - job_id
        - timestamp
        - influencer_field_value
        - influencer_score
      query:
        bool:
          filter:
            - term:
                result_type: influencer
            - term:
                influencer_field_name: trace.id
            - range:
                influencer_score:
                  gte: 50
            - range:
                timestamp:
                  gte: "now-2h"

  - name: log_evidence
    type: elasticsearch.esql.query
    on-failure:
      continue: true
    with:
      format: json
      query: |
        FROM {{ consts.log_index }}
        | WHERE @timestamp >= NOW() - 30 minutes AND log.level IN ("W", "E")
        | STATS events = COUNT(*) BY service.name, log.level
        | SORT events DESC
        | LIMIT 20
```

- `top_records`, `top_influencers`는 `${{ }}`로 읽어서 배열 그대로 넘깁니다. `{{ }}`는 항상 문자열을 만들고, `${{ }}`는 배열, 객체, 숫자를 그대로 둡니다([Templating](https://www.elastic.co/docs/explore-analyze/workflows/templating)).
- 결과 index 검색의 시간 범위는 Elasticsearch date math(`now-2h`)로 줍니다. overall buckets API의 `start`에는 ISO 8601 문자열을 Liquid로 만들어 넘깁니다. 이 형식은 Elastic의 workflow 예제에 쓰인 방식입니다([run rules on demand 예제](https://www.elastic.co/docs/explore-analyze/workflows/use-cases/security/manage-detection-rules/run-rules-on-demand)).
- `execution_url`은 지금 실행 중인 workflow의 실행 화면 링크입니다. `waitForInput`은 그 자체로 알림을 보내지 않으므로, Slack 메시지에 이 링크를 넣어 응답할 곳을 알려 줍니다. 링크 형식은 공식 예제를 따랐습니다([AI-driven alert triage](https://www.elastic.co/docs/explore-analyze/workflows/use-cases/security/automate-security-operations/ai-driven-alert-triage)). 기본 space가 아니라면 `{{ kibanaUrl }}/s/{{ workflow.spaceId }}/app/...`처럼 space 경로를 붙이세요.
- 로그 근거 step에는 `on-failure: continue`를 둡니다. 로그 index가 없거나 field가 매핑되지 않았다고 분석 전체가 멈추면 안 되기 때문입니다([cheat sheet](https://www.elastic.co/docs/explore-analyze/workflows/reference/cheat-sheet)).

### 4단계: AI 1차 분석

```yaml
  # -------------------------------------------------------------------------
  # 4단계: AI 1차 분석 (structured output). 실패해도 흐름은 계속됩니다.
  # -------------------------------------------------------------------------
  - name: triage
    type: ai.prompt
    connector-id: mfg-llm
    timeout: "2m"
    on-failure:
      retry:
        max-attempts: 2
        delay: "10s"
      continue: true
    with:
      temperature: 0.1
      systemPrompt: |
        당신은 제조 생산망(MES, 설비 인터페이스, DB)의 운영을 돕는 SRE 분석가입니다.
        아래에 주어진 근거만 사용하세요. 근거에 없는 내용은 추측하지 말고 "근거 없음"이라고 쓰세요.
        결정은 사람이 합니다. 당신은 결정에 필요한 근거와 선택지를 정리합니다.
      prompt: |
        ## 발생한 alert
        사유: {{ steps.resolve.output.reason }}
        job: {{ steps.resolve.output.job_id }}
        이상 시각: {{ steps.resolve.output.anomaly_time }}
        상위 record: {{ steps.resolve.output.top_records | json }}
        상위 influencer: {{ steps.resolve.output.top_influencers | json }}

        ## 최근 2시간 상위 anomaly record (record_score 25 이상)
        {{ steps.related_records.output.hits.hits | json }}

        ## 영역 교차 점수 (overall buckets, top_n=2, 50 이상)
        {{ steps.cross_domain.output | json }}

        ## 원인 trace 후보 (trace.id influencer, 50 이상)
        {{ steps.trace_candidates.output.hits.hits | json }}

        ## 최근 30분 서비스별 W/E 로그 건수
        {{ steps.log_evidence.output | json }}

        위 근거로 다음을 판단하세요.
        - category: 영향 범위
          - planned_or_benign: 계획 작업이나 운영상 의미 없는 변화
          - single_request: 특정 요청(trace) 하나에 몰린 문제
          - service_degradation: 서비스나 의존성 수준의 성능 저하
          - line_stop_risk: 생산 트랜잭션 급감, 설비 메시지 끊김 등 라인 정지 위험
          - needs_review: 근거가 부족하거나 엇갈림
        - summary: 한두 문장 요약
        - suspected_cause: 가장 유력한 원인 후보
        - evidence: 판단에 쓴 근거 (job, entity, 시각, 수치를 포함)
        - affected_entities: 영향을 받은 서비스, 호스트, 설비, trace.id
        - recommended_actions: 사람이 고를 수 있는 다음 조치
        - confidence: low, medium, high
      schema:
        type: object
        properties:
          category:
            type: string
            enum: ["planned_or_benign", "single_request", "service_degradation", "line_stop_risk", "needs_review"]
          summary:
            type: string
          suspected_cause:
            type: string
          evidence:
            type: array
            items:
              type: string
          affected_entities:
            type: array
            items:
              type: string
          recommended_actions:
            type: array
            items:
              type: string
          confidence:
            type: string
            enum: ["low", "medium", "high"]
        required: ["category", "summary", "evidence", "confidence"]

  # AI 단계가 실패했으면 needs_review로 내려서 사람이 보게 합니다.
  - name: decide
    type: data.set
    with:
      category: "{{ steps.triage.output.content.category | default: 'needs_review' }}"
      confidence: "{{ steps.triage.output.content.confidence | default: 'low' }}"
      summary: "{{ steps.triage.output.content.summary | default: steps.resolve.output.reason }}"
      suspected_cause: "{{ steps.triage.output.content.suspected_cause | default: '근거 없음' }}"
      ai_failed: "{% if steps.triage.error %}true{% else %}false{% endif %}"
```

- `ai.prompt`에 JSON Schema를 주면 결과가 `steps.triage.output.content.<field>`로 나옵니다([AI steps](https://www.elastic.co/docs/explore-analyze/workflows/steps/ai-steps)). 뒤의 `switch`가 `category`로 분기할 수 있는 이유입니다.
- `category`를 enum으로 묶고 `needs_review`를 두는 건, 모델이 애매할 때 갈 곳을 만들어 두기 위해서입니다. 분류만 필요하다면 `ai.classify`에 `fallbackCategory`를 주는 방법도 있고, 공식 문서는 운영 환경에서 `fallbackCategory`를 꼭 두라고 권합니다.
- AI step에는 `timeout`과 재시도를 두고, 그래도 실패하면 `continue: true`로 넘깁니다. 바로 다음 `decide` step이 `steps.triage.error`를 보고 분류를 `needs_review`로 내리므로, AI 장애가 나도 Case는 만들어지고 사람에게 넘어갑니다([cheat sheet](https://www.elastic.co/docs/explore-analyze/workflows/reference/cheat-sheet)).
- 프롬프트에 들어가는 데이터는 연결한 LLM으로 전송됩니다. 조직에서 승인한 모델과 connector를 쓰고, 로그에 개인정보나 영업 정보가 있다면 workflow에서 넘기는 field를 더 줄이세요.

| AI 사용 방식 | 장점 | 단점 | 이 글에서 |
| --- | --- | --- | --- |
| `ai.classify` | 분류만 빠르고 단순하게. `fallbackCategory`로 항상 쓸 수 있는 결과 | 요약과 근거 정리는 따로 필요 | 분류만 필요하면 대안 |
| `ai.prompt` + schema | 분류, 요약, 근거, 권장 조치를 한 번에 정해진 형식으로 | 근거 수집은 workflow가 직접 해야 함 | 선택 |
| `ai.agent` | agent가 도구로 데이터를 더 조회하며 깊게 조사 | 실행마다 경로가 달라 시간과 비용이 덜 예측됨 | 분류가 안정된 뒤 확장([RCA 예제](https://www.elastic.co/docs/explore-analyze/workflows/use-cases/observability/root-cause-analysis)) |

### 5단계: Case 기록

```yaml
  # -------------------------------------------------------------------------
  # 5단계: Case 기록
  # -------------------------------------------------------------------------
  - name: create_case
    type: cases.createCase
    with:
      title: "[생산망 이상] {{ steps.decide.output.summary | truncate: 80 }}"
      description: |
        {{ steps.resolve.output.reason }}

        - AI 분류: {{ steps.decide.output.category }} (신뢰도 {{ steps.decide.output.confidence }})
        - 원인 후보: {{ steps.decide.output.suspected_cause }}
        - Anomaly Explorer: {{ steps.resolve.output.explorer_url }}
        - Workflow 실행: {{ steps.resolve.output.execution_url }}
      owner: observability
      severity: "{% if steps.decide.output.category == 'line_stop_risk' %}critical{% elsif steps.decide.output.category == 'service_degradation' %}high{% else %}medium{% endif %}"
      tags: ["anomaly-detection", "ai-triage", "{{ steps.decide.output.category }}"]

  - name: attach_alert
    type: cases.addAlerts
    with:
      case_id: "{{ steps.create_case.output.case.id }}"
      alerts:
        - alertId: "{{ event.alerts[0]._id }}"
          index: "{{ event.alerts[0]._index }}"
          rule:
            id: "{{ event.rule.id }}"
            name: "{{ event.rule.name }}"

  - name: add_analysis
    type: cases.addComment
    with:
      case_id: "{{ steps.create_case.output.case.id }}"
      comment: |
        {% if steps.decide.output.ai_failed == 'true' %}
        ## AI 1차 분석 실패
        AI 단계가 실패해서 needs_review로 분류했습니다. 근거는 Anomaly Explorer에서 직접 확인해 주세요.
        {% else %}
        ## AI 1차 분석 ({{ steps.decide.output.category }}, 신뢰도 {{ steps.decide.output.confidence }})

        {{ steps.decide.output.summary }}

        **근거**
        {% for e in steps.triage.output.content.evidence %}
        - {{ e }}
        {% endfor %}

        **영향 대상**
        {% for a in steps.triage.output.content.affected_entities %}
        - {{ a }}
        {% endfor %}

        **권장 조치**
        {% for r in steps.triage.output.content.recommended_actions %}
        - {{ r }}
        {% endfor %}
        {% endif %}

        _AI 분석은 근거 정리용입니다. 조치는 담당자 결정 후 실행합니다._
```

- `cases.*` step의 파라미터는 `case_id`처럼 snake_case입니다([cheat sheet](https://www.elastic.co/docs/explore-analyze/workflows/reference/cheat-sheet)). observability Case는 `owner: observability`로 엽니다([RCA 예제](https://www.elastic.co/docs/explore-analyze/workflows/use-cases/observability/root-cause-analysis)).
- Case 태그에 AI 분류를 남기고 담당자의 판단과 비교하세요. 사람이 검토하지 않은 Case도 별도로 세세요.

### 6~9단계: 분기, 사람의 판단, 후속 조치

```mermaid
flowchart TD
  D{"AI 분류<br/>steps.decide.output.category"}
  D -->|planned_or_benign| B1["Case에 기록만"]
  D -->|single_request| B2["Slack 정보 알림<br/>당직자 호출 없음"]
  D -->|"service_degradation<br/>line_stop_risk<br/>needs_review"| N["Slack 판단 요청<br/>실행 화면 링크 포함"]
  N --> WI["waitForInput<br/>timeout 4h"]
  WI -->|단계 기한 만료| F["실행이 failed로 끝나면<br/>workflows.failed 처리"]
  WI --> REC["Case에 결정 기록"]
  REC --> X{"decision"}
  X -->|monitor| M["기록만"]
  X -->|false_positive| FP["기록, 주간 리뷰에서<br/>custom rule 검토"]
  X -->|planned_maintenance| CAL["ML calendar 이벤트 등록<br/>지금부터 종료 시각까지"]
  X -->|escalate| ESC["에스컬레이션 알림"]
  ESC --> L{"line_stop_risk인가"}
  L -->|아니오| END["종료"]
  L -->|예| AP["waitForApproval<br/>timeout 1h, Kibana 안에서만"]
  AP -->|거절| END
  AP -->|승인| OPS["조치 API 호출<br/>Case에 기록"]
```

```yaml
  # -------------------------------------------------------------------------
  # 6~9단계: 분기, 사람의 판단, 후속 조치
  # -------------------------------------------------------------------------
  - name: route
    type: switch
    expression: "{{ steps.decide.output.category }}"
    cases:
      - match: planned_or_benign
        steps:
          - name: note_benign
            type: cases.addComment
            with:
              case_id: "{{ steps.create_case.output.case.id }}"
              comment: "계획 작업 또는 운영상 의미 없는 변화로 분류되어 당직자 호출 없이 기록만 남겼습니다."
      - match: single_request
        steps:
          - name: notify_single_request
            type: slack
            connector-id: mfg-ops-slack
            with:
              message: |
                [정보] 특정 요청에 몰린 이상입니다. 라인 전체 대응은 필요하지 않은 것으로 보입니다.
                {{ steps.decide.output.summary }}
                Case: {{ kibanaUrl }}/app/observability/cases/{{ steps.create_case.output.case.id }}
    default:
      - name: notify_oncall
        type: slack
        connector-id: mfg-ops-slack
        with:
          message: |
            [판단 필요] 생산망 이상: {{ steps.decide.output.category }} (신뢰도 {{ steps.decide.output.confidence }})
            {{ steps.decide.output.summary }}
            원인 후보: {{ steps.decide.output.suspected_cause }}
            Case: {{ kibanaUrl }}/app/observability/cases/{{ steps.create_case.output.case.id }}
            대응 결정(4시간 안에): {{ steps.resolve.output.execution_url }}

      - name: review
        type: waitForInput
        timeout: 4h
        with:
          message: |
            ## 대응을 결정해 주세요

            **AI 분류:** {{ steps.decide.output.category }} (신뢰도 {{ steps.decide.output.confidence }})

            **요약:** {{ steps.decide.output.summary }}

            **원인 후보:** {{ steps.decide.output.suspected_cause }}

            **근거**
            {% for e in steps.triage.output.content.evidence %}
            - {{ e }}
            {% endfor %}

            **권장 조치**
            {% for r in steps.triage.output.content.recommended_actions %}
            - {{ r }}
            {% endfor %}
          schema:
            type: object
            properties:
              decision:
                type: string
                title: "대응 결정"
                enum: ["escalate", "monitor", "false_positive", "planned_maintenance"]
              maintenance_until:
                type: string
                title: "계획 정지 종료 시각 (planned_maintenance일 때, 예: 2026-12-06T20:00:00+09:00)"
              notes:
                type: string
                title: "메모"
            required: ["decision"]

      - name: record_decision
        type: cases.addComment
        with:
          case_id: "{{ steps.create_case.output.case.id }}"
          comment: |
            **담당자 결정:** {{ steps.review.output.response.decision }}
            **메모:** {{ steps.review.output.response.notes | default: '-' }}
            **응답자:** {{ steps.review.output.respondedBy }}
            **AI 분류와 비교:** {{ steps.decide.output.category }} → {{ steps.review.output.response.decision }}

      - name: on_escalate
        type: if
        condition: 'steps.review.output.response.decision : "escalate"'
        steps:
          - name: notify_escalation
            type: slack
            connector-id: mfg-ops-slack
            with:
              message: |
                [에스컬레이션] {{ steps.decide.output.summary }}
                결정: {{ steps.review.output.respondedBy }}
                Case: {{ kibanaUrl }}/app/observability/cases/{{ steps.create_case.output.case.id }}

          # 라인 정지 위험일 때만, 영향이 큰 조치를 한 번 더 승인받습니다.
          # 승인 링크를 외부로 보내지 않도록 channels는 두지 않습니다.
          - name: approve_restart
            type: waitForApproval
            if: 'steps.decide.output.category : "line_stop_risk"'
            timeout: 1h
            with:
              message: |
                ## 설비 I/F 어댑터 재시작을 실행할까요?

                {{ steps.decide.output.summary }}

                영향 대상: {{ steps.triage.output.content.affected_entities | join: ", " }}
              approveLabel: "재시작 실행"
              rejectLabel: "실행 안 함"

          - name: restart_adapter
            type: http
            if: "steps.approve_restart.output.response.approved : true"
            connector-id: mfg-ops-api
            with:
              method: POST
              url: "https://ops-api.example.internal/eqp-adapter/restart"
              body:
                case_id: "{{ steps.create_case.output.case.id }}"
                requested_by: "{{ steps.approve_restart.output.respondedBy }}"

          - name: record_restart
            type: cases.addComment
            if: "steps.approve_restart.output.response.approved : true"
            with:
              case_id: "{{ steps.create_case.output.case.id }}"
              comment: "설비 I/F 어댑터 재시작을 요청했습니다. 승인: {{ steps.approve_restart.output.respondedBy }}"

      - name: on_planned_maintenance
        type: if
        condition: 'steps.review.output.response.decision : "planned_maintenance"'
        steps:
          - name: register_calendar_event
            type: elasticsearch.request
            with:
              method: POST
              path: "/_ml/calendars/{{ consts.calendar_id }}/events"
              body:
                events:
                  - description: "workflow {{ execution.id }}: {{ steps.review.output.response.notes | default: '계획 정지' }}"
                    start_time: "{{ now | date_to_xmlschema }}"
                    end_time: "{{ steps.review.output.response.maintenance_until }}"

          - name: record_calendar
            type: cases.addComment
            with:
              case_id: "{{ steps.create_case.output.case.id }}"
              comment: "계획 정지로 판단되어 ML calendar `{{ consts.calendar_id }}`에 {{ steps.review.output.response.maintenance_until }}까지 이벤트를 등록했습니다."
```

- `planned_or_benign`이면 Case에 메모를 남깁니다. `single_request`이면 Slack에 정보 알림을 보내고, 두 경우 모두 당직자의 응답을 기다리지 않습니다. 나머지 분류에서는 Slack으로 판단을 요청하고 실행 화면에서 응답을 기다립니다. `switch.cases`는 map이 아니라 배열입니다([cheat sheet](https://www.elastic.co/docs/explore-analyze/workflows/reference/cheat-sheet)).
- 판단은 `waitForInput`으로 받습니다. 선택지가 넷이고 메모와 종료 시각까지 받아야 해서 JSON Schema 폼이 적합합니다([waitForInput](https://www.elastic.co/docs/explore-analyze/workflows/steps/wait-for-input)). 메시지 첫 줄에 결정할 내용을 쓰고, 근거를 메시지 안에 넣고, field는 적게 두라는 공식 가이드를 따랐습니다([Human-in-the-loop](https://www.elastic.co/docs/explore-analyze/workflows/authoring-techniques/human-in-the-loop)).
- 이 예제에서 Slack은 알림만 보내고 담당자는 Kibana 실행 화면에서 응답합니다. [실행 재개 API](https://www.elastic.co/docs/api/kibana/operation/operation-post-workflows-executions-executionid-resume)를 호출하려면 `workflowsManagement:execute`가 필요합니다. 9.5부터 제공하는 [Slack 응답 링크](https://www.elastic.co/docs/explore-analyze/workflows/authoring-techniques/human-in-the-loop)(미리보기)는 Kibana에 로그인하지 않아도 사용할 수 있고 첫 응답만 받습니다. 해당 설비의 승인 권한은 별도로 확인하세요.
- `line_stop_risk`에서 당직자가 에스컬레이션을 선택하면 [waitForApproval](https://www.elastic.co/docs/explore-analyze/workflows/steps/wait-for-approval)이 재시작 승인을 요청합니다. 거절해도 단계는 완료됩니다. `restart_adapter`와 `record_restart`는 모두 `response.approved`가 `true`일 때만 실행합니다.
- HTTP 본문의 `requested_by`에는 승인 단계의 응답자(`respondedBy`)가 들어갑니다. 본문에 있는 다른 값은 Case ID뿐입니다. 현장 책임자가 2라인 설비를 승인했는데 API가 1라인 설비를 선택해도 위 조건은 참입니다. 실제로 연결하려면 조치 API에서 응답자의 승인 권한과 해당 실행에서 승인한 설비를 대조하고, 둘 중 하나라도 확인할 수 없으면 요청을 거부하도록 하세요. 이 검사는 예시 코드에 없습니다.
- 승인 뒤 HTTP 응답을 받지 못했다면 요청은 이미 처리됐을 수 있습니다. 같은 조치를 다시 보내기 전에 API 접수 기록과 설비 로그를 확인하세요. 한 Case에 여러 조치가 있을 수 있으므로 승인한 조치마다 고유한 요청 ID를 발급하고, 같은 ID가 다시 오면 기존 처리 결과를 반환하도록 설계하세요.
- 승인 링크는 밖으로 보내지 않습니다. 외부 채널은 로그인 없이 누를 수 있는 짧은 수명의 링크를 보내는데, 공식 문서는 영향이 크거나 되돌리기 어려운 조치에는 쓰지 말라고 안내합니다. 그래서 재시작 승인에는 `channels`를 두지 않았습니다. 외부 응답 링크를 아예 끄려면 `kibana.yml`에서 `workflowsManagement.hitlExternalResume.enabled`와 `workflowsExecutionEngine.hitlExternalResume.enabled`를 `false`로 둡니다.
- calendar 이벤트는 앞으로 올 bucket에만 적용됩니다. 이미 분석된 결과는 소급해서 바뀌지 않으므로([05장](../05-noise-and-exceptions/#calendar와-scheduled-event)), 시작 시각은 지금(`{{ now | date_to_xmlschema }}`, ISO 8601)으로 넣습니다. calendar events API는 epoch millisecond나 ISO 8601 문자열을 받습니다([calendar events API](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-post-calendar-events)).

#### 응답이 없을 때

wait step이 응답 없이 실행 중인 상태는 아래처럼 바뀝니다. 9.5부터는 step별 기본 timeout이 있고, 지나면 step이 실패합니다([Human-in-the-loop](https://www.elastic.co/docs/explore-analyze/workflows/authoring-techniques/human-in-the-loop), [Workflow settings](https://www.elastic.co/docs/explore-analyze/workflows/authoring-techniques/settings)).

```mermaid
stateDiagram-v2
  [*] --> running
  running --> WAITING_FOR_INPUT: waitForInput 또는 waitForApproval
  WAITING_FOR_INPUT --> running: 응답 (실행 화면, resume API, Slack 링크)
  WAITING_FOR_INPUT --> failed: step timeout 경과
  WAITING_FOR_INPUT --> timed_out: settings.timeout 경과
  running --> timed_out: settings.timeout 경과
  running --> completed
  completed --> [*]
  failed --> [*]
  timed_out --> [*]
```

당직 채널로 실패를 알리려면 [이벤트 기반 트리거](https://www.elastic.co/docs/explore-analyze/workflows/triggers/event-driven-triggers) 중 `workflows.failed`를 사용하세요. 실행이 `failed`로 끝나야 알림용 워크플로가 시작됩니다. 전체 제한 8시간에는 두 대기 단계 외의 처리 시간도 들어갑니다. 예를 들어 승인 요청을 띄웠을 때 30분만 남았다면 승인 대기 한도인 1시간보다 전체 기한이 먼저 옵니다. [실행 상태](https://www.elastic.co/docs/explore-analyze/workflows/authoring-techniques/anatomy)가 `timed_out`인 건은 따로 조회하세요.

아래 알림용 워크플로는 서비스 계정을 지정하지 않아 실패한 워크플로의 권한을 이어받습니다. 서비스 계정을 지원하는 환경에서 알림용 워크플로에 계정을 지정했다면 그 계정의 [실행 권한](https://www.elastic.co/docs/explore-analyze/workflows/authorization)을 확인하세요.

```yaml
# mfg-anomaly-triage가 failed 상태로 끝나면 당직 채널로 알립니다.
# 기준: workflows.failed trigger는 Elastic Stack 9.5부터 GA (9.4 preview)
name: mfg-workflow-failure-alert
description: 생산망 이상 분석 workflow가 실패하면 당직 채널로 알립니다.
enabled: true
tags: ["anomaly-detection", "aiops", "manufacturing", "error-handler"]

triggers:
  - type: workflows.failed
    on:
      condition: "event.workflow.name : 'mfg-anomaly-triage'"

steps:
  - name: notify_failure
    type: slack
    connector-id: mfg-ops-slack
    with:
      message: |
        [workflow 실패] {{ event.workflow.name }}
        실패 step: {{ event.error.stepName }}
        오류: {{ event.error.message }}
        실행 화면: {{ kibanaUrl }}/app/workflows/{{ event.workflow.id }}?executionId={{ event.execution.id }}&tab=executions
```

### 확장하는 방법

| 확장 | 방법 |
| --- | --- |
| 더 깊은 원인 분석 | `ai.prompt` 대신 `ai.agent`로 Elastic Agent Builder agent를 부릅니다. `create-conversation: true`로 대화를 남기고 Case에 링크를 붙이는 예가 공식 문서에 있습니다([RCA 예제](https://www.elastic.co/docs/explore-analyze/workflows/use-cases/observability/root-cause-analysis)). 9.5부터 `ai.agent`의 `connector-id`는 deprecated이므로 `inference-id`를 쓰세요. |
| 담당 분리 | job이나 influencer 값으로 `switch`를 걸어 DB, 설비 I/F, AP 담당 채널을 나눕니다. |
| 오탐 학습 | 오탐으로 답한 건을 별도 index에 쌓고, 주간 리뷰에서 custom rule이나 filter list로 반영합니다. |
| 복구 알림 | rule action을 recovered 상태로 하나 더 두고, Case에 복구 시각을 남기는 짧은 workflow를 붙입니다. |

## 운영 API

### 생성 직후 확인

job을 모두 만들면 Anomaly Detection Jobs 화면에서 group 배지로 영역별 구성을 한눈에 확인할 수 있습니다. 아직 open하지 않았으므로 상태는 closed, datafeed는 stopped입니다.

![Anomaly Detection Jobs 목록에서 mes-로 검색한 화면. 각 job에 mes-all과 mes-apm, mes-host-metrics 같은 group 배지가 붙어 있습니다.](../../../../assets/ml-ad/mfg-jobs-list.jpg)

```
GET _ml/datafeeds/datafeed-mes-host-memory-pct/_preview
```

datafeed가 job에 넘기는 데이터를 미리 봅니다([runtime fields in datafeeds](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-configuring-transform)). 사용률이 정수로 나오는지, aggregation 입력 job의 결과에 분할 field와 influencer field가 모두 있는지 확인합니다.

### 메모리 추정

분할 field의 전체 종류 수(`overall_cardinality`)와 influencer의 bucket당 최대 종류 수(`max_bucket_cardinality`)를 넣어야 정확한 값이 나옵니다([estimate model memory API](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-estimate-model-memory), [03장](../03-memory-and-scale/#메모리-추정)).

```json
POST _ml/anomaly_detectors/_estimate_model_memory
{
  "analysis_config": {
    "bucket_span": "15m",
    "detectors": [
      { "function": "high_mean", "field_name": "memory_used_pct", "partition_field_name": "host.name" },
      { "function": "max", "field_name": "memory_used_pct", "partition_field_name": "host.name" }
    ],
    "influencers": ["host.name"]
  },
  "overall_cardinality": { "host.name": 200 },
  "max_bucket_cardinality": { "host.name": 200 }
}
```

trace.id를 influencer로 쓰는 L1, A3는 bucket(15분)당 trace.id 종류 수를 먼저 봅니다.

```json
GET logs-mes-*/_search
{
  "size": 0,
  "query": { "bool": { "filter": [{ "terms": { "log.level": ["W", "E"] } }, { "range": { "@timestamp": { "gte": "now-7d" } } }] } },
  "aggs": {
    "per_bucket": {
      "date_histogram": { "field": "@timestamp", "fixed_interval": "15m" },
      "aggs": { "trace_ids": { "cardinality": { "field": "trace.id" } } }
    },
    "max_trace_ids": { "max_bucket": { "buckets_path": "per_bucket>trace_ids" } }
  }
}
```

위 결과의 `max_trace_ids`를 넣어 추정합니다. 추정값이 `model_memory_limit`보다 크면 한도를 올리고, ML node 여유가 부족하면 trace.id influencer를 A3에만 남깁니다.

```json
POST _ml/anomaly_detectors/_estimate_model_memory
{
  "analysis_config": {
    "bucket_span": "15m",
    "categorization_field_name": "message",
    "per_partition_categorization": { "enabled": true, "stop_on_warn": true },
    "detectors": [
      { "function": "high_count", "by_field_name": "mlcategory", "partition_field_name": "event.dataset" },
      { "function": "rare", "by_field_name": "mlcategory", "partition_field_name": "event.dataset" }
    ],
    "influencers": ["mlcategory", "service.name", "host.name", "trace.id"]
  },
  "overall_cardinality": { "event.dataset": 20, "mlcategory": 500 },
  "max_bucket_cardinality": { "mlcategory": 100, "service.name": 30, "host.name": 50, "trace.id": 3000 }
}
```

이 글에는 위 두 요청의 응답 기록이 남아 있지 않아 추정값을 제시하지 않습니다. 각 환경에서 H1의 추정값이 설정값 128mb 안에 드는지, L1의 추정값이 설정값 256mb 안에 드는지 확인하세요. L1은 실제 `max_trace_ids`로 다시 추정한 뒤 한도를 정하세요.

### Job 시작

Open API는 job을 하나씩 받습니다([open job API](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-open-job)). `start`는 시간대를 포함한 ISO 8601이나 epoch ms로 주고, `end`를 생략하면 과거 데이터를 학습한 뒤 실시간으로 계속 분석합니다([start datafeed API](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-start-datafeed)).

```
POST _ml/anomaly_detectors/mes-host-memory-pct/_open
```

```json
POST _ml/datafeeds/datafeed-mes-host-memory-pct/_start
{ "start": "2026-10-27T00:00:00+09:00" }
```

### 계획 정지 calendar

calendar에는 group 이름으로 여러 job을 한 번에 연결할 수 있습니다([calendar job API](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-put-calendar-job)). workflow가 이벤트를 넣는 대상도 이 calendar입니다.

```json
PUT _ml/calendars/mes-planned-downtime
{ "description": "MES 계획 정지: 정기 PM, 공휴일 휴무, 연말 셧다운" }
```

```
PUT _ml/calendars/mes-planned-downtime/jobs/mes-all
```

```json
POST _ml/calendars/mes-planned-downtime/events
{
  "events": [
    { "description": "2026-12 정기 PM (1라인)", "start_time": "2026-12-06T08:00:00+09:00", "end_time": "2026-12-06T20:00:00+09:00" },
    { "description": "연말 셧다운", "start_time": "2026-12-31T00:00:00+09:00", "end_time": "2027-01-02T00:00:00+09:00" }
  ]
}
```

![Kibana의 calendar 편집 화면. Groups에 mes-all이 연결되어 있고, 정기 PM과 연말 셧다운 이벤트 두 건이 보입니다.](../../../../assets/ml-ad/mfg-calendar.jpg)

화면의 시각은 브라우저 시간대(KST)입니다. **위 요청의 함정은 설명에 1라인이라고 적어도 `mes-all`의 13개 작업에 모두 적용된다는 점입니다.** 2라인이 가동 중이면 첫 이벤트를 빼세요. 전체 YAML은 라인별 범위를 확인하지 않습니다. 1라인 전용 작업과 calendar를 분리하기 전에는 공통 calendar 자동 등록을 끄고 정비 기록만 Case에 남기세요.

### 운영 중 결과 필터 조정

```json
POST _ml/anomaly_detectors/mes-host-cpu-pct/_update
{
  "detectors": [
    {
      "detector_index": 0,
      "custom_rules": [
        { "actions": ["skip_result"], "conditions": [{ "applies_to": "actual", "operator": "lt", "value": 60 }] }
      ]
    }
  ]
}
```

custom rule, group, custom URL, model plot, 결과 보관 기간은 운영 중에 바꿀 수 있습니다. detector, 분할 field, bucket span은 바꿀 수 없어서 job을 다시 만들어야 합니다([01장](../01-job-design/#구성-요소)).

<span id="무엇이-잘못될-수-있는가"></span>

## 실패 유형과 대응

| 증상 | 원인 | 확인과 대응 |
| --- | --- | --- |
| alert는 생기는데 workflow가 안 돈다 | rule의 Actions에 workflow가 붙어 있지 않거나, workflow가 disabled | rule 편집 화면의 Actions에서 Workflows 확인. `type: alert`만으로는 실행되지 않습니다. |
| 단계에서 권한 오류가 발생한다 | 실행 계정의 권한 부족 | 규칙 저장자와 지정한 서비스 계정을 구분해 실패한 단계에 필요한 권한을 확인합니다. 외부 접속 오류는 커넥터 자격 증명도 봅니다. |
| `elasticsearch` step이 API key 오류로 실패한다 | 저장된 API key가 무효(의존하던 role 삭제 등). 목록 화면에는 따로 표시되지 않음 | workflow를 다시 저장하거나 Enabled를 껐다 켜서 key 갱신([Workflow authorization](https://www.elastic.co/docs/explore-analyze/workflows/authorization)) |
| 실행 시작이 몇 분씩 늦다 | Kibana Task Manager 포화(직접 구축 환경에서 rule과 task가 많을 때) | Task Manager health API, [Task Manager 문제 해결](https://www.elastic.co/docs/troubleshoot/kibana/task-manager) |
| 첫 step이 출력 크기 한도로 실패한다 | 많은 alert를 한 번에 받았거나 alert 문서를 통째로 복사 | action을 alert마다 실행으로, 첫 step에서 필요한 field만 추출. 필요하면 `settings.max-step-size` 조정 |
| AI 분류가 항상 `needs_review` | AI connector 오류나 timeout, 모델 미지정 | 실행 화면에서 `triage` step의 오류 확인. connector ID와 Feature Settings의 모델 확인 |
| 당직자가 판단 요청을 못 봤다 | 이 예시는 `waitForInput`에 외부 알림 채널을 지정하지 않음 | 별도 Slack 단계의 전송 결과와 실행 화면 링크를 확인 |
| 대기 중 응답을 받지 못했다 | 단계 또는 전체 실행 기한이 지남 | 실행이 끝났다면 `failed`와 `timed_out`을 구분하고 어느 기한이 먼저 지났는지 확인 |
| calendar 등록이 실패한다 | `manage_ml` 권한 없음, 종료 시각 형식 오류 | 실행 화면에서 응답 값 확인. 종료 시각은 `2026-12-06T20:00:00+09:00`처럼 시간대를 포함한 ISO 8601 |
| 같은 이상으로 workflow가 여러 번 돈다 | action 상태에 ongoing이 켜져 있음 | Action frequency의 상태를 new만 남김 |
| 승인 없이 조치가 실행됐다 | 조치 step에 `if` 조건 누락. 거절도 step 성공으로 끝남 | 조치 step마다 `if: "steps.<승인 step>.output.response.approved : true"` 확인 |

## 실측한 구간은 A2 탐지부터 승인 뒤의 분기까지입니다

2026년 12월 18일 ECH 9.6.0(데이터 노드 4대)에서 새 job 두 개에 같은 합성 입력을 넣었습니다. 각 job은 `mes / TrackIn`의 15분 집계 1,352개를 처리하고 종료했습니다. 처음 14일간 구간별 건수는 1,500~1,590건입니다. 15일째 첫 구간에 장애를 한 번 넣고 정상 구간 7개를 더 보냈습니다. 배포 버전과 데이터 노드 수는 실습 README의 기록이며, 공개한 ML 응답에는 들어 있지 않습니다. 두 job은 같은 배포에서 실행했으므로 독립된 환경의 반복은 아닙니다.

| A2 detector | 장애 구간의 모델 예상값 → 관측값 | 조회 시점 record score job 1 / job 2 |
| --- | --- | --- |
| 응답 시간 | 50.54 → 600 ms | 94.89 / 94.89 |
| 분당 처리량 | 100.06 → 10건 | 94.89 / 94.89 |
| 실패율 | 1.19 → 35% | 94.89 / 94.89 |
| 15분 건수 | 1,497.98 → 150건 | 94.89 / 94.89 |

2026년 11월 14일 00:00 UTC부터 15분간 합성 입력에는 `TrackIn` 1,530건이 있었고 두 job 모두 확정 이상 레코드를 한 건도 반환하지 않았습니다. 11월 15일 같은 시간에는 150건에 job별로 이상 레코드가 네 개씩 나왔습니다. 입력 생성기가 실패율 35%를 따로 지정했으므로 실패 건수는 알 수 없습니다.

2026-12-27에는 서로 독립인 로컬 Elasticsearch 9.6.0 단일 노드 두 곳에서 같은 요청을 다시 보내고 응답 원문을 남겼습니다([`rerun-local`](https://github.com/Munsik/engineering-notes/tree/6ae484a397009ebaa9c7ce9e75d103f4b0e76d14/labs/field-validation/rerun-local)). 두 환경 모두 두 job이 1,352건을 처리했고, 11월 14일 00:00 구간은 0건, 11월 15일 00:00 구간은 네 탐지기에 한 건씩이었습니다. 관측값과 점수(94.89)는 ECH와 같았고 예상값은 원본의 끝자리에서 차이가 났지만 표의 단위로 환산해 소수 둘째 자리까지 반올림하면 같았습니다. 로컬 두 환경의 결과는 서로 같았습니다.

`typical`은 모델 예상값입니다. [record score](https://www.elastic.co/docs/api/doc/elasticsearch/operation/operation-ml-get-records)는 모델이 계산한 확률을 0~100으로 정규화한 값이며 높을수록 이례적입니다. 이 입력에서 분당 처리량은 15분 건수를 15로 나눈 값입니다. 두 지표가 함께 내려갔다고 장애를 두 건으로 세지 마세요. 같은 서비스와 시간대의 경보를 묶고, 확인된 장애의 점수가 낮다면 집계 간격과 누락 구간부터 확인하세요.

Workflow에는 각 작업의 장애 구간 응답을 두 번씩, 전날 응답을 한 번씩 수동으로 전달했습니다. 두 작업의 공개 응답은 내용이 같아 장애 입력 네 번과 전날 입력 두 번은 각각 같은 문자열이었고, 여섯 실행 모두 같은 배포와 커넥터를 썼습니다. 로컬 반복에서는 이 workflow를 실행하지 않았습니다. AI 단계가 ECH의 유료 추론 커넥터를 쓰기 때문입니다. 실제 사용한 커넥터는 `.anthropic-claude-4.8-opus-chat_completion`입니다. `ai.prompt`에 실패율이 20%를 초과하고 건수가 예상값의 절반 미만이면 `line_stop_risk`로 분류하라고 지정했습니다. [승인 단계](https://www.elastic.co/docs/explore-analyze/workflows/steps/wait-for-approval)는 [resume API](https://www.elastic.co/docs/api/kibana/operation/operation-post-workflows-executions-executionid-resume)로 응답했습니다.

| 입력과 응답 | AI 단계 소요 시간(ms) 1회 / 2회 | 승인 대기 진입 | 모의 조치 표시 |
| --- | --- | --- | --- |
| 장애, 승인 | 1,817 / 1,619 | 2/2 | 2/2 |
| 장애, 거절 | 1,615 / 1,549 | 2/2 | 0/2 |
| 전날, 이상 레코드 없음 | 1,551 / 1,615 | 0/2 | 0/2 |

거절 두 건 모두 `gate` 단계는 `completed`였지만 `response.approved`는 `false`였고 `marker`가 없었습니다. 승인 두 건에는 `marker.output.simulated`가 `true`로 남았습니다. 실습 README에는 여섯 실행이 모두 완료됐다고 적혀 있습니다. 공개한 JSON은 단계별 기록이므로 전체 실행 상태를 독립적으로 확인할 수는 없습니다. 공개한 네 건은 `gate.output`에서 `response.approved`만 골라 저장해 응답자가 남지 않았고, 시험한 YAML의 승인 단계에는 설비 ID가 없습니다. 어느 설비에 대해 누가 승인했는지는 이 기록으로 확인할 수 없습니다.

거절 뒤 모의 조치 표시가 남은 실행은 거절 두 건 중 0건입니다. 승인 두 건과 승인 대기 단계에 들어가지 않은 전날 두 건은 분모에서 제외했습니다. 거절이 없으면 이 비율을 계산할 수 없습니다. 거절 뒤 표시가 하나라도 남으면 자동 조치를 중지하고 응답 경로와 `approved : true` 조건을 확인하세요. 표의 시간은 AI 단계의 `executionTimeMs`로 승인 대기 시간을 제외합니다.

미리 집계한 입력과 짧은 분류 지시를 썼습니다. 장애 한 종류를 반복한 결과로 분류 정확도를 추정할 수 없습니다. 실제 공장의 APM 원본, 당직자, 설비 API가 없어 1분 집계 변환, alert 연결, Case·Slack, 현장 대응 시간과 재시작은 검증 범위에서 뺐습니다. 승인 뒤에는 `data.set`으로 표시만 남겼습니다.

[입력 생성과 실행 절차](https://github.com/Munsik/engineering-notes/tree/89735c400ca5f95de6626bb5f440d62c6199f261/labs/field-validation) · [ML 응답](https://github.com/Munsik/engineering-notes/blob/89735c400ca5f95de6626bb5f440d62c6199f261/labs/field-validation/mes.json) · [실행한 YAML](https://github.com/Munsik/engineering-notes/blob/89735c400ca5f95de6626bb5f440d62c6199f261/labs/field-validation/mes.yaml) · [단계별 응답](https://github.com/Munsik/engineering-notes/blob/89735c400ca5f95de6626bb5f440d62c6199f261/labs/field-validation/steps.json)

[핵심 판단](#key-takeaway)

[승인 기록을 조회한 별도 시험](https://github.com/Munsik/engineering-notes/tree/89735c400ca5f95de6626bb5f440d62c6199f261/labs/editorial-103/approval-and-grades)에서는 합성 문서 다섯 건 중 조치 표시가 있는 세 건을 확인했습니다. A는 승인, C는 거절, D는 응답 누락이었습니다. ES|QL에서 표시가 있는 문서에 `approved == false`를 적용하면 C만 나왔고, 괄호 안에 `OR approved IS NULL`을 더하면 C와 D가 나왔습니다. 자체 관리형 Elasticsearch 9.6.0 Basic에서 두 번 모두 같았습니다. D는 승인 여부가 미확인입니다. 워크플로를 다시 실행하기 전에 해당 요청과 응답 기록부터 찾으세요.

승인이 두 건이고 요청도 두 건이면 충분할까요? [실행별로 승인 대상과 요청 대상을 대조했습니다](https://github.com/Munsik/engineering-notes/tree/1aaa3fcef55c5059624b7f1fbbebec734dd389d3/labs/editorial-103/targets-and-routing). L1과 L2의 승인은 그대로 두고 요청 대상만 맞바꾸자 일치한 기록이 2건에서 0건으로 줄었습니다. 첫 요청을 바로잡고 둘째 요청의 대상 값을 비우자 한 건은 일치했고 다른 한 건은 미확인이었습니다. 둘째 대상도 복구하자 다시 두 건이 일치했습니다. 자체 관리형 Elasticsearch 9.6.0 Trial에서 합성 기록을 두 번 비교한 결과가 같았습니다. 실제 설비에는 요청을 보내지 않았습니다. 승인자와 대상 설비를 실행별로 확인할 수 있을 때까지 재시작을 보류하세요.

## 검증과 적용 순서

### 검증 방법

1. **job**: `_preview`로 datafeed 출력을 보고, 4주 학습 뒤 상위 이상을 실제 장애 이력과 대조합니다([06장](../06-operations/#도입-단계별-확인-항목)).
2. **workflow 단독**: workflow 편집기의 Test 실행이나 Test workflow API로 각 step의 입력과 출력을 확인합니다. Slack connector는 테스트 채널을 가리키게 합니다.
3. **rule과 연결**: 테스트 space에서 같은 job group을 대상으로 severity를 낮춘 rule을 만들어 실제 alert로 workflow를 돌려 봅니다. 실행 화면에서 `resolve` step의 출력이 비어 있지 않은지부터 봅니다.
4. **사람의 판단**: 당직자가 실제로 링크를 받아 응답하는 데 걸리는 시간을 측정하고, timeout을 정합니다.
5. 몇 주간 AI 분류별로 당직자가 독립적으로 검토한 Case 중 같은 분류를 선택한 건수와 비율을 기록합니다. 검토가 없으면 비율을 계산하지 않습니다. 알림을 생략한 Case도 표본으로 검토하고, 일치율이 낮거나 확인되지 않은 분류는 계속 알리세요.

### 적용 순서

| 단계 | 적용 | 이유 |
| --- | --- | --- |
| 1 | H6, A1, H1, H2, A3 | 수집 공백과 서비스·호스트 상태부터 확인합니다. |
| 2 | L2, L1, A4 | 로그 field 정합성을 확인한 뒤 적용합니다. |
| 3 | L3, A2, H3, H4, H5, custom URL | 핵심 메시지, 트랜잭션, 서버 역할 같은 업무 정보가 필요합니다. |
| 4 | rule과 workflow(기록과 분류까지) | Slack 알림 없이 AI 분류를 Case에만 쌓으며 사람의 판단과 비교합니다. |
| 5 | Slack 알림, `waitForInput`, calendar 연동, `workflows.failed` 알림 | 당직자 응답과 실패 알림을 확인합니다. 일부 라인만 정비할 때는 공통 calendar 자동 등록을 끄세요. |
| 6 | `waitForApproval`을 건 조치 | 마지막에 켭니다. 조치 대상 API의 멱등성과 롤백 방법을 먼저 정합니다. |

## 정리

<aside id="key-takeaway" aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">핵심 판단</p>

**현장 책임자가 자동화할 조치와 대상 설비를 먼저 정합니다.** 이 설계에서는 경보를 받으면 조사 자료를 자동으로 모읍니다. Track-out 로그가 끊겨도 라인을 자동으로 멈추지 마세요. 인터페이스 재시작은 책임자가 해당 설비에 대해 그 요청을 승인할 때까지 보류하세요.

당직자는 먼저 제조 실행 시스템(MES) 원장에서 같은 15분 동안 새 생산 실적이 들어왔는지 확인하세요. 실적이 이어졌다면 설비별 수신 로그와 APM, 호스트 수집 기록에서 누락 지점을 찾습니다. 원장도 비었다면 현장에 생산 상태를 확인하세요. 인터페이스 장애가 확인되면 재시작 대상과 복구 절차를 검토합니다.

실습에서 완료된 승인 단계 네 건 중 두 건은 거절이었습니다. 실행별로 응답자와 `response.approved`, 승인 대상을 조치 API의 요청 기록과 대조하세요. 승인이 없으면 요청을 보내지 말고, 거절 뒤 요청이 한 건이라도 나갔다면 자동 조치를 중지하세요. 승인 뒤 API 응답이 없으면 처리 여부를 확인할 때까지 재시도를 보류하세요.

실습에서는 승인 뒤 모의 표시만 남겼습니다. 현장에서는 설비 로그에서 재시작 결과를, MES 원장에서 새 생산 실적이 다시 들어온 시각을 각각 확인하세요.

</aside>

[10장](../10-operating-loop/)에서는 이 기록으로 당직자가 언제 개입해야 하는지 검토합니다.

## 참고 문서

- [Workflows](https://www.elastic.co/docs/explore-analyze/workflows)
- [Alert triggers](https://www.elastic.co/docs/explore-analyze/workflows/triggers/alert-triggers)
- [Workflow settings](https://www.elastic.co/docs/explore-analyze/workflows/authoring-techniques/settings)
- [Workflow authorization](https://www.elastic.co/docs/explore-analyze/workflows/authorization)
- [AI steps](https://www.elastic.co/docs/explore-analyze/workflows/steps/ai-steps)
- [Human-in-the-loop workflows](https://www.elastic.co/docs/explore-analyze/workflows/authoring-techniques/human-in-the-loop)
- [waitForInput](https://www.elastic.co/docs/explore-analyze/workflows/steps/wait-for-input) / [waitForApproval](https://www.elastic.co/docs/explore-analyze/workflows/steps/wait-for-approval)
- [Elasticsearch action steps](https://www.elastic.co/docs/explore-analyze/workflows/steps/elasticsearch)
- [Templating](https://www.elastic.co/docs/explore-analyze/workflows/templating)
- [Workflows cheat sheet](https://www.elastic.co/docs/explore-analyze/workflows/reference/cheat-sheet)
- [Automate root cause analysis for an observability alert](https://www.elastic.co/docs/explore-analyze/workflows/use-cases/observability/root-cause-analysis)
- [Kibana Task Manager health monitoring](https://www.elastic.co/docs/deploy-manage/monitor/kibana-task-manager-health-monitoring)
- [Adding custom URLs to machine learning results](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-configuring-url)
- [Detecting anomalous categories of data](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-configuring-categories)
- [Aggregating data for faster performance](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-configuring-aggregation)
- [Integrate Elastic APM with machine learning](https://www.elastic.co/docs/solutions/observability/apm/machine-learning)
- [Metrics in Elastic APM](https://www.elastic.co/docs/solutions/observability/apm/metrics)
- [Traces](https://www.elastic.co/docs/solutions/observability/apm/traces) / [Transactions](https://www.elastic.co/docs/solutions/observability/apm/transactions) / [Errors](https://www.elastic.co/docs/solutions/observability/apm/errors)
- [Get overall bucket results (API)](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-get-overall-buckets)
- [Add scheduled events to calendar (API)](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-post-calendar-events)
- [elastic/workflows 예제 라이브러리](https://github.com/elastic/workflows)
