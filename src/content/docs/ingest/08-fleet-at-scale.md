---
title: "Fleet에서 대규모 Elastic Agent 정책 배포와 업그레이드"
description: "정책과 Agent 버전 변경을 소규모 그룹에 먼저 적용합니다. 상태와 수집량을 확인한 뒤 적용 대상을 늘리고 Fleet Server 장애 시 연결도 점검합니다."
related:
  - ingest/03-no-gap-ingest
  - change/07-cluster-config
  - ingest/07-collector-sizing
sidebar:
  label: 08. Fleet 운영
  order: 8
---

새 정책을 받은 Agent가 Fleet에서 정상으로 표시됩니다. 그런데 그 호스트의 최신 로그 시각은 그대로입니다. 다음 그룹까지 배포하기 전에 관리 연결과 실제 데이터 전송을 따로 확인해야 합니다.

:::note[기준]
- Fleet, Fleet Server, Elastic Agent 9.x 기준입니다. self-managed Fleet Server를 중심으로 썼습니다. 공식 문서는 2026년 12월 22일에 다시 확인했습니다.
- 정책별 자동 업그레이드는 Stack 9.1에서 정식 출시됐습니다. [직접 설치형](https://www.elastic.co/subscriptions)과 [Elastic Cloud Hosted](https://www.elastic.co/subscriptions/cloud) 구독표에서 `Automatic agent binary upgrades`는 Enterprise 항목입니다. Fleet 관리 Agent의 [수동 롤백](https://www.elastic.co/docs/reference/fleet/upgrade-elastic-agent)은 9.3에서 정식 출시됐으며, 구독과 이전 설치 파일 보존 여부를 따로 확인해야 합니다.

[정책 조회 시험 환경](https://github.com/Munsik/engineering-notes/tree/2ec3a6280cf06df1390dd62508e5f6706cc7ff9e/labs/field-validation)
:::

[핵심 판단](#key-takeaway)

## Fleet 구조: 정책, revision, check-in

- Agent는 Fleet Server에 HTTP long-polling으로 check-in합니다. 기본 설정에서는 전달할 변경이나 작업이 없으면 5분 뒤 다시 요청합니다. 이 간격은 조정할 수 있습니다([Agent health status](https://www.elastic.co/docs/reference/fleet/agent-health-status)).
- 정책을 바꾸면 새 revision이 만들어지고, 그 정책의 Agent는 다음 check-in 응답으로 새 revision을 받습니다. 연결이 끊긴 Agent까지 동시에 반영됐다고 볼 수 없습니다.
- `Offline`에서 `Inactive`로 바뀌는 시간은 inactivity timeout으로 조정합니다(같은 문서).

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
3. 카나리의 Agent ID, 목표 revision과 버전을 기록합니다. 변경 후 Fleet에서 카나리의 반영을 확인합니다. 대조군의 revision까지 바뀌면 확대를 보류하고 할당 목록을 봅니다.
4. 새 이벤트를 찾고 송신이 끝난 구간의 [송신·저장 순번](../05-count-reconciliation/)을 대조합니다. 누락과 중복이 없고 대조군이 그대로면 다음 정책으로 넘어갑니다. 송신 목록을 모르면 보류하고 [흐름 dashboard](../06-flow-dashboard/)에서 입력과 출력이 갈라진 시점을 확인합니다.

Agent 바이너리의 자동 업그레이드 비율은 일반 정책 수정의 적용 범위를 제한하지 않습니다.

출력 변경은 따로 조심합니다. 정책에 할당된 출력의 설정(host, 부하 분산기 주소, TLS)을 수정하는 것은 다시 수집을 일으키지 않습니다. 새 출력을 등록해 정책에 할당하면 Agent가 integration을 다시 만들고 registry가 새로 생겨, 소스에 남아 있는 로그를 다시 보낼 가능성이 높습니다([Considerations when changing outputs](https://www.elastic.co/docs/reference/fleet/fleet-settings-changing-outputs)). 목적지 클러스터가 같다면 기존 출력을 수정하고, 목적지가 실제로 바뀔 때만 새 출력을 할당합니다. 절차는 [03](../03-no-gap-ingest/#출력을-바꿀-때-수정과-교체는-다르다)에 있습니다.

두 Agent가 같은 순번을 쓰면 순번만으로는 누락을 찾지 못할 수 있습니다. [저장 내역 비교](https://github.com/Munsik/engineering-notes/tree/d673d29a720619e2f18c82f976c717a6f15f03cb/labs/editorial-103/identity-check)에서는 A와 B가 1번을 한 건씩 보내기로 했습니다. 두 번째 문서의 송신자를 B에서 A로 바꿔도 순번은 여전히 1, 1입니다. 송신자와 순번을 짝지으면 A의 중복과 B의 누락이 드러납니다. B로 되돌리자 두 쌍이 예상과 일치했습니다. 자체 구축 Elasticsearch 9.6.0 Basic에서 합성 문서를 직접 넣은 두 회차의 결과입니다. 실제 Agent가 중복 전송한 원인은 이 시험으로 알 수 없습니다.

## Agent 업그레이드

| 방법 | 동작 | 근거 |
| --- | --- | --- |
| 즉시 | 선택한 Agent가 바로 업그레이드. 10대 넘는 batch에는 쓰지 말라고 안내 | [Upgrade Elastic Agents](https://www.elastic.co/docs/reference/fleet/upgrade-elastic-agent) |
| 유지 보수 시간대 | 지정한 시간에 걸쳐 고르게 나눠 진행 | 같은 문서 |
| 정책별 자동 업그레이드의 배포 기간 | 업그레이드 대상이 10대 이상이면 자동 적용. 10분과 `대수 x 0.03`초 중 큰 값 | 같은 문서 |
| 정책 단위 자동 업그레이드(9.1 GA) | 활성 Agent 기준으로 대상 버전과 비율(%)을 지정. 신규 할당 시 대상 수 재조정. 자동 작업의 기본 실행 간격은 30분 | 같은 문서. 구독 등급 조건 |
| 롤백(9.3 GA) | Fleet 관리 Agent를 이전 버전으로 되돌림 | 같은 문서. 구독 등급 조건 |

- rollout 기간 안의 Agent는 업그레이드가 시작되기 전에도 `Updating` 상태로 보입니다(같은 문서).
- 바이너리를 업그레이드할 때는 기존 파일과 새 파일을 함께 저장할 수 있도록 디스크 공간을 두 배로 잡습니다([07](../07-collector-sizing/#elastic-agent)).
- Agent는 업그레이드하면서 다시 시작합니다. 수신 전용 Agent는 한 대씩 업그레이드합니다([03](../03-no-gap-ingest/#agent)).

![Fleet의 Agent 업그레이드 대화 상자. 여러 Agent를 고른 뒤 대상 버전과 Rollout period(2 hours)를 지정합니다.](../../../assets/ingest/ingest-fleet-upgrade.jpg)

화면에서는 Agent 3대를 9.5.7로 올리고 배포 기간을 2시간으로 정했습니다. 이 설정만 보고 세 대가 모두 2시간 안에 업그레이드를 마쳤다고 판단할 수는 없습니다. 배포가 끝나면 처음 선택한 Agent ID별로 실제 버전과 새 이벤트를 확인하세요.

권장 순서입니다.

1. [설치 방식과 버전 제약](https://www.elastic.co/docs/reference/fleet/upgrade-elastic-agent)을 확인하세요. DEB·RPM은 패키지를, 컨테이너는 이미지를 교체합니다. Fleet에서 새 마이너 버전으로 올릴 때는 호환성을 확인하고 Fleet Server를 먼저 올립니다. 같은 마이너 안에서는 Agent 패치가 더 높아도 됩니다.
2. 카나리를 먼저 올리고 관찰합니다. 예를 들어 하루 동안 정상 수집을 확인한 뒤 정책별 자동 업그레이드 비율을 10%, 50%, 100%로 늘립니다. 이 기능이 없으면 정책별로 유지 보수 시간대를 나눕니다. 특정 시작 시각을 예약하려면 별도 구독 조건을 확인하세요.
3. 문제가 생기면 확대를 중단합니다. Fleet 수동 롤백은 직전 버전과 현재 버전이 모두 9.3.0 이상이고 구독과 설치 방식이 지원되며 업그레이드 후 7일 이내에 직전 설치 파일이 남아 있어야 합니다. 카나리부터 롤백하고 재수집에 따른 중복도 확인하세요.

[알려진 문제](https://www.elastic.co/docs/release-notes/fleet-server/known-issues)도 확인하세요. Fleet Server 9.5.5(실험 버전)와 9.4.8에서는 재시작 후 check-in에 성공해도 정책 전달이 멈출 수 있습니다. `Updating`이 계속되면 `Waiting for initial configuration and composable variables` 메시지와 실제 revision을 확인하세요. Fleet 9.4.6과 9.5.3에서는 원격 Elasticsearch를 모니터링 출력으로 쓸 때 Agent가 반복해서 재시작할 수 있어 카나리에도 같은 모니터링 조건이 필요합니다.

integration 업그레이드도 같은 순서로 다룹니다. 자동 업그레이드 설정과 mapping 변경 위험은 [02](../02-where-to-parse/#운영)에 정리했습니다.

## 카나리 한 대로 확인한 정책 반영과 버전 교체

2026년 12월 18일 Rancher Desktop(arm64, 2 vCPU, 5.79 GiB, 평가판)에서 Elasticsearch·Kibana 9.6.0, Fleet Server 9.5.5, Agent 9.5.4 두 대를 구동했습니다. 한 대는 파일을 읽는 카나리, 한 대는 별도 정책을 쓰는 대조군입니다. 먼저 카나리의 자체 로그 수집을 켜고 대조군에도 적용한 뒤 같은 순서로 껐습니다. 이 과정을 두 번 반복했습니다.

| 정책 변경 | 카나리(초) 1회 / 2회 | 대조군(초) 1회 / 2회 |
| --- | --- | --- |
| 로그 수집 켜기 | 3.38 / 3.76 | 3.95 / 4.14 |
| 로그 수집 끄기 | 4.41 / 3.72 | 3.67 / 3.94 |

정책 저장 요청부터 Fleet 목록에서 대상 revision과 `online`을 함께 처음 확인할 때까지 쟀습니다. 저장 응답은 1.37–1.98초에 왔지만 반영 확인에는 3.38–4.41초가 걸렸습니다. 8회 모두 반대쪽 revision은 그대로였습니다. 확인 시간이 짧아도 실제 로그 도착은 따로 확인해야 합니다. 길면 저장 응답 시간과 이후 check-in을 나눠 보고, 다른 정책까지 바뀌면 확대를 멈추고 할당 대상을 확인하세요. 두 대의 관측값으로 수천 대의 배포 시간을 예측할 수는 없습니다.

<span id="교체할-때-등록-옵션을-다시-넣으면-어떻게-될까"></span>

### 교체 시 재등록 결과

[컨테이너 Agent](https://www.elastic.co/docs/reference/fleet/elastic-agent-container)의 `upgradeable`은 두 대 모두 `false`였습니다. Fleet의 업그레이드 명령과 롤백 대신 카나리 이미지 태그를 바꿨습니다. 상태 볼륨을 보존해도 새 등록 토큰과 `FLEET_ENROLL=1`을 다시 넘기면 두 번 모두 같은 호스트명으로 이전 버전과 새 버전 두 항목이 동시에 `online`으로 보였습니다. 첫 시험에서만 재등록 중에 입력을 계속했습니다. 두 시험에서 목록만 비교했고 이전 항목이 사라지는 시간은 재지 않았습니다. 호스트명만 보고 어느 쪽이 현재 수집 중인지 판단하지 마세요.

기존 등록 상태만 재사용한 본 실험에서는 합성 로그 파일에 약 0.1초마다 256바이트짜리 한 줄을 썼습니다. 검색 건수가 교체 전 파일에 쓴 줄 수를 넘고 목표 버전이 `online`인 첫 조회를 골랐습니다. 교체 시작 후 9.5.4 → 9.5.5는 20.13 / 20.03초, 9.5.4 복귀는 19.97 / 19.62초가 지난 시점이었습니다. 시각은 검색 건수를 받은 뒤 Fleet 상태를 묻기 전에 기록했습니다. 따라서 이 값으로 Agent가 언제 연결됐는지, 마지막 줄이 언제 도착했는지는 알 수 없습니다. 네 번 모두 Agent ID가 유지됐고, 한 파일에 연속으로 쓴 1,044건의 순번을 대조하니 000000부터 001043까지 누락과 중복은 각각 0건이었습니다.

첫 교체 전 마지막 조회에서 파일에 기록된 줄은 113개였습니다. 20.13초 뒤에 검색된 289건은 이 기준을 넘었지만 그사이 작성한 줄은 누적 308개였습니다. 교체 때마다 두 조건을 처음 확인한 시점에 누적 작성 건수에서 검색 건수를 빼면 차이는 순서대로 19, 20, 16, 15건입니다.

차이가 크면 파일 읽기, 출력 전송, 검색 갱신 중 어느 단계가 늦는지 확인하세요. 검색 건수와 작성 건수는 차례로 읽었으므로 차이를 큐 길이나 영구 손실로 단정할 수 없습니다. 차이가 0건이어도 한 순번이 빠지고 다른 순번이 두 번 들어오면 합계는 맞습니다. 쓰기를 마친 뒤 검색을 갱신하고 각 순번이 한 번씩 있는지 확인하세요.

인계 기록에는 정책과 Agent ID, 버전, 비교 구간, 누락·중복, 재집계 시각과 담당자를 남기세요. 이 시험은 보존한 파일을 뒤늦게 읽을 수 있었습니다. 재생할 수 없는 UDP, Fleet 명령을 통한 업그레이드와 롤백, CA 교체, 네트워크 단절은 시험하지 않았습니다.

[별도 합성 시험](https://github.com/Munsik/engineering-notes/tree/9c2371efd8a4815b28734f917ca57d20c341f087/labs/editorial-103/receipt-windows)에서는 a와 b에서 한 건씩 와야 한다고 정했습니다. 두 번째 기록을 b의 첫 이벤트에서 a의 두 번째 이벤트로 바꿔도 검색 결과는 두 건입니다. 두 회차 모두 호스트별로 나눠야 b의 누락을 찾을 수 있었습니다. 수신 내역만 바꾼 시험이므로 b가 왜 빠졌는지는 알 수 없습니다.

호스트가 모두 보여도 순번을 확인해야 합니다. [Elasticsearch 9.6.0 Basic 합성 시험](https://github.com/Munsik/engineering-notes/tree/2ec3a6280cf06df1390dd62508e5f6706cc7ff9e/labs/editorial-103/query-and-rollout)에서는 a와 b가 각각 1번과 2번을 한 번씩 보내기로 했습니다. 수신 시각이 0ms 이상 1,000ms 미만인 네 건을 조회하니 b의 1번은 두 번, 2번은 한 번도 없었습니다. 1,000ms에 도착한 2번까지 포함해도 중복은 남았습니다. 두 회차 모두 같은 결과여서 확대를 보류합니다. 수신 기록을 검색한 시험으로 실제 Agent를 교체하지는 않았습니다.

[실험 결과로 배포 판단하기](#key-takeaway)

[재현 절차](https://github.com/Munsik/engineering-notes/tree/2ec3a6280cf06df1390dd62508e5f6706cc7ff9e/labs/field-validation) · [정책 조회 원본](https://github.com/Munsik/engineering-notes/blob/2ec3a6280cf06df1390dd62508e5f6706cc7ff9e/labs/field-validation/policy.json) · [교체와 전수 대조](https://github.com/Munsik/engineering-notes/blob/2ec3a6280cf06df1390dd62508e5f6706cc7ff9e/labs/field-validation/rollout.json) · [재등록 1회](https://github.com/Munsik/engineering-notes/blob/2ec3a6280cf06df1390dd62508e5f6706cc7ff9e/labs/field-validation/pilot.json) · [2회](https://github.com/Munsik/engineering-notes/blob/2ec3a6280cf06df1390dd62508e5f6706cc7ff9e/labs/field-validation/reenroll.json)

## CA와 인증서 교체

공식 문서의 제약입니다([Rotate SSL/TLS CA certificates](https://www.elastic.co/docs/reference/fleet/certificates-rotation)).

- Agent는 인증서와 CA 파일의 hot reload를 지원하지 않습니다. 바꾼 뒤에는 Agent를 다시 시작해야 적용됩니다.
- Beats와 달리 CA 디렉터리를 넘기거나 디렉터리 변화를 감시하지 않습니다. 특정 파일을 가리켜야 합니다.

이 제약 때문에 CA 교체는 "새 CA와 이전 CA를 함께 신뢰하는 기간"을 두는 순서로 합니다.

1. Agent가 신뢰하는 CA 파일에 새 CA를 추가합니다(이전 CA와 함께). Agent를 다시 시작해 적용합니다. 수천 대면 이 단계를 정책별로 나눠 진행합니다.
2. Fleet Server의 인증서를 새 CA로 서명한 것으로 바꾸고 다시 시작합니다.
3. 모든 Agent가 정상 check-in하는 것을 확인합니다.
4. 이전 CA를 CA 파일에서 지우고 다시 시작합니다.

순서를 거꾸로 하면, Fleet Server 인증서를 먼저 바꾼 순간 새 CA를 모르는 Agent가 연결하지 못합니다.

## Fleet Server 가용성

- 여러 대를 부하 분산기 뒤에 두라고 권합니다. 인증서에는 부하 분산기 이름과 각 호스트 이름을 넣습니다([Deploy on-premises and self-managed Fleet Server](https://www.elastic.co/docs/reference/fleet/add-fleet-server-on-prem)).
- 부하 분산기 timeout은 long-polling에 맞춰 늘립니다. Fleet Server의 long-poll timeout은 기본 5분, Fleet Server write timeout과 Agent 요청 timeout은 10분입니다. 이 조건에서 권장하는 부하 분산기 timeout은 10분입니다(같은 문서).
- TLS pass through를 권하고, health check에는 `GET /api/status`를 씁니다(같은 문서).
- 크기는 [07](../07-collector-sizing/#fleet-server)의 표를 따릅니다.

## 네트워크가 끊겼을 때

- Fleet Server와의 연결만 끊겼다면 마지막 check-in과 목적지의 최신 이벤트를 따로 확인하세요.
- Agent는 출력에 닿지 못하는 동안 memory queue에 이벤트를 쌓습니다. queue가 차면 파일 입력은 읽기를 멈추고 기다리고, 다시 연결되면 이어서 읽습니다.
- Agent의 disk queue는 사용자가 설정할 수 없습니다([Beats and Elastic Agent capabilities](https://www.elastic.co/docs/reference/fleet/beats-agent-comparison)). TCP는 송신 측의 대기·재시도와 버퍼 한도를 확인하고 UDP는 수신 버퍼 초과 시 유실을 예상합니다([04](../04-syslog-udp/)).
- 단절 중 로그가 회전해 Agent가 아직 읽지 않은 파일에 다시 접근할 수 없으면 그 구간을 잃을 수 있습니다. 네트워크 단절이 잦은 구역은 로그 보존을 길게 둡니다.

## 운영 점검

9.2 이상에서 내장 경보를 쓰려면 Agent 설치나 업그레이드 전에 지원 구독 또는 평가판 라이선스가 적용돼 있어야 합니다. [내장 경보 규칙](https://www.elastic.co/docs/reference/fleet/alert-templates)의 활성화 여부를 확인하세요.

| 항목 | 볼 곳 |
| --- | --- |
| offline, unhealthy Agent | Fleet Agent 목록, 내장 규칙 "Offline status", "Unhealthy status" |
| 반복 재시작 | 내장 규칙 "Excessive restarts" |
| 업그레이드 진행 | Fleet의 업그레이드 상태 화면 |
| known issue | [Fleet Server known issues](https://www.elastic.co/docs/release-notes/fleet-server/known-issues), Elastic Agent release notes |


## 판단 기준

<aside id="key-takeaway" aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">핵심 판단</p>

**카나리가 정책을 받았어도 송신·저장 순번을 대조하기 전에는 다음 그룹 배포를 보류하세요.**

수집 담당자는 카나리별로 Agent ID와 입력 파일을 확인하고, 쓰기가 끝난 구간에서 각 순번이 한 번씩 검색되는지 확인하세요. 첫 이미지 교체 때 작성 308건과 검색 289건의 차이는 19건이었습니다. 파일을 보존한 이 시험에서는 마지막에 1,044개 순번이 각각 한 번씩 검색됐습니다.

송신 목록이 없으면 발신 측에 요청하고 새 이벤트가 보이지 않으면 입력부터 출력까지 추적하세요. 담당자와 재확인 시각을 남기세요. 카나리마다 새 이벤트가 도착하고 송신·저장 순번이 중복 없이 일치하며, 목표 정책과 버전이 적용되고 대조군 정책이 그대로일 때 다음 그룹으로 진행하세요.

</aside>

| 상황 | 권장 |
| --- | --- |
| 이기종 호스트 | OS, 역할, 네트워크 구역으로 정책 분리. 폴링은 전용 정책 |
| 정책 변경 | lab → 카나리 정책 → 운영 정책 순서 |
| 출력 변경 | 같은 클러스터면 기존 출력을 수정. 새 출력 할당은 재수집을 전제로 카나리와 정책 단위로 |
| 카나리 정책 | 출력과 모니터링 조건은 운영과 맞추고 바꿀 설정은 별도로 관리 |
| 업그레이드 | 새 마이너는 Fleet Server 먼저, 카나리 검증 후 확대 |
| CA 교체 | 새 CA 추가와 재시작 → Fleet Server 교체 → 이전 CA 제거 |
| Fleet Server | 2대 이상, 부하 분산기 timeout 조정, `/api/status` health check |

## 참고 문서

- [Agent health status](https://www.elastic.co/docs/reference/fleet/agent-health-status)
- [Upgrade Elastic Agents](https://www.elastic.co/docs/reference/fleet/upgrade-elastic-agent)
- [Rotate SSL/TLS CA certificates](https://www.elastic.co/docs/reference/fleet/certificates-rotation)
- [Deploy on-premises and self-managed Fleet Server](https://www.elastic.co/docs/reference/fleet/add-fleet-server-on-prem)
- [Fleet Server scalability](https://www.elastic.co/docs/reference/fleet/fleet-server-scalability)
- [Elastic Agent built-in alerts](https://www.elastic.co/docs/reference/fleet/alert-templates)
