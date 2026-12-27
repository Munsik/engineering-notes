# 어떤 장부가 실제 검색에 포함됐나?

[English](PLAN.md)

첫 실행 **전에** 이 계획과 `input.json`, `capture.py`, `verify.py`를 같은 리비전으로 고정합니다. 결과에 해당 리비전을 기록합니다. 새로 하는 소규모 자체 관리형 실험입니다. 과거 Hosted 응답의 빈칸을 채우거나 그때의 지연 원인을 밝힐 수 없습니다.

## 의사결정과 예상 결과

감사에 필요한 자료는 2026년 11월 UTC 기준으로 장부 세 곳의 문서 네 건입니다. 문서가 모두 해당 기간에 들어오므로 조회 기간을 바꾸지 않고 지정한 장부 전체를 검색합니다. 인덱스명과 문서 ID가 일치하는 항목이 하나라도 빠지거나 요청이 실패하면 frozen 이전을 보류합니다. 실제 룰의 첫 실행이 기한 내에 끝났는지 확인하지 못해도 보류합니다. 복구 후 재검색으로 다시 판단할 수 있는 항목은 조회 범위입니다.

검색 결과와 독립적으로 다음 목록을 고정합니다. 각 문서의 ID와 `entry`가 모두 일치해야 합니다. 중복이나 예상하지 못한 문서를 찾도록 항목별 출현 횟수까지 대조합니다.

| 필수 장부 | 형태 | ID |
| --- | --- | --- |
| `tier151-hot` | 일반 인덱스 | h1 |
| `tier151-full` | `tier151-csrc` 전체 마운트 | c1 |
| `tier151-part` | `tier151-fsrc` 부분 마운트 | f1, f2 |

**전체**는 장부 세 곳의 네 건, **누락**은 두 곳의 h1과 c1만 있는 상태입니다. 필터를 적용한 요청이 성공해도 f1과 f2가 빠지면 감사 요건을 충족하지 못합니다.

| Query DSL과 ES\|QL API 요청 | 정상 | 미할당 | 복구 전 같은 요청 재시도 | 복구 후 |
| --- | --- | --- | --- | --- |
| 전체 대상, 부분 결과 허용 | 전체 | 누락, 부분 응답 | 누락, 부분 응답 | 전체 |
| 전체 대상, 부분 결과 금지 | 전체 | 샤드 오류, 결과 없음 | 샤드 오류, 결과 없음 | 전체 |
| `data_frozen` 제외, 부분 결과 허용 | 누락 | 누락 | 누락 | 누락 |

부분 응답은 HTTP 200과 함께 Query DSL에서는 샤드 세 개 중 하나가 실패하고 ES|QL에서는 `is_partial=true`가 나올 것으로 예상합니다. 그 외 성공 응답은 각각 HTTP 200과 실패한 샤드 0개 또는 `is_partial=false`를 예상합니다. 노드마다 상태 4개 × 요청 3종 × API 2개로 모두 24건입니다. 요청이 거절되면 HTTP 상태와 오류 유형을 기록합니다. 건너뛴 샤드 수는 실행 방식에 따라 달라질 수 있어 따로 기록하고 장부를 모두 읽었는지 판단할 때는 쓰지 않습니다. 복구 전 재시도는 누락이 지속되는지 확인하는 절차입니다. 독립 회차로 세지 않습니다.

## 방법

- 9.5.5와 9.6.0에서 각 두 번씩 새 로컬 노드를 만들어 순차 실행합니다. 버전별 이미지 ID를 고정하고 클러스터 UUID 네 개가 모두 달라야 합니다. 활성 Trial, CPU 1개, 컨테이너 메모리 3GiB, 힙 1GiB, 공유 캐시 1GiB, 인덱스마다 기본 샤드 1개와 복제본 0개로 고정합니다. 로컬 `fs` 저장소는 컨테이너와 함께 없어집니다. 기본 노드 역할을 한곳에 둡니다. 여기서 티어 선호 순서는 논리적인 검색 대상을 나타내며 물리적 분리는 확인할 수 없습니다.
- 일반 인덱스에 문서 ID를 지정해 적재합니다. 변경하지 않을 원본 두 개를 각각 강제 병합하고 한 스냅샷에 담습니다. **별도 마운트 대조군**으로 `tier151-fsrc`와 이 인덱스의 전체 마운트 `tier151-control`, 부분 마운트 `tier151-part`를 비교합니다. 세 곳에 같은 f1, f2가 있는지 확인하고 스냅샷 식별자와 설정을 대조합니다. 첫 대조 검색 전에 기본 샤드의 저장 바이트를 기록합니다. 노드 캐시 카운터는 첫 대조 검색 전과 복구 후에 읽습니다. 추가 대조군과 원본 두 개는 감사 대상 세 곳에서 제외합니다. 저장 바이트는 한 시점의 관측치이며 크기의 순서나 절감률은 가정하지 않습니다. 캐시 예약량과 전체 디스크 사용량은 각각 다른 지표입니다.
- 각 API의 전체 대상·부분 결과 허용 요청에서 부분 결과 설정 또는 최상위 제외 조건 하나만 바꿉니다. 대상 인덱스명, 상한 20건과 문서를 고정합니다. Search는 `allow_partial_search_results`, ES|QL은 `allow_partial_results`를 사용합니다. `_tier`의 `must_not` 조건은 Query DSL의 검색 조건 또는 ES|QL API 본문의 `filter`에 넣습니다. 직접 API를 호출합니다. Security의 ES|QL 탐지 룰에서는 지원하는 필터가 다릅니다.
- 부분 마운트 인덱스에서 유일한 노드를 이름으로 할당 대상에서 제외합니다. 인덱스를 닫고 활성 샤드를 기다리지 않고 다시 엽니다. 기본 샤드 미할당, 필터에 의한 할당 거절, 나머지 두 샤드의 활성 상태가 필요합니다. 매 상태의 요청 세트를 실행하기 전후에 샤드 상태를 확인합니다. 복구 없이 한 번 재시도합니다. 해당 제외 설정만 해제하고 green을 기다린 뒤 다시 요청합니다. 이 방법으로 만든 미할당은 노드 재시작이나 저장소 장애를 재현하지 않습니다.
- 기존 준비 코드처럼 두 원본을 강제 병합한 뒤 스냅샷을 만들기 전에 `index.blocks.write=true`를 지정합니다. 마운트 설정에서 저장소, 스냅샷과 원본 인덱스 이름을 읽습니다. `index.lifecycle.name`만 무시하고 hot의 일반 인덱스 `tier151-restored`로 복원합니다. 일반 인덱스에 쓰기 차단이 남아 r1 생성 시 HTTP 403과 `cluster_block_exception`이 나올 것으로 예상합니다. 두 곳에 f1, f2만 있는지 확인합니다. 새로 복원한 실험용 일반 인덱스에서만 쓰기 차단을 해제하고 동일한 요청을 다시 보내 r1이 그곳에만 생겨야 합니다. green 상태와 문서 수가 맞아도 쓰기가 가능한지는 별도로 확인해야 합니다. 이 실험을 근거로 운영 인덱스의 차단을 해제하지 마세요.
- 별도 데이터 스트림에 i1과 i2를 넣고 refresh한 문서 두 건에서 자동 롤오버를 유도합니다. frozen 진입 최소 연령은 롤오버 후 20초, ILM 확인 주기는 5초입니다. explain과 배킹 인덱스 목록을 읽고 2초 뒤 다시 읽습니다. 첫 배킹 인덱스가 부분 마운트로 교체되고 새 쓰기 인덱스가 생기며 frozen 단계 완료 시 두 ID가 모두 교체된 인덱스에서 나와야 합니다. 관측 사이에 지나간 단계가 있을 수 있습니다.

## 실행과 판정

Python 3.10 이상 표준 라이브러리, 로컬 Docker Unix 소켓과 미리 받아 둔 공식 이미지 두 개가 필요합니다. 신뢰하는 격리 장비에서 진행하세요. 임시 노드의 Elasticsearch 보안은 끄고 Docker 포트는 IPv4 루프백에만 엽니다. 호스트 디렉터리를 마운트하지 않고 클러스터 주소나 계정 정보도 받지 않습니다. 다음 명령으로 현재 경로에 새 파일을 만듭니다. 미완료 실행도 원래 파일명으로 보존합니다.

```sh
python3 -B capture.py 9.5.5 955-a.jsonl
python3 -B capture.py 9.6.0 960-a.jsonl
python3 -B capture.py 9.6.0 960-b.jsonl
python3 -B capture.py 9.5.5 955-b.jsonl
python3 -B verify.py 955-a.jsonl 955-b.jsonl 960-a.jsonl 960-b.jsonl
```

JSONL마다 파일 해시, 환경, JSON 요청과 응답의 파싱 결과, 경고, 상태, UTC와 단조 시계 시각을 남깁니다. 첫 실행 직후 `python3 -B verify.py 955-a.jsonl`로 한 파일부터 확인합니다. 한 회차로는 반복 확인이 끝나지 않습니다. 공개 전에 중첩 오류와 경고를 검토하세요. 모든 회차를 보존합니다. 수집기는 종료할 때 `finally`에서 직접 생성한 컨테이너와 익명 볼륨을 지웁니다. 강제 종료 시에는 다음 실행 전에 정리 여부를 확인하세요.

검산기는 요청 전송 직전부터 응답 본문 수신까지 클라이언트에서 잰 시간을 밀리초로 표시합니다. 마운트 시간에는 이후 green 대기가 빠집니다. ILM은 첫 문서 생성 요청부터 마지막 배킹 인덱스 관측까지입니다. 버전별로 시간과 바이트 원자료 두 값, B에서 A를 뺀 차이를 기록합니다. 건너뛴 샤드 수를 포함한 API별 결과를 같은 버전 안에서 대조하고 버전 사이의 차이도 별도로 검토합니다. 버전을 합쳐 계산하지 않습니다. 버전당 두 번의 결과로 꼬리 지연, 룰 완료 시각, 빈 캐시, 처리량, 비용, Hosted 동작은 판단할 수 없습니다.

노드 식별이나 입력 불일치, 부적절한 샤드 상태, 준비 실패, 통신 오류, 예상 밖 응답, 문서 불일치 또는 회차별 판정 차이가 있으면 중지합니다. 시작 확인 240초, Trial 확인 60회, green 대기 90초, 미할당 확인 60초, ILM 관측 300초로 제한합니다. 진행 중인 HTTP 호출에 소켓 제한 120초가 추가로 걸릴 수 있습니다. 해당 판단을 보류하고 차이가 난 자료를 보존합니다. 원인을 밝히고 계획을 수정했다면 다시 고정한 뒤 재실행합니다. 기대값을 사후에 바꿔 과거 실패를 통과로 처리하지 않습니다.

## Elastic 공식 문서

- [검색 가능한 스냅샷](https://www.elastic.co/docs/deploy-manage/tools/snapshot-and-restore/searchable-snapshots), [마운트](https://www.elastic.co/docs/api/elasticsearch/operation/operation-searchable-snapshots-mount), [일반 인덱스로 복원](https://www.elastic.co/docs/deploy-manage/tools/snapshot-and-restore/restore-searchable-snapshot-to-regular-index)
- [할당 필터](https://www.elastic.co/docs/reference/elasticsearch/index-settings/shard-allocation), [인덱스 열기](https://www.elastic.co/docs/api/elasticsearch/operation/operation-indices-open), [티어 일치 조건](https://www.elastic.co/docs/reference/elasticsearch/mapping-reference/mapping-tier-field)
- [Search](https://www.elastic.co/docs/api/elasticsearch/operation/operation-search), [ES|QL](https://www.elastic.co/docs/api/elasticsearch/operation/operation-esql-query), [탐지 룰 데이터 소스](https://www.elastic.co/docs/solutions/security/detect-and-alert/set-rule-data-sources)
- [롤오버](https://www.elastic.co/docs/reference/elasticsearch/index-lifecycle-actions/ilm-rollover), [ILM의 검색 가능한 스냅샷](https://www.elastic.co/docs/reference/elasticsearch/index-lifecycle-actions/ilm-searchable-snapshot)
- [복원 설정](https://www.elastic.co/docs/api/elasticsearch/operation/operation-snapshot-restore), [인덱스 차단](https://www.elastic.co/docs/reference/elasticsearch/index-settings/index-block)
