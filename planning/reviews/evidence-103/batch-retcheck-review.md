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

## 2026-12-23 · 선호 티어와 실제 조회 범위

- V08 data/05-tiers-and-retention.md 매시간 지난달 로그를 읽는 운영자의 판단을 먼저 읽었다. 이전 보류를 첫 문장에 두고 첫 실행 기한과 장부 누락을 독립 조건으로 유지했다. 한영 모두 예시의 최소 연령을 ILM 롤오버 기준 14일·365일, DLM 전환은 생성 후 30일 경과, 보존은 유효 보존 기간과 generation_time으로 구별했다. ES|QL API 예와 룰 편집기의 제약을 나란히 놓았다. 가정한 warm 배치가 관측으로 읽히지 않도록 별도 단일 노드 결과를 붙였다.

09:36:54 개정 계획. 04의 배치 상태를 알고 있는 룰 운영자가 필터를 넣으면 어떤 장부가 빠지는지, 오류가 없으면 이전해도 되는지 판단한다. 06의 매핑 선택은 범위 밖이다. 기준 42f0ebc의 한영 색인과 [1-5](../../collections/01-data-design.md)를 대조했다.

C08 · [출처 ID와 원본](batch-retcheck-sources.tsv). 566과 223에서 자체 관리형 searchable snapshots는 Enterprise이며 전용 frozen 공유 캐시 기본값은 90%와 전체에서 100GB를 뺀 값 중 큰 쪽이다. 381의 force_merge_index와 force_merge_on_clone은 기본 true다. 224에서는 쓰기 클러스터 한 곳 외에는 readonly로 등록한다. 347의 전환은 Stack 9.5 이상이며 대상 표시 뒤에는 설정을 바꿔도 취소되지 않는다. 346에서 보존 기산점을 확인했다. 564의 AWS 예와 35의 Azure·GCP 지원 범위를 구분했다. 별도 도구의 지원 계약은 확인 필요다. [ILM 단계](https://www.elastic.co/docs/manage-data/lifecycle/index-lifecycle-management/index-lifecycle)와 [9.6.0 릴리스](https://www.elastic.co/docs/release-notes/elasticsearch)를 함께 대조했다.

운영 책임자가 반복 조회 시간만으로 승인하면 819의 첫 조회 1,832·1,789ms가 빠진다. timings.py로 양쪽 72개 표기값을 재검산했다. 시니어 담당자가 필터 후 성공만 확인하면 1469에서 is_partial이 false여도 partial-lab이 결과에 없다. 두 인덱스에 같은 원본이 있어 실제 누락량을 단정할 수도 없다. 396의 첫 선호와 529의 ES|QL·ML 룰별 제한을 대조했다. [새 시험 1636](../../../labs/editorial-103/tier-and-synonym/) 두 회차에서 동일 노드 안의 hot 필터 결과는 a, 없음, a였다. search-scope의 닫힌 장부는 기존 기록을 다시 검산했다. 필수 장부와 실제 기한이 모두 확인돼야 이전을 재심한다.

[문단 모델 시험](section49-retcheck-reader.jsonl) 3/6. 영어는 매번 찾았다고 인용하면서 U를 선택했다. 실제 기한을 알 수 있느냐는 두 질문은 U를 예상했으나 양쪽 모두 실행하지 않았다는 근거와 N을 냈다. 질문이 답할 수 있는지 묻고 있어 N도 타당하다. 원채점을 보존하고 후속에는 실제 기한을 지켰는지 직접 묻는다. 실제 독자와 변경한 핵심 판단의 독립 독해는 미확인이다. C06·12·13·21·26·42·43·44와 V04·05·07·09·11을 유지한다.

09:45:55~09:46:27 KST 두 글의 변경된 요점을 다시 시험했다. [자유 응답](../../../labs/editorial-103/reader/after.jsonl)에서 한국어는 기한·장부 확인을 언급했지만 승인 여부를 명시하지 않았다. 영어는 보류와 완료 시각만 짚었다. 첫 실행이 기한을 넘길 때 반복 조회만으로 승인할지 묻자 [단답](../../../labs/editorial-103/reader/transfer/responses.jsonl)은 한국어 Y, 영어 N, [설명형](../../../labs/editorial-103/reader/transfer/explain.jsonl)은 모두 N이었다. C26 보류.

Chrome 320·1280px 한영 일반 진입, 표 스크롤, 언어 전환, 요점 직접 진입을 확인했다. 처음에는 화면 검사에서 도식 수를 0으로 잘못 예상했다. 두 언어의 원본에서 한 개씩 확인한 뒤 동일 빌드에서 SVG 한 개와 가로 넘침 0을 확인했다. 390px 요점도 읽었다. 이 비교는 본문과 코드로 제공하며 조작형 웹 실습은 없다.

## 2026-12-25 · 장부와 필수 조건 재심

- V11 data/05-tiers-and-retention.md · 14·365일과 30일 기산점, 첫 조회와 반복 중앙값, 장부별 ID와 보류 조건을 대조했다. 한국어 제한 단답과 설명이 갈려 V09는 보류한다. 320·1280px 일반 진입·언어 전환·요점 링크와 직행·표를 확인했다. 별도 조작형 웹 실습은 없다. V04·05·07 및 실제 독자와 최종 승인은 미확인이다. [공식 근거·실험과 반론](batch92-review.md).

## 2026-12-26 · 단일 측정 범위와 요점 재심

- V04 data/05-tiers-and-retention.md · 정의(ILM·DLM·searchable snapshot 문서), 구현(로컬·ECH 9.5.5 측정), 관측을 나누고 구독·배포·기능 단계를 출처와 함께 남겼다. [115회차](batch115-review.md)
- V07 data/05-tiers-and-retention.md · 그림이 없고 입력은 합성 데이터이며 고객·개인 자료가 없다.
- V09 data/05-tiers-and-retention.md · 한영 요점의 결정·사례·첫 기록·전환 조건이 같다. 기대 N인 전이 질문에 31b 단답·설명형이 한영 N으로 두 회차 같았다. 320·1280px 한영 일반 진입, 요점 직행, 언어 전환, 표를 확인했다. 모델 대리 독해이며 실제 독자는 미확인이다.

## 151회차 재검증

- V05 data/05-tiers-and-retention.md 사전 계획의 고정 입력, 같은 문서 대조군, 각 버전의 두 독립 회차·48개 검색, 복원과 ILM의 결과 및 편차를 위에서 대조했다. 동일 상태의 재시도와 독립 실행은 구분한다. 실제 기한이나 ECH 효과를 주장하면 근거 부족으로 보류한다. [측정 범위와 원본](batch151-review.md)을 대조했다.
- V09 data/05-tiers-and-retention.md 한영 판단과 사례, 보류 조건, 실제로 확인할 기록을 다시 읽었다. 수정 전과 세 교정 단계의 오류와 서술형 답변을 보존했다.
- V11 data/05-tiers-and-retention.md 한영 제목, 앵커, 언어 전환, 표 마지막 열, 도식과 요점 이동을 320·1280px에서 확인했다. 실제 독자와 편집 승인은 따로 남았다.
