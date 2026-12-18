# Query language 비교

[01. Query language 고르기](https://munsik.github.io/engineering-notes/search/01-query-languages/)에 쓴 실험입니다. 같은 조건을 Query DSL(`bool`, `kql`, `query_string`), ES|QL(`WHERE`, `KQL()`, `QSTR()`), SQL로 쓰고 건수가 같은지, SQL translate와 EQL sequence를 확인합니다.

## 파일

- `run.py`: 실험 스크립트. 실험마다 docstring에 설명이 있음
- `results/result.json`은 언어별 결과 1세트입니다. 같은 7가지 표현의 ID를 대조한 두 회차는 `language1/2.json`에 있습니다. [9.6.0 원본](../../replay/results/)

## 환경

로컬 Elasticsearch 9.5.7 단일 노드(vCPU 1, heap 1GB), basic 라이선스, 보안 끔, `analysis-nori` 플러그인 설치. Python 3와 `requests`. 주소는 `ES` 환경변수로 바꿉니다. 자세한 조건은 상위 [README](../README.md#환경)에 있습니다.

## 실행

```bash
python3 run.py
```

`../query-dsl/run.py --load`를 먼저 실행합니다.
