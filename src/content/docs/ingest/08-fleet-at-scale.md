---
title: "Fleet에서 대규모 Elastic Agent 정책 배포와 업그레이드"
description: "Fleet 정책이나 버전을 바꾼 뒤 카나리별 송신 순번과 실제 수집한 Agent ID를 대조해 다음 그룹의 배포 여부를 결정합니다."
related:
  - ingest/03-no-gap-ingest
  - change/07-cluster-config
  - ingest/07-collector-sizing
sidebar:
  label: 08. Fleet 운영
  order: 8
tags: [ingest, changes, automation]
measuredVersions: ["9.5.4", "9.5.5", "9.6.0"]
lastReviewed: '2026-12-25'
---

컨테이너를 교체한 뒤 Fleet에 같은 호스트가 두 번 보입니다. 두 항목 모두 `online`이고 새 로그도 검색됩니다. 다음 그룹을 배포하기 전에 전환 후 로그를 어느 Agent가 수집했는지 확인하세요.

:::note[기준]
- Elastic Stack 9.6과 직접 운영하는 Fleet Server를 기준으로 2026년 12월 25일에 공식 문서를 확인했습니다. 실습에서는 Fleet Server와 Agent에 9.5.x를 사용했습니다.
- 정책별 자동 업그레이드는 Stack 9.1에서 정식 출시됐습니다. [직접 설치형](https://www.elastic.co/subscriptions)과 [Elastic Cloud Hosted](https://www.elastic.co/subscriptions/cloud) 구독표에서 `Automatic agent binary upgrades`와 통합 정책 재사용은 Enterprise에 표시됩니다. 업그레이드 예약과 정책별 출력 할당은 직접 설치형에서 Platinum과 Enterprise, Hosted에서 Gold와 Platinum, Enterprise에 표시됩니다. 직접 설치형 Platinum은 기존 고객용입니다. Fleet 관리 Agent의 [수동 롤백](https://www.elastic.co/docs/reference/fleet/upgrade-elastic-agent)은 9.3에서 정식 출시됐으며, 구독과 이전 설치 파일 보존 여부를 따로 확인해야 합니다.

[정책 조회 시험 환경](https://github.com/Munsik/engineering-notes/tree/2ec3a6280cf06df1390dd62508e5f6706cc7ff9e/labs/field-validation)
:::

[핵심 판단](#key-takeaway)

## Fleet 구조: 정책, revision, check-in

- Agent는 Fleet Server에 HTTP long-polling으로 check-in합니다. 기본 설정에서는 전달할 변경이나 작업이 없으면 5분 뒤 다시 요청합니다([Agent health status](https://www.elastic.co/docs/reference/fleet/agent-health-status)). 이 시간은 Fleet Server의 `server.timeouts.checkin_long_poll` 설정으로 조정할 수 있습니다([Fleet Server scalability](https://www.elastic.co/docs/reference/fleet/fleet-server-scalability)).
- 정책을 바꾸면 새 revision이 만들어지고, 그 정책의 Agent는 다음 check-in 응답으로 새 revision을 받습니다. 연결이 끊긴 Agent까지 동시에 반영됐다고 볼 수 없습니다.
- [Fleet의 상태 표시](https://www.elastic.co/docs/reference/fleet/monitor-elastic-agent)에서 `Healthy`는 등록과 check-in을 마쳤고 정책 업데이트나 바이너리 자동 업그레이드를 진행 중이지 않다는 뜻입니다. 설치된 버전이 오래됐어도 이 상태가 표시될 수 있습니다. `Unhealthy`이면 입력에 필요한 권한이 빠졌는지 등 오류나 기능 저하의 원인을 확인하세요. [Fleet Server](https://www.elastic.co/docs/reference/fleet/fleet-server-scalability)는 check-in이 5분간 없으면 `Offline`으로 판정합니다. long-poll 대기 시간을 늘려도 이 기준은 그대로입니다. inactivity timeout은 `Offline`에서 `Inactive`로 바뀌는 시간을 정합니다.

## 정책 설계

변경을 먼저 시험하는 소수의 Agent를 카나리라고 합니다. 운영 정책을 나눌 때는 아래 조건을 확인하세요.

| 기준 | 나누는 이유 |
| --- | --- |
| OS | integration과 경로가 다름. Windows와 Linux를 한 정책에 두면 쓰지 않는 입력 오류가 상태를 흐림 |
| 역할(웹, DB, 수신 전용, 폴링 전용) | 수집 대상이 다름. 같은 범위를 폴링하면 중복 위험 |
| 네트워크 구역 | 출력(Elasticsearch, Logstash)과 proxy가 다름 |
| 변경 위험도 | 카나리 정책을 따로 두고 변경을 먼저 적용 |

Agent 하나에 정책 하나를 할당합니다. [같은 component를 쓰는 입력](../04-syslog-udp/#같은-component를-쓰는-입력은-서로-영향을-준다)을 독립적으로 배포하려면 수신 전용 호스트를 고려하세요. [직접 설치](https://www.elastic.co/docs/reference/fleet/install-elastic-agents)는 호스트당 Agent 하나만 지원합니다. 한 호스트에 컨테이너를 여러 개 두면 각 Agent의 상태 볼륨을 분리하세요.

직접 운영하는 [Fleet 인스턴스](https://www.elastic.co/docs/reference/fleet/fleet-server-scalability)에서는 모든 Kibana 공간을 합쳐 Agent 정책을 최대 1,000개까지 지원합니다. [Elastic Cloud Serverless](https://www.elastic.co/docs/reference/fleet/agent-policy)의 상한은 500개입니다. 호스트마다 정책을 만들기 전에 같은 역할과 변경 일정을 공유하는 호스트를 묶을 수 있는지 확인하세요.

## 변경 적용 순서

1. 시험 환경에서 변경을 검증하고, 운영과 같은 입력·출력·모니터링 조건으로 소수 Agent의 카나리 정책을 만듭니다.
2. [여러 Agent 정책이 공유하는 통합 정책](https://www.elastic.co/docs/reference/fleet/agent-policy)과 출력을 확인합니다. 공유 설정을 수정하면 운영에도 영향을 줄 수 있습니다. 변경 대상을 분리할 수 없다면 운영에서 시험하지 마세요. 정책별 출력 할당과 통합 정책 재사용은 구독 조건을 확인하세요.
3. 카나리와 변경하지 않을 대조군의 Agent ID, 정책 ID, revision, 버전을 기록합니다. 재등록한다면 이전 ID와 새 ID를 연결해 둡니다. 변경 후 카나리가 목표 정책과 버전을 받았는지, 대조군이 그대로인지 확인합니다.
4. 전환 후 새 로그를 쓰고, 쓰기가 끝난 구간의 [송신·저장 순번](../05-count-reconciliation/)과 수집한 Agent를 대조합니다. 송신 목록이 없다면 배포를 보류하고 발신 측에 요청하세요. 새 로그가 없다면 [흐름 dashboard](../06-flow-dashboard/)에서 입력과 출력이 갈라진 시점을 찾습니다.

[정책 유형](https://www.elastic.co/docs/reference/fleet/agent-policy)도 확인하세요. 자물쇠가 표시된 hosted 정책이라면 Kubernetes나 Elastic Cloud처럼 해당 Agent를 관리하는 플랫폼에서 업그레이드하세요. Stack 9.4부터는 통합에 최소 Agent 버전 요건이 있으면 업그레이드 뒤 Fleet이 [버전에 맞는 정책으로 재할당](https://www.elastic.co/docs/reference/fleet/upgrade-elastic-agent)할 수 있습니다. 이때는 재할당 후 예상하는 정책 ID와 revision을 기준으로 대조하세요.

Agent 바이너리의 자동 업그레이드 비율은 일반 정책 수정의 적용 범위를 제한하지 않습니다.

출력 변경은 따로 조심합니다. 정책에 할당된 기존 출력을 수정하는 것, 예를 들어 같은 클러스터를 가리키는 고정 IP를 부하 분산기 주소로 바꾸는 것은 다시 수집을 일으키지 않습니다. 새 출력을 등록해 정책에 할당하면 Agent가 integration을 다시 만들고 registry가 새로 생겨, 소스에 남아 있는 로그를 다시 보낼 가능성이 높습니다([Considerations when changing outputs](https://www.elastic.co/docs/reference/fleet/fleet-settings-changing-outputs)). 목적지 클러스터가 같다면 기존 출력을 수정하고, 목적지가 실제로 바뀔 때만 새 출력을 할당합니다. 절차는 [03](../03-no-gap-ingest/#출력을-바꿀-때-수정과-교체는-다르다)에 있습니다.

두 Agent가 같은 순번을 쓰면 순번만으로는 누락을 찾지 못할 수 있습니다. [저장 내역 비교](https://github.com/Munsik/engineering-notes/tree/d673d29a720619e2f18c82f976c717a6f15f03cb/labs/editorial-103/identity-check)에서는 A와 B가 1번을 한 건씩 보내기로 했습니다. 두 번째 문서의 송신자를 B에서 A로 바꿔도 순번은 여전히 1, 1입니다. 송신자와 순번을 짝지으면 A의 중복과 B의 누락이 드러납니다. B로 되돌리자 두 쌍이 예상과 일치했습니다. 자체 구축 Elasticsearch 9.6.0 Basic에서 합성 문서를 직접 넣은 두 회차의 결과입니다. 실제 Agent가 중복 전송한 원인은 이 시험으로 알 수 없습니다.

## Agent 업그레이드

| 방법 | 동작 | 근거 |
| --- | --- | --- |
| 즉시 | 선택한 Agent의 업그레이드를 바로 시작합니다. 한 번에 10대를 넘기면 이 방식은 권장하지 않습니다. | [Upgrade Elastic Agents](https://www.elastic.co/docs/reference/fleet/upgrade-elastic-agent) |
| 유지 보수 시간대 | 지정한 시간에 걸쳐 고르게 나눠 진행 | 같은 문서 |
| 정책별 자동 업그레이드의 배포 기간 | 업그레이드 대상이 10대 이상이면 자동 적용. 10분과 `대수 x 0.03`초 중 큰 값 | 같은 문서 |
| 정책 단위 자동 업그레이드(9.1 GA) | 활성 Agent 기준으로 대상 버전과 비율(%)을 지정. 신규 할당 시 대상 수 재조정. 자동 작업의 기본 실행 간격은 30분 | 같은 문서. 구독 등급 조건 |
| 롤백(9.3 GA) | Fleet 관리 Agent를 이전 버전으로 되돌림 | 같은 문서. 구독 등급 조건 |

- rollout 기간 안의 Agent는 업그레이드가 시작되기 전에도 `Updating` 상태로 보입니다(같은 문서).
- 바이너리를 업그레이드할 때는 기존 파일과 새 파일을 함께 저장할 수 있도록 디스크 공간을 두 배로 잡습니다([07](../07-collector-sizing/#elastic-agent)).
- Agent는 업그레이드하면서 다시 시작합니다. 수신 전용 Agent는 한 대씩 업그레이드합니다([03](../03-no-gap-ingest/#agent)).

![Fleet의 Agent 업그레이드 대화 상자. 여러 Agent를 고른 뒤 대상 버전과 Rollout period(2 hours)를 지정합니다.](../../../assets/ingest/ingest-fleet-upgrade.jpg)

화면에서는 Agent 3대를 9.5.7로 올리고 배포 기간을 2시간으로 정했습니다. 이 설정만 보고 세 대가 모두 2시간 안에 업그레이드를 마쳤다고 판단할 수는 없습니다. 배포가 끝나면 처음 선택한 Agent ID별로 실제 버전과 새 이벤트를 확인하세요.

[Kibana v9 일괄 업그레이드 API](https://www.elastic.co/docs/api/kibana/v9/operation/operation-post-fleet-agents-bulk-upgrade)의 `POST /api/fleet/agents/bulk_upgrade`에는 `agents`와 `version`이 필요합니다. 호출에는 `fleet-agents-all` 권한과 `kbn-xsrf` 헤더가 필요합니다. 배포 전에 대상 ID 목록을 보관하세요. `rollout_duration_seconds`를 지정하면 최솟값은 600초입니다. `batchSize`는 별도 옵션입니다. 응답의 `actionId`나 `count`로 각 Agent의 설치 완료를 확인할 수는 없습니다.

### 업그레이드 순서

1. [설치 방식과 버전 제약](https://www.elastic.co/docs/reference/fleet/upgrade-elastic-agent)을 확인하세요. DEB·RPM은 패키지를, 컨테이너는 이미지를 교체합니다. Fleet에서 새 마이너 버전으로 올릴 때는 호환성을 확인하고 Fleet Server를 먼저 올립니다. 같은 마이너 안에서는 Agent 패치가 더 높아도 됩니다.
2. 카나리를 먼저 올리고 관찰합니다. 예를 들어 하루 동안 정상 수집을 확인한 뒤 정책별 자동 업그레이드 비율을 10%, 50%, 100%로 늘립니다. 이 기능이 없으면 정책별로 유지 보수 시간대를 나눕니다. 특정 시작 시각을 예약하려면 별도 구독 조건을 확인하세요.
3. 문제가 생기면 확대를 중단합니다. Fleet에서 수동으로 롤백하려면 직전 버전과 현재 버전이 모두 9.3.0 이상이어야 합니다. DEB·RPM은 지원하지 않습니다. 구독과 직전 설치 파일을 확인하고 업그레이드 후 7일 안에 롤백하세요. 여러 대를 선택하면 롤백 메뉴가 보여도 일부는 실패할 수 있습니다. 카나리부터 되돌리고 각 Agent의 버전과 재수집에 따른 중복을 확인하세요.

[알려진 문제](https://www.elastic.co/docs/release-notes/fleet-server/known-issues)도 확인하세요. Fleet Server 9.5.5(실습에 사용한 버전)와 9.4.8에서는 재시작 후 check-in에 성공해도 정책 전달이 멈출 수 있습니다. `Updating`이 계속되면 `Waiting for initial configuration and composable variables` 메시지와 실제 revision을 확인하세요. Fleet 9.4.6과 9.5.3에서는 원격 Elasticsearch를 모니터링 출력으로 쓸 때 Agent가 반복해서 재시작할 수 있어 카나리에도 같은 모니터링 조건이 필요합니다.

integration 업그레이드도 같은 순서로 다룹니다. 자동 업그레이드 설정과 mapping 변경 위험은 [02](../02-where-to-parse/#운영)에 정리했습니다.

## 카나리 한 대로 확인한 정책 반영과 버전 교체

2026년 12월 18일 Rancher Desktop(arm64, 2 vCPU, 5.79 GiB, 평가판)에서 Elasticsearch·Kibana 9.6.0, Fleet Server 9.5.5, Agent 9.5.4 두 대를 구동했습니다. 한 대는 파일을 읽는 카나리, 한 대는 별도 정책을 쓰는 대조군입니다. 먼저 카나리의 자체 로그 수집을 켜고 대조군에도 적용한 뒤 같은 순서로 껐습니다. 이렇게 켰다가 끄는 과정을 총 두 차례 진행했습니다.

| 정책 변경 | 카나리(초) 1회 / 2회 | 대조군(초) 1회 / 2회 |
| --- | --- | --- |
| 로그 수집 켜기 | 3.38 / 3.76 | 3.95 / 4.14 |
| 로그 수집 끄기 | 4.41 / 3.72 | 3.67 / 3.94 |

정책 저장 요청부터 Fleet 목록에서 대상 revision과 `online`을 함께 처음 확인할 때까지 쟀습니다. 저장 응답은 1.37–1.98초에 왔지만 반영 확인에는 3.38–4.41초가 걸렸습니다. 8회 모두 반대쪽 revision은 그대로였습니다. 확인 시간이 짧아도 실제 로그 도착은 따로 확인해야 합니다. 길면 저장 응답 시간과 이후 check-in을 나눠 보고, 다른 정책까지 바뀌면 확대를 멈추고 할당 대상을 확인하세요. 두 대의 관측값으로 수천 대의 배포 시간을 예측할 수는 없습니다.

<span id="교체할-때-등록-옵션을-다시-넣으면-어떻게-될까"></span>

### 교체 시 재등록 결과

[컨테이너 Agent](https://www.elastic.co/docs/reference/fleet/elastic-agent-container) 두 대 모두 `upgradeable: false`여서 카나리 이미지를 교체했습니다. 재등록 시험 두 번 모두 Fleet 목록에 9.5.4와 9.5.5가 함께 `online`으로 표시됐고 revision도 6으로 같았습니다. 두 번째 시험의 [조회 코드](https://github.com/Munsik/engineering-notes/blob/2ec3a6280cf06df1390dd62508e5f6706cc7ff9e/labs/field-validation/reenroll.py)는 호스트명이 `canary`인 항목을 골랐습니다. 보관한 목록에는 Agent ID가 없습니다. 두 Agent가 동시에 파일을 읽었는지, 이전 항목이 언제 사라졌는지는 알 수 없습니다.

상태 볼륨을 남겨 둔 채 새 등록 토큰과 `FLEET_ENROLL=1`을 다시 넘겼습니다. 첫 시험에서는 계속 로그를 썼습니다. [시험 기록](https://github.com/Munsik/engineering-notes/blob/2ec3a6280cf06df1390dd62508e5f6706cc7ff9e/labs/field-validation/README.md)에 따르면 9.5.5의 로그가 검색됐는데도 목록 순서로 항목을 골라 기다리던 절차는 145초 만에 시간 초과로 끝났습니다. 두 번째 재등록은 아래 이미지 교체 시험에서 쓰기를 마친 뒤에 진행했습니다. 이때 버전별 집계에 잡힌 9.5.4의 600건과 9.5.5의 444건은 앞서 쓴 로그입니다. 두 시험에서 비교할 수 있는 것은 재등록 직후의 목록입니다.

### 전환 후 새 로그를 수집한 Agent

[Kibana에서 Agent별로](https://www.elastic.co/docs/api/kibana/v9/operation/operation-get-fleet-agents-agentid) `GET /api/fleet/agents/{agentId}`를 호출해 `item`의 `id`, `policy_id`, `policy_revision`, `status`, `last_checkin`을 기록하고 Fleet에서 버전도 확인하세요. 문서의 [`agent.id`](https://www.elastic.co/docs/reference/ecs/ecs-agent)는 Beat의 ID일 수도 있습니다. 한 대씩 시험 로그를 보내 저장 문서의 어느 필드가 Fleet의 등록 ID와 일치하는지 먼저 확인하세요.

Stack 9.6에서 정식 출시된 [Include agent tags in events](https://www.elastic.co/docs/reference/fleet/agent-policy)를 켜면 카나리 태그로 문서를 찾을 수 있습니다. 기본값은 꺼짐입니다. 직접 운영할 때는 [Agent](https://www.elastic.co/docs/release-notes/elastic-agent)와 [Fleet Server](https://www.elastic.co/docs/release-notes/fleet-server) 모두 9.6 이상이어야 합니다. Serverless에서는 Elastic이 Fleet Server를 관리하므로 Agent가 9.6 이상인지 확인하세요. 두 등록에 같은 태그를 붙였다면 태그만으로 수집자를 구분할 수 없습니다.

다음은 합성 예시입니다. 호스트 h의 파일 f에 전환 후 새 실행 r의 1번과 2번을 한 번씩 씁니다. 새 등록 `new`만 이 실행을 맡습니다. 이전 로그의 재전송은 따로 셉니다. 카나리의 정책과 revision, 버전은 목표와 일치하고 대조군은 그대로입니다. 같은 마감 시각에 두 순번이 각각 한 번씩 검색됩니다. 1번은 `new`가 수집했습니다.

| 2번의 수집자 | 새 등록으로 확인한 건수 | 다음 그룹 배포 |
| --- | --- | --- |
| 새 등록 `new` | 2/2 | 진행 |
| 이전 등록 `old` | 1/2 | 보류하고 두 등록의 입력 할당 확인 |
| 기록 없음 | 1/2 | 수집자 미확인으로 보류하고 ID가 어느 단계에서 빠졌는지 조사 |

처음부터 `new`로 검색 범위를 좁히면 표의 마지막 두 경우 모두 2번이 안 보입니다. 실행·호스트·파일로 먼저 찾고 각 순번의 수집자를 확인하세요. 이미 저장된 2번을 재전송하면 중복될 수 있습니다. 문제를 해결한 뒤 새 실행의 기록으로 [배포 여부를 결정하세요](#key-takeaway).

[수집자별 합성 예시와 검산 결과](https://github.com/Munsik/engineering-notes/tree/7bba83b5bd66e134b9e69ea1db56a3d220d5fb2b/labs/editorial-103/collector-and-alert)

[Elasticsearch 9.6.0에서 두 번](https://github.com/Munsik/engineering-notes/tree/582aa64c1163a9871eed52af7c76461bee4e7560/labs/editorial-103/collector-and-cardinality) 이 예시의 순번과 등록 ID만 합성 문서로 저장해 조회했습니다. 2번의 ID를 새 등록에서 이전 등록으로 바꾸고, 지웠다가 새 등록으로 복원했습니다. 매번 두 건 모두 검색됐지만 새 등록과 일치한 건수는 2건, 1건, 1건, 2건이었습니다. 실제 Agent로 수집한 결과는 아닙니다.

### 등록을 유지한 이미지 교체

기존 등록 상태만 재사용한 본 실험에서는 합성 로그 파일에 약 0.1초마다 256바이트짜리 한 줄을 썼습니다. 검색 건수가 교체 전 파일에 쓴 줄 수를 넘고 목표 버전이 `online`인 첫 조회를 골랐습니다. 교체 시작 후 9.5.4 → 9.5.5는 20.13 / 20.03초, 9.5.4 복귀는 19.97 / 19.62초가 지난 시점이었습니다. 시각은 검색 건수를 받은 뒤 Fleet 상태를 묻기 전에 기록했습니다. 따라서 이 값으로 Agent가 언제 연결됐는지, 마지막 줄이 언제 도착했는지는 알 수 없습니다. 네 번 모두 Agent ID가 유지됐고, 한 파일에 연속으로 쓴 1,044건의 순번을 대조하니 000000부터 001043까지 누락과 중복은 각각 0건이었습니다.

첫 교체 전 마지막 조회에서 파일에 기록된 줄은 113개였습니다. 20.13초 뒤에 검색된 289건은 이 기준을 넘었지만 그사이 작성한 줄은 누적 308개였습니다. 교체 때마다 두 조건을 처음 확인한 시점에 누적 작성 건수에서 검색 건수를 빼면 차이는 순서대로 19, 20, 16, 15건입니다.

차이가 크면 파일 읽기, 출력 전송, 검색 갱신 중 어느 단계가 늦는지 확인하세요. 검색 건수와 작성 건수는 차례로 읽었으므로 차이를 큐 길이나 영구 손실로 단정할 수 없습니다. 차이가 0건이어도 한 순번이 빠지고 다른 순번이 두 번 들어오면 합계는 맞습니다. 쓰기를 마친 뒤 검색을 갱신하고 각 순번이 한 번씩 있는지 확인하세요.

인계 기록에는 정책과 Agent ID, 버전, 비교 구간, 누락·중복, 재집계 시각과 담당자를 남기세요. 이 시험은 보존한 파일을 뒤늦게 읽을 수 있었습니다. 재생할 수 없는 UDP, Fleet 명령을 통한 업그레이드와 롤백, CA 교체, 네트워크 단절은 시험하지 않았습니다.

[별도 합성 시험](https://github.com/Munsik/engineering-notes/tree/9c2371efd8a4815b28734f917ca57d20c341f087/labs/editorial-103/receipt-windows)에서는 a와 b에서 한 건씩 와야 한다고 정했습니다. 두 번째 기록을 b의 첫 이벤트에서 a의 두 번째 이벤트로 바꿔도 검색 결과는 두 건입니다. 두 회차 모두 호스트별로 나눠야 b의 누락을 찾을 수 있었습니다. 조회할 기록만 바꾼 시험이므로 b가 왜 빠졌는지는 알 수 없습니다.

호스트가 모두 보여도 순번을 확인해야 합니다. [Elasticsearch 9.6.0 Basic 합성 시험](https://github.com/Munsik/engineering-notes/tree/2ec3a6280cf06df1390dd62508e5f6706cc7ff9e/labs/editorial-103/query-and-rollout)에서는 a와 b가 각각 1번과 2번을 한 번씩 보내기로 했습니다. 수신 시각이 0ms 이상 1,000ms 미만인 네 건을 조회하니 b의 1번은 두 번, 2번은 한 번도 없었습니다. 1,000ms에 도착한 2번까지 포함해도 중복은 남았습니다. 두 회차 모두 같은 결과여서 확대를 보류합니다. 수신 기록을 검색한 시험으로 실제 Agent를 교체하지는 않았습니다.

[실험 결과로 배포 판단하기](#key-takeaway)

[재현 절차](https://github.com/Munsik/engineering-notes/tree/2ec3a6280cf06df1390dd62508e5f6706cc7ff9e/labs/field-validation) · [정책 조회 원본](https://github.com/Munsik/engineering-notes/blob/2ec3a6280cf06df1390dd62508e5f6706cc7ff9e/labs/field-validation/policy.json) · [교체와 전수 대조](https://github.com/Munsik/engineering-notes/blob/2ec3a6280cf06df1390dd62508e5f6706cc7ff9e/labs/field-validation/rollout.json) · [재등록 1회](https://github.com/Munsik/engineering-notes/blob/2ec3a6280cf06df1390dd62508e5f6706cc7ff9e/labs/field-validation/pilot.json) · [2회](https://github.com/Munsik/engineering-notes/blob/2ec3a6280cf06df1390dd62508e5f6706cc7ff9e/labs/field-validation/reenroll.json)

## CA와 인증서 교체

[Fleet Server CA 교체](https://www.elastic.co/docs/reference/fleet/certificates-rotation) 방법 중 만료를 앞둔 CA 파일을 같은 경로에서 갱신하는 경우입니다. Agent를 재등록하는 방법을 택하면 Fleet에 새 항목이 생기므로 등록 ID도 다시 확인하세요. 상호 TLS(mTLS)에서는 양쪽의 신뢰 설정을 모두 확인하세요.

- Agent는 인증서와 CA 파일의 hot reload를 지원하지 않습니다. 바꾼 뒤에는 Agent를 다시 시작해야 적용됩니다.
- Beats와 달리 CA 디렉터리를 넘기거나 디렉터리 변화를 감시하지 않습니다. 특정 파일을 가리켜야 합니다.

아래 순서는 Agent가 Fleet Server의 인증서를 검증하는 경우에 적용합니다. mTLS로 클라이언트 인증서도 교체한다면 Fleet Server에도 먼저 새 클라이언트 CA를 추가하고 모든 클라이언트가 전환할 때까지 기존 CA를 유지하세요.

1. Agent가 신뢰하는 CA 파일에 새 CA를 추가합니다(이전 CA와 함께). Agent를 다시 시작해 적용합니다. 수천 대면 이 단계를 정책별로 나눠 진행합니다.
2. Fleet Server의 인증서와 개인 키를 교체하고 CA 파일을 갱신합니다. Fleet Server를 실행하는 Agent를 다시 시작합니다.
3. 모든 Agent가 정상 check-in하는 것을 확인합니다.
4. 이전 CA가 더는 필요하지 않으면 각 Agent의 CA 파일에서 제거하고 해당 Agent를 다시 시작합니다.

순서를 거꾸로 하면, Fleet Server 인증서를 먼저 바꾼 순간 새 CA를 모르는 Agent가 연결하지 못합니다.

## Fleet Server 가용성

- 여러 대를 부하 분산기 뒤에 두라고 권합니다. 인증서에는 부하 분산기 이름과 각 호스트 이름을 넣습니다([Deploy on-premises and self-managed Fleet Server](https://www.elastic.co/docs/reference/fleet/add-fleet-server-on-prem)).
- 부하 분산기 timeout은 long-polling에 맞춰 늘립니다. Fleet Server의 long-poll timeout은 기본 5분, Fleet Server write timeout과 Agent 요청 timeout은 10분입니다. 이 조건에서 권장하는 부하 분산기 timeout은 10분입니다(같은 문서).
- TLS pass through를 권하고, health check에는 `GET /api/status`를 씁니다(같은 문서).
- 크기는 [07](../07-collector-sizing/#fleet-server)의 표를 따릅니다.

## 네트워크가 끊겼을 때

- Fleet Server와의 연결만 끊겼다면 마지막 check-in과 목적지의 최신 이벤트를 따로 확인하세요.
- Elasticsearch 출력의 [메모리 큐](https://www.elastic.co/docs/reference/fleet/elasticsearch-output)가 차면 새 이벤트를 받을 수 없습니다. 출력이 이벤트를 확인하거나 버리면 빈자리가 생깁니다. 연결이 복구돼 큐가 줄어도 단절 구간의 송신 순번과 저장 내역을 대조하세요.
- Agent의 disk queue는 사용자가 설정할 수 없습니다([Beats and Elastic Agent capabilities](https://www.elastic.co/docs/reference/fleet/beats-agent-comparison)). TCP는 송신 측의 대기·재시도와 버퍼 한도를 확인하고 UDP는 수신 버퍼 초과 시 유실을 예상합니다([04](../04-syslog-udp/)).
- 단절 중 로그가 회전해 Agent가 아직 읽지 않은 파일에 다시 접근할 수 없으면 그 구간을 잃을 수 있습니다. 네트워크 단절이 잦은 구역은 로그 보존을 길게 둡니다.

## 운영 점검

9.2 이상에서 내장 경보를 쓰려면 Agent 설치나 업그레이드 전에 지원 구독 또는 평가판 라이선스가 적용돼 있어야 합니다. [내장 경보 규칙](https://www.elastic.co/docs/reference/fleet/alert-templates)의 활성화 여부를 확인하세요.

| 항목 | 볼 곳 |
| --- | --- |
| offline, unhealthy Agent | Fleet Agent 목록, 내장 규칙 "Offline status", "Unhealthy status" |
| 반복 재시작 | 내장 규칙 "Excessive restarts" |
| 업그레이드 진행 | Fleet의 업그레이드 상태 화면 |
| known issue | [Fleet Server known issues](https://www.elastic.co/docs/release-notes/fleet-server/known-issues), [Elastic Agent release notes](https://www.elastic.co/docs/release-notes/elastic-agent) |


## 판단 기준

<aside id="key-takeaway" aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">핵심 판단</p>

**정책 수신만 확인했다면 다음 그룹 배포를 보류하세요.** 전환 후 새로 쓴 로그의 송신 순번마다 수집한 Agent의 등록 ID를 대조하세요.

재등록 시험에서는 두 버전이 모두 `online`이었습니다. 위 예시처럼 새 등록이 단독으로 맡은 두 건 중 한 건에 이전 등록 ID가 찍혔다면 순번이 모두 있어도 입력 할당을 점검하세요. ID가 없다면 수집자는 미확인입니다. 두 경우 모두 저장된 로그를 다시 보내지 마세요.

배포 담당자는 카나리별 등록 ID와 목표 정책·revision·버전, 파일과 실행 구간, 누락·중복, 재확인 담당자와 시각을 남기세요. 대조군이 그대로이고 모든 카나리가 목표 설정으로 새 구간의 송신 순번을 각각 한 번씩 수집한 기록이 확인되면 확대하세요.

</aside>

| 상황 | 권장 |
| --- | --- |
| 이기종 호스트 | OS, 역할, 네트워크 구역으로 정책 분리. 폴링은 전용 정책 |
| 정책 변경 | lab → 카나리 정책 → 운영 정책 순서 |
| 출력 변경 | 같은 클러스터면 기존 출력을 수정. 새 출력 할당은 재수집을 전제로 카나리와 정책 단위로 |
| 카나리 정책 | 출력과 모니터링 조건은 운영과 맞추고 바꿀 설정은 별도로 관리 |
| 업그레이드 | 새 마이너는 Fleet Server 먼저, 카나리 검증 후 확대 |
| CA 교체 | 새 CA 추가 후 재시작 → Fleet Server 인증서 교체 후 재시작 → check-in 확인 → 이전 CA 제거 시 Agent 재시작 |
| Fleet Server | 2대 이상, 부하 분산기 timeout 조정, `/api/status` health check |

## 참고 문서

- [Agent health status](https://www.elastic.co/docs/reference/fleet/agent-health-status)
- [Upgrade Elastic Agents](https://www.elastic.co/docs/reference/fleet/upgrade-elastic-agent)
- [Rotate SSL/TLS CA certificates](https://www.elastic.co/docs/reference/fleet/certificates-rotation)
- [Deploy on-premises and self-managed Fleet Server](https://www.elastic.co/docs/reference/fleet/add-fleet-server-on-prem)
- [Fleet Server scalability](https://www.elastic.co/docs/reference/fleet/fleet-server-scalability)
- [Elastic Agent built-in alerts](https://www.elastic.co/docs/reference/fleet/alert-templates)
