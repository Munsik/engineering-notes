# 9.5에서 9.6으로 업그레이드 실측

[11. 9.5에서 9.6으로 올릴 때 바뀌는 기본 동작](https://munsik.github.io/engineering-notes/change/11-upgrade-95-96/)에서 쓴 스크립트와 결과입니다. 로컬 단일 노드(security, ML 끔)에서 9.5.7로 테스트 객체를 만들고, 노드를 멈춘 뒤 같은 data path로 9.6.0을 띄웠습니다. 셸 스크립트는 `ES` 환경 변수(기본 `localhost:9200`)로 대상을 바꿉니다. 인증이 필요한 클러스터에서는 `curl` 옵션을 고쳐 씁니다.

| 파일 | 실행 버전 | 하는 일 |
| --- | --- | --- |
| [`precheck-96.py`](precheck-96.py) | 9.5.x | 업그레이드 전에 영향받는 TSDS, lookup index, pipeline, `dense_vector` index를 찾습니다. GET 외에 조건에 따라 [템플릿 시뮬레이션](https://www.elastic.co/docs/api/elasticsearch/operation/operation-indices-simulate-template)을 POST로 요청합니다. 이때 `manage_index_templates` 권한이 필요합니다. 요청이 실패하면 이후 항목을 확인하지 못할 수 있습니다. 출력은 점검 후보로 사용하세요. `ES_URL`, `ES_AUTH`(예: `ApiKey <base64>`), `ES_INSECURE=1` 환경 변수를 읽습니다 |
| [`fixtures.sh`](fixtures.sh) | 9.5.7 | TSDS 세 개와 일반 data stream, 1.1MB pipeline, ILM policy를 붙인 lookup index, `exclude_source_vectors: false`인 `dense_vector` index를 만듭니다 |
| [`ttl-fixtures.sh`](ttl-fixtures.sh) | 9.5.7 | delete `min_age: 12m` policy를 붙인 lookup index와 일반 index. ILM poll 간격을 `10s`로 줄입니다 |
| [`state.sh`](state.sh) | 9.5.7 | 업그레이드 전 상태. lookup index를 ILM `move`로 delete phase에 보냅니다(9.5.7에서는 index가 지워짐) |
| [`state96.sh`](state96.sh) | 9.6.0 | 업그레이드 직후 상태 |
| [`after-96.sh`](after-96.sh) | 9.6.0 | rollover, lookup index API, pipeline PUT, 되돌리는 설정, `dense_vector` `format: binary` |
| [`preferfalse.sh`](preferfalse.sh) | 9.5.7, 9.6.0 | 직접 만든 ILM policy와 `prefer_ilm: false`만 있는 TSDS. 9.6.0에서는 `minimum.enabled`를 껐다 켭니다 |

순서는 `fixtures.sh`, `ttl-fixtures.sh`, `precheck-96.py`, `state.sh`(9.5.7) → 9.6.0으로 교체 → `state96.sh`, `after-96.sh`(9.6.0)입니다. 실험이 끝나면 `indices.lifecycle.poll_interval`을 `null`로 되돌립니다. 운영 클러스터에서 돌리지 않습니다. `state.sh`와 `ttl-fixtures.sh`는 index를 지웁니다.

## 결과

`results/`의 파일은 2026년 12월 14일 실행 결과입니다. 처음에는 요청을 손으로 보냈고, 같은 요청을 위 스크립트로 묶어 새 data path에서 처음부터 다시 돌렸습니다(`results/rerun/`). 결과는 같았고, 다른 점은 두 가지였습니다. 첫 기록은 23개, 재실행은 18개였습니다. `after-96.sh`는 `filter_path=*.description`으로 응답을 줄여 설명이 없는 정의가 빠질 수 있습니다. 이 차이를 설치 시점만으로 설명하거나 전체 개수로 쓰지 않습니다. 또 9.5.7에서 `move`한 `notes-lookup`이 지워지기 전에 노드를 멈춰서, 9.6.0에서는 lookup index로 건너뛰어져 delete phase에 남았습니다.

| 파일 | 내용 |
| --- | --- |
| `precheck-957.txt` | 9.5.7에서 `precheck-96.py` 출력 |
| `957-fixtures.txt`, `957-ttl-fixtures.txt` | 테스트 객체 생성 응답 |
| `957-state-before.txt` | 9.5.7 상태. `_migration/deprecations`가 비어 있음. lookup index `move`가 200 |
| `957-lookup-move.txt` | 9.5.7에서 `move` 뒤 lookup index가 사라짐(404) |
| `957-preferfalse.txt`, `960-preferfalse.txt` | 같은 TSDS가 9.5.7에서는 ILM, 9.6.0에서는 data stream lifecycle |
| `960-state-after-start.txt` | 9.6.0 업그레이드 직후. lifecycle 없는 TSDS가 data stream lifecycle로, `dense_vector` fields 결과가 숫자 배열로 |
| `960-dsl-rollover.txt` | `metrics` policy TSDS의 rollover 뒤 `prefer_ilm: false`와 data stream lifecycle |
| `960-optout.txt` | 두 cluster setting으로 되돌렸을 때 |
| `960-lookup.txt` | lookup index의 `unmanaged_reason`, retry와 move 400, 같은 policy의 일반 index만 삭제됨 |
| `960-pipeline-size.txt`, `960-pipeline-count.txt` | 1mb를 넘는 pipeline의 PUT 거부, 개수 제한 |
