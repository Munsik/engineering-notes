# 어떤 기록이 남았나

[English](README.md) · [계획](plan.ko.md) · [1회](run1.json) · [2회](run2.json)

Python 3.10 이상에서 단언문을 켜고 여기서 첫 명령으로 기존 응답을 검산한다. 이후 명령은 [공통 코드](../field-visibility/trial.py)로 외부 통신을 차단한 Elasticsearch 9.6.0 Basic 컨테이너 두 개를 차례로 실행한다. 각각 CPU 1개, 메모리 3,400 MiB, 힙 768 MiB다. 해시를 대조한 Nori 플러그인을 설치하지만 두 시험에 쓰지 않는다. 입력은 코드가 생성한다. 두 쓰기 범위에 들어가도록 두 회차에 쓸 UTC 시각을 시작할 때 한 번 정한다. 이미지 ID, 환경, 메서드, 경로, 본문, 선택 태그, HTTP 상태와 응답을 남긴다.

```sh
python3 -B check.py
out=$(mktemp -d)
mkdir "$out/series-and-filters" "$out/field-visibility"
cp check.py "$out/series-and-filters/"
cp ../field-visibility/trial.py "$out/field-visibility/"
cd "$out"
docker pull docker.elastic.co/elasticsearch/elasticsearch:9.6.0
curl -fSLO https://artifacts.elastic.co/downloads/elasticsearch-plugins/analysis-nori/analysis-nori-9.6.0.zip
python3 -B series-and-filters/check.py --capture
```

- 두 회차 모두 a, b, b 순으로 썼다. host만 차원이면 a만 남았다. 라우팅 경로를 고정하고 별도 스트림에 device 차원을 추가하자 a와 b가 남았다. 마지막 b는 양쪽 모두 충돌했다.
- 팀 조건으로 a와 b, 운영 필터를 더하면 a와 c가 나왔다. 최소 한 건의 조건 일치를 요구하거나 팀 조건을 별도 bool로 묶으면 a만 남았다. 이전 질의로 돌아가자 c도 다시 나왔다.

두 회차의 항목별 상태와 저장 값, 검색된 티켓 ID가 같았다. 처리 시간이나 운영 복구율을 추정하지 않는다.
