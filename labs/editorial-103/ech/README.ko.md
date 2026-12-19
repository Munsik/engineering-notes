# hot 노드 세 대에서 쓰기와 검색을 나눠 보면

[English](README.md) · [데이터 04](../../../src/content/docs/data/04-shards-and-bulk.md) · [Console 측정값](observations.json)

2026년 12월 20일 한국 시각, Elastic Cloud Hosted 9.6.0에서 hot 노드 세 대(표시 힙 각각 14.8GB)로 시험했다. 배포와 겹쳐 예열에 실패한 인덱스를 정리했다. 클러스터가 green으로 돌아오고 복구가 끝난 뒤 새로 만든 결과만 사용했다. 노드 이름은 알파벳으로 바꿨다.

`python3 -B check.py`로 재계산한다. JSON은 검색 시간 768개 등 비교에 사용한 응답 필드를 옮겨 적은 것이다. 모든 응답에서 동일하게 통과한 항목은 묶었다. HTTP 원문 전체는 포함하지 않는다. 이 검사는 ECH 인증 정보나 운영 데이터, 호스트명이 필요 없다.

재실행은 hot 노드가 세 대인 일회용 실습 환경에서 한다. `python3 requests.py notes-test-abcdefgh preflight`의 예시 접미사를 새 임의 문자열로 바꾼다. 각 단계가 출력하는 요청을 Kibana Console에서 검토한다. 같은 접두사가 이미 있거나 상태가 바뀌거나 샤드 실패, 시간 초과, 건수 불일치가 있으면 중지한다. 실패한 시험은 다른 접두사로 새로 시작한다.

1. `preflight`, `create`, `input` 순서로 실행한다. 새 인덱스 11개에 primary 23개가 할당되고, 합성 문서 2만 건의 v가 0~19,999, 합계 199,990,000인지 확인한다. 다시 만들 수 있는 실습 인덱스에만 복제본 0개와 주기적 새로 고침 중지를 적용한다.
2. `warm`, `write` 순서로 실행한다. 샤드 세 개인 동일 원본에 슬라이스 3개, 읽기 단위 500건을 사용한다. 매번 새 대상에 2만 건이 생성되고 실패, 재시도, 충돌은 0이어야 한다. 2만 건을 각 서버 응답의 경과 초로 나눈 뒤 중앙값을 구한다. primary 1개는 초당 97,898건, 3개는 104,815건이었다. 3개 쪽이 빨랐던 경우는 네 쌍 중 두 쌍이다. 원본 읽기와 작업 분할, 쓰기를 포함한 짧은 시험이다. 지속 처리량은 알 수 없다.
3. primary가 같은 노드에 하나씩 있는 두 인덱스를 고른다. 이번에는 a1과 d1이었다. 배치가 다르면 이름을 조정한다. `copies1`, `prime1`, `read1`, `copies2`, `prime2`, `read2` 순서로 복제본 2개를 둘 인덱스를 맞바꾼다. 예열을 제외하고, 요청 캐시를 끈 뒤 48건을 최대 동시성 4로 실행한다. 0부터 세는 i번째 검색의 응답 200, 실패 샤드 0, 일치 건수 20,000 − 100 × i를 검사한다. 사본별 쿼리 증가분은 조건별로 각 단계에서 192건이어야 한다. 개별 검색 384건을 오름차순으로 정렬한 365번째 값인 p95는 양쪽 모두 4ms였다. 묶음 중앙값은 37ms와 34ms다. 클라이언트와 Kibana 시간은 빠져 있다. 캐시 상태, 라우팅, 동시에 실행한 다른 작업의 영향을 받을 수 있다.
4. `baseline`, `direct1`, `direct2`로 primary의 벌크 작업 수 증가분을 본다. 5천 건 요청마다 1개 또는 3개 증가했다. 샤드 카운터가 증가했는데도 응답 7개에는 0ms로 표시됐다. 이 값으로 요청 속도를 계산하거나 샤드의 누적 시간을 경과 시간으로 쓰지 않는다. 측정 대상별 25,000건과 합계 312,487,500을 대조한다.
5. 직접 만든 임시 인덱스만 이름을 하나씩 지정해 정리한다. 남은 실험 샤드가 없고 클러스터가 green인지 확인한다. 클러스터 설정을 바꿀 필요가 없다.

[재색인](https://www.elastic.co/docs/api/elasticsearch/operation/operation-reindex) · [다중 검색](https://www.elastic.co/docs/api/elasticsearch/operation/operation-msearch) · [색인](https://www.elastic.co/docs/deploy-manage/production-guidance/optimize-performance/indexing-speed) · [검색](https://www.elastic.co/docs/deploy-manage/production-guidance/optimize-performance/search-speed)
