# failure store 재처리

[9.6.0 후속 실험](../../replay/) · 비어 있는 스트림에서 300건 중 60건을 두 번씩 복구했습니다. 누적 실패 이력과 재처리 후 실패를 구분합니다.

[02. 파싱 위치](https://munsik.github.io/engineering-notes/ingest/02-where-to-parse/)에 쓴 실험입니다. failure store에 쌓인 mapping 실패와 pipeline 실패 문서를 원인을 고친 뒤 원래 data stream으로 재처리하고, 건수가 맞는지 확인합니다.

## 파일

- `remediate.console`: failure store rollover, 재처리 pipeline, `_reindex`, 건수 확인
- `run.py`: 같은 절차를 실행하고 건수를 기록
- `results/remediation.json`: 실행 결과

## 환경

로컬 Elasticsearch 9.5.5(trial 라이선스) 단일 노드.

## 실행

```bash
ES=http://localhost:9200 python3 run.py
```

또는 `remediate.console`을 Kibana Dev Tools에서 위에서부터 실행합니다.
