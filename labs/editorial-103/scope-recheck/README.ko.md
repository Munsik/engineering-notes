# 검색 범위와 집계 단위

[English](README.md) · [계획](plan.ko.md) · [1회](run1.json) · [2회](run2.json)

여기서 `python3 -B compare.py`로 요청과 응답 ID를 검산한다. 새 실행은 [격리 절차](../search-scope/README.ko.md)에서 search-scope/check.py를 모두 scope-recheck/compare.py로 바꾸고 기존 결과를 복사하지 않는다. [실행기](../field-visibility/trial.py)는 Elasticsearch 9.6.0 Basic 단일 노드 컨테이너 두 개를 차례로 새로 만든다. Nori는 설치하지만 쓰지 않는다.

두 회차 모두 열린 두 인덱스에서 a와 b를 찾았다. 이전 인덱스를 숨기자 b만 나왔다. 숨김을 포함하거나 설정을 되돌리면 모두 a와 b였다. 별도 인덱스의 네 문서에서 태그를 펼쳐 r*로 찾으면 a, b, b였다. ID별로 묶자 prefix와 같은 a, b였다. ID별 출현 횟수의 회차 차이는 0이다. frozen 저장소와 응답 시간, 전달 결과는 측정하지 않았다.
