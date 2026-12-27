---
title: 수집
description: 수집기 선택부터 무중단 구성, UDP syslog, 건수 정합성, 흐름 dashboard, 자원 산정, 대규모 Fleet 운영까지 데이터를 안정적으로 수집하는 방법을 실무 순서대로 정리합니다.
sidebar:
  label: 개요
  order: 0
---

도입 프로젝트마다 빠지지 않는 질문이 세 가지 있습니다. 무엇으로 받을지, 수집기가 멈춰도 끊기지 않게 하려면 어떻게 할지, 누락 없이 다 받았다는 것을 어떻게 확인할지입니다.
세 질문 모두 제품 기능 하나로 답이 나오지 않습니다. Logstash와 Elastic Agent에는 clustering이 없고, UDP는 받았다는 확인을 돌려주지 않으며, 저장 건수만 봐서는 어느 구간에서 빠졌는지 알 수 없습니다.

그래서 기능이 아니라 구성과 운영으로 푸는 방법을 정리했습니다.

수집기가 멈췄다가 다시 뜨면 어제 로그를 모두 받았다고 언제 보고할 수 있을까요? 수집 경로 하나를 고르고 [같은 시간대의 송신·저장 ID](05-count-reconciliation/)를 대조해 보세요. 마지막에는 누락, 중복, 늦게 도착한 건과 확인할 수 없는 건을 구분하고, [다시 집계할 시각](06-flow-dashboard/)과 담당자를 인계 기록에 남기세요.

:::note[기준]
- Elastic Agent, Fleet, Logstash, Elasticsearch, Kibana 9.x 기준입니다. 글마다 맨 위에 기준 버전을 따로 적었습니다.
- self-managed와 Elastic Cloud Hosted를 기준으로 썼고, Serverless와 다른 점은 본문에 따로 적었습니다.
- 공식 문서로 확인한 내용에는 출처를 달았습니다. 출처가 없는 판단과 권장은 제 현장 경험에서 나온 것이고, 아직 확인하지 못한 내용에는 "확인 필요"라고 표시했습니다. 소스 코드로 확인한 내용은 근거를 같이 적었습니다.
- 설정 예시는 저장소의 [`labs/ingest/`](https://github.com/Munsik/engineering-notes/tree/main/labs/ingest)에 있습니다.
:::

## 구성

| 순서 | 글 | 다루는 내용 |
| --- | --- | --- |
| 01 | [수집기 선택](01-choose-collector/) | Agent·Logstash·Kafka와 릴레이의 역할을 고르고, 실패한 항목을 다시 보낼 때 필요한 기록 정하기 |
| 02 | [파싱 위치](02-where-to-parse/) | integration, `@custom` pipeline, Logstash의 역할 구분, failure store와 DLQ, 실패 문서 재처리, integration 업그레이드 |
| 03 | [무중단 수집](03-no-gap-ingest/) | clustering 없는 수집기를 구성으로 이중화하는 패턴, 출력 교체와 재수집, filestream file identity, persistent queue, rolling upgrade |
| 04 | [UDP syslog](04-syslog-udp/) | UDP 유실 지점과 계측, 버퍼, relay, 부하 분산 |
| 05 | [건수 정합성](05-count-reconciliation/) | 구간별 카운터 대조, 유실과 중복 찾기, 저장되지 않은 문서 세기 |
| 06 | [흐름 dashboard](06-flow-dashboard/) | 기본 제공 화면, ES\|QL로 만드는 흐름 dashboard(Dashboards API JSON 포함), 끊김 알림 |
| 07 | [자원 산정](07-collector-sizing/) | Agent, Logstash, Fleet Server의 CPU, 메모리, 디스크 |
| 08 | [Fleet 운영](08-fleet-at-scale/) | 카나리별 송신·저장 순번과 정책을 대조해 다음 그룹 배포 여부 결정, 인증서 교체 |

## 자주 묻는 질문

| 질문 | 짧은 답 | 자세히 |
| --- | --- | --- |
| Logstash를 꼭 써야 하나 | 프록시, 외부 조회, 같은 이벤트의 복사나 persistent queue가 필요한지 확인하세요. 고가용성이 필요하면 최소 2대를 권장합니다. | [01](01-choose-collector/) |
| Logstash나 Agent를 cluster로 묶을 수 있나 | 없습니다. 송신 측 부하 분산, L4 부하 분산, Kafka 분리로 구성합니다. | [03](03-no-gap-ingest/) |
| Agent 출력을 Logstash로 바꾸면 로그가 다시 들어오나 | 같은 클러스터를 가리키는 기존 출력의 주소만 바꾸는 경우와 새 출력을 할당하는 경우를 구분하세요. 새로 할당하면 남아 있는 로그를 다시 읽을 수 있습니다. | [03](03-no-gap-ingest/#출력을-바꿀-때-수정과-교체는-다르다) |
| Agent를 다시 시작했더니 오래된 로그가 다시 들어왔다 | filestream은 파일을 앞부분 hash로 식별합니다. fingerprint 설정이나 input `id`를 바꾸면 처음부터 다시 읽습니다. | [03](03-no-gap-ingest/#패턴-4-소스의-보존을-버퍼로-쓰기) |
| failure store에 쌓인 문서를 재처리할 수 있나 | 원인을 고친 뒤 원본을 복원하는 pipeline과 `_reindex`로 재처리합니다. lab에서 60건을 모두 재처리했습니다. | [02](02-where-to-parse/#실패한-문서-재처리) |
| UDP syslog 유실을 0으로 만들 수 있나 | UDP 구간이 남아 있는 한 보장할 수 없습니다. 장비 가까이에서 TCP로 바꾸고, 남은 구간의 drop을 계측합니다. | [04](04-syslog-udp/) |
| 다 받았다는 것을 어떻게 확인하나 | 같은 구간의 송신 ID와 저장된 ID를 대조하고 누락과 중복을 따로 셉니다. 합계만 맞거나 송신 기록이 없으면 수집 완료 판단을 보류합니다. | [05](05-count-reconciliation/) |
| 실패해 저장되지 않은 문서는 어디서 보나 | [failure store](https://www.elastic.co/docs/manage-data/data-store/data-streams/failure-store)를 켠 data stream에서 수집 pipeline과 mapping 오류를 확인합니다. 버전 충돌이나 권한 오류는 쓰기 응답을 확인하세요. | [02](02-where-to-parse/), [05](05-count-reconciliation/) |
| UDP 부하 분산에 오픈소스 nginx나 HAProxy를 써도 되나 | UDP syslog는 정상 수신기와 멈춘 수신기가 모두 응답하지 않을 수 있습니다. nginx의 전달 오류나 HAProxy의 별도 TCP·에이전트 점검만으로 수신 성공을 단정하지 말고 한 대를 멈췄을 때 새 순번이 어디에 도착하는지 확인하세요. | [04](04-syslog-udp/) |
| Logstash 한 대에 자원은 얼마나 주나 | heap 4GB에서 8GB로 시작하고, 처리량은 운영 데이터로 직접 측정합니다. | [07](07-collector-sizing/) |

## 읽는 순서

01을 먼저 읽으면 나머지 글의 위치가 보입니다. 03, 04, 05는 같은 측정 방법(순번 기반 유실, 중복 계산)을 공유하므로 이어서 읽기를 권합니다.
