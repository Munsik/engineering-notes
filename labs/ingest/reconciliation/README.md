# 건수 정합성 확인

[05. 건수 정합성](https://munsik.github.io/engineering-notes/ingest/05-count-reconciliation/)에 쓴 실험입니다. 보낸 건수와 저장된 건수를 맞춰 유실, 중복, 실패 문서를 셉니다.

## 파일

- `queries.esql`: 순번 구간 유실, 중복, failure store 건수를 세는 ES|QL 4개
- `fingerprint-agent.yml`, `fingerprint-logstash.conf`: 중복 제거용 fingerprint 설정

## 환경

ES|QL query 4개는 Elastic Cloud Hosted 9.5.5에서 실행해 확인했습니다. fingerprint 설정은 공식 문서 기준입니다.

## 실행

`../_sender/send.py`로 순번을 붙여 보낸 뒤 `queries.esql`의 query를 Discover나 Dev Tools에서 실행합니다. `labels.run` 값을 시험 이름으로 바꿉니다.

2026-12-18에 송신 범위로 세는 6번 식을 추가했습니다. 1번과 5번은 관측한 최소·최대 사이의 빈자리만 보며, 5번은 중복이 있으면 누락을 적게 셉니다. [양끝 누락과 중복을 섞은 2회 측정](../../repeat-96/ech-sequence.json)과 [재현 절차](../../repeat-96/)를 참고하세요.
