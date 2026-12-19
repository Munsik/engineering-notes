# 검색 04·05 · Nori and synonyms

2026-12-20 KST · Elastic Cloud Hosted 9.6.0 · Kibana Console · No index writes.

```sh
python3 -B labs/editorial-103/nori/verify.py
python3 -B labs/editorial-103/nori/verify.py console
```

첫 명령은 저장한 값과 원고를 대조한다. 두 번째는 Console 요청을 출력한다. 버전과 네 모드를 먼저 실행하고, 나머지 일곱 요청을 실행한다. [상품 생성기](../../search/catalog.py)의 카테고리 순서에 ‘폰’과 ‘휴대폰’을 덧붙였다. `standard`는 기본 분석기, 나머지는 실험 C와 같은 필터 순서다. 모드 순서를 바꾼 뒤 응답 토큰 배열을 모드별로 대조했다. 마지막 세 요청은 별도로 ‘휴대폰케이스’의 위치를 한 번씩 확인한다. 분석과 검색을 구분하기 위해 [실험 C](../../search/korean-analysis/results/exp_c.json)와 [실험 G](../../search/korean-analysis/results/exp_g.json)의 문서 수는 그대로 분리했다.

[ech.json](ech.json) is a compact transcription, not a raw response archive. The two four-request passes on the same deployment produced equal token arrays after reversing the second response order. Only the first copy is stored, with tokens joined by spaces. The last three calls measured positions once per mode. The offline checker cannot independently repeat the live equality check. It also checks the old 9.5.7 tables and [9.6.0 synonym timings](../../replay/results/syn1.json) from both saved runs. No 100,000-document search was run on ECH in this check. Nori requires the analysis-nori plugin.
