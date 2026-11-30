# Query DSL 실측

[02. Query DSL](https://munsik.github.io/engineering-notes/search/02-query-dsl/)에 쓴 실험입니다. `must`와 `filter`의 query cache, `now`와 `now/m`의 cache 적중, `track_total_hits`, `minimum_should_match` 기본값, 숫자 ID를 `long`과 `keyword`로 둘 때, dynamic 기본과 명시 mapping, logs data stream을 비교합니다. 다른 검색 실험이 이 폴더의 `--load`로 만든 `lab-logs`를 씁니다.

## 파일

- `run.py`: 실험 스크립트. 실험마다 docstring에 설명이 있음
- `results/`: 실험별 결과 JSON. 시간 측정은 두 번 반복했고(`_round1`, `_round2`) 본문에는 중앙값을 적음

## 환경

로컬 Elasticsearch 9.5.7 단일 노드(vCPU 1, heap 1GB), basic 라이선스, 보안 끔, `analysis-nori` 플러그인 설치. Python 3와 `requests`. 주소는 `ES` 환경변수로 바꿉니다. 자세한 조건은 상위 [README](../README.md#환경)에 있습니다.

## 실행

```bash
python3 run.py --load        # lab-logs 100만 건(최근 약 3시간 시각)
python3 run.py --exp A       # ... H
```

실험 B는 시각이 실행 시점 기준이라 `--load` 후 3시간 안에 돌립니다.
