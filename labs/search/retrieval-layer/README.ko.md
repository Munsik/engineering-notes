# RAG 검색 계층 실험

[English](README.md)

[9.6.0 후속 실험](../../replay/) · 로컬 모델 두 종의 36문항 순위 원본을 두 번씩 저장했습니다. 기존 EIS 결과와 별개입니다.

[06. RAG 검색 계층 구성](https://munsik.github.io/engineering-notes/search/06-retrieval-layer/)에 쓴 실험입니다. 가상의 사내 IT 운영 매뉴얼 18개 문서(65개 절)와 질의 36개로 chunking 6종, Jina 모델과 차원, lexical, semantic, rrf, linear, reranker를 비교합니다.

## 파일

- `corpus.py`: 문서와 질의 생성기(`--json`으로 `corpus.json` 출력)
- `corpus.json`: 생성한 문서 묶음
- `run_in_kibana.js`: 실험 A, C, D, E
- `results/ech-9.5.5.json`: 실측 결과와 환경

## 환경

Elastic Cloud Hosted 9.5.5(`analysis-nori` 설치), EIS의 Jina 모델.

## 실행

```bash
python3 corpus.py --json
```

콘솔에 `run_in_kibana.js`를 붙여 넣고 `RL.CORPUS`에 `corpus.json` 내용을 넣은 뒤 `RL.expA()`, `RL.expC()`, `RL.expD()`, `RL.expE()` 순서로 실행합니다.

## 보관된 시간과 새 계산식

[기존 코드](https://github.com/Munsik/engineering-notes/blob/96f74870e018d9a5658c70aa3fb4a738cc7e42ce/labs/search/retrieval-layer/run_in_kibana.js#L136-L140)는 36개를 정렬해 19번째 값을 저장했습니다. 과거 JSON의 `took_median_ms`와 `wall_median_ms`는 각각 서버 시간과 브라우저 경과 시간의 19번째 값입니다. `words_median`도 짝수 개일 때 가운데 두 길이 중 긴 쪽입니다. 원본 표본이 없어 이전 실행의 중앙값을 다시 계산할 수 없습니다. 한 질의가 실패해 재시도하면 대기 시간도 브라우저 경과 시간에 포함됩니다.

현재 코드는 짝수 개면 가운데 두 값의 평균을 냅니다. 질의별 결과와 재시도 여부, 정렬한 chunk 길이를 보존합니다. 이 디렉터리에서 `node check-summary.mjs`를 실행하면 모의 입력 두 회로 계산식을 검증하고, 별도로 기존 EIS 요약의 시간 차이를 확인합니다. 0~35ms 표본에서 중앙값은 17.5ms이고 이전 방식은 18ms입니다. 새 EIS 호출은 없습니다.
