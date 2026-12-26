# 설정을 바꾼 뒤에도 기존 문서를 찾을 수 있을까

[English](README.md) · [계획](plan.ko.md) · [1회](run1.json) · [2회](run2.json)

이 디렉터리에서 Python 3.10 이상으로 단언문을 켜고 실행한다. 첫 명령은 저장한 응답 검산이다. 나머지는 빈 경로에 [공통 코드](../field-visibility/trial.py)를 복사하고 외부 네트워크를 끈 새 Docker 컨테이너에서 두 차례 순차 실행한다. 코드가 플러그인 해시를 확인한다. Nori를 설치하지만 두 시험에는 쓰지 않는다.

```sh
python3 -B check.py
out=$(mktemp -d)
mkdir "$out/keep-matches" "$out/field-visibility"
cp check.py "$out/keep-matches/"
cp ../field-visibility/trial.py "$out/field-visibility/"
cd "$out"
docker pull docker.elastic.co/elasticsearch/elasticsearch:9.6.0
curl -fSLO https://artifacts.elastic.co/downloads/elasticsearch-plugins/analysis-nori/analysis-nori-9.6.0.zip
python3 -B keep-matches/check.py --capture
python3 -B keep-matches/check.py
```

회차마다 Elasticsearch 9.6.0 Basic, CPU 1개, 메모리 3,400 MiB, 힙 768 MiB에서 51개 요청을 보냈다. 환경과 요청별 메서드, 경로, 합성 입력, 선택 태그, 상태, 응답을 기록했다. refresh 뒤 요청 캐시를 끄고 매핑, 규칙 ID와 질의별 문서 ID를 비교했다. 클러스터 ID는 달랐고 세 비교 결과의 회차 차이는 없었다.

- 필드 한도를 높여도 old는 검색되지 않았다. 다음 쓰기 뒤 new만, old를 다시 쓴 뒤 두 건 모두 일치했다.
- 새 규칙만 담은 세트로 교체하기 전후 각각 한 질의가 같은 제목을 찾았다. 일치한 질의는 바뀌었다. 두 규칙을 복원하거나 원래 세트에 한 규칙만 추가하면 두 질의 모두 일치했다.

소규모 합성 입력의 ID만 확인했다. 속도, 검색 품질, 운영 복구율은 추정하지 않는다.
