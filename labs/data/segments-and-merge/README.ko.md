# 세그먼트와 강제 병합 실험

[English](README.md)

데이터 설계 컬렉션의 [01. Segment의 생애](https://munsik.github.io/engineering-notes/data/01-segments/)와 [02. Merge와 force merge](https://munsik.github.io/engineering-notes/data/02-merge-and-force-merge/)에 나온 수치를 만든 실험 자료입니다.

| 경로 | 내용 |
| --- | --- |
| [`lab.js`](lab.js) | 실험 스크립트. Kibana에 로그인한 브라우저 탭의 개발자 도구 콘솔에 붙여 넣어 실행합니다 |
| [`segments-and-merge.console`](segments-and-merge.console) | 본문에 나온 점검 요청 모음. Kibana Dev Tools Console용 |
| [`expunge-by-policy.console`](expunge-by-policy.console) | `only_expunge_deletes`가 Tiered와 time-based policy에서 다르게 동작하는지 재현. 로컬 Elasticsearch 9.5.5 단일 노드에서 실행 |
| [`results/`](results/) | 실측 결과. `raw.json`(1회차), `raw_run2.json`(2회차, replica 1 조건, kNN 기본 조건), `raw_run3.json`(replica 1 조건 force merge, kNN segment 40개 조건)이 원본이고 CSV는 원본에서 뽑은 표입니다 |

## 실행 환경

| 항목 | 값 |
| --- | --- |
| 배포 | Elastic Cloud Hosted 9.5.5 (Lucene 10.5.1) |
| 데이터 노드 | hot node 2대. 노드당 RAM 8GB, JVM heap 4GB, vCPU 2 |
| 기본 인덱스 | primary 1개, replica 0개. B', C2 일부와 D2에서는 replica 1개 |
| 데이터 | `lab.js`의 `genDocs()`로 만든 synthetic 로그. 문서당 약 350바이트, host 50개, service 5개, 단어 32개로 만든 message |
| 적재 방식 | 브라우저 client 하나가 2,000건씩 `_bulk` |
| 실행일 | 2026-11-25 |

절대값은 환경마다 다릅니다. 조건 사이의 차이를 보는 용도로 쓰세요.

## 실험과 결과 파일

| 실험 | 함수 | 결과 파일 | 본문 |
| --- | --- | --- | --- |
| A. `refresh_interval` 미설정, `1s`, `30s`, `-1`로 100만 건 적재. 2회 | `expRefresh()`, `expRefresh({ suffix: '-r2' })` | `A_refresh.csv`, `A_timeline.csv` | 01 |
| B. 20만 건을 같은 `_id`로 다섯 번 update, `only_expunge_deletes` | `expUpdate()` | `B_update.csv` | 01 |
| B'. B를 replica 1개로 | `expUpdate({ suffix: '-rep1', replicas: 1 })` | `B_update_replica1.csv` | 01 |
| C1. force merge 전후 snapshot 증분 | `expForceMergeSnapshot()` | `C_snapshot.csv` | 02 |
| C2. force merge 진행 중 `store.size`. replica 0개, 1개 | `expForceMergePeak(index)` | `C_forcemerge.csv`, `C_peak_samples.csv` | 02 |
| D. `@timestamp` mapping / `ts` 필드 / dynamic `@timestamp` 비교, close/open 후 추가 적재. 2회 | `expPolicy()`, `expPolicy({ suffix: '-r2' })` | `D_policy.csv`, `D_timeline.csv` | 02 |
| D2. dynamic `@timestamp` index에서 primary는 mapping 전, replica는 mapping 뒤에 열렸을 때 copy별 merge. replica 1개, 2회(2026-12-04) | `expPolicyPerCopy()` | `D2_policy_per_copy.csv` | 02 |
| E. kNN 검색 지연, segment 여러 개와 1개. segment 40개 조건 2회 | `expKnn()`, `expKnnSegments()`, `expKnnSegments({ suffix: '-seg40-r2' })` | `E_knn.csv` | 02 |
| `_disk_usage` | 콘솔 요청 | `raw.json`의 `disk_usage` | 01 |
| F. `only_expunge_deletes`, Tiered와 time-based 비교(로컬 9.5.5) | `expunge-by-policy.console` | 파일 안 주석 | 02 |

`raw.json`의 `timeline` 배열은 `[보낸 문서 수, 경과 초, segment 수, commit된 segment 수]`입니다. 실험 D와 close/open 뒤 timeline은 `[보낸 문서 수, 경과 초, 검색 가능 segment 수]`입니다.

## 기존 측정값 검산

이 폴더에서 `python3 check-samples.py`와 `node check-peak.mjs`를 실행하면 클러스터에 접속하지 않고 원본과 수집기를 따로 확인할 수 있습니다.

- [replica가 없는 첫 기록](results/raw.json)의 51개 표본은 278~315ms 간격입니다. 세 번째 값은 파일 시스템 여유 공간입니다. [replica가 1개인 기록](results/raw_run3.json)의 12개 표본은 237~293ms 간격이고 세 번째 값은 두 복사본의 저장 크기 합계입니다. 검산 코드는 63개 표본을 [CSV](results/C_peak_samples.csv)와 대조하고 한영 본문에서 단위와 주요 수치를 확인합니다. 각 구성은 한 번씩 실행했고 시작 조건도 달라 replica에 따른 성능 비교에는 쓰지 않습니다.
- C2의 150ms는 통계와 작업 상태를 조회한 다음 쉬는 시간입니다. 마지막 표본과 `forcemerge_ms`의 차이가 각각 200ms와 5,046ms입니다. 기존 코드에는 완료 확인 후 5초 대기가 포함됩니다. 이 코드로 첫 기록의 시간 차이를 설명할 수 없어 두 시간값 모두 병합 성능의 근거에서 뺐습니다. 원본과 요약 CSV는 보존했습니다.
- 수정한 함수는 작업 ID를 받은 직후부터 완료 응답을 확인할 때까지를 `ms`에 기록합니다. 마지막 크기 조회 전 대기 시간은 `settleMs`로 분리합니다. 모의 시계로 완료 확인 250ms와 대기 5,000ms가 구분되는지, 설정·노드 상태·작업 제출·통계·상태 조회·샤드 실패·작업 오류 때 중단하는지 검사합니다. 이 검사는 ECH 재실행이 아닙니다.

## 실행 순서

인덱스와 스냅샷을 만들고 지우므로 격리한 실습 환경에서만 실행하세요. 미리 `segments-lab-*` 이름을 다른 작업에서 쓰지 않는지 확인하세요. C1은 미리 정한 세 스냅샷 이름을 사용한 뒤 삭제합니다. 이름이 겹치면 실행하지 마세요.

1. Kibana에 로그인한 탭에서 개발자 도구 콘솔을 열고 `lab.js` 전체를 붙여 넣습니다.
2. `await expRefresh()`를 실행합니다. 약 9분 걸립니다. 반복하려면 `await expRefresh({ suffix: '-r2' })`처럼 이름을 바꿔 돌립니다.
3. `await expPolicy()`, `await expUpdate()`를 실행합니다.
4. `await expForceMergeSnapshot()`, `await expForceMergePeak('segments-lab-policy-dynamic-ts')`를 실행합니다. 각각 A와 D가 만든 index를 씁니다.
5. `await expKnnSegments()`로 kNN 실험을 합니다.
6. 끝나면 `await cleanup()`으로 `segments-lab-*` index를 지웁니다.

## 실행하면서 알게 된 것

- `store.size`는 기본 10초 동안 캐시됩니다(`index.store.stats_refresh_interval`). 측정 전에 15초를 기다립니다. force merge 중간값을 보려면 그 index의 이 설정을 `0s`로 바꿔야 하고, 정적 설정이라 `?reopen=true`가 필요합니다.
- 기본 주기를 따로 설정하지 않은 실험에서는 검색 유휴 조건을 맞추려고 40초 기다린 뒤 적재했습니다.
- console proxy로 보내는 `_bulk`는 2,000건(약 0.7MB)에서 성공하고 5,000건(약 1.8MB)에서 실패했습니다.
- C1에서 첫 스냅샷과 두 번째 스냅샷의 새 파일은 0개였습니다. [이미 저장된 세그먼트를 재사용](https://www.elastic.co/docs/deploy-manage/tools/snapshot-and-restore)할 수 있습니다. 어떤 선행 작업이 저장했는지는 이번 기록으로 확인할 수 없습니다.
- `_cat/segments`는 primary와 replica의 segment를 모두 나열합니다. `idxStats()`의 segment 수도 replica가 있으면 모든 copy를 합친 값입니다. replica 조건 CSV의 열 이름에 `all_copies`를 붙인 이유입니다.
- 실험 C2의 replica 1 조건은 2회차 D의 `segments-lab-policy-ts-field-r2`를 `number_of_replicas: 1`로 바꾼 뒤 `expForceMergePeak('segments-lab-policy-ts-field-r2')`로 쟀습니다.
- 실험 E를 기본 merge policy로 돌리면(`expKnn()`) 3만 건을 넣는 동안 segment가 2개로 합쳐져 비교가 되지 않았습니다. 그래서 `expKnnSegments()`는 `index.merge.policy.segments_per_tier: 64`, `refresh_interval: -1`로 만들고 750건마다 `_refresh`해서 segment 40개를 만든 뒤 비교합니다. `segments_per_tier`는 현재 공식 문서에 없는 설정이라 실험용으로만 썼습니다.
- 실험 D의 close/open 단계는 원래 실행에서 seed를 `7 + 절대 위치`로 줬습니다. `lab.js`는 `offset` 옵션을 써서 seed 계산이 조금 다릅니다. 이전과 바이트 단위로 같은 입력이라고 가정하지 마세요.
- 실험 F는 Elastic Cloud Hosted가 아니라 로컬 Elasticsearch 9.5.5 단일 노드(tarball, JVM heap 1GB)에서 돌렸습니다. 처음에는 여유 공간이 부족해 병합이 대기했습니다. 실험용 설정 예시는 허용 사용률을 95%에서 99%로 올리고 max headroom을 1gb로 바꿉니다. 두 설정의 개별 효과는 분리하지 않았습니다. 운영 환경에 적용할 권장값이 아닙니다.
- A의 주기 미설정 및 `-1` 조건에서 관측한 `refresh.external_total` 2회를 주기적 refresh가 두 번 실행됐다는 근거로 쓰지 않습니다.
