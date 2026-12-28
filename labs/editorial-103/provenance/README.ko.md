# Kibana 샘플 웹 로그와 기본 이상 탐지 작업의 이용 범위

[English](README.md) · 2026년 12월 20일 · [버전별 파일 대조](verify.py) · [실험 기록과 한계](trials.md) · [78 SHA-256](upstream.tsv)

## 실습을 재현하려면

권한이 있는 환경에서 [Kibana 안내](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-getting-started)에 따라 Web logs를 한 번 설치하세요. [9.5.5](https://github.com/elastic/kibana/blob/v9.5.5/src/platform/plugins/shared/home/server/services/sample_data/data_sets/logs/index.ts)와 [9.6.0](https://github.com/elastic/kibana/blob/v9.6.0/src/platform/plugins/shared/home/server/services/sample_data/data_sets/logs/index.ts) 설치 코드가 읽는 `logs.json.gz`는 각각 14,074행이며 두 파일의 SHA-256은 `dd68adcdd30ad37da097f62b45436bee1fa3de4557e8e1ea6839956b58d75f55`로 같았습니다. 같은 파일이라도 다시 설치하면 시각이 달라질 수 있습니다. 두 실험이 끝날 때까지 설치 상태를 유지하세요.

- **변경 06.** [직접 구성한 패널 두 개](../../change/dashboards-as-code/dashboards/web-logs-overview.json)는 설치한 인덱스를 참조합니다. 인덱스 조회 권한과 공간의 저장 권한을 각각 확인하세요.
- **이상 탐지 07.** 버전마다 기본 작업 18개와 데이터 피드 18개를 대조했습니다. [조건 비교 실험](../../controlled/anomaly.py)은 입력을 따로 생성합니다. 그 점수를 기본 작업의 성능으로 해석하지 마세요.
- **이상 탐지 08.** [재실험 코드](../../replay/hands.py)는 작업을 별도로 구성합니다. [1회차](../../replay/results/web1.json)와 [2회차](../../replay/results/web2.json)에 각 작업이 문서 14,074건을 처리했고 분석 구간은 1,461개였습니다. 결과 레코드는 두 번 모두 advanced 118건, low 5건, population 101건이었습니다. [자체 구축](https://www.elastic.co/subscriptions)과 [Hosted](https://www.elastic.co/subscriptions/cloud)의 구독표는 이상 탐지를 Platinum과 Enterprise에 표시합니다. 구독 등급과 사용자 권한을 각각 확인하세요.

## 이용 조건

설치 코드의 머리말과 [9.5.5](https://github.com/elastic/kibana/blob/v9.5.5/LICENSE.txt) 및 [9.6.0](https://github.com/elastic/kibana/blob/v9.6.0/LICENSE.txt)의 고지를 대조했습니다. 해당 코드에는 ELv2, AGPLv3-only, SSPL v1 중 하나를 선택하는 조건이 있습니다. 다른 파일은 개별 고지를 확인해야 합니다. [ELv2](https://www.elastic.co/licensing/elastic-license)는 관리형 서비스 제공, 라이선스 기능 변경과 고지 제거 등을 제한합니다. [적용 예시](https://www.elastic.co/licensing/elastic-license/faq)도 확인하세요.

샘플은 Kibana 안에서 사용했습니다. 압축 파일의 데이터를 별도 조건으로 재허락할 권리는 확인하지 못했습니다. 이 저장소는 직접 작성한 절차와 설정, 측정 결과, [출처를 기록한 화면](../../../planning/reviews/asset-sources.md)을 제공합니다. Elastic의 샘플 압축 파일, 인덱스 내보내기 파일이나 기본 작업 패키지는 포함하지 않습니다. 외부 소프트웨어·데이터·제품 화면·상표에 [저장소 라이선스](../../../LICENSE)를 일괄 적용할 수 없습니다. 해당 자료를 재배포할 때는 원래 고지를 보존하고 권리자의 조건을 확인하세요.

## 다시 확인하기

여기서 Python 3.10 이상으로 `python3 -B verify.py`를 실행하면 저장소의 기록을 검산합니다. `--upstream`을 추가하면 네트워크를 통해 두 태그의 파일 78개를 메모리로 읽고 각각의 SHA-256과 버전 차이를 출력합니다.
