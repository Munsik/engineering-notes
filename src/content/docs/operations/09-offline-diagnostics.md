---
title: "폐쇄망에서 Elasticsearch 진단 자료 수집과 분석"
description: "반출 가능한 정보와 현장에서만 볼 정보를 구분합니다. 진단 파일을 내보낼 수 없다면 필요한 API 결과를 내부에 모아 장애 시각과 대조합니다."
related:
  - operations/10-incident-runbook
  - operations/03-node-failure-triage
  - access/05-security-review
sidebar:
  label: 09. 폐쇄망 점검
  order: 9
---

장애가 난 폐쇄망에서 진단 파일을 외부로 보낼 수 없습니다. 현장에서 보관할 원본과 외부 지원팀에 전달할 수 있는 요약을 어떻게 나누면 장애 시각과 영향을 함께 설명할 수 있을까요?

:::note[기준과 전제]
- Linux에 직접 설치한 Elasticsearch 9.x를 기준으로 2026년 12월 20일에 문서를 확인했습니다. [로컬 실험](https://github.com/Munsik/engineering-notes/tree/e4fb20e661837915ab3fb14114cda35c74e481cc/labs/operations/incident-evidence)에서는 매회 새 9.6.0 Basic 노드를 썼습니다. Hosted 환경의 권한이나 실제 반출 승인 절차는 시험하지 않았습니다.
- [수집 스크립트](https://github.com/Munsik/engineering-notes/blob/e4fb20e661837915ab3fb14114cda35c74e481cc/labs/operations/offline-collect.sh)는 GET 37건을 보냅니다. [Task management API](https://www.elastic.co/docs/api/elasticsearch/operation/operation-tasks-list)는 공식 문서에서 베타로 안내합니다. 자동화에 넣기 전에 사용 중인 버전의 응답을 확인하세요.
:::

[핵심 판단](#key-takeaway)

## support diagnostic 도구가 모으는 것

[Support Diagnostic](https://www.elastic.co/docs/troubleshoot/elasticsearch/diagnostic)은 수집 시점의 통계와 설정을 압축 파일에 담습니다. Elasticsearch에는 조회 요청만 보냅니다. index가 많으면 `_stats` 같은 호출에 시간이 걸릴 수 있습니다. 장애가 진행 중이면 대표 요청의 실패 시각과 응답을 먼저 보관하고 수집 범위를 정하세요.

| 모드 | 수집 범위 | 필요한 접근 |
| --- | --- | --- |
| `local`(기본) | API 응답, OS 정보, Elasticsearch와 GC 로그 | 노드에서 실행하고 로그를 읽을 권한 |
| `remote` | SSH로 접속해 `local`과 같은 항목을 수집 | 원격 호스트에 SSH로 접속할 권한 |
| `api` | API 응답만 수집 | Elasticsearch 접속 권한. OS 정보와 로그는 따로 확보 |

폐쇄망에는 Java 실행 환경과 도구 배포본을 미리 준비합니다. [도구의 실행 옵션](https://github.com/elastic/support-diagnostics) 중 `--bypassDiagVerify`는 GitHub에서 새 버전을 확인하는 절차를 건너뜁니다. 서버 인증서 검증과는 별개입니다. 실행한 뒤에는 `diagnostic.log`에서 실패한 항목을 찾습니다.

## 반출할 수 있다면 가리고 보낸다

반출 규정에 따라 자료 소유자와 보안 담당자에게 허용 항목과 수신자를 먼저 확인하세요. 원본은 내부에 두고 사본을 검토합니다. 승인 범위가 불분명하면 요약도 보내지 않습니다.

[마스킹 도구](https://github.com/elastic/support-diagnostics#file-sanitization-utility)는 노드 ID와 이름, IPv4·IPv6 주소, MAC 주소를 기본으로 가립니다. 같은 실행에서 같은 IP는 파일이 달라도 같은 대체 값으로 바뀝니다. 실행을 달리하면 같은 주소의 대체 값도 달라질 수 있습니다. 전후 파일을 비교할 때는 내부에서 노드의 대응 관계를 확인하세요.

도구 설치 경로의 `config/scrub.yml`에 추가로 가릴 문자열이나 정규식을 지정합니다. 다음은 Elasticsearch 진단 압축 파일을 처리하는 예입니다.

```bash
./scrub.sh -i /path/to/local-diagnostics-20261127-101500.zip
```

`scrubbed-`로 시작하는 결과 파일을 열고 아래 항목을 확인합니다. 자동 처리가 끝나도 식별 정보가 남을 수 있습니다. 공개 게시판에는 진단 파일을 올리지 마세요.

| 확인할 내용 | 검토할 위치 |
| --- | --- |
| 고객명이나 업무를 드러내는 이름 | 클러스터, index, alias, 필드 이름 |
| 계정과 시스템 식별 정보 | 역할, 인증서, 호스트 이름 |
| 업무 데이터와 요청 내용 | 로그, pipeline 정의, 실행 중인 task의 설명 |
| 장애 흐름을 재구성하는 데 필요한 단서 | 시각과 시간대, 노드별 대체 값, 오류 유형 |

<span id="반출할-수-없다면-같은-정보를-직접-모은다"></span>

## 현장에서 필요한 정보만 수집하기

도구를 반입할 수 있다면 결과를 내부에서 분석해도 됩니다. 도구를 반입하지 못하면 아래에서 필요한 요청만 고릅니다. 스크립트를 그대로 실행하면 목록의 예시 외에도 전체 mapping과 pipeline 등 민감할 수 있는 정보를 수집합니다. 실행 계정의 [권한](https://www.elastic.co/docs/reference/elasticsearch/security-privileges)과 보관 경로를 먼저 확인하세요.

| 목적 | 요청 예시 |
| --- | --- |
| 상태와 미할당 수 | [`_health_report`](https://www.elastic.co/docs/api/elasticsearch/operation/operation-health-report), [`_cluster/health`](https://www.elastic.co/docs/api/elasticsearch/operation/operation-cluster-health) |
| 클러스터와 노드별 설정 | [`_cluster/settings`](https://www.elastic.co/docs/api/elasticsearch/operation/operation-cluster-get-settings), [`_nodes`](https://www.elastic.co/docs/api/elasticsearch/operation/operation-nodes-info) |
| 현재 작업과 대기 중인 클러스터 상태 변경 | `_tasks?detailed=true`, [`_cluster/pending_tasks`](https://www.elastic.co/docs/api/elasticsearch/operation/operation-cluster-pending-tasks) |
| CPU와 거부 현황 | [`_nodes/hot_threads`](https://www.elastic.co/docs/api/elasticsearch/operation/operation-nodes-hot-threads), [`_cat/thread_pool`](https://www.elastic.co/docs/api/elasticsearch/operation/operation-cat-thread-pool) |
| shard 배치 | `_cat/shards`, [`_cluster/allocation/explain`](https://www.elastic.co/docs/api/elasticsearch/operation/operation-cluster-allocation-explain) |
| JVM과 메모리 보호 | [`_nodes/stats`](https://www.elastic.co/docs/api/elasticsearch/operation/operation-nodes-stats)의 `jvm`, `breakers`, `indexing_pressure` |

다음은 예시 주소입니다. 인증서에 맞는 노드 주소, 신뢰할 CA 파일과 진단 계정을 지정합니다. 스크립트가 비밀번호를 물어봅니다. `ES_API_KEY`가 설정돼 있으면 그 키를 우선 사용합니다.

```bash
ES_URL=https://es01.example.org:9200 CURL_CA_BUNDLE=/path/to/ca.pem \
  ES_USER=diagnostics ./offline-collect.sh
```

새 출력 디렉터리에서 `_status.txt`의 요청별 HTTP 코드와 응답 파일을 대조합니다. `os.txt`는 스크립트를 실행한 환경의 정보입니다. 다른 호스트에서 실행했다면 노드의 OS 정보와 로그는 별도로 수집합니다. 인증에 실패하면 [운영 10](../10-incident-runbook/#로그인이-안-될-때)을 참고하세요.

## 읽는 순서

노드가 반복해서 빠지면 [선출된 master의 로그](https://www.elastic.co/docs/troubleshoot/elasticsearch/troubleshooting-unstable-cluster)에서 `node-left`와 `node-join` 시각을 먼저 맞춥니다. 한 번의 조회로는 그사이에 일어난 이탈을 놓칠 수 있습니다.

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
| `allocation_explain` | 대상 index, primary 여부, `can_allocate`와 거부 이유 | [원인별 조치](../02-red-yellow/#원인별-조치) |
| `cat_thread_pool` | `queue`는 현재 대기 수, `rejected`는 [누적 거부 수](https://www.elastic.co/docs/troubleshoot/elasticsearch/rejected-requests) | [같은 노드와 pool의 시간대별 변화](../05-slow-cluster/#thread-pool과-거부) |
| `tasks`, `cluster_pending_tasks` | 오래 실행되는 요청과 대기 중인 클러스터 상태 변경을 구분 | [무거운 요청](../06-expensive-queries/) 또는 [클러스터 작업 지연](../05-slow-cluster/#cluster-작업이-쌓일-때) |
| `nodes_stats` | GC 횟수와 `breakers.*.tripped` 증가분 | [메모리 압박](../03-node-failure-triage/#circuit-breaker-429) |

[클러스터 설정 조회](https://www.elastic.co/docs/api/elasticsearch/operation/operation-cluster-get-settings)에 `include_defaults=true`를 붙이면 노드 하나의 구성과 기본값이 반영됩니다. 노드별 설정이 다를 수 있으므로 `GET _nodes/settings`와 대조합니다. 두 시점의 누적값은 같은 프로세스가 계속 동작했을 때만 뺍니다. 값이 줄었다면 [노드 가동 시간](https://www.elastic.co/docs/api/elasticsearch/operation/operation-cat-nodes)부터 확인하세요.

## 수집이 끝나도 비어 있는 항목이 있습니다

12월 18일 9.6.0 노드 세 대 중 한 곳에서 실행한 [이전 수집 코드](https://github.com/Munsik/engineering-notes/blob/8261b4abce6278db30227b168e53723195e7247f/labs/ops-checks/diagnostics.py)와 [기록](https://github.com/Munsik/engineering-notes/blob/8261b4abce6278db30227b168e53723195e7247f/labs/ops-checks/results/offline.json)을 다시 계산했습니다. 두 번 모두 본문이 있는 파일은 37/37개였지만 HTTP 200은 36/37건(97.3%)이었습니다. `allocation_explain`은 400이었고 `swap`과 `dmesg`는 각각 0줄이었습니다. 당시 기록에는 오류 본문과 명령별 종료 코드가 없습니다. 빈 출력으로 swap 사용량이나 메모리 부족 여부를 판단할 수 없습니다.

## HTTP 성공률이 더 높은데 replica가 없는 경우

12월 20일에는 [단일 노드에서 두 번](https://github.com/Munsik/engineering-notes/tree/e4fb20e661837915ab3fb14114cda35c74e481cc/labs/operations/incident-evidence) 수집했습니다. 매회 합성 index에 primary 한 개만 두고 수집한 뒤 replica 한 개를 요청해 같은 순서로 다시 수집했습니다. HTTP 성공률은 스크립트의 GET 37건 중 200을 받은 비율입니다.

| 상태 | 1회 | 2회 | 대상을 지정하지 않은 할당 설명 |
| --- | --- | --- | --- |
| 녹색, 미할당 0개 | 36/37 (97.3%) | 36/37 (97.3%) | 400, 설명할 미할당 shard가 없음 |
| 노란색, 미할당 replica 1개 | 37/37 (100%) | 37/37 (100%) | 200, `same_shard`가 같은 노드 배치를 거부 |

어느 조건에서도 두 회차의 성공률 차이는 0%p였습니다. 할당 설명 요청은 설명할 문제가 생기자 200을 반환했습니다. replica가 생겼는지는 `_cluster/health`와 대상 shard의 배치로 확인하세요. 다른 400도 같은 이유라고 넘기지 말고 오류 본문을 읽으세요.

이때 수집 요청 37건은 모두 성공했지만 replica 한 개는 여전히 미할당이었습니다. 사용자의 검색 요청은 이 37건에 포함되지 않습니다. 실제 검색이 모두 성공했는지, 일부가 실패했는지는 이 자료만으로 알 수 없습니다. 같은 시간대의 애플리케이션 응답을 확인하세요.

[핵심 판단으로 돌아가기](#key-takeaway)

## 판단 기준

<aside id="key-takeaway" aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">핵심 판단</p>

**폐쇄망에서는 진단을 시작하기 전에 반출 가능한 항목을 정하세요.**

반출할 수 없다면 장애 시각에 맞춰 내부에서 응답 본문과 로그를 대조하세요. 수집 요청 37건이 모두 성공해도 미할당 replica가 있었습니다. 대상 shard의 배치를 확인하고, 그 시각의 기록이 비었다면 원인 확정을 미루고 다음 수집 항목을 적으세요.

</aside>

| 상황 | 먼저 할 일 |
| --- | --- |
| 반출 범위가 불명확함 | 내부에 보관하고 승인 대상과 수신자를 확인 |
| 수집 요청이 전부 성공함 | 대상 shard와 오류가 난 시각을 대조 |
| 증상이 계속됨 | 부하를 감당할 수 있을 때 다시 수집하고 같은 노드의 증가분 확인 |
| API가 응답하지 않음 | 노드와 master의 로그, 호스트 기록부터 확보 |
