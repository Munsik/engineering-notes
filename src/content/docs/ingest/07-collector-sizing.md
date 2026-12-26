---
title: "Elastic Agent·Logstash·Fleet Server의 CPU와 메모리 산정"
description: "수집기마다 실제 이벤트 크기와 처리량을 재고 CPU와 메모리 사용량을 비교합니다. 디스크 버퍼는 감당할 중단 시간까지 반영해 산정합니다."
related:
  - ingest/01-choose-collector
  - data/04-shards-and-bulk
  - ingest/08-fleet-at-scale
sidebar:
  label: 07. 자원 산정
  order: 7
---

초당 이벤트 수는 그대로인데 큐 디스크가 예상보다 일찍 찹니다. 평소 변환에 쓸 CPU와 전송 중단 중 데이터를 버틸 저장 공간은 각각 어떤 표본으로 산정해야 할까요?

:::note[기준]
- 2026년 12월 20일 확인. 자체 구축 수집기와 Elastic Cloud Hosted(ECH)의 Fleet Server 기준입니다. 로컬 실험에서는 Agent와 Logstash 9.5.5, Elasticsearch 9.6.0을 사용했습니다. [자체 구축](https://www.elastic.co/subscriptions)과 [ECH](https://www.elastic.co/subscriptions/cloud) 구독표에는 Elastic Agent, Logstash, Fleet Server가 각각 Basic과 Standard부터 표시됩니다. 이 표는 ECH에서 별도 Logstash 서버를 운영해 준다는 뜻이 아닙니다.
- 공식 문서의 시험과 아래 로컬 파일 수집 실험은 하드웨어와 모니터링 조건이 다릅니다.

[수집기 표본과 설정](https://github.com/Munsik/engineering-notes/tree/298c2df12ec24f16d9a7b8139bcf38ac887b3c1b/labs/field-validation)
:::

[핵심 판단](#key-takeaway)

## Elastic Agent

공식 문서의 측정값입니다. AWS `m7i.large`(2 vCPU, 8GB 메모리)에서 로그 파일 하나를 최대한 빠르게 수집했고, self-monitoring을 포함했습니다([Install Elastic Agents: Resource requirements](https://www.elastic.co/docs/reference/fleet/install-elastic-agents#elastic-agent-installation-resource-requirements)).

| 자원 | throughput preset | scale preset |
| --- | --- | --- |
| CPU | 약 67% | 약 20% |
| RSS 메모리 | 약 280MB | 약 220MB |
| 쓰기 네트워크 처리량 | 약 3.5MB/s | 약 480KB/s |

- integration을 추가할수록 메모리 사용량이 늘어납니다(같은 문서).
- 디스크는 Linux 9.0 기준 1.5GB, Windows 705MB, macOS 775MB이고, 업그레이드하는 동안에는 새 binary를 받기 위해 두 배가 필요합니다(같은 문서).
- 파일이 쌓이는 속도와 활성화한 통합이 다르면 이 수치를 그대로 적용할 수 없습니다. 실제 입력률에서 CPU와 메모리를 다시 측정하세요.

<span id="output-performance-preset"></span>

### Elasticsearch 출력 프리셋

Elasticsearch output은 `preset`으로 관련 설정을 한 번에 바꿉니다. 기본은 `balanced`입니다([Elasticsearch output settings](https://www.elastic.co/docs/reference/fleet/es-output-settings)).

| 설정 | balanced | throughput | scale | latency |
| --- | --- | --- | --- | --- |
| `bulk_max_size` | 1600 | 1600 | 1600 | 50 |
| `worker` | 1 | 4 | 1 | 1 |
| `queue.mem.events` | 6400 | 25600 | 6400 | 4100 |
| `queue.mem.flush.min_events` | 1600 | 1600 | 1600 | 2050 |
| `queue.mem.flush.timeout` (s) | 10 | 5 | 20 | 1 |
| `idle_connection_timeout` (s) | 3 | 15 | 1 | 60 |

- 위 표는 9.6 환경을 준비할 때 참고하는 현재 프리셋입니다. 이전 구성표에서 `queue.mem.events`는 balanced와 scale이 3,200, throughput이 12,800입니다. 기존 정책을 그대로 쓴다면 적용된 출력 설정부터 확인하세요.
- 공식 문서의 대용량 파일 시험에서 balanced 대비 초당 처리 건수(EPS)는 throughput이 약 4배, scale은 비슷한 수준, latency는 약 20% 낮았습니다. 아래의 16,000건 실험은 다른 조건에서 얻은 결과입니다.
- `queue.mem.events`는 메모리 큐의 이벤트 수를 정합니다. 같은 건수라도 이벤트 크기에 따라 메모리 사용량이 달라집니다. [Fleet 관리형과 독립 실행형](https://www.elastic.co/docs/reference/fleet/beats-agent-comparison) 모두 사용자가 내부 디스크 큐를 설정할 수 없습니다. 원본 파일이 남아 있어 다시 읽을 수 있는지는 따로 확인하세요.

고르는 기준입니다.

| 호스트 | preset |
| --- | --- |
| 일반 업무 서버, 로그가 적음 | balanced 또는 scale |
| 수천에서 수만 대 | scale(연결과 메모리를 적게) |
| syslog, 대량 수신 전용 Agent | throughput |
| 탐지 지연이 중요한 소량 이벤트 | latency |

## Logstash

### JVM heap

일반적인 수집 환경에서 힙 크기를 정할 때 참고할 기준입니다([Logstash JVM settings](https://www.elastic.co/docs/reference/logstash/jvm-settings)).

- 일반적인 수집 환경에서는 힙 4~8GB를 출발점으로 삼습니다.
- heap이 너무 작으면 GC가 잦아져 CPU를 불필요하게 씁니다. heap을 두 배로 늘려 성능이 좋아지는지 보면 확인할 수 있습니다.
- 운영체제와 다른 프로세스 몫을 남기세요. 문서에서 제시한 물리 메모리의 50~75%는 환경에 맞춰 정할 상한의 범위입니다.
- `Xms`와 `Xmx`를 같은 값으로 둡니다.

영속 큐(PQ)를 쓸 때는 큐 파일을 메모리에 매핑하는 데 필요한 공간을 JVM 힙과 별도로 확보합니다.

<span id="pipeline-설정"></span>

### 파이프라인 설정

[Logstash 설정 문서](https://www.elastic.co/docs/reference/logstash/logstash-settings-file)에서 기본값을 확인했습니다. `pipeline.batch.metrics.sampling_mode`는 9.2부터 제공하는 기술 미리 보기 기능입니다. 기본값 `minimal`은 일부 배치만 표본으로 삼습니다. 이 글의 처리량과 CPU 시간은 외부 카운터에서 계산했고 이 기능의 오버헤드는 측정하지 않았습니다.

| 설정 | 기본값 | 조정 기준 |
| --- | --- | --- |
| `pipeline.workers` | JVM이 사용할 수 있는 프로세서 수 | filter, output이 CPU를 다 쓰지 않는데 이벤트가 밀리면 늘림. 출력이 I/O 대기가 많으면 core 수보다 많아도 됨 |
| `pipeline.batch.size` | 125 | 크기를 늘릴 때 처리량과 메모리, 대기 시간을 함께 측정 |
| inflight 이벤트 | `workers` x `batch.size` | heap 산정에 반영 |

[Tuning and profiling Logstash performance](https://www.elastic.co/docs/reference/logstash/tuning-logstash) 문서의 기준입니다. 같은 문서는 flow metrics를 조정 근거로 쓰라고 권합니다. `worker_utilization`이 계속 100 근처면 worker가 모두 filter와 output 처리에 묶여 있다는 뜻입니다.

<span id="persistent-queue-디스크"></span>

### 영속 큐(PQ)의 디스크 용량

[Logstash 영속 큐 문서](https://www.elastic.co/docs/reference/logstash/persistent-queues)는 직렬화로 늘어나는 크기를 반영하기 위해 1.10을 시작값으로 제시합니다. 아래 계산에서는 1KB를 1,000바이트로 두었습니다. 초당 1,000건을 12시간 받으면 원본은 43.2GB이고 1.10을 곱하면 47.52GB입니다. 운영 여유 공간은 따로 잡으세요.

```text
queue.max_bytes ≈ 초당 이벤트 수 × 이벤트당 원본 바이트 × 중단 시간(초) × 직렬화 배수
```

- 같은 문서의 평문 예시에서는 1,212바이트가 큐에서 1,416바이트가 됩니다. 배수는 약 1.17입니다. 실제 표본의 직렬화 전후 바이트를 비교해 배수를 정하고, 같은 디스크를 쓰는 모든 pipeline의 `queue.max_bytes` 합이 가용 용량보다 작은지 확인하세요.
- 디스크는 이중화합니다(온프레미스 RAID)([Deploying and scaling Logstash](https://www.elastic.co/docs/reference/logstash/deploying-scaling-logstash)).
- "버틸 시간"은 Elasticsearch 장애 대응 목표 시간으로 정합니다. 주말 동안 버텨야 하면 수십 시간이 됩니다.

### 대수

아래는 한 대가 중단돼도 피크 입력을 받을 수 있도록 여유를 둔 산정 예입니다. 예를 들어 피크가 초당 25,000건이고 같은 파이프라인을 한 대에서 초당 10,000건까지 안정적으로 처리한다고 가정하면 2.5를 올림한 세 대에 예비 한 대를 더합니다. 네 대는 이 가정에 따른 계산값입니다.

```text
필요 대수 = ceil(피크 EPS / 한 대가 안정적으로 처리하는 EPS) + 1
```

- "한 대가 안정적으로 처리하는 EPS"는 아래 절차로 운영 입력을 재현한 표본과 같은 pipeline으로 직접 측정합니다. 다른 환경의 숫자를 쓰지 않습니다.
- `+1`은 한 대를 업그레이드하거나 잃어도 나머지가 피크를 받기 위한 여유입니다. 고가용성이 필요할 때는 공식 문서도 최소 두 대를 권장합니다.
- PQ는 디스크 쓰기와 체크포인트 비용이 있으므로 실제 운영할 설정으로 측정합니다.

## Fleet Server

Elastic Cloud Hosted 기준 공식 규모별 권장 사양입니다([Fleet Server scalability](https://www.elastic.co/docs/reference/fleet/fleet-server-scalability)). 메모리는 여러 zone에 나눠 담은 합계입니다.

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

- 표는 설치, 업그레이드, 정책 변경, integration 추가와 삭제 뒤 Agent가 `Healthy`가 되는지를 기준으로 Elastic Cloud에서 정기적으로 시험한 값입니다(같은 문서). self-managed에서 같은 환경을 만들기 어려우면 여유를 두고 잡습니다.
- Fleet 인스턴스 하나에서 지원하는 에이전트 정책은 최대 1,000개입니다. 에이전트가 10,000대 이상이면 같은 문서에서 Elasticsearch의 `xpack.security.authc.api_key.cache.max_keys`를 최대 에이전트 수의 두 배로 설정하도록 권합니다. 직접 설정할 수 있는 환경에서 캐시 교체가 자주 일어나는지 확인하세요.
- 가용성을 위해 여러 대를 부하 분산기 뒤에 둡니다([03](../03-no-gap-ingest/#fleet-server)).

## syslog relay, Kafka

- 전달 서버에서는 필터와 전송 암호화를 켠 상태로 CPU를 재세요. 중단 시 쌓인 큐의 실제 바이트 증가량을 수신 건수로 나누면 디스크 산정에 쓸 건당 크기를 얻을 수 있습니다.
- Kafka는 보관할 시간 동안 실제로 기록된 압축 후 바이트와 파티션별 복제본 수로 대략적인 공간을 계산하세요. 가장 큰 파티션이 놓인 디스크의 여유와 장애 복구에 필요한 추가 공간도 따로 확인합니다.

<span id="프리셋을-바꾸면-같은-파일을-읽는-비용이-얼마나-달라질까"></span>

## 같은 파일을 읽을 때 프리셋별 자원 사용량

2026년 12월 18일 Rancher Desktop의 Linux VM(arm64, 2 vCPU, 5.79 GiB)에서 Agent 9.5.5와 Elasticsearch 9.6.0을 함께 실행했습니다. 매번 새 Agent로 512바이트짜리 16,000줄을 `filestream`으로 읽었습니다. 자체 모니터링은 껐습니다. 아래 표는 장애를 주입하지 않고 직접 전송한 두 회차의 기록을 다시 계산한 결과입니다. Elasticsearch는 계속 실행했고 프리셋 순서는 고정했습니다. 실행 순서의 영향은 분리하지 못했습니다.

| [프리셋](https://www.elastic.co/docs/reference/fleet/es-output-settings) | 검색 완료 기준 EPS 1회 / 2회 | Agent 평균 CPU(%) | 관측 최대 RSS(MiB) |
| --- | --- | --- | --- |
| balanced | 4,270 / 6,956 | 11.2 / 16.5 | 467 / 470 |
| throughput | 11,626 / 11,616 | 29.0 / 26.4 | 524 / 525 |
| scale | 6,844 / 6,838 | 16.6 / 16.1 | 480 / 460 |
| latency | 5,734 / 4,285 | 25.2 / 21.1 | 451 / 457 |

- EPS는 16,000을 파일 공개부터 전량 검색을 처음 확인할 때까지의 초로 나눴습니다. 두 번의 차이가 `balanced`에서 2,686 EPS였습니다. 검색 갱신과 약 0.45초 간격의 조회까지 포함해 짧은 배치일수록 오차가 큽니다. `latency`의 개별 이벤트 지연을 비교하려면 일정한 저속 입력으로 문서별 도착 시간을 재세요.
- CPU는 Agent 컨테이너의 CPU 사용 시간 증가량을 경과 시간으로 나눈 백분율입니다. 한 코어가 100%입니다. 건수를 조회한 뒤 CPU 카운터를 읽어 두 측정의 종료 시점은 조금 다릅니다. RSS는 매번 컨테이너 안 프로세스의 `VmRSS`를 합산한 뒤 가장 큰 값을 골랐습니다. 공유 페이지가 중복될 수 있고 조회 사이의 순간 피크는 빠집니다.
- `throughput`은 두 회차 모두 평균 CPU 사용률과 관측 최대 RSS가 가장 높았습니다. 하지만 같은 16,000건에 쓴 [컨테이너 CPU 시간](https://docs.kernel.org/admin-guide/cgroup-v2.html) 증가량은 `throughput`이 399.024 / 363.814ms, `balanced`가 420.825 / 380.311ms였습니다. 처리 시간이 짧아지면 같은 일을 하는 동안 평균 사용률이 더 높아질 수 있습니다. 업무 서버의 순간적인 부하가 문제라면 같은 시간대의 업무 응답 지연을, 처리 비용이 문제라면 같은 건수에 쓴 CPU 시간을 비교하세요. 이 두 회차로 장기 비용을 추정할 수는 없습니다.

같은 파일을 Logstash 9.5.5(실험용 힙 512 MiB, 작업 스레드 2개)에 보내면 메모리 큐는 **6.59 / 3.70초**, [영속 큐](https://www.elastic.co/docs/reference/logstash/persistent-queues)는 **4.78 / 3.79초**가 걸렸습니다. 영속 큐에서 전량을 확인한 시각은 첫 회에 더 일렀고 두 번째에는 0.09초 늦었습니다. 두 번째 차이는 조회 간격보다 작습니다. 각 큐의 첫 실행에는 새 JVM의 영향도 들어가므로 이 결과로 디스크 쓰기 비용을 단정할 수 없습니다. 이 시험에서는 작업 스레드 수와 체크포인트 설정을 바꾸지 않았으므로 코어당 처리량이나 쓰기마다 체크포인트를 남기는 비용은 알 수 없습니다. 운영 크기와 같은 큐를 채우며 장시간 안정적으로 처리하는 속도를 따로 재세요.

[환경과 설정](https://github.com/Munsik/engineering-notes/tree/298c2df12ec24f16d9a7b8139bcf38ac887b3c1b/labs/field-validation) · [시계열 원본](https://github.com/Munsik/engineering-notes/tree/298c2df12ec24f16d9a7b8139bcf38ac887b3c1b/labs/field-validation/samples) · [계산 코드](https://github.com/Munsik/engineering-notes/blob/298c2df12ec24f16d9a7b8139bcf38ac887b3c1b/labs/field-validation/report.py)

## 처리량을 직접 측정하는 절차

아래 순서는 제가 쓰는 방법입니다.

1. 운영과 같은 사양의 Logstash 1대를 준비합니다. pipeline, PQ 설정, JVM heap도 운영과 같게 둡니다.
2. 크기와 필드 분포를 재현한 합성 입력을 준비합니다. 평상시와 피크 구간을 나눠 원본 바이트와 건수를 기록하세요.
3. 운영과 비슷한 사양의 격리된 Elasticsearch로 보냅니다. 같은 입력을 테스트용 폐기 출력으로도 보내 차이가 크면 실제 출력의 응답 지연과 재시도를 조사하세요.
4. `pipeline.workers`, `pipeline.batch.size`를 하나씩 바꾸며 flow metrics(`input_throughput`, `worker_utilization`, `queue_backpressure`)와 CPU, heap을 기록합니다.
5. 입력을 단계적으로 늘려 큐가 계속 자라지 않고 목표 지연을 지키는 처리량을 찾으세요. worker가 출력 응답을 기다릴 때도 사용률은 높을 수 있습니다. 예상 대수로 시험 환경을 확장한 뒤 한 대를 제외하고 피크 입력을 다시 보내고, 복구 후 목표 시간 안에 적체가 해소되는지 확인하세요.

Agent는 대표 시험 서버에서 integration을 켜기 전후의 CPU, 메모리와 업무 응답 시간을 같은 부하로 며칠간 비교하세요.

## 판단 기준

<aside id="key-takeaway" aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">핵심 판단</p>

**수집 비용을 비교할 때는 같은 건수를 처리하는 데 쓴 CPU 시간을 재세요.**

평균 CPU 사용률이 높아도 같은 건수를 더 빨리 처리하면 총 CPU 시간은 줄 수 있습니다. 16,000건을 처리한 두 회차 모두 `throughput`이 `balanced`보다 CPU 시간을 적게 썼습니다. 같은 건수에 쓴 CPU 시간과 업무 지연을 비교하고, 중단에 대비한 디스크 용량은 큐에 실제 쌓인 바이트로 계산하세요.

</aside>

| 구성 요소 | 출발점 | 맞추는 방법 |
| --- | --- | --- |
| Agent | 공식 측정값을 참고해 balanced 또는 scale부터 시험 | 시험 서버에서 같은 부하로 전후 비교 |
| Logstash | 힙 4~8GB, JVM이 인식한 프로세서 수만큼의 작업 스레드, 고가용성 구성은 최소 2대 | 대표 표본으로 장애 시 처리량 확인 |
| Logstash 영속 큐 | 중단 시간(초) × 초당 원본 바이트 × 직렬화 배수 | 실제 표본으로 배수 검증 |
| Fleet Server | 공식 권장 사양표를 참고해 이중화 검토 | Agent 수 증가에 맞춰 |

## 참고 문서

- [Install Elastic Agents: Resource requirements](https://www.elastic.co/docs/reference/fleet/install-elastic-agents#elastic-agent-installation-resource-requirements)
- [Elasticsearch output settings: Performance tuning](https://www.elastic.co/docs/reference/fleet/es-output-settings)
- [Logstash JVM settings](https://www.elastic.co/docs/reference/logstash/jvm-settings)
- [Tuning and profiling Logstash performance](https://www.elastic.co/docs/reference/logstash/tuning-logstash)
- [Persistent queues](https://www.elastic.co/docs/reference/logstash/persistent-queues)
- [Fleet Server scalability](https://www.elastic.co/docs/reference/fleet/fleet-server-scalability)
