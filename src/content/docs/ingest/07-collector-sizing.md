---
title: "Elastic Agent·Logstash·Fleet Server의 CPU와 메모리 산정"
description: "같은 입력을 처리한 CPU 시간과 업무 응답 지연을 비교합니다. Logstash 큐에는 전송 중단 동안 쌓일 실제 바이트를 반영합니다."
related:
  - ingest/01-choose-collector
  - data/04-shards-and-bulk
  - ingest/08-fleet-at-scale
sidebar:
  label: 07. 자원 산정
  order: 7
tags: [ingest, performance]
measuredVersions: ["9.5.5", "9.6.0"]
lastReviewed: '2026-12-28'
---

Elastic Agent의 프리셋을 바꿨더니 평균 CPU 사용률이 올랐습니다. 원래대로 돌려야 할까요? 한편 초당 이벤트 수가 같은데도 Logstash 큐가 예상보다 빨리 찹니다. CPU와 디스크를 산정할 때 각각 어떤 기록을 봐야 할까요?

:::note[기준과 전제]
- 2026년 12월 28일 자체 구축 수집기와 Elastic Cloud Hosted(ECH)의 Fleet Server에 관한 공식 문서와 보관 자료를 대조했습니다. [자체 구축](https://www.elastic.co/subscriptions)과 [ECH](https://www.elastic.co/subscriptions/cloud) 구독표에는 Elastic Agent, Logstash, Fleet Server가 각각 Basic과 Standard부터 표시됩니다. 구독표만 보고 ECH가 별도 Logstash 서버까지 운영해 준다고 가정하지 마세요.
- 로컬 비교에는 Agent와 Logstash 9.5.5, Elasticsearch 9.6.0 Trial을 사용했습니다. 공식 문서의 시험과 하드웨어, 모니터링 조건이 다릅니다.

[수집기 표본과 설정](https://github.com/Munsik/engineering-notes/tree/298c2df12ec24f16d9a7b8139bcf38ac887b3c1b/labs/field-validation)
:::

[핵심 판단](#key-takeaway)

## Elastic Agent

[Elastic의 자원 측정](https://www.elastic.co/docs/reference/fleet/install-elastic-agents#elastic-agent-installation-resource-requirements)에서는 AWS `m7i.large`(2 vCPU, 메모리 8 GB)에서 자체 모니터링을 켜고 로그 파일 하나를 최대한 빠르게 수집했습니다. RSS는 프로세스가 사용하는 물리 메모리의 크기입니다.

| 자원 | throughput preset | scale preset |
| --- | --- | --- |
| CPU | 약 67% | 약 20% |
| RSS 메모리 | 약 280MB | 약 220MB |
| 쓰기 네트워크 처리량 | 약 3.5MB/s | 약 480KB/s |

- 통합을 추가하면 Agent와 관련 프로세스가 사용하는 메모리도 늘어납니다.
- 같은 문서의 Agent 9.0 설치 용량은 Linux 1.5 GB, Windows 705 MB, macOS 775 MB입니다. 업그레이드 중에는 새 실행 파일도 저장해야 하므로 두 배가 필요합니다.
- 파일이 쌓이는 속도와 활성화한 통합이 다르면 이 수치를 그대로 적용할 수 없습니다. 실제 입력률에서 CPU와 메모리를 다시 측정하세요.

<span id="output-performance-preset"></span>

### Elasticsearch 출력 프리셋

[Elasticsearch 출력 설정](https://www.elastic.co/docs/reference/fleet/es-output-settings)에서 `preset`을 바꾸면 여러 값이 함께 바뀝니다. 기본 프리셋은 `balanced`입니다. 아래는 Fleet 문서의 첫 번째 설정표입니다.

| 설정 | balanced | throughput | scale | latency |
| --- | --- | --- | --- | --- |
| `bulk_max_size` | 1600 | 1600 | 1600 | 50 |
| `worker` | 1 | 4 | 1 | 1 |
| `queue.mem.events` | 6400 | 25600 | 6400 | 4100 |
| `queue.mem.flush.min_events` | 1600 | 1600 | 1600 | 2050 |
| `queue.mem.flush.timeout` (s) | 10 | 5 | 20 | 1 |
| `idle_connection_timeout` (s) | 3 | 15 | 1 | 60 |

- 같은 문서의 두 번째 표에서는 `queue.mem.events`가 `balanced`와 `scale`에서 3,200, `throughput`에서 12,800입니다. 두 표의 버전 표시는 9.5에서 겹칩니다. Agent 버전과 현재 적용한 출력 정책, 각 구성 요소의 실제 큐 크기를 확인하세요. 아래 9.5.5 실험에서는 프리셋을 이름으로 지정했습니다. 당시 큐 크기가 첫 번째 표와 같았는지는 확인할 수 없습니다.
- 공식 문서의 대용량 파일 시험에서 `balanced` 대비 초당 처리 건수(EPS)는 `throughput`이 약 4배, `scale`은 비슷한 수준, `latency`는 약 20% 낮았습니다. 아래의 16,000건 비교는 조건이 달라 이 배율을 그대로 적용할 수 없습니다.
- `queue.mem.events`는 메모리 큐의 이벤트 수를 정합니다. 같은 건수라도 이벤트 크기에 따라 메모리 사용량이 달라집니다. [Fleet 관리형과 독립 실행형](https://www.elastic.co/docs/reference/fleet/beats-agent-comparison) 모두 사용자가 내부 디스크 큐를 설정할 수 없습니다. 원본 파일이 남아 있어 다시 읽을 수 있는지는 따로 확인하세요.

아래는 호스트별로 먼저 비교할 후보입니다. 업무 지연이나 메모리 한도를 넘는 구성은 제외하세요.

| 호스트 | preset |
| --- | --- |
| 일반 업무 서버, 로그가 적음 | balanced 또는 scale |
| 수천~수만 대를 운영하는 환경 | `scale`로 연결 수와 메모리 사용량 확인 |
| syslog, 대량 수신 전용 Agent | throughput |
| 탐지 지연이 중요한 소량 이벤트 | latency |

## Logstash

### JVM heap

[Logstash JVM 설정](https://www.elastic.co/docs/reference/logstash/jvm-settings)을 기준으로 운영체제와 다른 프로세스가 쓸 메모리를 먼저 남겨 두세요.

- 일반적인 수집 환경에서는 JVM heap 4~8 GB를 출발점으로 삼습니다.
- heap이 너무 작으면 가비지 컬렉션(GC)이 잦아져 CPU 사용률이 올라갑니다. 메모리에 여유가 있으면 시험 환경에서 heap을 늘려 GC 빈도와 처리량이 달라지는지 비교하세요.
- 문서에서 제시한 물리 메모리의 50~75%는 환경에 맞춰 정할 상한의 범위입니다.
- `Xms`와 `Xmx`를 같은 값으로 둡니다.

persistent queue(PQ)를 쓸 때는 메모리에 올릴 큐 파일의 페이지를 위해 JVM heap 외에 여유 공간을 남겨 두세요.



<span id="파이프라인-설정"></span>

### pipeline 설정

[Logstash 설정 문서](https://www.elastic.co/docs/reference/logstash/logstash-settings-file)에서 기본값을 확인했습니다. `pipeline.batch.metrics.sampling_mode`는 9.2부터 제공하는 기술 미리 보기 기능입니다. 기본값 `minimal`은 일부 배치만 표본으로 삼습니다. 이 글의 처리량과 CPU 시간은 외부 카운터에서 계산했고 이 기능의 오버헤드는 측정하지 않았습니다.

| 설정 | 기본값 | 조정 기준 |
| --- | --- | --- |
| `pipeline.workers` | JVM에서 사용할 수 있는 프로세서 수 | CPU 여유와 출력 쪽 적체를 먼저 확인. 입출력 대기가 많으면 코어 수보다 많은 작업 스레드도 시험 |
| `pipeline.batch.size` | 125 | 크기를 늘릴 때 처리량과 메모리, 대기 시간을 함께 측정 |
| 처리 중인 이벤트 수 | `workers` × `batch.size` | JVM heap 산정에 반영 |

[Logstash 성능 조정 문서](https://www.elastic.co/docs/reference/logstash/tuning-logstash)에서 권하는 `worker_utilization`이 계속 100 근처면 작업 스레드 대부분이 필터와 출력 처리에 묶여 있습니다. 출력 응답을 기다리는 동안에도 이 값은 높을 수 있습니다. 플러그인별 `worker_millis_per_event`와 CPU 사용률을 함께 확인하세요.

<span id="persistent-queue-디스크"></span>

<span id="영속-큐pq의-디스크-용량"></span>

### persistent queue(PQ)의 디스크 용량

[Logstash persistent queue 문서](https://www.elastic.co/docs/reference/logstash/persistent-queues)에 따르면 PQ는 기본적으로 꺼져 있습니다. `queue.type: persisted`로 켜면 `queue.max_bytes`는 pipeline별 한도입니다. 문서는 직렬화 배수의 시작값으로 1.10을 제시합니다.

다음은 1 KB를 1,000바이트, 1 GB를 10억 바이트로 놓고 직접 계산한 예입니다. 건당 1 KB인 이벤트를 초당 1,000건씩 받으면서 12시간(43,200초) 동안 출력이 완전히 멈추면 원본은 43.2 GB입니다. 1.10을 곱하면 47.52 GB입니다. 기존 적체와 운영 여유 공간은 따로 잡으세요.

```text
queue.max_bytes ≈ 초당 이벤트 수 × 이벤트당 원본 바이트 × 중단 시간(초) × 직렬화 배수
```

- 같은 문서의 평문 예시에서는 1,212바이트가 큐에서 1,416바이트가 됩니다. 배수는 약 1.17입니다. 입력률은 초당 1,000건으로 같아도 이 표본을 12시간 쌓으면 큐에 약 61.17 GB가 필요합니다. 실제 표본의 직렬화 전후 바이트를 비교해 배수를 정하세요. 이미 직렬화된 크기로 계산했다면 배수를 다시 곱하지 마세요.
- 같은 디스크를 쓰는 모든 pipeline의 `queue.max_bytes` 합과 가용 공간을 대조하세요. [Logstash 배포 지침](https://www.elastic.co/docs/reference/logstash/deploying-scaling-logstash)은 디스크 장애에 대비해 온프레미스에서 RAID 구성을 권장합니다.
- 중단 시간은 출력이 멈춘 상태에서도 계속 받아야 하는 시간입니다. 복구 후에는 새 입력을 처리하면서 적체까지 비울 수 있는지 확인하세요.

### 대수

예를 들어 피크가 초당 25,000건이고 같은 pipeline에서 한 대가 초당 10,000건을 안정적으로 처리한다고 가정합니다. 2.5를 올림한 세 대에 예비 한 대를 더해 총 네 대입니다. 한 대가 빠지면 나머지 세 대의 처리량 합계는 초당 30,000건입니다. 피크 입력이 계속되면 적체 해소에 쓸 수 있는 여유는 계산상 초당 5,000건입니다.

```text
필요 대수 = ceil(피크 EPS / 한 대가 안정적으로 처리하는 EPS) + 1
```

- 아래 절차에 따라 실제 입력을 대표하는 표본과 같은 pipeline에서 한 대가 안정적으로 처리하는 EPS를 측정하세요. 부하가 한쪽에 몰리거나 출력이 막히면 단순 합산한 여유를 쓰기 어렵습니다.
- `+1`은 한 대를 업그레이드하거나 잃어도 나머지가 피크를 받기 위한 여유입니다. 고가용성이 필요할 때는 공식 문서도 최소 두 대를 권장합니다.
- PQ는 디스크 쓰기와 체크포인트 비용이 있으므로 운영에 쓸 설정으로 측정하세요. PQ 자체는 다른 노드에 데이터를 복제하지 않습니다. 나머지 노드가 새 입력을 받더라도 장애 노드의 큐에 있던 이벤트가 전달됐는지는 별도로 확인하세요.

## Fleet Server

[Fleet Server 규모별 최소 사양](https://www.elastic.co/docs/reference/fleet/fleet-server-scalability)은 Elastic Cloud Hosted 기준입니다. 메모리는 여러 가용 영역에 나누어 배치할 수 있는 합계입니다.

| Agent 수 | Fleet Server 메모리 | Fleet Server vCPU | Elasticsearch hot tier | Kibana 메모리 |
| --- | --- | --- | --- | --- |
| 2,000 | 2GiB | 8 | 16GiB RAM, 8 vCPU | 4GiB |
| 5,000 | 2GiB | 8 | 16GiB RAM, 8 vCPU | 4GiB |
| 10,000 | 4GiB | 8 | 32GiB RAM, 16 vCPU | 4GiB |
| 15,000 | 8GiB | 8 | 32GiB RAM, 16 vCPU | 4GiB |
| 25,000 | 8GiB | 8 | 32GiB RAM, 16 vCPU | 4GiB |
| 50,000 | 16GiB | 16 | 256GiB RAM, 96 vCPU | 16GiB |
| 75,000 | 16GiB | 16 | 256GiB RAM, 96 vCPU | 16GiB |
| 100,000 | 32GiB | 24 | 512GiB RAM, 128 vCPU | 32GiB |

- Elastic은 설치, 업그레이드, 정책 변경, 통합 추가·삭제 후 Agent가 `Healthy` 상태에 도달하는지 확인합니다. 이 기준으로는 로그가 검색될 때까지 걸리는 시간이나 초당 수집량을 알 수 없습니다. 자체 구축 환경에서는 실제 구성으로 관리 작업과 데이터 수집을 따로 검증하세요.
- Fleet 인스턴스 하나에서 지원하는 에이전트 정책은 최대 1,000개입니다. 에이전트가 10,000대 이상이면 같은 문서에서 Elasticsearch의 `xpack.security.authc.api_key.cache.max_keys`를 최대 에이전트 수의 두 배로 설정하도록 권합니다. 직접 설정할 수 있는 환경에서 캐시 교체가 자주 일어나는지 확인하세요.
- [Fleet Server 이중화](../03-no-gap-ingest/#fleet-server)가 필요하면 부하 분산기 뒤에 여러 대를 둡니다.

## syslog relay, Kafka

- 전달 서버에서는 필터와 전송 암호화를 켜고 CPU를 재세요. 출력이 완전히 멈추고 큐에 여유가 있는 동안 큐의 바이트 증가량을 실제로 큐에 넣은 건수로 나누면 건당 크기를 추정할 수 있습니다. 일부 전송이 계속된다면 순증가량만으로 건당 크기를 정하지 마세요.
- Kafka는 파티션마다 [보존 정책](https://kafka.apache.org/43/configuration/topic-configs/)에 따라 남는 복사본 한 개의 크기를 압축 후 바이트로 추정하세요. 이 값에 [리더를 포함한 복사본 수](https://kafka.apache.org/43/design/design/)를 곱하고 파티션별 결과를 합산합니다. 이미 복사본 전체를 합산했다면 다시 곱하지 않습니다. 가장 큰 파티션이 있는 디스크의 여유와 장애 복구에 필요한 추가 공간도 따로 확인하세요.

<span id="프리셋을-바꾸면-같은-파일을-읽는-비용이-얼마나-달라질까"></span>

<span id="같은-파일을-읽을-때-프리셋별-자원-사용량"></span>

## 같은 크기의 로그를 수집할 때 프리셋별 자원 사용량

2026년 12월 18일 Rancher Desktop의 Linux VM(arm64, 2 vCPU, 5.79 GiB)에서 Agent 9.5.5와 Elasticsearch 9.6.0을 함께 실행했습니다. 매번 새 Agent로 512바이트짜리 합성 로그 16,000줄을 `filestream`으로 읽었습니다. [입력 생성 코드](https://github.com/Munsik/engineering-notes/blob/298c2df12ec24f16d9a7b8139bcf38ac887b3c1b/labs/field-validation/collect.py)는 각 줄에 회차와 조건을 구별하는 값, 일련번호와 문자 `x` 479개를 넣습니다. 줄바꿈을 포함한 파일 크기는 매번 8,192,000바이트였습니다. 자체 모니터링은 껐습니다. 아래 표는 장애 없이 직접 전송한 두 회차의 보관 기록으로 계산했습니다. Elasticsearch는 계속 실행했고 프리셋 순서도 고정해 순서의 영향은 분리하지 못했습니다.

| [프리셋](https://www.elastic.co/docs/reference/fleet/es-output-settings) | 검색 완료 기준 EPS 1회 / 2회 | Agent 평균 CPU(%) | 관측 최대 RSS(MiB) |
| --- | --- | --- | --- |
| balanced | 4,270 / 6,956 | 11.2 / 16.5 | 467 / 470 |
| throughput | 11,626 / 11,616 | 29.0 / 26.4 | 524 / 525 |
| scale | 6,844 / 6,838 | 16.6 / 16.1 | 480 / 460 |
| latency | 5,734 / 4,285 | 25.2 / 21.1 | 451 / 457 |

- EPS는 16,000을 파일 공개부터 전량 검색을 처음 확인할 때까지 걸린 초로 나눈 값입니다. 두 회차의 차이는 `balanced`에서 2,686 EPS였습니다. refresh와 약 0.45초 간격의 조회가 짧은 배치의 결과에 영향을 줍니다. `latency`의 개별 이벤트 지연을 비교하려면 일정한 저속 입력으로 문서별 도착 시간을 재세요.
- CPU는 Agent 컨테이너의 CPU 사용 시간 증가량을 경과 시간으로 나눈 백분율입니다. 한 코어가 100%입니다. 건수를 조회한 뒤 CPU 카운터를 읽어 두 측정의 종료 시점은 조금 다릅니다. RSS는 매번 컨테이너 안 프로세스의 `VmRSS`를 합산한 뒤 가장 큰 값을 골랐습니다. 공유 페이지가 중복될 수 있고 조회 사이의 순간 피크는 빠집니다.
- `throughput`은 두 회차 모두 평균 CPU 사용률과 관측 최대 RSS가 가장 높았습니다. 같은 16,000건에 쓴 [컨테이너 CPU 시간](https://docs.kernel.org/admin-guide/cgroup-v2.html)은 `throughput`이 399.024 / 363.814 ms, `balanced`가 420.825 / 380.311 ms였습니다. 1회차 CPU 시간을 16,000으로 나누면 각각 건당 약 24.94 µs와 26.30 µs입니다. 프리셋을 바꾸면 여러 설정이 함께 바뀝니다. 두 회차로 장기 비용이나 개별 설정의 효과를 추정하기는 어렵습니다.

같은 크기와 건수의 합성 로그를 Logstash 9.5.5(시험용 JVM heap 512 MiB, 작업 스레드 2개)로 보냈습니다. 전량이 검색된 첫 관측 시각까지 메모리 큐는 6.59 / 3.70초, [persistent queue](https://www.elastic.co/docs/reference/logstash/persistent-queues)는 4.78 / 3.79초가 걸렸습니다. persistent queue에서 전량을 먼저 확인한 것은 첫 회차뿐입니다. 두 번째 회차에서는 어느 쪽이 먼저 검색 가능해졌는지 알 수 없습니다. 전량이 검색되기 시작한 시점은 메모리 큐에서 3.2600~3.7025초 사이, persistent queue에서 3.3213~3.7918초 사이입니다. 두 구간이 겹칩니다. 약 0.09초는 전량을 처음 확인한 두 조회 시각의 차이입니다.

큐 종류를 바꿀 때마다 새 JVM을 시작했고 작업 스레드 수와 체크포인트 설정은 고정했습니다. 이 비교로는 디스크 쓰기 비용, 코어당 처리량이나 매번 체크포인트를 남기는 비용을 따로 계산할 수 없습니다. 운영 크기와 같은 큐로 장시간 안정적으로 처리하는 속도를 따로 재세요.

[환경과 설정](https://github.com/Munsik/engineering-notes/tree/298c2df12ec24f16d9a7b8139bcf38ac887b3c1b/labs/field-validation) · [시계열 원본](https://github.com/Munsik/engineering-notes/tree/298c2df12ec24f16d9a7b8139bcf38ac887b3c1b/labs/field-validation/samples) · [계산 코드](https://github.com/Munsik/engineering-notes/blob/298c2df12ec24f16d9a7b8139bcf38ac887b3c1b/labs/field-validation/report.py)

직접 전송 8회와 Logstash 경유 4회에서 처음 16,000건을 모두 확인한 뒤 3초를 기다렸습니다. 이어서 refresh한 뒤 일련번호를 대조했습니다. 모두 고유 번호가 16,000개였고 누락과 중복은 없었습니다. 이후의 재시도와 업무 애플리케이션의 응답 지연은 확인하지 않았습니다.

[핵심 판단](#key-takeaway)

## 처리량을 직접 측정하는 절차

운영 대수를 정하기 전에는 장애 중 쌓이는 양과 복구 후 비울 수 있는 양을 함께 확인하세요.

1. 운영과 같은 사양의 Logstash 한 대를 준비합니다. pipeline, PQ 설정, JVM heap도 운영과 같게 둡니다.
2. 크기와 필드 분포를 재현한 합성 입력을 준비합니다. 평상시와 피크 구간을 나눠 원본 바이트와 건수를 기록하세요.
3. 운영과 비슷한 사양의 격리된 Elasticsearch로 보냅니다. 같은 입력을 테스트용 폐기 출력으로도 보내 차이가 크면 실제 출력의 응답 지연과 재시도를 조사하세요.
4. `pipeline.workers`, `pipeline.batch.size`를 하나씩 바꾸며 flow metrics(`input_throughput`, `worker_utilization`, `queue_backpressure`)와 CPU, heap을 기록합니다.
5. 입력을 단계적으로 늘려 큐가 계속 자라지 않고 목표 지연을 지키는 처리량을 찾으세요. worker가 출력 응답을 기다릴 때도 사용률은 높을 수 있습니다. 예상 대수로 시험 환경을 확장한 뒤 한 대를 제외하고 피크 입력을 다시 보내고, 복구 후 목표 시간 안에 적체가 해소되는지 확인하세요.

Agent는 대표 시험 서버에서 통합을 켜기 전후의 CPU, 메모리와 업무 응답 시간을 같은 부하로 며칠간 비교하세요.

## 판단 기준

<aside id="key-takeaway" aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">핵심 판단</p>

**평균 CPU 사용률이 올라도 이벤트 한 건당 CPU 시간은 줄 수 있습니다.**

프리셋을 되돌리기 전에 같은 건수를 처리하는 데 쓴 CPU 시간을 비교하세요. 합성 로그 16,000건을 처리한 두 회차 모두 `throughput`은 `balanced`보다 평균 CPU 사용률이 높고 총 CPU 시간은 짧았습니다. 첫 회차에는 각각 399.024 ms와 420.825 ms를 썼습니다. 업무 응답 시간은 측정하지 않았습니다. 같은 입력에서 업무 지연과 메모리 사용량도 확인하고, 둘 중 하나라도 한도를 넘으면 적용을 보류하세요.

전송이 멈췄을 때 큐에 쌓이는 초당 바이트에 감당할 중단 시간(초)을 곱해 디스크 용량을 산정하세요. 초당 건수가 같아도 큐에 기록되는 이벤트가 커지면 디스크가 더 빨리 찹니다. 중단 목표를 버티지 못한다면 용량을 다시 산정하세요.

</aside>

| 구성 요소 | 출발점 | 맞추는 방법 |
| --- | --- | --- |
| Agent | 공식 측정값을 참고해 `balanced` 또는 `scale`부터 시험 | 같은 입력에서 CPU 시간과 업무 지연 확인 |
| Logstash | JVM heap 4~8 GB, JVM이 인식한 프로세서 수만큼의 작업 스레드, 고가용성 구성은 최소 2대 | 대표 표본으로 장애 시 처리량 확인 |
| Logstash persistent queue | 중단 시간(초) × 초당 원본 바이트 × 직렬화 배수 | 실제 표본으로 배수 검증 |
| Fleet Server | 공식 최소 사양표와 이중화 구성 확인 | Agent 수에 맞춰 정책 변경 후 상태 확인 |

## 참고 문서

- [Install Elastic Agents: Resource requirements](https://www.elastic.co/docs/reference/fleet/install-elastic-agents#elastic-agent-installation-resource-requirements)
- [Elasticsearch output settings: Performance tuning](https://www.elastic.co/docs/reference/fleet/es-output-settings)
- [Logstash JVM settings](https://www.elastic.co/docs/reference/logstash/jvm-settings)
- [Tuning and profiling Logstash performance](https://www.elastic.co/docs/reference/logstash/tuning-logstash)
- [Persistent queues](https://www.elastic.co/docs/reference/logstash/persistent-queues)
- [Fleet Server scalability](https://www.elastic.co/docs/reference/fleet/fleet-server-scalability)
