# 저장 용량 비교 실측

[03. 로그 저장 용량은 무엇과 비교해 몇 % 줄어드는가](https://munsik.github.io/engineering-notes/data/03-storage-footprint/)의 수치를 만든 실험 자료입니다.
본문은 9.6.0 결과를 쓰고, 9.5.5 결과는 비교용으로 남겨 두었습니다.

| 경로 | 내용 |
| --- | --- |
| [`run.py`](run.py) | 5개 설정 x 4개 데이터셋 적재, 크기, `_disk_usage`, 조회 지연 측정 |
| [`summarize.py`](summarize.py) | `raw_run1.jsonl`, `raw_run2.jsonl`에서 `summary.csv`, `disk_usage_run2.csv`를 만듦 |
| [`fidelity.py`](fidelity.py) | 같은 문서를 4개 설정에 넣고 돌아오는 `_source` 비교 |
| [`results/9.6.0/`](results/9.6.0/) | 9.6.0 결과. 본문 표의 출처 |
| [`results/9.5.5/`](results/9.5.5/) | 9.5.5 결과. 본문의 9.5.5 비교 표 출처. `logsdb_hicard_ech-9.5.5.json`은 Elastic Cloud Hosted 9.5.5에서 잰 logsdb 집계 지연 |
| [`columnar-96.console`](columnar-96.console) | 9.6 columnar index(tech preview)의 기본 `index_options`와 `norms`, 잘못된 값 처리, 큰 keyword 값, position 없는 `match_phrase`, `index: false` text 검색. ECH 9.6.0 Kibana Dev Tools에서 2026-12-14에 그대로 실행했고 결과는 주석과 같음 |

버전 디렉터리마다 같은 파일이 있습니다.

| 파일 | 내용 |
| --- | --- |
| `raw_run1.jsonl`, `raw_run2.jsonl` | 조합별 원본 결과. `disk_usage`에 구조별 합계와 큰 필드 8개 |
| `summary.csv` | 본문 크기 표. 칸마다 "1회차 / 2회차" |
| `disk_usage_run2.csv` | 본문 `_disk_usage` 표 |
| `fidelity.json` | `_source` 비교 결과 |

## 실행 환경

| 항목 | 9.6.0 | 9.5.5 |
| --- | --- | --- |
| Elasticsearch | 9.6.0 tarball(Lucene 10.5.2), 단일 노드, JVM heap 1GB | 9.5.5 tarball(Lucene 10.5.1), 단일 노드, JVM heap 1GB |
| 머신 | vCPU 4, RAM 15GB. 적재 클라이언트도 같은 머신 | vCPU 1, RAM 3GB. 적재 클라이언트도 같은 머신 |
| 라이선스 | trial. basic 라이선스 동작은 새 data 디렉터리로 다시 띄운 노드에서 확인 | trial. basic 라이선스 동작은 같은 노드에서 trial 시작 전에 확인 |
| index | index template으로 만든 data stream, primary 1개, replica 0개, `refresh_interval: 30s` | 같음 |
| 실행일 | 2026-12-14 | 2026-11-26 |

두 버전의 머신이 다르므로 적재 속도, CPU, 조회 지연은 버전끼리 비교하지 않습니다. 크기는 머신과 상관없이 비교할 수 있습니다.

## 실행

```bash
pip install requests
python3 run.py --es http://localhost:9200 --run 1 --out-dir results/9.6.0
python3 run.py --es http://localhost:9200 --run 2 --out-dir results/9.6.0
python3 summarize.py results/9.6.0
python3 fidelity.py http://localhost:9200 > results/9.6.0/fidelity.json
```

9.6.0 환경에서는 조합 하나에 30초에서 1분, 한 회차에 12분 안팎 걸렸습니다. 데이터셋 NDJSON은 `/tmp/sf-work`에 한 번 만들어 재사용합니다.

## 실행하면서 알게 된 것

- 1회차의 첫 조합들은 JVM warm-up 영향으로 적재 속도가 낮게 나왔습니다. 적재 속도와 CPU는 2회차 값으로 봅니다. 크기는 두 회차가 1% 안쪽으로 같았습니다.
- create index 요청이나 `data_stream`이 없는 index template으로 `index.mode: logsdb`를 주면 `host.name` 정렬이 붙지 않습니다. 9.5.5와 9.6.0이 같았습니다. 그래서 모든 조합을 `data_stream: {}`가 있는 index template으로 만든 data stream으로 했습니다.
- basic 라이선스에서 `index.mapping.source.mode: synthetic`은 HTTP 200으로 받아들여지지만 실제 값은 STORED였습니다. 9.5.5와 9.6.0이 같았습니다.
- 9.6.0에서 새 data 디렉터리로 노드를 처음 띄운 직후, basic 라이선스가 적용되기 전(로그 기준 1초 안쪽)에 만든 index는 basic에서도 synthetic `_source`가 됐습니다. 라이선스 적용 뒤에 만든 index는 STORED였습니다. basic 동작을 확인할 때는 `GET _license`로 basic이 적용된 것을 본 뒤에 index를 만듭니다.
