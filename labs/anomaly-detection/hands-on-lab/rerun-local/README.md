# Web logs 실습을 독립 9.6.0 환경 두 곳에서 반복 (2026-12-27)

[이상 탐지 08. 실습](https://munsik.github.io/engineering-notes/ml/anomaly-detection/08-hands-on-lab/)의 Web logs 결과를 서로 독립인 새 환경 두 곳에서 한 번씩 다시 확인했습니다. 2026-12-18 재실험([`labs/replay/hands.py`](../../../replay/hands.py))은 한 클러스터에서 연달아 두 번 돌렸고 `filter_path`로 응답을 줄였습니다. 여기서는 응답을 줄이지 않고 모두 보존했습니다. 기대값과 철회 기준은 실행 전에 [PLAN.md](PLAN.md)에 적었습니다. 9.5.5 실습은 반복할 수 없으므로 샘플 데이터의 성질만 대조했습니다.

- 환경: 회차마다 새 Elasticsearch 9.6.0 + Kibana 9.6.0 컨테이너(로컬 이미지, `--pull never`, trial, 새 비밀번호, 볼륨 없음), [lab.sh](../../../detection/silencing/rerun-local/lab.sh). 비밀번호는 환경 변수로만 넘기고 파일에 쓰지 않았습니다.
- 입력: `POST kbn:/api/sample_data/logs`. 두 환경 모두 범위·고유값·필터 건수가 12-18 설치와 같았고 설치일 차이는 정확히 14일이었습니다. `_update_by_query`로 `@timestamp`를 14일 앞당겨 12-18과 같은 시각으로 맞췄습니다.
- 요청: [run.py](run.py)가 [`hands-on-lab.console`](../../hands-on-lab.console)과 `hands.py`의 요청을 그대로 씁니다. 샘플 작업 세 개는 Kibana ML module(`sample_data_weblogs`) 내부 경로로 만들었습니다.
- 결과: `results/run1/`, `results/run2/`(`requests.json`에 모든 요청과 전체 응답), `results/summary.json`([analyze.py](analyze.py)). `results/aborted-run1/`은 시각 이동 스크립트 오류로 멈춘 첫 시도입니다.

## 결과

| # | 확인 | run1 | run2 |
| --- | --- | --- | --- |
| 1 | 세 작업 모두 14,074건, 버킷 1,461개 | 일치 | 일치 |
| 2 | 통합 작업 레코드 118건, 상위 3개 | 118건. 1·2위 99.62449·98.80882 일치. **3위(탐지기 2, 2027-01-05 12:00)는 97.02662로 12-18의 97.24162와 다름** | run1과 같음 |
| | 4·5위(기대값 없음) | 94.70149, 91.92096 | 94.70149, 77.05267(12-18 1회차와 같음) |
| 3 | population 101건·99.62, low 5건·95.21 | 일치 | 일치 |
| 4 | 7일 예측: 통합 672, low 168, population 400 | 일치 | 일치 |
| 5 | `record_score` 80 이상(기대값 없음) | 5건 | 4건 |
| 6 | 스냅샷 1개. 복원 직전 118 → 직후 118 → 초기화 뒤 0 | 같음. `latest_record_time_stamp`는 마지막 로그(2027-02-04 21:45:26Z) | 같음 |
| 7 | Lab 2 그대로: 14,074건, `ok`. 추정 16mb | 일치 | 일치 |
| 8 | 2027-01-16 12:00 버킷: 탐지기 1 actual 88(그 IP의 고유 URL 수), 탐지기 0 404 actual 101(404 건수) | 일치. typical 1과 1.17 | 일치 |
| 9 | 기여도 상위 IP 99.62·404 98.81, 같은 버킷에 탐지기 2 없음, 그 시간 124건(시간당 중앙값 6건) | 일치. 404 101건 중 100건이 그 IP, 1건은 다른 IP | 일치 |
| 10 | module 작업 3개, `low_request_rate`만 `summary_count_field_name: doc_count`(처리 1,216건) | 일치 | 일치 |
| 11 | overall buckets `top_n` 1·2·3에서 50점 이상 구간 수 | 3, 2, 1 | 3, 2, 1 |
| 12 | 예측: `low_request_rate` 168, `url_scanning` 400 | 일치 | 일치 |
| 13 | 통합 작업 예측 672 = 탐지기 0 응답코드 3개 × 168 + 탐지기 2 168 | 일치 | 일치 |

해석 한계: 같은 입력과 같은 이미지에서도 4·5위 점수, 80점 이상 건수, `model_bytes`는 환경마다 달랐습니다. 3위 점수는 두 새 환경이 서로 같았지만 12-18 값과 달랐습니다. 원인은 이 실험으로 가리지 않았습니다. 9.5.5 값과 같은 숫자(88, 101, 3·2·1, 168, 400)는 같은 샘플을 9.6.0에서 분석한 결과이며 9.5.5 원본을 대신하지 않습니다.
