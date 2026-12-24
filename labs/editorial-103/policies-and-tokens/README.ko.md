# 정책 적용 범위와 토큰 수 누락

[English](README.md)

이 폴더에서 Python 3.10 이상으로 확인한다. 입력은 모두 합성했다.

- [정책 범위](policy-plan.ko.md). `python3 -I -B policy-check.py` 출력을 policy-run1.jsonl과 policy-run2.jsonl에 대조한다. KQL 일치 여부를 입력으로 준 모의 계산 6조건의 회차 간 차이는 없다. Kibana 실행과 외부 전달은 시험하지 않았다.
- [토큰 수](plan.ko.md). `python3 -B tokens.py`로 tokens1.json과 tokens2.json을 검산한다. 별도 사본에서 두 결과 파일 없이 로컬 Elasticsearch 9.6.0 Docker 이미지와 `--capture`로 다시 실행한다. [실행 코드](../forecast-and-limits/trial.py)는 네트워크를 끈 새 Trial 노드 두 대를 CPU 1개, 힙 768 MiB로 차례로 띄운다. 두 번째 출력이 없을 때 완전한 쌍의 합 70000과 필드별 합 110000으로 두 번 모두 갈렸다. 누락된 값은 알 수 없다. 알림이나 과금은 실행하지 않았다.
- [별도 검산](sqlite-plan.ko.md). `python3 -I -B token_check.py` 출력을 token1.jsonl과 token2.jsonl에 대조한다. SQLite 모의 계산 7조건에 경계, 복원과 호출 전체 누락을 포함했다. 처음 두 번은 Python 3.12.16과 SQLite 3.55.0, 이후 두 번은 3.14.2와 3.50.4에서 실행했다. 첫 줄 버전 정보만 달랐다.
