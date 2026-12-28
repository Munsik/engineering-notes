---
title: "폐쇄망에서 Elasticsearch 진단 자료 수집과 분석"
description: "수집 전에 반출할 수 있는 항목과 수신자를 정합니다. 폐쇄망 안에서 장애 시각의 응답과 로그를 대조하고, 진단 요청의 성공과 사용자 서비스의 복구를 따로 확인합니다."
related:
  - operations/10-incident-runbook
  - operations/03-node-failure-triage
  - access/05-security-review
sidebar:
  label: 09. 폐쇄망 점검
  order: 9
tags: [incidents, audit]
measuredVersions: ["9.6.0"]
lastReviewed: '2026-12-28'
---

장애가 난 폐쇄망에서 진단 파일을 외부로 보낼 수 없습니다. 현장에서 보관할 원본과 외부 지원팀에 전달할 수 있는 요약을 어떻게 나누면 장애 시각과 영향을 함께 설명할 수 있을까요?

:::note[기준과 전제]
- Linux에 직접 설치한 Elasticsearch 9.x를 기준으로 2026년 12월 28일에 문서를 재검토했습니다. [12월 20일 수집 시험](https://github.com/Munsik/engineering-notes/tree/e4fb20e661837915ab3fb14114cda35c74e481cc/labs/operations/incident-evidence)은 매회 새 9.6.0 Basic 노드에서 진행했습니다. Hosted 권한, 실제 반출 승인 절차와 마스킹 효과는 시험하지 않았습니다.
- 아래 [수집 스크립트](https://github.com/Munsik/engineering-notes/blob/e4fb20e661837915ab3fb14114cda35c74e481cc/labs/operations/offline-collect.sh)는 GET 37건을 보냅니다. [Task management API](https://www.elastic.co/docs/api/elasticsearch/operation/operation-tasks-list)는 실험 단계로 응답 형식이 바뀔 수 있습니다. 자동화하기 전에 대상 버전에서 확인하세요.
:::

[핵심 판단](#key-takeaway)

## support diagnostic 도구가 모으는 것

[Support Diagnostic](https://www.elastic.co/docs/troubleshoot/elasticsearch/diagnostic)은 수집 시점의 통계와 설정 등을 압축 파일에 담습니다. Elasticsearch에는 조회 요청만 보내지만 index가 많으면 `_stats` 같은 호출에 시간이 걸릴 수 있습니다. 장애 중에는 먼저 대표 요청이 실패한 시각과 응답을 내부에 남기고, 당시의 서비스 부하를 고려해 수집할 항목을 고르세요.

| 모드 | 수집 범위 | 필요한 접근 |
| --- | --- | --- |
| `local`(기본) | API 응답, OS 정보, Elasticsearch와 GC 로그 | 노드에서 실행하고 로그를 읽을 권한 |
| `remote` | SSH로 접속해 `local`과 같은 항목을 수집 | 원격 호스트에 SSH로 접속할 권한 |
| `api` | API 응답만 수집 | Elasticsearch 접속 권한. OS 정보와 로그는 따로 확보 |

폐쇄망에 반입할 도구의 버전과 해당 버전의 Java 요구 사항을 확인하고 필요한 실행 환경을 미리 준비하세요. [실행 옵션](https://github.com/elastic/support-diagnostics) 중 `--bypassDiagVerify`는 GitHub에서 새 버전을 확인하는 절차만 건너뜁니다. 서버 인증서 검증은 별개입니다. 실행 뒤에는 해당 버전의 실행 로그에서 실패하거나 빠진 항목을 확인하세요. 로그 파일 이름은 버전에 따라 다를 수 있습니다.

## 반출할 수 있다면 가리고 보낸다

자료를 수집하기 전에 소유자와 보안 담당자에게 허용 항목과 수신자를 확인하세요. 원본은 내부에 보관하고 반출을 검토할 복사본만 가립니다. 압축 파일은 보낼 수 없고 요약만 허용된다면 승인된 시각·영향 범위·오류 유형과 확인하지 못한 구간을 정리합니다. 허용 범위가 불분명하면 요약도 보내지 마세요.

[마스킹 도구](https://github.com/elastic/support-diagnostics#file-sanitization-utility)는 노드 ID와 이름, IPv4·IPv6 주소, MAC 주소를 기본으로 가립니다. 같은 실행에서 같은 IP는 파일이 달라도 같은 대체 값으로 바뀝니다. 실행을 달리하면 같은 주소의 대체 값도 달라질 수 있습니다. 전후 파일을 비교할 때는 내부에서 노드의 대응 관계를 확인하세요.

도구 설치 경로의 `config/scrub.yml`에 추가로 가릴 문자열이나 정규식을 지정합니다. 다음은 Elasticsearch 진단 압축 파일을 처리하는 예입니다.

```bash
./scrub.sh -i /path/to/local-diagnostics-20261127-101500.zip
```

`scrubbed-`로 시작하는 결과 파일을 열고 아래 항목을 확인합니다. 자동 처리 뒤에도 식별 정보가 남거나 장애 시각과 노드를 연결할 단서가 사라질 수 있습니다. 승인 범위와 맞지 않으면 복사본을 다시 검토하세요. 진단 파일은 공개 게시판에 올리지 마세요.

| 확인할 내용 | 검토할 위치 |
| --- | --- |
| 고객명이나 업무를 드러내는 이름 | 클러스터, index, 별칭, 필드 이름 |
| 계정과 시스템 식별 정보 | 역할, 인증서, 호스트 이름 |
| 업무 데이터와 요청 내용 | 로그, pipeline 정의, 실행 중인 작업의 설명 |
| 장애 흐름을 재구성하는 데 필요한 단서 | 시각과 시간대, 노드별 대체 값, 오류 유형 |

<span id="반출할-수-없다면-같은-정보를-직접-모은다"></span>

## 현장에서 필요한 정보만 수집하기

도구를 반입할 수 있다면 결과를 내부에서 분석할 수 있습니다. 도구를 쓸 수 없다면 아래에서 승인된 요청만 고르세요. 전체 스크립트는 mapping과 pipeline 정의도 수집합니다. 민감한 내용이 포함될 수 있으므로 보관 경로와 실행 계정의 [권한](https://www.elastic.co/docs/reference/elasticsearch/security-privileges)부터 확인하세요.

클러스터 `monitor`만으로는 37건을 모두 조회할 수 없습니다. 예를 들어 [CAT shards](https://www.elastic.co/docs/api/elasticsearch/operation/operation-cat-shards)는 대상 index의 `monitor`, [mapping 조회](https://www.elastic.co/docs/api/elasticsearch/operation/operation-indices-get-mapping)는 `view_index_metadata`, pipeline 조회는 클러스터 `read_pipeline` 권한을 확인합니다. template과 스냅샷 수명 주기 관리(SLM)도 요청별 권한을 확인하세요. 수집 목록을 채우기 위해 권한을 넓히지 마세요.

| 목적 | 요청 예시 |
| --- | --- |
| 상태와 미할당 수 | [`_health_report`](https://www.elastic.co/docs/api/elasticsearch/operation/operation-health-report), [`_cluster/health`](https://www.elastic.co/docs/api/elasticsearch/operation/operation-cluster-health) |
| 클러스터와 노드별 설정 | [`_cluster/settings`](https://www.elastic.co/docs/api/elasticsearch/operation/operation-cluster-get-settings), [`_nodes`](https://www.elastic.co/docs/api/elasticsearch/operation/operation-nodes-info) |
| 현재 작업과 대기 중인 클러스터 상태 변경 | `_tasks?detailed=true`, [`_cluster/pending_tasks`](https://www.elastic.co/docs/api/elasticsearch/operation/operation-cluster-pending-tasks) |
| CPU와 거부 현황 | [`_nodes/hot_threads`](https://www.elastic.co/docs/api/elasticsearch/operation/operation-nodes-hot-threads), [`_cat/thread_pool`](https://www.elastic.co/docs/api/elasticsearch/operation/operation-cat-thread-pool) |
| shard 배치 | `_cat/shards`, [`_cluster/allocation/explain`](https://www.elastic.co/docs/api/elasticsearch/operation/operation-cluster-allocation-explain) |
| JVM과 메모리 보호 | [`_nodes/stats`](https://www.elastic.co/docs/api/elasticsearch/operation/operation-nodes-stats)의 `jvm`, `breakers`, `indexing_pressure` |

이 스크립트는 요청을 고르는 옵션 없이 37건을 차례로 보냅니다. [`_cat/circuit_breaker`](https://www.elastic.co/docs/troubleshoot/elasticsearch/circuit-breaker-errors)는 9.3부터 쓸 수 있습니다. `_nodes/shutdown`을 포함한 전체 목록은 격리 실습을 위한 것입니다. 운영 환경에서는 대상 버전에서 지원하고 수집이 허용된 요청만 따로 실행하세요.

아래 예시는 모든 요청과 실행 호스트의 정보 수집이 승인된 실습 환경을 가정합니다. 인증서와 일치하는 노드 주소, 신뢰할 CA 파일과 진단 계정을 지정합니다. 스크립트는 `ES_API_KEY`가 설정돼 있으면 그 키를 사용하고, 아니면 진단 계정의 비밀번호를 묻습니다.

```bash
ES_URL=https://es01.example.org:9200 CURL_CA_BUNDLE=/path/to/ca.pem \
  ES_USER=diagnostics ./offline-collect.sh
```

요청 시각과 시간대, 대상, 전송 오류와 누락된 구간은 따로 기록하세요. 새 출력 디렉터리에서 `_status.txt`의 요청별 HTTP 코드와 응답 파일을 대조합니다. `os.txt`는 스크립트를 실행한 환경의 정보입니다. 다른 호스트에서 실행했다면 노드의 OS 정보와 로그는 별도로 수집합니다. 인증에 실패하면 [운영 10](../10-incident-runbook/#로그인이-안-될-때)을 참고하세요.

## 읽는 순서

노드가 반복해서 빠지면 [선출된 마스터의 로그](https://www.elastic.co/docs/troubleshoot/elasticsearch/troubleshooting-unstable-cluster)에서 `node-left`와 `node-join` 시각을 장애 시각과 대조하세요. 조회 사이에 이탈했다가 다시 합류한 노드는 수집 시점에 정상으로 보일 수 있습니다.

```mermaid
flowchart TD
    A["장애 시각과 실패 요청"] --> B{"노드 이탈 반복?"}
    B -->|예| C["master 로그에서 이탈과 재합류 대조"]
    B -->|아니요| D["상태와 할당, 실행 중인 작업 확인"]
    C --> E["수집 공백과 추가로 필요한 자료 기록"]
    D --> E
```

| 파일 | 먼저 확인할 내용 | 다음 판단 |
| --- | --- | --- |
| `health_report`, `cluster_health` | 지표별 증상과 미할당 shard 수 | [할당 문제](../02-red-yellow/)인지 확인 |
| `cluster_settings` | 명시적으로 지정한 `persistent`와 `transient` 값 | 변경자와 변경 시각은 배포·변경 기록에서 확인 |
| `allocation_explain` | 대상 index, primary shard 여부, `can_allocate`와 거부 사유 | [원인별 조치](../02-red-yellow/#원인별-조치) |
| `cat_thread_pool` | `queue`는 현재 대기 수, `rejected`는 [누적 거부 수](https://www.elastic.co/docs/troubleshoot/elasticsearch/rejected-requests) | [같은 노드와 풀의 시간대별 변화](../05-slow-cluster/#thread-pool과-거부) |
| `tasks`, `cluster_pending_tasks` | 오래 실행되는 요청과 대기 중인 클러스터 상태 변경을 구분 | [무거운 요청](../06-expensive-queries/) 또는 [클러스터 작업 지연](../05-slow-cluster/#cluster-작업이-쌓일-때) |
| `nodes_stats` | GC 횟수와 `breakers.*.tripped` 증가분 | [메모리 압박](../03-node-failure-triage/#circuit-breaker-429) |

[클러스터 설정 조회](https://www.elastic.co/docs/api/elasticsearch/operation/operation-cluster-get-settings)에 `include_defaults=true`를 붙이면 노드 하나의 구성과 기본값이 반영됩니다. 모든 노드에 같은 값이 적용됐는지는 `GET _nodes/settings`와 대조하세요. 누계는 같은 프로세스에서 읽은 두 값을 비교합니다. 누계가 줄었다면 [노드 가동 시간](https://www.elastic.co/docs/api/elasticsearch/operation/operation-cat-nodes)부터 확인하세요.

## 수집이 끝나도 비어 있는 항목이 있습니다

2026년 12월 18일에는 9.6.0 노드 세 대 중 한 곳에서 수집했습니다. [당시 코드](https://github.com/Munsik/engineering-notes/blob/8261b4abce6278db30227b168e53723195e7247f/labs/ops-checks/diagnostics.py)와 [기록](https://github.com/Munsik/engineering-notes/blob/8261b4abce6278db30227b168e53723195e7247f/labs/ops-checks/results/offline.json)을 대조하니 두 회차 모두 응답 파일 37개에 내용이 있었지만 HTTP 200은 36/37건(97.3%)이었습니다. `allocation_explain`은 400이었고 `swap`과 `dmesg`는 각 0줄이었습니다. 오류 본문과 명령별 종료 코드가 없어 400의 원인과 두 항목이 빈 이유는 알 수 없습니다. 빈 출력은 스왑 사용량이 0이거나 메모리 부족이 없었다는 증거가 아닙니다.

<span id="http-성공률이-더-높은데-replica가-없는-경우"></span>

<span id="복제본이-미할당인데도-진단-요청-37건이-모두-성공한-이유"></span>

## replica가 미할당인데도 진단 요청 37건이 모두 성공한 이유

12월 20일의 [별도 시험](https://github.com/Munsik/engineering-notes/tree/e4fb20e661837915ab3fb14114cda35c74e481cc/labs/operations/incident-evidence)은 매회 새 단일 노드에서 진행했습니다. 합성 index에 primary shard 하나만 둔 상태에서 수집한 뒤 replica 하나를 요청하고 같은 순서로 다시 수집했습니다. 아래는 각 상태에서 스크립트의 GET 37건 중 HTTP 200을 받은 비율입니다.

| 수집 시점 | HTTP 200 (1회차 / 2회차) | shard를 지정하지 않은 할당 설명 |
| --- | --- | --- |
| 녹색, 미할당 0개 | 36/37 · 36/37 (각 97.3%) | 400, 설명할 미할당 shard 없음 |
| 노란색, replica 1개 미할당 | 37/37 · 37/37 (각 100%) | 200, `same_shard`가 같은 노드 배치를 거부 |

각 상태의 HTTP 성공률은 두 회차가 같았습니다. 노란색일 때 200이 하나 늘어난 이유는 할당 설명 API가 미할당 replica를 찾아 배치할 수 없는 이유를 알려 줬기 때문입니다. 두 회차 모두 `evidence` index의 0번 shard에 replica가 빠져 있었습니다. 다른 400도 같은 이유라고 넘기지 말고 오류 본문을 읽으세요.

노란색일 때 클러스터 전체의 활성 primary shard는 1회차 2개, 2회차 1개였습니다. 따라서 대상 shard의 상태와 응답 코드별 건수만 비교했습니다. 이 37건에는 사용자 검색이 없어 당시 검색이 성공했는지 알 수 없습니다. replica가 활성화됐는지는 `_cluster/health`와 shard 배치로, 사용자 검색이 성공했는지는 같은 시간대의 애플리케이션 응답으로 확인하세요.

[핵심 판단](#key-takeaway)

## 판단 기준

<aside id="key-takeaway" aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">핵심 판단</p>

**진단 자료를 수집하기 전에 무엇을 누구에게 보낼 수 있는지 합의하세요.** 반출 승인이 불분명하면 요약도 보내지 마세요.

반출할 수 없다면 현장에서 장애 시각을 기준으로 애플리케이션의 응답과 노드 로그를 대조하고, 문제가 된 shard가 어디에 배치됐는지 확인하세요.

진단 요청 37건이 모두 성공해도 replica가 미할당일 수 있습니다. 사용자의 검색이 성공했는지는 당시 응답을 봐야 압니다. 그 시간대의 기록이 없으면 원인 판단을 미루고 다음에 수집할 항목을 남기세요.

</aside>

| 상황 | 먼저 할 일 |
| --- | --- |
| 반출 범위가 불명확함 | 내부에 보관하고 승인 대상과 수신자를 확인 |
| 수집 요청이 전부 성공함 | 장애 시각의 대상 shard 배치와 실제 사용자 응답을 대조 |
| 증상이 계속됨 | 부하를 감당할 수 있을 때 다시 수집하고 같은 노드의 증가분 확인 |
| API가 응답하지 않음 | 해당 노드와 마스터의 로그, 호스트 기록부터 확보 |
