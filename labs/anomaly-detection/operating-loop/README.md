# 운영 루프 실험

[9.6.0 후속 실험](../../replay/) · 과거 1건 결과와 별개로 LOOKUP JOIN을 두 번 실행했습니다. 완료율은 전체, 정탐 비율은 완료 건수를 분모로 합니다. unknown과 누락은 미완료입니다.

[10. 운영 루프](https://munsik.github.io/engineering-notes/ml/anomaly-detection/10-operating-loop/)에 쓴 실험입니다. host 50대의 synthetic metric으로 custom rule과 filter list가 언제 반영되는지 확인하고, triage와 효과 지표를 ES|QL로 계산하고, 판정을 index에 남기는 workflow를 돌립니다.

## 파일

- `gen_metrics.py`: host 50대, 14일, 5분 간격 metric 생성기. h07은 계획된 야간 배치, h12는 진짜 장애
- `operating-loop.console`: rule 반영 시점 실험, triage와 효과 지표 ES|QL
- `verdict-workflow.yaml`: 판정을 `lab-ad-verdicts`에 남기는 workflow
- `results/ech-9.5.5.json`: 실측 결과와 환경

## 환경

Elastic Cloud Hosted 9.5.5, ML node 32GB 1대.

## 실행

```bash
ES=https://... ES_API_KEY=... python3 gen_metrics.py
```

그다음 `operating-loop.console`을 Kibana Dev Tools에서 위에서부터 실행합니다. 시각은 실행 시점 기준이라 날짜는 본문과 다르게 나옵니다.
