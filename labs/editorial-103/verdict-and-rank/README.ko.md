# 두 건씩 나와도 놓치는 것

[English](README.md) · [계획](plan.ko.md) · [1회](run1.json) · [2회](run2.json)

이곳에서 `python3 -B compare.py`로 두 원본을 확인한다. 새 실행은 [격리 절차](../search-scope/README.md)의 mktemp부터 search-scope를 verdict-and-rank로, check.py를 compare.py로 바꾼다. 회차마다 외부 네트워크 없는 자체 구축 Elasticsearch 9.6.0 Basic 단일 노드를 새로 띄웠다. CPU 1개, 힙 768 MiB, 메모리 3,400 MiB다. 공통 실행기가 설치한 Nori는 쓰지 않았다.

두 합성 시험에서 모두 a와 b가 조회됐다. b를 마감 시각으로 옮기고 a를 중복 기록하면 a만 두 번 나왔다. 복원하면 a와 b가 나왔다. 질의 벡터에 따라 첫 절은 a에서 b로 바뀌었다가 a로 돌아왔다. 경보 ID 목록과 절 순서의 회차 차이는 없었다. 문서 조회만 시험했다. 경보 전달과 임베딩 모델은 측정하지 않았다.
