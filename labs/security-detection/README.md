# SIEM 탐지 설계 실습 / Security detection lab

[9.6.0 후속 실험](../replay/) · 브라우저 실습과 별개로 실제 KQL과 예약 룰의 경보 ID를 두 번 대조했습니다. The optional Stack replay checks scheduled rule alerts against both KQL result sets.

[한국어](https://munsik.github.io/engineering-notes/security-detection/01-what-to-detect/) · [English](https://munsik.github.io/engineering-notes/en/security-detection/01-what-to-detect/)

고객정보 반출 20건에 조건을 하나씩 바꿔 봅니다. 신규 데이터 수집이나 외부 API 호출은 없습니다. 실습 1은 권한·업로드·메일의 단일 시도를 분류하고 실습 2는 **전송에 의한 실제 피해**를 즉시 조사 대상으로 잡았는지 비교합니다. 차단 시도를 따로 탐지하려면 정답 기준도 바꿔야 합니다.

These are hand-authored synthetic cases. Exercise 1 routes individual attempts. Exercise 2 asks whether a rule flags realized data loss for immediate investigation. Neither exercise uses customer events or runs a SIEM. No credentials, dependencies or cluster are required for the replay.

## Reproduce / 재현

Run from this directory with Python 3.10+ and Node 24+. The scripts use only the standard libraries.

```sh
python3 check_detection.py
python3 check_detection.py --csv
python3 export.py
node test.mjs
git diff --exit-code -- expected.json ../../public/labs/security-detection/cases.mjs
```

- [check_detection.py](check_detection.py) defines the actors, grants, evidence, independent case labels and reference rules. The approval interval is half-open. Unavailable approvals remain unknown.
- [results.csv](results.csv) records every case. [summary.txt](summary.txt) gives TP, FP, FN, TN in that order. The final Yang et al. calculation refers to a separate published dataset.
- [export.py](export.py) generates the browser [inputs](../../public/labs/security-detection/cases.mjs) and [expected.json](expected.json). [test.mjs](test.mjs) compares all 32 combinations with the [browser logic](../../public/labs/security-detection/rules.mjs) and flips labels to verify they do not affect matches. The UI renders in the article language.
- In the PR check, [browser.cjs](browser.cjs) exercises the built Korean and English pages in Chrome at 1280 and 390 px. See [the workflow](../../.github/workflows/check.yml) for the base path and test dependency.

## 판정과 한계 / Interpretation

20개 시도 중 피해 10건, 승인된 전송 7건, 차단 3건입니다. 판단에 필요한 전송 로그가 없으면 추가 확인으로 보냅니다. 피해가 있었지만 즉시 조사 대상으로 분류되지 않았다면 이 표에서는 미탐입니다. E5와 E7의 관측값은 같지만 수신 계정 탈취 여부가 다릅니다. I4의 오탐 원인은 오래된 승인 데이터입니다. I5는 개인 계정 반출 금지 정책에 예외가 없어야 승인 조회 장애 중에도 즉시 조사할 수 있습니다.

The synthetic ledger has 10 losses, 7 approved deliveries and 3 blocked attempts. Review is a miss for a realized loss when the target is an immediate alert. The two policy filters are ORed, then each selected read, row or hop filter is required. Clearing both policies removes that predicate. Delivery remains mandatory. Missing, stale and unrelated reads differ. These counts cannot estimate prevalence, recall or workload in production. The same author created the rules and examples. The personal storage ban is a post-hoc comparison on the same set. The retry timeline in the article is a separate design example.

2026-12-18 · Python 3.14.2 / Node 25.8.1. Two independent executions of the same deterministic input produced identical CSV, summary, browser input and expected decisions. No Elasticsearch or Kibana execution, ingestion timing, delivery SLA or suppression behavior was measured.
