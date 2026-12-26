# 검색에 포함된 기록 확인하기

[English](README.md) · [계획](plan.ko.md) · [1회](run1.json) · [2회](run2.json)

여기서 Python 3.10 이상으로 첫 두 명령을 실행해 새 응답과 과거 기록을 따로 검산한다. 이후 명령은 [공통 실행기](../field-visibility/trial.py)로 자체 관리형 Elasticsearch 9.6.0 Basic 노드 두 개를 순차로 새로 띄운다. 노드마다 CPU 1개, 메모리 3,400 MiB, 힙 768 MiB이며 외부 통신을 막는다. 실행기가 해시를 검증한 Nori를 설치하지만 두 시험에 쓰지 않는다. 독립 합성 입력이다. 첫 시도에서 실행기의 이전 요청이 두 번 실행돼 요청 대조가 실패했다. 새 순서를 연결한 뒤 처음부터 다시 실행한 두 회차만 수록했다.

```sh
python3 -B check.py
python3 -B historical.py

out=$(mktemp -d)
mkdir "$out/search-scope" "$out/field-visibility"
cp check.py "$out/search-scope/"
cp ../field-visibility/trial.py "$out/field-visibility/"
cd "$out"
docker pull docker.elastic.co/elasticsearch/elasticsearch:9.6.0
curl -fSLO https://artifacts.elastic.co/downloads/elasticsearch-plugins/analysis-nori/analysis-nori-9.6.0.zip
python3 -B search-scope/check.py --capture
```

과거 인덱스를 닫자 패턴 검색에서 a가 빠지고 다시 열자 돌아왔다. 값 하나를 비교하는 등식에서 태그가 두 개인 b가 빠졌다. 값을 펼치고 필터링하자 b가 돌아왔다. 회차별로 각 단계의 ID 차이는 없었다. 응답 JSON을 보존했고 HTTP 경고 헤더는 수집하지 않았다. frozen 저장소와 지연, 순위는 측정하지 않았다.
