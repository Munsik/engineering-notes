# Query DSL 실측

[02. Query DSL](https://munsik.github.io/engineering-notes/search/02-query-dsl/)에 쓴 실험입니다. `must`와 `filter`의 query cache, `now`와 `now/m`의 cache 적중, `track_total_hits`, `minimum_should_match` 기본값, 숫자 ID를 `long`과 `keyword`로 둘 때, dynamic 기본과 명시 mapping, logs data stream을 비교합니다. 다른 검색 실험이 이 폴더의 `--load`로 만든 `lab-logs`를 씁니다.

## 파일

- `run.py`: 실험 스크립트. 실험마다 docstring에 설명이 있음
- `results/`: 실험별 결과 JSON. 키에 `_round1`, `_round2`가 있으면 회차별 중앙값을 비교한다. F의 구 검색은 반환 10건 조건으로 20회, 건수만 구하는 조건으로 10회 실행한 각 한 묶음이다

## 환경

로컬 Elasticsearch 9.5.7 단일 노드(vCPU 1, heap 1GB), basic 라이선스, 보안 끔, `analysis-nori` 플러그인 설치. Python 3와 `requests`. 주소는 `ES` 환경변수로 바꿉니다. 자세한 조건은 상위 [README](../README.md#환경)에 있습니다.

## 실행

```bash
python3 run.py --load        # lab-logs 100만 건(최근 약 3시간 시각)
python3 run.py --exp A       # ... H
```

실험 B는 시각이 실행 시점 기준이라 `--load` 후 3시간 안에 돌립니다.

## 원본 재검산

`python3 verify_saved.py`는 클러스터에 접속하지 않고 A·C·D·E·F와 ECH I의 저장값을 대조합니다. E는 회차별로 필터 조회 300건을 실행하고 앞의 101개 ID에 별도 `term` 요청으로 프로파일을 수집합니다. 프로파일 중앙값을 일반 조회 300건의 응답 시간으로 해석할 수 없습니다.

`cache_count`는 문서 ID 집합을 캐시에 추가한 누적 횟수입니다. `cache_size`는 현재 남은 집합 수입니다. [9.5.5](https://github.com/elastic/elasticsearch/blob/v9.5.5/server/src/main/java/org/elasticsearch/index/cache/query/QueryCacheStats.java#L94-L112)와 [9.6.0](https://github.com/elastic/elasticsearch/blob/v9.6.0/server/src/main/java/org/elasticsearch/index/cache/query/QueryCacheStats.java#L94-L112)에서 두 필드의 의미를 대조했습니다. A의 통계에는 캐시 항목별 이름이 없습니다. ECH I의 요청 조합은 로컬 A와 문서 수와 버전이 다릅니다.
