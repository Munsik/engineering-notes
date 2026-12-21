# 어느 문서가 빠졌을까?

[English](README.md) · [계획](plan.ko.md) · [첫 회](run1.json) · [둘째 회](run2.json)

네트워크를 격리한 Elasticsearch 9.6.0 Basic 노드 두 개에 analysis-nori 9.6.0을 설치해 차례로 실행했다. 노드당 CPU 1개, 메모리 3,400 MiB, 힙 768 MiB다. 모두 합성 입력이다. 결과에는 이미지 ID, 아키텍처, Python 버전, 플러그인 해시와 요청별 메서드, 경로, 입력, 빈 태그, 상태 코드, 응답이 있다. 입력은 코드로 만든다. Python 3.10 이상에서 assert를 켜고 실행한다.

```sh
python3 -B trial.py
out=$(mktemp -d)
cp trial.py "$out"
cd "$out"
docker pull docker.elastic.co/elasticsearch/elasticsearch:9.6.0
curl -fSLO https://artifacts.elastic.co/downloads/elasticsearch-plugins/analysis-nori/analysis-nori-9.6.0.zip
python3 -B trial.py --capture
python3 -B trial.py
```

첫 명령은 저장본 검산이다. 마지막 두 명령은 새 노드 두 개를 실행하고 결과를 검산한다. 회차 간에는 문서 ID 집합과 토큰 순서만 비교한다. 자동 생성 ID와 시간은 달라질 수 있다.

- 길이 한도 4에서 코드가 색인되지 않은 문서는 b와 d, 무시된 값이 있는 문서는 b와 c였다. 한도 5에서는 ABCDE로 b와 c를 찾았다. d만 계속 코드가 없었다.
- 도시를 검색하면 standard는 a와 c, nori는 a, b, c를 찾았다. 둘 다 쉼표에서 단어를 나눴다. ‘도시를’의 조사는 standard에만 남았다. 두 회차의 ID 집합과 토큰 차이는 없었다. 검색 품질과 파서 처리량, 과거 복구율은 추정하지 않는다.
- 준비 중 경로 함수 이름 오류와 HTTP 401로 입력 전에 각각 중단했다. 함수 이름을 고치고 플러그인 설치 후 이미지의 기본 시작 절차를 복원했다. 6열 기록을 5열로 읽던 검산 코드를 고치고 두 파일이 모두 저장된 뒤 재검산했다. 관측값은 교체하지 않았다.
