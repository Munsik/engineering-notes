# 1. 데이터를 얼마나, 어디에, 어떤 모양으로 둘 것인가

2026-12-22 개정 검토. [데이터 07](../reviews/evidence-103/batch-gauges-review.md)에서 06의 필드 선택을 이어받아 측정 기기와 시각별 재처리 목록을 정한다. 실패 응답과 실제 저장값을 대조하고, 요약 뒤에는 구간 수와 유효 표본 수 중 어느 쪽을 분모로 삼았는지 기록한다. 보존량 결정에는 실제 차원 분포가 더 필요하다.

도입 초기 sizing과, 운영 중 비용 압박이 왔을 때 가장 먼저 부딪히는 질문을 다룹니다.
1-1, 1-2는 shard 내부 구조(segment, merge)를 먼저 설명합니다. 뒤의 세 글(1-3, 1-4, 1-5)은 이 내용을 전제로 하고, `labs/_datagen/`의 같은 synthetic 로그 데이터셋을 이어서 씁니다.

- 폴더: `src/content/docs/data/` (0-1 A안: 기존 AD URL은 유지하고 새 컬렉션은 문제 축 폴더에 둠)
- labs: `labs/data/`
- sidebar: `astro.config.mjs`에 "데이터 설계" 그룹(`autogenerate: { directory: 'data' }`)을 최상위 첫 번째로 추가했습니다(01, 02 발행과 함께, 2026-11-25).

---

## 1-1. Shard 안의 Lucene: segment가 생기고 사라지기까지

상태: `발행` (2026-11-25)
파일: `data/01-segments.md`, `labs/data/segments-and-merge/`

- 답하는 질문: 넣은 문서가 왜 바로 검색되지 않나, update만 했는데 디스크가 왜 늘어나나, merge 뒤에도 `store.size`가 왜 그대로인가, refresh와 flush와 commit은 무엇이 다른가
- 실측(ECH 9.5.5): `refresh_interval` 미설정/`1s`/`30s`/`-1` 비교(2회), 반복 update와 `only_expunge_deletes`(replica 0개, 1개), `_disk_usage`
- 소스로 확인한 것: `flush_threshold_age` 1m, indexing buffer 압박 시 segment 쓰기, 유휴 shard flush 5m, compound file 기준, `__soft_deletes`
- 발행 전 사실검증: 공식 문서, 9.5.5 소스, 로컬 9.5.5 재현으로 다시 확인하고 반영(2026-11-25)

## 1-2. Merge와 force merge: 언제 하고 언제 하지 말아야 하나

상태: `발행` (2026-11-25)
파일: `data/02-merge-and-force-merge.md`, `labs/data/segments-and-merge/`

- 답하는 질문: merge policy는 무엇이 다른가, merge가 indexing을 늦추는 조건, force merge를 해도 되는 때와 하면 안 되는 때, 디스크와 snapshot 영향
- 기존 실험(ECH 9.5.5) 재검토: 생성 시 매핑 두 조건에서 병합된 누적 문서 수의 비율은 3.09배와 2.35배였다. 정책은 코드와 매핑에서 추론했다. 서로 다른 두 인덱스에서 기본 샤드의 관측 최대 크기는 시작 크기의 2.96배와 2.46배였다. 복제본 효과를 분리한 반복이 아니다. 한 스냅샷 계열에서만 병합 직후 전체가 새 파일이었다. 384차원 3만 건 kNN 요약에서 40개와 1개의 평균 차이는 0.3ms와 1.1ms였고 p99의 방향은 달랐다.
- 새 실험(자체 관리형 9.6.0 Basic): [두 노드에서 각각 같은 입력으로 확인](../../labs/data/merge-targets/README.ko.md)했다. 병합 목표가 2와 1일 때 실제 파일과 세그먼트를 대조했다. 직후 저장 통계만으로 절감량을 판정하지 않는다.
- 남은 연구 범위: 대형 벡터 인덱스에서의 응답 시간과 검색 품질. 기존 질의별 응답은 없어 요약값의 범위만 본문에 남겼다.
- 소스와 배포 조건: 9.5.5와 9.6.0에서 샤드 시작 시 매핑 판정과 자동 병합의 크기 설정을 확인했다. Serverless의 수동 강제 병합 제한과 Enterprise의 검색 가능한 스냅샷을 구분한다.
- 2026-12-21 [한영 재심 기록](../reviews/evidence-103/merge-targets-review.md)

---

## 1-3. 로그 저장 용량은 무엇과 비교해 몇 % 줄어드는가

2026-12-23 개정. 저장 담당자는 정렬을 지정하면 시각도 따라오는가? 중복 없는 배열에서도 담당자가 달라질 수 있는가? 기존 압축 대비 비용과 별도로 [빈자리 비교](../../labs/editorial-103/recovery-and-arrays/README.ko.md)로 전환 여부를 판단한다. 앱이 읽는 위치와 길이, 정렬 필드와 방향을 남긴다. 과거 Basic·Hosted 개별 응답, 운영 앱 결과와 codec 내부 알고리즘의 버전 경계는 확인 필요.

2026-12-21 [개정 검토](../reviews/evidence-103/batch-footprint-review.md). 현재 codec을 기준으로 절감률을 다시 계산하고 원문을 읽는 프로그램의 결과를 비교한다. 단일 필드의 보존을 전체 문서로 확대하지 않는다. 고카디널리티 두 회차는 CPU 시간의 순서가 달라 운영 비용 판단을 보류했다.

상태: `발행` (2026-11-26)
파일: `data/03-storage-footprint.md`, `labs/data/storage-footprint/`

2026-12-22 개정. 배열 순서를 유지해도 최상위 키를 그대로 찾을 수 있는가? 기존 압축 설정과 앱의 실제 출력으로 [전환 여부를 다시 검토](../reviews/evidence-103/batch-footprint-review.md)한다.

- 실측(로컬 9.5.5 단일 노드, trial): 5개 설정 x 4개 데이터셋(1천만 건 대신 10만에서 30만 건) x 2회, `_disk_usage`, `_source` 차이
- 소스로 확인한 것: 라이선스 fallback(`LogsdbIndexModeSettingsProvider.java`, `LogsdbLicenseService.java`), template으로 줄 때만 `host.name` 정렬
- 남은 확인: 운영 하드웨어에서의 적재 비용 차이, 객체 배열 비율 축(fidelity 예시로 대체)

### 이 글이 답하는 질문

- logsdb를 켜면 디스크가 얼마나 줄어드나. 무엇과 비교한 숫자인가
- best_compression, synthetic source, logsdb, columnar 모드는 각각 무엇을 줄이고 무엇을 잃나
- 보관 기간을 늘리고 싶을 때 어떤 설정부터 바꿔야 하나
- 우리 데이터에서 절감률을 미리 가늠하려면 무엇을 측정해야 하나

### 독자와 전제

- 로그 보관 기간과 디스크 비용을 같이 고민하는 운영자, sizing을 하는 도입 담당자
- 기준: Elasticsearch 9.x 최신 patch. columnar 모드는 문서상 일부 항목이 9.5 preview, 다수가 planned로 표기되어 있으므로 실험 시점 상태를 다시 확인

### 범위

다룸:

- 같은 데이터를 5가지 조합으로 적재해 비교: standard + default codec, standard + best_compression, standard + synthetic source, logsdb, logsdb_columnar
- 데이터 특성(host cardinality, 필드 수, message 길이, 배열과 객체 비율)에 따라 절감률이 어떻게 달라지는지
- 절감과 맞바꾸는 것: `_source` 충실도(객체 배열 묶음, unmapped 필드, 배열 순서), 매핑 제약, indexing 처리량, 조회 지연
- 공개 자료의 절감률 수치를 읽을 때 baseline을 확인하는 법

다루지 않음:

- 가격과 라이선스 비용 계산
- 특정 제품과의 경쟁 비교

### 목차 초안

1. 업무 문제: "보관 기간을 두 배로 늘리면 디스크가 두 배 필요한가"
2. 비교의 함정: 절감률은 항상 baseline과 함께 읽어야 한다
3. 저장 공간을 차지하는 요소: inverted index, doc values, stored `_source`, points (`_disk_usage`로 필드별 분해)
4. 설정 조합별 설계 결정과 trade-off
5. 구현: index template과 `logs@custom` component template 예시
6. 검증: labs 실측 결과 표와 해석
7. 운영 고려사항: 기존 data stream 전환 시 rollover 이후부터 적용, 통합(integration) data stream 적용 방법, 전환 전 `_source` 소비자 점검
8. 판단 기준 요약

### labs 실험 설계

- 데이터: `labs/_datagen/`로 생성. 기본 1천만 문서. 아래 축을 바꾼 데이터셋 3~4종
  - 저 cardinality(host 50) / 고 cardinality(host 5만)
  - 필드 20개 / 200개
  - message 평균 200B / 2KB
  - 객체 배열 포함 여부
- 조합: 위 5가지 index 설정
- 절차: 같은 순서로 bulk 적재, refresh 후 측정, `_forcemerge?max_num_segments=1` 후 다시 측정
- 지표:
  - `store.size`, 문서당 bytes
  - `_disk_usage` API의 필드별 분해
  - 적재 처리량(docs/s), 적재 중 CPU
  - 조회 지연: term filter, range + terms aggregation, `_source` fetch 100건
  - `_source` 차이: 같은 문서를 각 조합에서 꺼내 원본과 diff
- 반복: 조합별 2회 이상
- 산출물: `results/*.csv`, 결과 요약 표, 재현 스크립트

### 공식 출처

- [Logs data streams](https://www.elastic.co/docs/manage-data/data-store/data-streams/logs-data-stream)
- [Configure a logs data stream](https://www.elastic.co/docs/manage-data/data-store/data-streams/logs-data-stream-configure)
- [Enable logsdb for integrations](https://www.elastic.co/docs/manage-data/data-store/data-streams/logs-data-stream-integrations)
- [_source field](https://www.elastic.co/docs/reference/elasticsearch/mapping-reference/mapping-source-field)
- [Columnar index mode](https://www.elastic.co/docs/reference/elasticsearch/columnar)
- [Analyze the index disk usage API](https://www.elastic.co/docs/api/elasticsearch/operation/operation-indices-disk-usage)
- Search Labs: [LogsDB index mode](https://www.elastic.co/search-labs/blog/elasticsearch-logsdb-index-mode)
- Search Labs: [Columnar storage](https://www.elastic.co/search-labs/blog/elasticsearch-columnar-storage)

### 확인할 사실

- [x] `logs-*-*` data stream에서 logsdb가 기본으로 켜지는 조건(버전, 배포 형태, 라이선스)
- [x] synthetic source를 쓸 수 있는 라이선스 조건과, 조건이 안 될 때의 동작
- [x] logsdb의 기본 index sorting 필드와 `index.mapping.synthetic_source_keep` 기본값
- [x] columnar 모드의 버전별, 배포 형태별 상태(preview, planned)와 라이선스에 따른 `_source` 모드
- [x] 공식 문서와 Labs 글에 나오는 절감률 수치의 baseline(index mode, codec)
- [ ] best_compression 사용 시 압축 알고리즘(zstd 적용 버전) (글 범위에서 뺌. codec 비교는 `best_compression`과 `default`만 다룸)

### 작업 항목

- [x] 0-3의 공통 datagen이 위 데이터 축을 모두 지원하도록 구현 (`labs/_datagen/loggen.py`)
- [x] 5개 조합의 index template 작성, 라이선스가 필요한 조합은 trial로 실행하고 README에 명시
- [x] 측정 스크립트 작성 및 2회 이상 실행
- [x] 결과 표 작성, 실측과 예시 구분
- [x] `_source` diff 예시 1~2개 선정해 본문에 수록
- [x] 초안 작성 → [공통 체크리스트](../ARTICLE-CHECKLIST.md)

---

### 2026-12-22 요점 재심

현재 codec과 원문 저장 방식을 예산의 기준으로 남긴다. 병합 후 크기와 앱이 실제로 읽는 첫 값을 대조하고, 필드 하나만 보존했을 때 다른 필드의 순서가 달라지는지 확인한다. 샤드 수와 처리량 판단은 다음 글에서 다룬다. [후속 검증](../reviews/evidence-103/batch-footprint-review.md)

## 1-4. Shard 수와 크기, bulk 형태를 어떻게 정할 것인가

2026-12-23 개정. 저장 크기를 추정한 뒤 적재 담당자가 요청량을 늘리기 전에 실패 항목을 가려낸다. HTTP 200이면 전부 성공했는가? 409와 같은 문서 수만으로 중복을 확정할 수 있는가? [비교 원본](../../labs/editorial-103/bulk-and-deletes/README.ko.md)의 요청 순서와 문서 값을 연결해 재시도 목록을 남긴다. 기존 라우팅 실험은 사본 수를 다뤘다. 이번에는 같은 인덱스와 기본 라우팅에서 한 ID의 값만 바꾼다. 당시 ILM logs 정책 응답과 운영 부하에서의 최적 크기는 확인 필요.

2026-12-21 재심. 아래 3노드 계획과 단일 노드 결과를 구별한다. 공용 구성의 권한은 검색 필터와 따로 검증한다. [대조 기록](../reviews/evidence-103/batch-bulk-review.md)

2026-12-22 개정. 데이터 설계 04에서 공용 구성을 택할 담당자는 역할별 예상 ID와 조회 결과, 재시도 뒤 같은 ID가 남은 샤드를 기록한다. 처리량이 늘어도 다른 고객의 문서가 보이거나 사본이 남으면 전환을 미룬다.

상태: `발행` (2026-11-26)
파일: `data/04-shards-and-bulk.md`, `labs/data/shards-and-bulk/`

- 실측(로컬 9.5.5 단일 노드): 실험 A 1·2회차는 primary 1·5·20개, 3회차는 1개만 추가, 실험 B 2회, 실험 C 1회. 3노드 구성은 쓰지 않음
- 남은 확인: 다중 노드에서 write queue 편중 재현

### 이 글이 답하는 질문

- primary shard는 몇 개로 잡아야 하나. 크기 기준은 무엇인가
- bulk 요청은 몇 건, 몇 MB로 보내야 하나. 작게 자주 보내면 무엇이 비싸지나
- tenant나 dataset마다 data stream을 나누면 shard가 얼마나 늘어나나
- 특정 노드만 느리거나 바쁠 때 무엇부터 봐야 하나

### 독자와 전제

- 인덱스 설계를 정하는 도입 담당자, indexing 지연을 겪는 운영자
- 기준: Elasticsearch 9.x, self-managed와 ECH 위주. Serverless의 자동 sharding은 차이만 짧게 언급

### 범위

다룸:

- shard 크기와 개수 기준(공식 가이드), 노드당 shard 수 제한
- bulk 크기와 shard 수의 조합이 처리량과 CPU에 미치는 영향
- multi-tenant 설계 3가지: tenant별 data stream, 공용 data stream + tenant 필드, routing
- hot spotting 진단 순서: shard 크기 편차, write load, 노드 자원

다루지 않음:

- 검색 쪽 shard 튜닝 상세(3-3과 6장으로)

### 목차 초안

1. 업무 문제: "처음 정한 shard 수를 몇 년째 그대로 쓰고 있다"
2. shard가 비용이 되는 지점: 요청 분산, cluster state, 노드당 한도
3. bulk와 shard의 관계: 한 bulk가 여러 shard로 쪼개지는 구조
4. 설계 결정: shard 크기 목표, rollover 조건, bulk 크기
5. multi-tenant 설계 비교 표
6. 검증: labs 실측
7. 운영: hot spotting 진단 순서, 노드당 shard 한도에 다가갈 때의 신호
8. 판단 기준 요약

### labs 실험 설계

- 환경: 3노드 docker compose (`labs/_env/`)
- 실험 A, bulk와 shard:
  - primary 1 / 5 / 20, bulk 크기 1 / 10 / 100 / 1,000 / 5,000 문서
  - 지표: docs/s, 노드 CPU, write thread pool queue와 rejected, 요청 지연
- 실험 B, multi-tenant:
  - tenant 100 × dataset 3을 별도 data stream으로 만든 경우와 공용 data stream + tenant 필드
  - 지표: 총 shard 수, cluster state 크기, tenant 단일 조회 지연
- 실험 C, hot spotting 재현:
  - 한 data stream에 쓰기를 몰고, shard 크기가 불균형한 상태를 만들어 `_cat/shards`, `_nodes/stats`로 진단하는 과정 기록
- 산출물: 결과 CSV, 진단 명령 모음

### 공식 출처

- [Size your shards](https://www.elastic.co/docs/deploy-manage/production-guidance/optimize-performance/size-shards)
- [Tune for indexing speed](https://www.elastic.co/docs/deploy-manage/production-guidance/optimize-performance/indexing-speed)
- [Hot spotting](https://www.elastic.co/docs/troubleshoot/elasticsearch/hotspotting)
- [Total number of shards for an index on a single node exceeded](https://www.elastic.co/docs/troubleshoot/elasticsearch/increase-shard-limit)

### 확인할 사실

- [x] 현재 공식 문서의 shard 크기 권장 범위와 문서 수 기준
- [x] `cluster.max_shards_per_node` 기본값과 tier별 적용 방식
- [x] data stream rollover 기본 조건(관리형 lifecycle과 ILM 각각)
- [x] bulk 크기에 대한 공식 권장(문서 수가 아니라 크기 기준인지)
- [x] Serverless 자동 sharding의 공개 문서 범위

### 작업 항목

- [x] 실험 A, B, C 스크립트 작성과 실행
- [x] multi-tenant 비교 표 작성
- [x] hot spotting 진단 순서를 체크리스트로 정리
- [x] 초안 작성 → [공통 체크리스트](../ARTICLE-CHECKLIST.md)

---

## 1-5. 오래된 데이터는 어디에 보관하고 어떻게 조회할 것인가

2026-12-21 [기존 글 재검토](../reviews/evidence-103/batch-tier-review.md). 용량과 샤드 배치를 결정한 운영자가 드물게 보는 로그를 언제 옮길지 정한다. 탐지 룰의 첫 실행이 늦어지는가? 실패한 샤드가 없어도 대상이 빠지는가? [Search API](https://www.elastic.co/docs/api/elasticsearch/operation/operation-search)의 allow_no_indices와 expand_wildcards, [이름 확인](https://www.elastic.co/docs/api/elasticsearch/operation/operation-indices-resolve-index)의 all을 대조한다. [두 장부 실험](../../labs/editorial-103/search-scope/)에서 이전 장부를 닫자 새 장부만 남았다. 완전성은 필수 목록에, 기한은 첫 실행 기록에 대조하고 실제 복원 절차는 운영 08에서 확인한다.

상태: `발행` (2026-11-26)
파일: `data/05-tiers-and-retention.md`, `labs/data/tiers-and-retention/`

- 실측(로컬 9.5.5 단일 노드, shared cache 1GB, `fs` repository): mount 방식별 크기와 조회 지연 2회, ILM 전환 단계, regular index 복원, `_tier` 제외(Query DSL, ES|QL filter)
- ECH S3 첫 조회는 두 기록을 확인했다. MinIO와 다중 노드의 실제 frozen 재시작은 확인 필요

### 이 글이 답하는 질문

- 1년치 데이터를 싸게 보관하면서도 검색할 수 있나
- hot, warm, cold, frozen은 각각 언제 쓰나. frozen을 쓰면 무엇이 달라지나
- frozen 데이터를 query나 탐지 rule이 건드릴 때 어떤 실패가 생기고 어떻게 피하나
- snapshot repository를 운영할 때 지켜야 할 것은 무엇인가
- frozen보다 더 싸게, 검색은 거의 안 하는 데이터는 어떻게 하나

### 독자와 전제

- 장기 보관 요구가 있는 운영자, 규제 산업의 보관 정책 담당자
- 기준: Elasticsearch 9.x, self-managed는 S3 호환 저장소, ECH 비교는 차이점만

### 범위

다룸:

- tier별 역할과 선택 기준, ILM 정책 설계
- fully mounted와 partially mounted searchable snapshot의 차이
- frozen 조회 지연(첫 조회와 반복), 샤드 할당 제외와 실제 재시작의 차이
- query와 탐지 rule에서 cold, frozen 데이터를 제외하는 방법
- snapshot repository 운영 규칙: 여러 클러스터의 쓰기 금지, read-only 등록, 저장소 점검 시 SLM과 ILM 처리
- frozen 이후 보관 대안(공개 Labs 글 범위)

다루지 않음:

- 특정 제품과의 비교
- 클라우드 저장소 가격

### 목차 초안

1. 업무 문제: "최근 2주는 자주, 1년은 가끔, 3년은 감사 때만 본다"
2. tier별 비용과 조회 특성
3. 설계 결정: ILM 단계와 min_age, searchable snapshot 종류
4. 구현: ILM 정책, repository 등록 예시
5. 검증: frozen 조회 지연 실측, 재시작 시나리오
6. 운영: frozen을 피해야 할 query와 rule, repository 운영 규칙, 복원 절차
7. 판단 기준 요약

### labs 실험 설계

- 환경: `labs/_env/` + MinIO
- ILM을 분 단위로 줄여 hot → frozen 이동을 빠르게 재현
- 측정:
  - 같은 query를 hot, cold(fully mounted), frozen(partially mounted)에서 실행. 첫 실행과 반복 실행 지연
  - frozen 노드 재시작 중 넓은 index pattern query와 tier 제외 query의 결과 비교
- 복원: searchable snapshot을 일반 index로 복원하는 절차와 소요 시간
- 산출물: ILM 정책, 측정 결과, 절차 기록

### 공식 출처

- [Data tiers](https://www.elastic.co/docs/manage-data/lifecycle/data-tiers)
- [ILM searchable snapshot action](https://www.elastic.co/docs/reference/elasticsearch/index-lifecycle-actions/ilm-searchable-snapshot)
- [Searchable snapshots](https://www.elastic.co/docs/deploy-manage/tools/snapshot-and-restore/searchable-snapshots)
- [Snapshot and restore](https://www.elastic.co/docs/deploy-manage/tools/snapshot-and-restore)
- [Restore searchable snapshot data to a regular index](https://www.elastic.co/docs/deploy-manage/tools/snapshot-and-restore/restore-searchable-snapshot-to-regular-index)
- [Security: Set rule data sources](https://www.elastic.co/docs/solutions/security/detect-and-alert/set-rule-data-sources)
- Search Labs: [S3 Glacier archiving with Deepfreeze](https://www.elastic.co/search-labs/blog/s3-glacier-archiving-elasticsearch-deepfreeze)

### 확인할 사실

- [x] frozen tier 사용 가능 라이선스 조건
- [x] partially mounted index의 로컬 캐시 크기 설정과 기본값
- [x] ILM searchable snapshot action의 force merge 관련 옵션과 기본값
- [x] 한 repository에 여러 클러스터가 쓰면 안 된다는 공식 문구와 read-only 등록 방법
- [x] query에서 tier를 제외하는 공식 방법(`_tier` 필드 등)과 ES|QL에서의 동작
- [x] Deepfreeze의 지원 상태(공식 기능인지, 공개 도구인지)

### 작업 항목

- [ ] MinIO 포함 compose 구성 (하지 않음. 같은 디스크의 `fs` repository로 측정하고 object storage 지연은 남은 확인으로 둠)
- [x] 측정 스크립트와 재시작 시나리오 작성, 실행
- [x] repository 운영 규칙을 공식 문구 기준으로 정리
- [x] 초안 작성 → [공통 체크리스트](../ARTICLE-CHECKLIST.md)

## 1-6. 한도를 넘은 로그를 다시 받을 것인가

2026-12-23 · 필수 코드가 배열이면 존재 여부와 모든 값의 조회 가능 여부가 같은가? 생성 버전에 따라 제한이 달라지는가? 05에서 보관 대상을 정한 담당자는 [배열 시험](../../labs/editorial-103/clock-and-arrays/)처럼 ID별로 원문과 검색값의 차이를 남긴다. [버전 예외 및 확인 필요 항목](../reviews/evidence-103/batch-fieldcopy-review.md)을 확인하고 복구 원문이 없으면 재처리를 보류한다.

2026-12-22 개정 검토. [06](../reviews/evidence-103/batch-fieldcopy-review.md)에서 매핑 생성과 첫 쓰기 시간을 더해 비교했다. 재색인한 문서 수가 같을 때도 필수 값별 검색 ID를 확인한다.

2026-12-22 [필드 한도 재심](../reviews/evidence-103/batch-mapper-review.md). 보존 원문을 확보한 수집 운영자가 키를 고정할지 정한다. 한 문서에서 무시된 이름이 여럿이면 몇 건인가? 정확한 값만 찾으면 되는가? 첫 키와 마지막 키의 일치 ID, 분석 검색의 필요 여부와 재전송 보류 이유를 남긴다. 05의 보관 기간과 07의 시계열 식별은 바꾸지 않는다.

2026-12-21 [기존 글 개정 검토](../reviews/evidence-103/batch-fields-review.md). 기존 05까지의 계획에 빠진 범위를 소급해 적었다. 처음 작성할 때의 계획은 확인하지 못했다.

수집 운영자는 보존 기한 안에 원문을 다시 얻을 수 있는지 05에서 확인한다. 201이 가리키는 저장소는 어디인가? 한도만 높이면 과거 ID도 필수 키로 찾을 수 있는가? 새 키가 계속 생기는 입력은 어떻게 바꿀까? 03의 원문 재구성이나 04의 샤드 수를 이 결과로 정하지 않는다. 필수 키와 과거·신규 ID별 일치 여부, 실패 원인, 재처리 범위를 남긴다. 07의 시계열 차원 선택은 별도로 검토한다.

- [한도 설정](https://www.elastic.co/docs/reference/elasticsearch/index-settings/mapping-limit)의 매퍼 수와 [실패 저장소](https://www.elastic.co/docs/manage-data/data-store/data-streams/failure-store)의 응답을 구별한다. [logsdb](https://www.elastic.co/docs/manage-data/data-store/data-streams/logs-data-stream-configure)의 원문 보존 방식과 [구독표](https://www.elastic.co/subscriptions)를 대조한다.
- [x] [기존 결과](../../labs/data/mappings-and-fields/results/)의 키 표본, [새 실험](../../labs/editorial-103/keep-matches/)의 한도 변경과 같은 ID 재처리를 구별한다.
- [ ] 확인 필요. 대량 입력의 항목별 실패와 마지막 키의 누락 원인을 확인한다. 단일 노드의 시간을 운영 권고치로 쓰지 않는다.

## 1-7. 디스크별 측정값과 재처리

2026-12-21 [기존 원고 개정](../reviews/evidence-103/batch-time-review.md). 최초 기획은 미확인이다. 06에서 확인한 필드가 실제로 기기를 구분하는 차원인가? 같은 시각의 409를 재시도로 처리해도 되는가? 수집기 복구 담당자는 쓰기 응답과 원본을 항목별로 맞춰 다시 보낼 기기·시각 목록을 남긴다. 05의 보존 기한과 수집 05의 송신 기록은 따로 확인한다.

- [시계열 식별](https://www.elastic.co/docs/manage-data/data-store/data-streams/time-series-data-stream-tsds), [쓰기 시간 범위](https://www.elastic.co/docs/manage-data/data-store/data-streams/time-bound-tsds), [실패 저장소](https://www.elastic.co/docs/manage-data/data-store/data-streams/failure-store)의 201과 [요약 방식](https://www.elastic.co/docs/manage-data/data-store/data-streams/downsampling-concepts), [ILM 원본 교체](https://www.elastic.co/docs/reference/elasticsearch/index-lifecycle-actions/ilm-downsample), [구독표](https://www.elastic.co/subscriptions)를 구분한다.
- [x] [기존 실험](../../labs/data/time-series/results/)의 미측정 칸을 바로잡고 [새 비교](../../labs/editorial-103/series-and-filters/)에서 같은 입력의 차원만 바꿔 항목별 상태와 저장값을 확인했다.
- [ ] 확인 필요. 과거 30일 입력의 설정 해제 대조군, counter 초기화 경계와 장기 용량 산정은 남았다.

### 05 보완 · 2026-12-22

감사 기한을 지키려면 첫 룰 실행의 완료 시각과 대상 장부를 함께 대조한다. [열린 인덱스 두 곳의 숨김 시험](../../labs/editorial-103/scope-recheck/)은 [Search API](https://www.elastic.co/docs/api/elasticsearch/operation/operation-search)의 expand_wildcards를 바꿨다. [보관 기록과 전환 제약](../reviews/evidence-103/batch-retcheck-review.md)에서 실제 노드 재시작과 각 반복 시간 원본은 확인 필요.

### 1-7 보완 · 2026-12-23

[최고치의 시각](../reviews/evidence-103/batch-gauges-review.md). 차원으로 기기를 구분한 뒤 조사에 필요한 시간 해상도를 정한다. 어느 기기가 먼저 급증했나? 5분 요약만 남겨도 그 순서를 알 수 있나? 원본과 요약의 분별 최고치를 나란히 남기고 원본 보관 기한을 05로 넘긴다.

- [x] 시계열 차원·시각, 쓰기 종료 제외, 실패 저장소의 201, ILM 원본 교체, 재요약 간격의 배수 조건을 확인했다. API 직접 실행에서는 원본을 유지했다.
- [ ] 확인 필요. 기존 30일 대조군과 counter 초기화, 장기 용량 외에 실제 ILM 전환과 12분 재요약 오류는 이번 비교로 확인하지 않았다.

### 1-5 재검토 · 2026-12-23

지난달 장부를 읽는 룰의 운영자는 04에서 확인한 샤드 배치와 검색 범위를 구별한다. 샤드가 그대로면 조회 결과도 같을까? 필터를 걸고 실패가 없어도 장부가 빠질까? [선호 티어 순서 시험](../../labs/editorial-103/tier-and-synonym/)은 일반 인덱스 한 곳에서 전체와 필터의 ID를 대조했다. 스냅샷을 실제로 읽는 첫 실행의 기한은 확인 필요. [사실 목록 재심](../reviews/evidence-103/batch-retcheck-review.md)

### 2026-12-24 개정 범위

03에서는 기존 압축과 앱 조회 결과를 보관 예산표에 적는다. 06의 재처리 대상은 문서 존재가 아니라 필수 값별로 찾은 ID와 원문의 차이로 정한다. [대조 근거](../reviews/evidence-103/batch64-review.md)

### 2026-12-24 후속 점검

03의 저장량에서 04의 샤드별 크기와 쓰기 분포를 구한다. 총량이 같아도 rollover 조건이 갈리므로 최대 샤드 크기와 전환 시점을 05의 보관 계획에 넘긴다. [근거와 반례](../reviews/evidence-103/batch70-review.md)

### 2026-12-24 후속 점검

06에서 검색에 필요한 필드를 확인한 뒤 07에서는 시계열을 구별할 차원을 고른다. 기기별 측정값 하나에 여러 쓰기 시도가 있을 때 원장과 대조한 복구 목록으로 마무리한다. [근거와 반례](../reviews/evidence-103/batch71-review.md)

### 2026-12-24 · 04 후속 검토

03의 용량 추정 뒤 쓰기 분포를 확인할 때 최초 요청의 routing과 재시도 키, 전체 검색의 ID별 사본 수도 함께 남긴다. 필수 설정으로 누락을 막아도 다른 샤드로 보낸 오기는 성공했다. 현재 인덱스의 수명주기와 전환 조건을 확인해 05의 보관 설계로 넘긴다. [두 회차와 적용 한계](../reviews/evidence-103/batch86-review.md)

### 2026-12-24 · 06 후속 검토

04에서 쓰기 대상을 확인한 뒤 06에서는 다음 세대의 설정과 기존 문서의 검색 결과를 나눠 기록한다. 필드를 나중에 추가했다면 무시된 필드가 없어도 필수 값별로 이전 문서 ID를 다시 확인한다. [매핑 예외와 복구 결과](../reviews/evidence-103/batch87-review.md)

### 2026-12-24 · 03 후속 검토

02에서 병합 조건을 맞춘 뒤 03에서 현재 압축 설정을 분모로 고른다. 원문을 저장하는 설정이어도 앱이 읽는 객체가 같은지 GET으로 대조한다. 적용한 설정과 앱별 출력이 다음 검토의 기준이다. [Basic에서 확인한 예외](../reviews/evidence-103/batch88-review.md)

### 2026-12-25 · 07 지연 측정값 복구

06에서 확인한 차원이 같아도 생산자 시각과 저장 정밀도가 다르면 별개의 측정이 빠질 수 있다. 재전송과 누락을 분리해 재처리 목록에 원본 시각과 값을 남긴다. 05의 보관 기간을 정할 때 원본이 필요한 조사 기간을 함께 기록한다. [정밀도와 쓰기 범위](../reviews/evidence-103/batch89-review.md)

### 2026-12-25 · 05 보관 이전

04에서 정한 배치가 감사에 필요한 범위까지 충족하는지 확인한다. 필수 장부와 실제 조회한 인덱스·문서 ID, 첫 실행의 완료 시각과 기한을 나란히 남긴다. [같은 ID가 다른 장부에서 나온 사례](../reviews/evidence-103/batch92-review.md)처럼 범위가 다르거나 첫 실행이 늦으면 이전을 보류한다. 06에서 필드별 저장 방식을 검토한다.

### 2026-12-25 · 03의 보관 기간과 앱 호환성

로그 운영자는 현재 코덱으로도 두 배 기간을 감당할 수 있는지, 배열이 남아도 앱에서 이름과 시간을 제대로 짝짓는지 묻는다. 02의 병합 조건을 맞춰 문서당 primary 바이트와 각 앱의 입력·출력을 남긴다. 둘 중 하나라도 목표를 놓치면 전환을 보류한다. 05에서 다룰 티어별 비용은 별도다. [검산과 반례](../reviews/evidence-103/batch101-review.md)
