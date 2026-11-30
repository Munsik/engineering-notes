# job이 많을 때 실험

[11. job이 많을 때](https://munsik.github.io/engineering-notes/ml/anomaly-detection/11-many-jobs/)에 쓴 실험입니다. job을 수백 개 만들어 동시에 열 때 걸리는 시간과 ML node 메모리, host별 job 50개와 partition job 1개의 모델 메모리, upgrade mode를 켜고 끄는 시간을 잽니다.

## 파일

- `many_jobs.py`: 실험 `alloc`, `split`, `upgrade`, `cleanup`
- `results/ech-9.5.5.json`: 실측 결과와 환경

## 환경

Elastic Cloud Hosted 9.5.5, ML node 32GB 1대. 본문 수치는 같은 절차를 Kibana console proxy로 실행해 얻었습니다.

## 실행

```bash
ES=https://... ES_API_KEY=... python3 many_jobs.py alloc --count 500
python3 many_jobs.py split     # ../operating-loop/gen_metrics.py 데이터 필요
python3 many_jobs.py upgrade
python3 many_jobs.py cleanup
```

기존 job과 섞이지 않도록 `lab-many-`, `lab-split-` 접두사와 group을 씁니다.
