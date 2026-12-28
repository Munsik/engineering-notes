# 정수 백분율이 1만큼 바뀌려면 실제로 1%p가 필요할까

[English](README.md) · [제조 AIOps](../../../src/content/docs/ml/anomaly-detection/09-manufacturing-aiops.md) · [1회](run1.json) · [2회](run2.json)

같은 사용률을 `double`과 `scaled_float`(배율 1,000)에 넣었다. 두 필드 모두 검색할 때 문서 값에 100을 곱하고 `Math.round`를 적용했다. 한 번에 바꾼 조건은 매핑이다. [숫자 필드](https://www.elastic.co/docs/reference/elasticsearch/mapping-reference/number)에서 정한 저장 정밀도와 [런타임 변환](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-configuring-transform)을 분리해 본다.

| 입력 | 배율 적용 후 문서 값 | double을 정수로 표시 | scaled_float을 정수로 표시 |
| ---: | ---: | ---: | ---: |
| 0.8123 | 0.812 | 81 | 81 |
| 0.8132 | 0.813 | 81 | 81 |
| 0.8144 | 0.814 | 81 | 81 |
| 0.8145 | 0.815 | 81 | 82 |
| 0.8149 | 0.815 | 81 | 82 |
| 0.8150 | 0.815 | 82 | 82 |
| 0.8190 | 0.819 | 82 | 82 |

같은 표가 두 번 나왔다. 표는 문서 값을 소수 셋째 자리까지 표시한다. 매회 여덟 번째 문서는 값이 없었고 각 런타임 필드의 값은 7개였다. 원본 비율 0.8144와 0.8145의 차이는 0.01%p다. 배율을 적용하면 표시값만 1만큼 달라진다. 0.8123과 0.8132의 차이는 0.09%p로 더 크지만 둘 다 81로 보인다. 이 시험은 정밀도 변환만 다룬다. 실제 이상 점수나 오탐률을 측정하지 않았다.

2026년 12월 20일 Rancher Desktop arm64에서 Elasticsearch 9.6.0 trial 노드를 두 번 따로 만들었다. 각 노드는 CPU 1개, 메모리 2,100 MiB, 힙 768 MiB이며 ML을 끄고 호스트 포트와 볼륨 없이 외부 통신을 차단했다. 노드마다 준비와 검증을 포함해 HTTP 요청 12개를 보냈다. `python3 -B trial.py`는 네트워크 없이 각 응답을 십진수 기준값과 대조한다. 같은 컨테이너 이미지가 로컬에 있으면 `python3 -B trial.py --capture`로 다시 실행한다. 표준 출력의 한 줄이 한 회차다. 실험이 끝나면 직접 만든 컨테이너를 제거한다.
