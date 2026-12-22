# 데이터 설계 05 · 보관 위치를 바꾸기 전 확인할 기한

## 개정 전 기록 · 2026-12-22 14:33:20 KST 시작

- V01 data/05-tiers-and-retention.md [이전 판정](batch-tier-review.md), [기획](../../collections/01-data-design.md), [한국어 색인](../../../src/content/docs/data/index.md), [영어 색인](../../../src/content/docs/en/data/index.md)과 양쪽 본문을 475588f 기준으로 대조한다. 주 브랜치와 권리 고지 차이는 통합 검토를 따른다.
- V02 data/05-tiers-and-retention.md 월말 감사를 맡은 보관 정책 담당자가 스냅샷만 남길지 결정한다. 매년 한 번이라도 복원을 기다릴 수 있는가? 첫 검색 시간에 복원 시간도 들어 있는가? 이전 직후 빠진 장부는 언제 재조회할까? 03의 크기와 04의 배치가 같아도 검색 가능해지는 기한이 다르다. 복구 훈련 자체는 운영 08에 남긴다. 노드 절감액과 최악 지연은 추정하지 않는다.
- V03 data/05-tiers-and-retention.md 시리즈는 샤드 안에서 데이터가 쌓이는 방식을 출발점으로 삼고, 07에서 시간대별 메트릭을 보관하거나 재처리할 기준을 정한다. 두 색인의 05와 지연·룰 FAQ가 같은 언어의 대표 원고로 연결된다. 직접 진입 시 룰의 조회 기간과 마감부터 정하고 티어별 첫 실행 완료 시각과 필수 장부 대조표를 남긴다. 06에서 필드가 매핑되지 않아 필요한 검색이 실패하는지도 확인한다. 복구와 경보는 도입의 관련 글로 이어진다.

## 수치와 범위 재심 · 2026-12-22

- [실험 환경과 원본](../../../labs/data/tiers-and-retention/)에서 로컬 9.5.5 한 노드, trial, 힙·캐시 각 1GB, fs를 확인했다. vCPU 1은 해당 환경 표에서 확인할 수 없어 양쪽에서 뺐다. run.py와 setup.jsonl의 100만 건, bytes=mb의 110·110·0, 생성 3.2초와 마운트 0.5·0.3초, restore.jsonl의 원본 이름·복원 3.2초와 100만 건·110을 각각 대조했다. ECH의 ech_s3.js는 입력 기본값만 100만 건이다. latency_ech_s3.jsonl은 세 인덱스의 전체 건수를 입증하지 않아 단정을 거뒀다. 해당 파일의 첫 행에서 9.5.5 서울, hot 두 대, frozen 한 대 4GB, S3, 생성·마운트 3.5·1.3·1.2초를 확인했다.
- 두 생성기의 요청 캐시 해제, 오류 문서 100건 요청, 최초와 이후 열 번의 중앙값을 확인했다. 양쪽 지연 표를 원본 순서에서 요청별로 묶어 대조한 뒤 [검산기](../../../labs/editorial-103/timings.py)를 두 번 실행했다. 언어별 72개 표시값 모두 일치하고 검산 결과 차이는 0이다. 로컬 36개는 클라이언트 시간 반올림, ECH 36개는 서버 took이다. ECH의 첫 100건에서 서버 1,832·1,789ms와 콘솔 1,886·1,854ms를 구별했다. 로컬 각 7회·115,769,344바이트, 영역당 16 MiB와 ECH 누적 7→14회·116,895,744→233,791,488바이트를 확인했다. 개별 반복 표본이 없어 중앙값 자체는 재계산하지 못했다.
- run.py에서 ILM 5초·10만 건·20초, 12만 건 입력 전 시작, 2초 대기를 확인했다. ilm.jsonl의 21.1·25.2·51.4·55.4·61.4·65.5·71.5·73.5초를 반올림해 교체 단계와 대조했다. tier.jsonl에서 전체 샤드 3개, 필터 후 1개 건너뜀, 같은 원본 두 벌을 확인했다. ECH의 마지막 행에는 실패 1/3과 필터 후 실패 0·건너뜀 1, ES|QL의 부분 결과 플래그가 남았다. 실제 누락 수는 미확인이다.
- [검색 가능 스냅샷](https://www.elastic.co/docs/deploy-manage/tools/snapshot-and-restore/searchable-snapshots)의 Enterprise, 기본 복제본 0과 전용 노드 캐시 90%·100GB 조건을 확인했다. 4,000과 400GB에 각각 3,900과 360GB다. [탐지 원본 설정](https://www.elastic.co/docs/solutions/security/detect-and-alert/set-rule-data-sources)의 hot 24시간 권고와 ML 예외를 구별했다. [ILM](https://www.elastic.co/docs/reference/elasticsearch/index-lifecycle-actions/ilm-searchable-snapshot)의 첫 작업 복제본 하나와 다음 단계 최소 연령 제약을 명시했다. 50gb·1d·14d·365d는 예제다. [9.5.0 릴리스](https://www.elastic.co/docs/release-notes/elasticsearch)와 [DLM](https://www.elastic.co/docs/manage-data/lifecycle/data-stream/dlm-searchable-snapshots)에서 Enterprise와 Serverless 제외, 생성 후 30일 예시와 대상 지정 뒤 취소 제약을 확인했다. [보존](https://www.elastic.co/docs/manage-data/lifecycle/data-stream)의 365일 예시는 generation_time 기준이다. [Deepfreeze](https://github.com/elastic/deepfreeze)의 지원 환경·요건과 라이선스에서 8.x·9.x, 서버리스 제외와 Elastic License 2.0을 확인했다. 특정 계약의 기술지원은 미확인이다.

## 편집 뒤 재심

- V06 data/05-tiers-and-retention.md [두 노드의 보관 응답](../../../labs/editorial-103/search-scope/)을 다시 검산했다. 닫힌 장부는 실패한 샤드 0개여도 누락됐다. 장부 두 곳의 a와 b가 돌아와야 범위 조건을 충족한다. 실험은 9.6.0 Basic 일반 인덱스로 실제 감사 완료와 룰 기한은 미확인이다.
- V10 data/05-tiers-and-retention.md 비용 책임자는 연간 조회 횟수가 적으니 스냅샷만 남기자고 할 수 있다. 단 한 번의 감사라도 복원 대기 시간을 감당할 수 없다면 이 선택을 철회하도록 도식을 바꿨다. 시니어 운영자는 반복 검색이 빠르니 이전하자고 할 수 있다. 첫 검색을 빼면 캐시 미스 지연을, 검색 뒤 룰 이력을 빼면 실제 마감을, 장부 대조를 빼면 닫힌 대상 누락을 판단할 수 없다. 세 근거를 확인할 때까지 이전을 보류한다.
2026-12-22 14:36:21 KST 편별 검토 종료

## 통합 재심 · 2026-12-22

[실험 계획과 두 원본](../../../labs/editorial-103/scope-recheck/) · [출처별 해시](batch-retcheck-sources.tsv) · [절별 독해](batch-retcheck-reader.jsonl) · [전이 응답](../../../labs/editorial-103/reader/transfer/)

열린 PR #100·101·102와 작업 트리를 대조했다. main 8261b4a와 기준 475588f에서 출처·문체·용어·보안 지침은 같았다. PR의 다섯 추가 항목과 제3자 자료 고지를 포함했다. 양 언어 색인의 대표 경로와 앞뒤 과제를 확인해 V03을 기록했다. V01·02·06·10을 개정 범위에서 재심했다. 전체 문헌·기존 실험 설계·권리·문체·요점·독자 검증을 마치지 않아 V04·05·07·08·09·11은 보류한다.

[Search API](https://www.elastic.co/docs/api/elasticsearch/operation/operation-search)의 expand_wildcards와 두 회차의 요청을 비교했다. 열린 두 인덱스 중 하나를 숨기자 a,b → b였고 open,hidden으로 바꾸거나 숨김을 해제하면 a,b가 돌아왔다. 실패 샤드는 매번 0개다. 범위가 맞더라도 실제 룰의 첫 실행 기한은 별개다. 지연 표의 한영 72개씩과 설정·시간 구분을 다시 검산해 C45를 확인했다. 보관한 ECH와 로컬 기록의 재계산을 새 실행으로 세지 않았다.

절별 5/6이 예상과 일치했다. 숨긴 장부의 소요 시간을 알 수 있느냐는 영어 문항에서 예상 U와 응답 N이 달랐다. 본문에 시간이 없다는 설명과 N이 양립하므로 문항이 모호하다. 점수를 사후 변경하지 않았다. 자유 답변에는 기한과 장부를 확인하는 행동이 나왔지만 반복 조회만으로 이전해도 되는지를 묻는 한국어 단답이 Y였다. 영어 단답과 한영 설명형은 N이었다. 모델 대리 시험이며 실제 초독자와 담당자 승인은 미확인이다. C26은 보류한다.

Chrome에서 한영 각각 320px·1280px의 일반 진입, 표 마지막 열, 도식, 언어 전환과 핵심 판단 직접 진입을 확인했다. 문서 가로 넘침이 없었다. 390px에서도 요점을 읽었다. 두 글에는 예측·초기화 버튼을 누르는 실습이 없다. 별도 실습 및 실제 초독자 확인으로 확대하지 않는다.
