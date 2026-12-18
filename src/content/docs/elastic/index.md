---
title: Elastic Stack
description: Elastic Stack으로 Search, Observability, Security 환경을 구축하고 운영할 때 필요한 설계와 운영 기준을 업무 문제별 시리즈로 정리합니다.
---

Elastic은 Elasticsearch 하나를 바탕으로 Search, Observability, Security를 제공합니다([Elastic](https://www.elastic.co/)). 용도는 달라도 데이터를 수집하고, 저장하고, 검색한다는 점은 같습니다. 그래서 shard 설계, 수집 구성, 장애 대응, 변경 관리 같은 운영 문제도 대부분 겹칩니다.
여기서는 그런 운영 문제를 업무 문제별 시리즈로 나눠 정리합니다. 기능 설명은 공식 문서를 보시면 되고, 여기서는 구축하고 운영하면서 직접 정해야 하는 설정과 절차를 다룹니다.

이 글들은 Elastic 공식 문서나 기술 지원을 대신하지 않습니다. 제가 직접 확인하고 판단한 내용이라 Elastic의 공식 입장과 다를 수 있고, 기능과 설정은 공식 문서를 기준으로 봐 주세요.

:::note[기준]
- Elastic Stack 9.x 기준입니다. 공식 문서는 2026년 11월에 다시 확인했고, 9.6.0이 나온 뒤인 12월에 9.6에서 달라진 부분을 더 확인했습니다. 시리즈와 글마다 기준 버전과 GA 상태를 따로 적었습니다.
- 배포 형태(self-managed, Elastic Cloud Hosted 등)에 따라 달라지는 점은 글마다 적었습니다.
:::

## 다루는 구성 요소

Elastic Stack은 데이터를 수집하고, 저장하고, 검색하고, 시각화하는 제품들로 이뤄집니다. 모든 배포에 Elasticsearch와 Kibana가 들어가고, 용도에 따라 Elastic Agent, Logstash 같은 수집 제품을 더합니다([The Elastic Stack](https://www.elastic.co/docs/get-started/the-stack)).

| 구성 요소 | 하는 일 | 주로 다루는 시리즈 |
| --- | --- | --- |
| Elasticsearch | 데이터 저장, 검색, 분석. 여러 노드로 클러스터를 구성하고 index를 shard 단위로 나눠 저장 | [데이터 설계](../data/), [안정성 운영](../operations/), [검색](../search/), [보안과 접근 통제](../access/) |
| Kibana | UI, dashboard, alerting rule, Agent Builder와 Workflows, Stack 관리 | [변경 관리](../change/), [Alerting 설계](../detection/), [Anomaly Detection in Production](../ml/anomaly-detection/), [검색](../search/), [보안 탐지 설계](../security-detection/) |
| Elastic Agent와 Fleet | 호스트에서 로그, 메트릭, 보안 데이터를 수집하는 agent와 중앙 관리 도구 | [수집](../ingest/), [변경 관리](../change/) |
| Logstash | 데이터 변환과 중계 | [수집](../ingest/) |
| Elastic Inference Service(EIS) | embedding, rerank, LLM을 ML node 없이 쓰는 Elastic Cloud 서비스 | [검색](../search/) |

## 구성 요소와 시리즈

데이터가 흐르는 순서대로 구성 요소를 놓고, 괄호 안에 주로 다루는 시리즈를 적었습니다. 변경 관리와 보안과 접근 통제는 모든 구성 요소에 걸칩니다.

```mermaid
flowchart LR
  S["소스<br/>서버, 장비, 애플리케이션"] --> C
  subgraph X["변경 관리, 보안과 접근 통제: 모든 구성 요소"]
    direction LR
    C["Elastic Agent, Fleet, Logstash<br/>(수집)"] --> E["Elasticsearch<br/>(데이터 설계, 안정성 운영, 검색)"]
    E --> K["Kibana<br/>(Alerting 설계, Anomaly Detection,<br/>Agent Builder와 Workflows)"]
  end
```

## 시리즈

| 시리즈 | 다루는 문제 |
| --- | --- |
| [데이터 설계](../data/) | shard 내부 구조, 저장 용량, shard 수와 bulk, 데이터 tier와 보관 기간, mapping과 필드 수, metrics(TSDS) |
| [수집](../ingest/) | 수집기 선택, 파싱 위치, 무중단 구성, UDP syslog, 건수 정합성, 흐름 dashboard, 수집 계층 사이징, 대규모 Fleet 운영 |
| [안정성 운영](../operations/) | 평소 점검, RED와 YELLOW, 노드 장애, 디스크 부족, 성능 저하, 무거운 query, 복구 설계, 폐쇄망 점검, 장애 첫 30분 |
| [변경 관리](../change/) | 업그레이드, 구성 변경, template과 pipeline, Kibana 객체를 롤백할 수 있게 바꾸고 코드로 관리하는 방법, 9.5에서 9.6으로 올릴 때 바뀌는 기본 동작 |
| [Anomaly Detection in Production](../ml/anomaly-detection/) | ML anomaly detection의 job 설계, 결과 해석, noise 처리, 운영 루프, job이 많을 때 |
| [Alerting 설계](../detection/) | alert가 오지 않을 때 정상인지 고장인지 구분하는 rule 설계: no-data 처리, 늦게 들어오는 데이터, rule 실행 실패와 알림 경로 감시, Classic에서 Universal Alerting으로 옮길 때 달라지는 동작 |
| [보안 탐지 설계](../security-detection/) | SIEM 탐지 시나리오 선정, 경보 분류, 같은 20건에 조건을 바꿔 가며 정탐·오탐·미탐 비교 |
| [검색](../search/) | query language 고르기, Query DSL과 ES\|QL, 한국어 분석기(Nori)와 Synonyms API, semantic search와 RAG의 검색 계층, context 조립, 모델 의존성, Agent Builder와 Workflows 운영 |
| [보안과 접근 통제](../access/) | role과 space 설계, DLS와 FLS, audit log, API key 수명 관리, 보안성 심의 대응 |

## 읽는 순서

제가 권하는 순서입니다.

- 새로 구축한다면 [데이터 설계](../data/), [수집](../ingest/), [안정성 운영](../operations/) 순서로 읽습니다. 앞에서 정한 shard와 tier 구성이 수집 사이징과 운영 기준의 전제가 됩니다.
- 여러 부서가 함께 쓰거나 보안성 심의를 앞두고 있다면 [보안과 접근 통제](../access/)를 구축 초기에 같이 읽습니다. role과 권한 field는 나중에 바꾸기 어렵습니다.
- 이미 운영 중인 클러스터를 맡았다면 [안정성 운영의 평소 점검](../operations/01-daily-checks/)과 [장애 첫 30분](../operations/10-incident-runbook/)부터 읽습니다.
- 알림을 운영에 올린다면 [Alerting 설계](../detection/)부터 읽습니다. 이상 탐지 job을 함께 쓴다면 [Anomaly Detection in Production](../ml/anomaly-detection/)을 이어서 읽습니다. 9.6의 Universal Alerting으로 옮길 계획이라면 [02](../detection/02-universal-alerting/)를 먼저 봅니다.
- 업그레이드나 큰 변경을 앞두고 있다면 [변경 관리의 01. 변경 대상과 관리 기준](../change/01-change-map/)부터 읽습니다. 9.5에서 9.6으로 올린다면 [11](../change/11-upgrade-95-96/)을 먼저 봅니다.
- 검색이 느리거나 한국어 검색 결과가 이상하다면 [검색](../search/)의 01부터, RAG나 agent를 구성한다면 06부터 읽습니다.
