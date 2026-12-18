# Synonyms API와 Nori 실측

[05. Synonyms API](https://munsik.github.io/engineering-notes/search/05-synonyms/)에 쓴 실험입니다. `decompound_mode`별 synonym 적용, 재색인 없는 반영, `lenient: false`에서 RED, `lenient: true`에서 조용한 누락, 검증 index 절차, 여러 set과 `refresh=false`, index-time 거부, rule 추가 직후 request cache를 확인합니다.

## 파일

- `run.py`: 실험 스크립트. 실험마다 docstring에 설명이 있음
- `results/exp_a.json`부터 `exp_h.json`까지는 실험별 단일 기록입니다. F의 기존 일괄 시간은 reload를 제외합니다. 같은 초기 조건으로 비교한 PUT과 reload 시간은 `syn1/2.json`에 있습니다. [9.6.0 원본](../../replay/results/)

## 환경

로컬 Elasticsearch 9.5.7 단일 노드(vCPU 1, heap 1GB), basic 라이선스, 보안 끔, `analysis-nori` 플러그인 설치. Python 3와 `requests`. 주소는 `ES` 환경변수로 바꿉니다. 자세한 조건은 상위 [README](../README.md#환경)에 있습니다.

## 실행

```bash
python3 run.py --exp A       # ... H
```

`analysis-nori` 플러그인이 필요합니다. 실험 H는 Elastic Cloud Hosted 9.5.5에서 Kibana console proxy로 실행했습니다.
