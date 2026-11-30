# 건수 정합성 확인

[05. 건수 정합성](https://munsik.github.io/engineering-notes/ingest/05-count-reconciliation/)에 쓴 실험입니다. 보낸 건수와 저장된 건수를 맞춰 유실, 중복, 실패 문서를 셉니다.

## 파일

- `queries.esql`: 순번 구간 유실, 중복, failure store 건수를 세는 ES|QL 4개
- `fingerprint-agent.yml`, `fingerprint-logstash.conf`: 중복 제거용 fingerprint 설정

## 환경

ES|QL query 4개는 Elastic Cloud Hosted 9.5.5에서 실행해 확인했습니다. fingerprint 설정은 공식 문서 기준입니다.

## 실행

`../_sender/send.py`로 순번을 붙여 보낸 뒤 `queries.esql`의 query를 Discover나 Dev Tools에서 실행합니다. `labels.run` 값을 시험 이름으로 바꿉니다.
