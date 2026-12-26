# 롤오버 경계와 거래 ID

[English](README.md) · [제품 시험 계획과 최초 실패](plan.ko.md) · [원고별 판단](../../../planning/reviews/evidence-103/batch70-review.md)

이 폴더에서 `python3 -B check.py`로 보관한 응답을 검산한다. 새 실행은 check.py와 ../forecast-and-limits/trial.py만 상대 경로를 유지해 빈 사본으로 옮긴 뒤 지정 이미지를 미리 받아 `python3 -B check.py --capture`로 한다. 자체 관리형 Elasticsearch 9.6.0 Trial 단일 노드를 외부 연결 없이 한 번에 하나씩 두 번 시작한다. CPU 1개, 힙 768 MiB이며 각 파일에 합성 입력, 환경, 요청과 응답이 있다.

pilot.json은 flush 직후 저장 크기를 읽어 경계 조건을 갖추지 못했다. 이후 조회를 12초 늦춘 두 회차에서 primary는 227과 4,437바이트였다. max_docs를 채웠을 때 최소 1kb는 충족했고 1gb는 충족하지 못했다. 실제 전환은 하지 않았다. east 다음 west 순서로 같은 ID를 복사하면 west만 남았고 원본별로 ID를 구분하면 두 거래가 남았다. 여러 원본을 한 요청으로 읽을 때 이 순서를 보장하지 않는다.

`python3 -B calendar_check.py`와 `python3 -B rollover.py`를 각각 두 번 실행해 calendar-1·2.jsonl과 rollover1·2.jsonl에 대조한다. 합성 계산은 10월의 완전한 응답을 가정한 날짜 대조와 여섯 가지 크기·기간 조합에 대한 정책 네 개의 판정이다. 실제 ILM 처리 시점이나 운영 처리량을 측정하지 않는다.
