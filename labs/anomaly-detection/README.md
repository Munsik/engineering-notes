# Anomaly Detection Labs

[9.6.0 후속 실험](../replay/) · 06의 예약 룰, 07의 12개 축소 시나리오, 08의 Web logs와 10의 혼합 판정 집계를 두 번씩 실행했습니다.

[Anomaly Detection in Production](https://munsik.github.io/engineering-notes/ml/anomaly-detection/) 컬렉션의 실습 자료입니다.

| 경로 | 내용 | 설명 페이지 |
| --- | --- | --- |
| [`hands-on-lab.console`](hands-on-lab.console) | Kibana Dev Tools Console에 붙여 넣어 Lab 순서대로 실행하는 요청 모음 | [08. 실습](https://munsik.github.io/engineering-notes/ml/anomaly-detection/08-hands-on-lab/) |
| [`manufacturing/`](manufacturing/) | 공장 생산망 use case의 Workflow YAML | [09. Use case: 공장 생산망 AIOps](https://munsik.github.io/engineering-notes/ml/anomaly-detection/09-manufacturing-aiops/) |
| [`operating-loop/`](operating-loop/) | host 50대 synthetic metric 생성기(`gen_metrics.py`), custom rule과 filter list 반영 시점 실험, triage와 효과 지표 ES\|QL(`operating-loop.console`), 판정을 index에 남기는 workflow(`verdict-workflow.yaml`), 실측 결과(`results/`) | [10. 운영 루프](https://munsik.github.io/engineering-notes/ml/anomaly-detection/10-operating-loop/) |
| [`many-jobs/`](many-jobs/) | job을 수백 개 만들어 여는 실험, job 50개와 partition job 1개 메모리 비교, upgrade mode 시간 측정(`many_jobs.py`), 실측 결과(`results/`) | [11. job이 많을 때](https://munsik.github.io/engineering-notes/ml/anomaly-detection/11-many-jobs/) |
| [`alert-ingested/`](alert-ingested/) | anomaly detection rule이 지난 실행 뒤에 쓰인 결과만 평가하는지, Alert delay가 check interval에 따라 어떻게 동작하는지 보는 실험. 데이터와 job, spike 생성기(`gen_ad.py`), rule(`03-rules.console`), 결과 조회(`05-results.console`), 정리(`06-cleanup.console`), 실측 결과(`results/`) | [06. 운영 체크리스트](https://munsik.github.io/engineering-notes/ml/anomaly-detection/06-operations/) |

08 실습은 Kibana 샘플 Web logs(`kibana_sample_data_logs`)만 씁니다.
본문의 결과 수치와 Kibana 화면은 Elastic Cloud Hosted 9.5.5에서 실습을 그대로 돌려서 얻은 실측값입니다. 샘플 데이터는 추가한 날짜를 기준으로 시각이 정해지기 때문에, 직접 돌리면 날짜와 일부 수치가 다르게 나옵니다.

`hands-on-lab.console`은 08 페이지의 코드 블록을 순서대로 모은 것입니다. 페이지와 다르면 페이지가 기준입니다.

10, 11의 실측은 Elastic Cloud Hosted 9.5.5(ML node 32GB 1대)에서 했습니다. 스크립트와 같은 절차를 Kibana console proxy로 실행했고, 결과는 각 폴더의 `results/ech-9.5.5.json`에 환경과 함께 적었습니다. `gen_metrics.py`는 실행 시점을 기준으로 시각을 만들기 때문에 날짜는 다르게 나옵니다.

`alert-ingested/`의 실측은 Elastic Cloud Hosted 9.6.0에서 했습니다. `python3 gen_ad.py`로 만든 `01`, `02`를 실행하고, `03`으로 rule을 만든 뒤 `04-spikes.console`을 넣습니다. spike가 들어간 bucket의 결과가 쓰이는 시각(spike 시각 + bucket span + query delay 정도)부터 `05`로 결과를 봅니다.

2026-12-18에 추가한 01~05와 11의 ECH·로컬 9.6.0 반복 비교는 [별도 재현 절차와 원본](../repeat-96/)을 사용합니다. 기존 600개 할당 실험은 포함하지 않습니다.
