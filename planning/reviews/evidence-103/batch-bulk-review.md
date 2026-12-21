# 데이터 설계 04 · 쓰기 분산을 확인할 때

2026-12-21 · 기준 7f1a678 · [한국어](../../../src/content/docs/data/04-shards-and-bulk.md) · [영어](../../../src/content/docs/en/data/04-shards-and-bulk.md)

## 판단과 검토 범위

- V02 data/04-shards-and-bulk.md 한 노드에 쓰기가 몰린 운영자는 요청을 더 키울지, 다른 노드로 primary를 나눌지, 공용 stream이 테넌트별 권한을 지킬 수 있을지 판단해야 한다. 03의 문서당 크기 추정 뒤에 실제 쓰기 분포가 추가된다. 배치 전후의 노드별 색인 건수와 거절 증가분을 남기고 05에서 보관 기한과 저장 위치를 고른다. 이번 개정에서 장비 대수와 한계 부하는 정하지 않는다.
- V06 data/04-shards-and-bulk.md [단일 노드 원본](../../../labs/data/shards-and-bulk/results/C_skew.json)의 shard 3은 문서 148,993/200,000건, 누적 색인 시간 5,299/7,119 ms다. 각각 74.5%, 74.4%다. 생성 코드 exp_c는 70% 확률로 값을 덮어쓰며 원래 tenant도 같은 값일 수 있다. 한 번의 관측이므로 다른 노드의 CPU와 대기열을 예측하는 문장을 삭제했다. 접근 권한과 삭제 기한 검증도 이 시험에는 없다.
- V10 data/04-shards-and-bulk.md 책임자가 처리량 중앙값 7.1% 상승을 증설 근거로 쓰려 할 때, 세 노드를 고정한 채 primary 수만 바꿨고 먼저 실행한 조건이 네 쌍 모두 빨랐다는 점을 확인했다. 실무자가 순서만 바꿔도 이득이 남는다고 가정하면 [10만 건 여섯 쌍](../../../labs/editorial-103/ech/crossover.json) 중 단일 primary 위치가 C일 때 두 번 모두 결론이 뒤집힌다. 목표 지연이나 오류 예산을 지키지 못하면 증설 효과 판단을 보류한다. 원고와 분리한 모델 검토이며 외부 심사와 실제 독자 평가는 미확인이다.

## 증거와 수정 사유

C05의 컬렉션 1-4 공식 출처를 대조했다. [크기](https://www.elastic.co/docs/deploy-manage/production-guidance/optimize-performance/size-shards)의 10~50GB와 2억 건 미만은 초기 기준이다. [쓰기 성능](https://www.elastic.co/docs/deploy-manage/production-guidance/optimize-performance/indexing-speed)의 단일 shard에서 100건부터 두 배씩 늘리는 단계와 [대기열](https://www.elastic.co/docs/troubleshoot/elasticsearch/hotspotting)의 현재값·누적값을 분리했다. [노드별 배치 한도](https://www.elastic.co/docs/troubleshoot/elasticsearch/increase-shard-limit)를 넘겨 미할당된 shard도 열린 index라면 클러스터 한도에 들어간다.

[필터가 있는 별칭](https://www.elastic.co/docs/deploy-manage/security/limitations)은 문서 권한을 격리하지 못한다. [문서 수준 보안](https://www.elastic.co/docs/deploy-manage/users-roles/cluster-or-deployment-auth/controlling-access-at-document-field-level)의 읽기 전용 조건을 양쪽에 명시했다. [자체 관리형](https://www.elastic.co/pricing/self-managed)의 Platinum과 Enterprise 포함을 확인했다. ECH 실제 구독은 미확인이다. [routing 필수 조건](https://www.elastic.co/docs/reference/elasticsearch/mapping-reference/mapping-routing-field)을 대조해 기존 요청에서 routing을 빼자는 권고도 삭제했다.

[실험 코드](../../../labs/data/shards-and-bulk/run.py)에서 A의 write 거절은 조정 단계와 별개다. B의 실행 순서는 항상 분리 후 공용이다. 공용 처리량 비율은 14,285/4,285와 16,961/4,853으로 3.33배와 3.49배다. `labs/editorial-103`의 `bulk/replay.py`, `distribution/check.py`, `ech/check.py`를 각각 두 번 실행해 같은 출력임을 확인했다. 해당 성능 시험을 다시 실행하지 않았다.

원래 ILM 정책 응답과 9.5.5 구현 원문을 확인하지 못해 날짜 기본값과 메서드 단정을 삭제했다. [data stream lifecycle 설정](https://www.elastic.co/docs/reference/elasticsearch/configuration-reference/data-stream-lifecycle-settings)의 현재 기본값은 변경될 수 있다. API 예시 실행, 전체 권리와 등급별 조건, 장기 성능 비교, 나머지 근거와 최종 승인은 보류한다.

## 별도 검증

같은 관리자의 인덱스 조회 A 2건과 B 2건, 별칭 조회 A 2건을 두 번 확인했다. 고객별 권한 판정과는 별개다. [실행 전 계획](../../../labs/editorial-103/visibility/plan.ko.md) · [두 회차](../../../labs/editorial-103/visibility/README.ko.md) · [출처 목록](batch-bulk-sources.tsv)

[모델 응답](batch-bulk-reader.jsonl)은 한국어와 영어 각 세 문항의 단답이 예상과 일치했다. 발췌문과 질문만 제공했다. 동일 계정, 별칭 권한, 감사 일자를 물었다. 실제 초독자와 외부 심사는 미확인이다. 실습 화면은 별도 판정한다.

공통 시험과 별개로 두 언어의 320px·1280px 화면에서 표 끝 열, 본문 이동, 요점 링크 두 곳과 언어 전환을 확인했다. 새로 연결한 실험은 코드와 응답 파일을 제공한다. 웹 실습의 예측과 초기화 확인으로 세지 않았다.
