# 무중단 수집 구성

[9.6.0 후속 실험](../../replay/) · 아래 구성과 별개로 Filebeat → Logstash 2대 경로에서 한 대 중지를 반복했습니다. 고유 ID 누락과 추가 사본을 따로 계산합니다.

[03. 무중단 수집](https://munsik.github.io/engineering-notes/ingest/03-no-gap-ingest/)에 쓴 실험입니다. Logstash 한 대가 멈춰도 수집이 끊기지 않게 하는 구성 예시입니다. Logstash persistent queue, Beats 입력, HAProxy TCP 부하 분산, Agent의 Logstash output, Kafka를 소비하는 Agent용 unwrap pipeline, Logstash Kafka input을 담았습니다.

## 파일

- `logstash.yml`: persistent queue
- `beats-in.conf`: Beats 입력과 Elasticsearch output
- `haproxy.cfg`: TCP 부하 분산
- `agent-logstash-output.yml`: Fleet Logstash output(hosts 2개, `loadbalance: true`)
- `kafka-agent-unwrap.console`: Kafka 메시지를 풀고 `_id`를 옮기는 pipeline
- `logstash-kafka-in.conf`: Logstash Kafka input
- `fleet-output-change.js`: 출력과 integration을 바꿀 때 Agent가 파일을 다시 읽는지 확인(Kibana 콘솔에서 실행). 결과는 `results/fleet-output-change.csv`

## 환경

실행 상태는 파일마다 다릅니다. Fleet Logstash output은 `../compose/`에서 한 대 정지 시험까지 확인했습니다. `kafka-agent-unwrap.console`은 로컬 Elasticsearch 9.5.5에서 bulk create로 `_id` 이전과 409를 확인했습니다. persistent queue, HAProxy, Logstash Kafka input, `beats-in.conf`는 공식 문서 기준이고 실행하지 않았습니다. `fleet-output-change.js`는 Elastic Cloud Hosted 9.5.5에 Docker로 띄운 Elastic Agent 9.5.5 한 대로 실행했습니다(2026-12-04).

## 실행

설정 파일은 값(호스트, 인증서 경로, topic)을 환경에 맞게 바꿔 씁니다. `.console` 파일은 Kibana Dev Tools에 붙여 넣어 실행합니다.
