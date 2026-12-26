# 운영 지침 14개와 한영 103쌍 대조

2026년 12월 20일 · [원고 기준점](https://github.com/Munsik/engineering-notes/tree/256e10bd2bae04c25f6c193998707437d7ac4b5f/src/content/docs) · [편별 검토](review-103.md) · [원전별 범위](sources-103.md) · [이전 수치 검토](numeric-688.md)

## 어떤 결정이 바뀌었나

**먼저 쓰기가 어느 노드로 갔는지 확인한다.** 동일 VM의 컨테이너 두 대는 [작업 배치](../../labs/editorial-103/distribution/README.ko.md) 확인에 썼다. ECH에서 primary를 1개에서 3개로 바꾸자 세 노드가 쓰기를 나눴다. 실제 부하에서 기대할 증가율은 이 시험으로 정할 수 없다.

| [ECH 9.6.0](../../labs/editorial-103/ech/README.ko.md) | 대조 | 해석을 제한하는 관찰 |
| --- | --- | --- |
| [2만 건, 4쌍](../../labs/editorial-103/ech/observations.json) | 1개와 3개의 중앙값은 초당 97,898건과 104,815건 | 네 쌍 모두 먼저 실행한 쪽이 빨랐다. 단일 primary를 먼저 실행한 두 번은 같은 노드였다. |
| [10만 건, 6쌍](../../labs/editorial-103/ech/crossover.json) | 각 노드에서 순서를 바꾸자 중앙값은 초당 111,984건과 110,134건이었다. 각 조건이 세 번씩 빨랐다 | 원본 읽기를 포함해 모두 1초 미만이었다. 노드별 순간 CPU나 사후 병합 누계로 속도 차이를 설명할 수 없다. |
| [복제본 교체 전후](../../labs/editorial-103/ech/check.py) | 복제본 2개가 384건 중 258건 처리. 개별 검색 p95는 양쪽 4ms | 복제본 0개와 2개의 묶음 중앙값이 40 대 34ms에서 33.5 대 34ms로 바뀌었다. |

**Filebeat 출력 건수만으로 저장 중복을 계산하지 않는다.** 새 정상 종료 10회에서 출력 total은 4,130이고 저장은 4,000건이었다. 반면 확인 응답만 지연한 시험 2회에서는 A가 처리한 0~129번을 B가 다시 처리했다. 자동 ID에서는 매회 그 130개 순번에 문서 ID 260개가 남았다. 같은 일반 인덱스에 고정 ID로 다시 색인할 때는 처리 4,130건, 최종 4,000건이었다. [원장 검증](../../labs/editorial-103/delivery/README.ko.md)은 수집 경로 시험이며 ECH 성능 측정과 분리했다.

기존 중지 2회차는 보관된 순번에서 1,950~2,079가 각각 두 번 나와 4,130건이라는 산술을 확인했다. 그때의 문서 ID와 ACK 기록이 없어 새 실험의 원인을 과거에 소급하지 않는다. 이 회차를 전환 판단의 근거에서 제외했다.

## 적용 범위

보안 36편을 포함한 103쌍의 한영 본문에서 링크 주소를 제외하고 주제별 용어를 찾았다. 예를 들어 샤드·rollover, replica·캐시, force merge·디스크, 작업 적체·실행 주기를 묶어 양쪽 중 한쪽이라도 일치하면 한 쌍으로 셌다. 후보 수는 겹친다. 75쌍에 후보가 있었다. 나머지는 ML 모델 메모리 1편과 보안 판단 실습 27편이다. ML 노드 메모리와 Kibana 힙을 구분했고, 실습에서 경보를 센다고 해서 Kibana 예약 규칙의 용량 권고로 보지 않았다.

후보는 검토 대상을 찾는 수단이다. 아래는 지침을 적용해 수정하거나 근거 범위를 명시한 대표 문장에 대한 판단이다. 모든 문장의 원전과 편집 기준을 확인했다는 표시는 아니다.

| Elastic 원전 | 후보 쌍 | 적용 원고 | 판단 |
| --- | ---: | --- | --- |
| [성능 최적화](https://www.elastic.co/docs/deploy-manage/production-guidance/optimize-performance) | 44 | [operations 05](../../src/content/docs/operations/05-slow-cluster.md) · [EN](../../src/content/docs/en/operations/05-slow-cluster.md) | 어느 요청이 느린지 확인한 뒤 색인과 검색을 나눈다. 클러스터 평균 CPU만으로 Kibana 패널 지연을 설명하지 않는다. |
| [일반 권장 사항](https://www.elastic.co/docs/deploy-manage/production-guidance/general-recommendations) | 5 | [operations 06](../../src/content/docs/operations/06-expensive-queries.md) · [EN](../../src/content/docs/en/operations/06-expensive-queries.md) | 화면에서 필요한 결과 수부터 줄인다. 문서가 지나치게 클 때는 검색하고 표시할 단위를 다시 잡는다. |
| [색인 속도](https://www.elastic.co/docs/deploy-manage/production-guidance/optimize-performance/indexing-speed) | 34 | [data 04](../../src/content/docs/data/04-shards-and-bulk.md) · [EN](../../src/content/docs/en/data/04-shards-and-bulk.md) | 단일 노드에서 벌크 크기를 찾는 단계와 여러 노드의 동시 처리량을 구분했다. 재적재할 원본이 있을 때만 초기 적재용으로 복제본을 일시 중단한다. |
| [검색 속도](https://www.elastic.co/docs/deploy-manage/production-guidance/optimize-performance/search-speed) | 34 | [data 04](../../src/content/docs/data/04-shards-and-bulk.md) · [EN](../../src/content/docs/en/data/04-shards-and-bulk.md) | 사본이 놀던 노드에 배치되면 동시 요청을 분담할 수 있다. 요청 분포, 묶음 시간, 개별 p95를 구분했다. |
| [근사 kNN](https://www.elastic.co/docs/deploy-manage/production-guidance/optimize-performance/approximate-knn-search) | 7 | [data 02](../../src/content/docs/data/02-merge-and-force-merge.md) · [EN](../../src/content/docs/en/data/02-merge-and-force-merge.md) | 회차별 첫 평균의 차이는 0.3ms와 1.1ms다. p99는 7→8ms와 8→6ms다. 캐시 상주와 지연 개선을 단정한 설명을 걷어냈다. |
| [디스크 사용량](https://www.elastic.co/docs/deploy-manage/production-guidance/optimize-performance/disk-usage) | 32 | [data 02](../../src/content/docs/data/02-merge-and-force-merge.md) · [EN](../../src/content/docs/en/data/02-merge-and-force-merge.md) | 쓰기 중 삭제 문서 정리에 only_expunge_deletes를 권하던 문장과 그림을 고쳤다. 이 옵션도 강제 병합이다. 읽기 전용이 된 뒤 비용과 효과를 비교한다. |
| [샤드 크기](https://www.elastic.co/docs/deploy-manage/production-guidance/optimize-performance/size-shards) | 37 | [data 04](../../src/content/docs/data/04-shards-and-bulk.md) · [EN](../../src/content/docs/en/data/04-shards-and-bulk.md) | 10~50GB와 샤드당 2억 문서 미만은 설계 출발점이다. 수만 건의 합성 입력으로 적정 크기나 운영 처리량을 정하지 않는다. |
| [Kibana 운영](https://www.elastic.co/docs/deploy-manage/production-guidance/kibana-in-production-environments) | 15 | [change 08](../../src/content/docs/change/08-major-upgrade.md) · [EN](../../src/content/docs/en/change/08-major-upgrade.md) | 자체 관리 Kibana의 업그레이드 중 혼합 버전을 피한다. 대시보드 외에 백그라운드 작업도 확인한다. |
| [고가용성과 부하 분산](https://www.elastic.co/docs/deploy-manage/production-guidance/kibana-load-balance-traffic) | 8 | [change 05](../../src/content/docs/change/05-kibana-objects.md) · [EN](../../src/content/docs/en/change/05-kibana-objects.md) | 동일 배포의 인증·세션·암호화 설정과 인스턴스별 로그 파일을 구분했다. 오케스트레이터가 맡는 설정 범위를 표시했다. |
| [Kibana 메모리](https://www.elastic.co/docs/deploy-manage/production-guidance/kibana-configure-memory) | 3 | [change 08](../../src/content/docs/change/08-major-upgrade.md) · [EN](../../src/content/docs/en/change/08-major-upgrade.md) | Platinum·Enterprise 인스턴스당 2GB 권장을 적용 범위와 함께 적었다. ECH와 ECE는 배포 단위에서 조정한다. |
| [Task Manager](https://www.elastic.co/docs/deploy-manage/production-guidance/kibana-task-manager-scaling-considerations) | 14 | [detection 01](../../src/content/docs/detection/01-trustworthy-alerting.md) · [EN](../../src/content/docs/en/detection/01-trustworthy-alerting.md) | 수집 지연과 규칙 실행 지연을 분리했다. 실제 적체와 실행 시각을 확인하고 운영용 작업 인덱스의 복제본을 점검한다. |
| [Kibana 트래픽](https://www.elastic.co/docs/deploy-manage/production-guidance/kibana-traffic-scaling-considerations) | 6 | [operations 05](../../src/content/docs/operations/05-slow-cluster.md) · [EN](../../src/content/docs/en/operations/05-slow-cluster.md) | 패널의 Inspect로 Elasticsearch 요청을 대조한다. 검색 응답이 빨라도 Kibana에 트래픽이 몰리면 화면은 느릴 수 있다. |
| [Classic Alerting](https://www.elastic.co/docs/deploy-manage/production-guidance/kibana-alerting-production-considerations) | 31 | [detection 01](../../src/content/docs/detection/01-trustworthy-alerting.md) · [EN](../../src/content/docs/en/detection/01-trustworthy-alerting.md) | 반복되는 규칙 확인과 알림 전송 작업을 따로 센다. 설정한 주기와 실제 실행 시각을 나란히 본다. |
| [Reporting](https://www.elastic.co/docs/deploy-manage/production-guidance/kibana-reporting-production-considerations) | 14 | [change 08](../../src/content/docs/change/08-major-upgrade.md) · [EN](../../src/content/docs/en/change/08-major-upgrade.md) | 대시보드 표시와 서버에서의 PDF·PNG 생성은 다른 경로다. Chromium의 운영체제 의존성과 샌드박스 조건을 확인한다. |

## 수치가 같아도 판단이 달라지는 네 곳

- [ingest 03](../../src/content/docs/ingest/03-no-gap-ingest.md) · [EN](../../src/content/docs/en/ingest/03-no-gap-ingest.md) · [Filebeat 재전송](https://www.elastic.co/docs/reference/beats/filebeat/filebeat-deduplication) · 출력 실패 이벤트, 재전송된 순번, 실제 저장 문서를 따로 확인한다. 실험의 고정 ID 효과는 같은 인덱스의 index 작업에 한정한다.
- [operations 02](../../src/content/docs/operations/02-red-yellow.md) · [EN](../../src/content/docs/en/operations/02-red-yellow.md) · [검색 API](https://www.elastic.co/docs/api/elasticsearch/operation/operation-search) · HTTP 200만으로 완전한 집계인지 판단하지 않는다. 부분 결과 허용 여부와 샤드 실패를 확인한다.
- [access 03](../../src/content/docs/access/03-audit-log.md) · [EN](../../src/content/docs/en/access/03-audit-log.md) · [감사 기록 실험](../../labs/editorial-103/correlation/README.ko.md) · 허용 이벤트가 두 건씩 남아도 응답의 검색 결과는 0건과 1건이다. 권한 검사와 문서 반환을 구분한다.
- [search 11](../../src/content/docs/search/11-agent-traces.md) · [EN](../../src/content/docs/en/search/11-agent-traces.md) · [요청별 대조](../../labs/editorial-103/correlation/trial.py) · 같은 건수에서도 키 하나가 빠지고 다른 키가 반복됐다. 관측 기간이 다른 집계를 빼서 누락량으로 쓰지 않는다.

## 남은 확인

GitHub 이외의 본문 링크를 프래그먼트 단위로 중복 제거하면 531개, 기본 주소로는 484개다. 추출 본문 460개는 이전과 같고 14개는 비교 본문이 새로 생겼다. 2개는 공지 목록이나 통합 문서의 문구가 달라졌다. 8개는 일괄 추출에 실패했다. 공개 화면과 발행처 검색에서 추가 대조했으나 Red Hat 구독 본문과 일부 논문 전문까지 확인한 것으로 처리하지 않았다. 페이지의 존재와 문장에 대한 근거는 따로 판단한다.

[화면의 제작 이력](asset-sources.md)과 공개 허락도 구분한다. [공통 병합 조건](../ARTICLE-CHECKLIST.md)에 따라 문장별 원전·공개 권한·독자 이해도 등 미확인 항목은 보류한다.
