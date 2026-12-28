# 같은 데이터 뷰를 두 번 가져오면 어떤 ID가 남을까

[English](README.md)

자체 관리형 Elasticsearch와 Kibana 9.6.0, Basic. Docker에 두 공식 이미지와 Python 3이 필요하다. 매 회차 새 컨테이너 두 개가 외부 연결이 없는 네트워크에서 루프백만 쓴다. 포트는 공개하지 않는다. 이 조건에서만 인증을 끈다. 각 2 CPU, Elasticsearch 2160 MiB(힙 768 MiB), Kibana 2600 MiB로 제한한다.

```sh
python3 -B check.py
python3 -B run.py fresh
python3 -B check.py fresh
```

첫 명령은 보관한 [1회차](raw/run1.jsonl)와 [2회차](raw/run2.jsonl)를 확인한다. 나머지 명령은 새 경로에 재실행하고 검산한다. 실행마다 첫 회차의 [내보낸 파일](raw/sample.ndjson) 하나를 두 회차의 모든 요청에 그대로 쓴다. 별도로 만든 두 번째 원본에는 생성 시각 등이 다를 수 있다. 각 줄은 환경 또는 요청과 JSON 응답이며 업로드 본문은 SHA-256으로 대조한다.

합성 데이터 뷰 `order-view` 하나만 만든다. `orders-*`에 일치하는 문서나 인덱스는 만들지 않는다. 같은 Kibana 안의 빈 대상 공간마다 한 옵션만 사용한다. 원본 ID가 이미 다른 공간에 있으므로 첫 대상 ID는 달라질 수 있다. 덮어쓰기는 두 번째에 같은 대상을, 독립 복사는 서로 다른 대상을 기대한다. 응답의 `destinationId`와 매번 다시 조회한 전체 ID 집합을 대조한다.

두 회차 모두 4건씩 성공했다. `overwrite=true`에서는 1개에서 1개, `createNewCopies=true`에서는 1개에서 2개가 됐다. 두 번째 조회의 회차 간 개수 차이는 각 0개였다. 생성된 ID 문자열은 회차 간 비교 대상이 아니다. 실행 시간, 룰 권한, 비밀값 복구와 외부 전달은 측정하지 않았다.

[Import](https://www.elastic.co/docs/api/kibana/operation/operation-post-saved-objects-import) · [Saved object IDs](https://www.elastic.co/docs/explore-analyze/find-and-organize/saved-objects) · [List data views](https://www.elastic.co/docs/api/kibana/operation/operation-getalldataviewsdefault)
