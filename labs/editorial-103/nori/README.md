# 검색 04·05 · Nori and synonyms

2026-12-20 KST · Elastic Cloud Hosted 9.6.0 · Kibana Console · No index writes.

```sh
python3 -B labs/editorial-103/nori/verify.py
python3 -B labs/editorial-103/nori/verify.py console
```

첫 명령은 응답과 원고를 대조한다. 두 번째는 실험 순서대로 Kibana Console 요청을 출력한다. 요청 1~5, 6~12, 13~15를 세 묶음으로 실행했다. [상품 생성기](../../search/catalog.py)의 카테고리 순서에 ‘폰’과 ‘휴대폰’을 덧붙였다. `standard`는 기본 분석기, 나머지는 실험 C와 같은 필터 순서다. 분석기 순서를 뒤집자 두 번의 토큰 배열과 ‘휴대폰케이스’ 위치 값 모두 차이가 없었다.

[응답 15건](responses.ndjson)은 Console의 요청 헤더와 들여쓰기를 제외한 JSON을 한 줄씩 옮긴 것이다. [대조값](ech.json)은 Console에서 직접 읽은 응답을 같은 형식으로 직렬화해 구했다. 문자 수와 32비트 체크섬은 전사 오류를 찾는 용도다. 위·변조를 증명하지 않는다. [실험 C](../../search/korean-analysis/results/exp_c.json)와 [실험 G](../../search/korean-analysis/results/exp_g.json)의 문서 수를 이번 시험에서 다시 측정하지 않았다.

The first command checks offline results. The second prints the exact requests for Kibana Console. Execute requests 1–5, 6–12 and 13–15 as three batches. They require analysis-nori. Line 1 records the version. Lines 2–9 compare four analyzers on 14 category names and two queries. Lines 10–15 record token positions for 휴대폰케이스. Both comparisons repeat in reverse order on the same deployment. Both passes matched. These are compact, transcribed JSON bodies, checked against lengths and rolling checksums taken from the parsed Console output. They do not reproduce the historical document counts. The verifier separately checks the old 9.5.7 tables and two [9.6.0 synonym timing runs](../../replay/results/syn1.json).
