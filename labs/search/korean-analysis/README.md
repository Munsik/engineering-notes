# 한국어 분석기(Nori) 실측

[04. 한국어 분석기](https://munsik.github.io/engineering-notes/search/04-korean-analysis/)에 쓴 실험입니다. standard와 Nori 분석, 기본 stoptags의 `XPN`, `decompound_mode`별 크기와 검색 결과, 사용자 사전 변경과 `_update_by_query`, `nori_number`, 색인과 검색 mode 조합, 복합명사 검색을 좁히는 `operator`를 확인합니다.

## 파일

- `run.py`: 실험 스크립트. 실험마다 docstring에 설명이 있음
- `results/exp_a.json`부터 `exp_h.json`까지는 실험별 단일 기록입니다. A·B·C·H의 두 회차는 `nori1/2.json`에 있습니다. [9.6.0 원본](../../replay/results/)

## 환경

로컬 Elasticsearch 9.5.7 단일 노드(vCPU 1, heap 1GB), basic 라이선스, 보안 끔, `analysis-nori` 플러그인 설치. Python 3와 `requests`. 주소는 `ES` 환경변수로 바꿉니다. 자세한 조건은 상위 [README](../README.md#환경)에 있습니다.

## 실행

```bash
python3 run.py --exp A       # ... H. G는 C의 index를 씀
```

`analysis-nori` 플러그인이 필요합니다. 실험 H는 Elastic Cloud Hosted 9.5.5에서 Kibana console proxy로 실행했습니다.
