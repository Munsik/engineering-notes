# 한국어 동의어 후보를 하나씩 시험하기

[English](README.md) · [계획](plan.ko.md) · [설정](index.json) · [1회](run1.json) · [2회](run2.json)

이 경로에서 Python 3.10 이상으로 단언문을 켜고 저장한 응답을 검산한다. 나머지 명령은 [공통 코드](../field-visibility/trial.py)로 네트워크를 분리한 새 Elasticsearch 9.6.0 Basic 노드 두 개를 순차 실행한다. 각각 analysis-nori 9.6.0, CPU 1개, 힙 768 MiB, 메모리 3,400 MiB를 썼다.

```sh
python3 -B check.py
out=$(mktemp -d)
mkdir "$out/rule-check" "$out/field-visibility"
cp index.json check.py "$out/rule-check/"
cp ../field-visibility/trial.py "$out/field-visibility/"
cd "$out"
docker pull docker.elastic.co/elasticsearch/elasticsearch:9.6.0
curl -fSLO https://artifacts.elastic.co/downloads/elasticsearch-plugins/analysis-nori/analysis-nori-9.6.0.zip
python3 -B rule-check/check.py --capture
```

두 노드 모두 첫 후보가 HTTP 201을 반환하고 세트에 남았지만 갱신은 한 건 실패했다. 삭제 후 갱신에 성공했다. 합성 제목 한 건으로 시험해 두 번째 규칙이 있을 때만 test-1이 일치했다. 검색 건수는 0, 1, 0이고 회차별 ID 차이는 없었다. 규칙 목록, 갱신 실패 수와 검색 결과를 비교한다. 검증 색인만 시험했다. 과거 9.5 실험은 입력이 다르다. 두 번째 파일을 쓰는 중간에 읽은 검산은 실패했고 완성된 두 파일의 검산은 통과했다.
