# 로컬 9.6.0 새 노드 반복 계획 (실행 전 작성, 2026-12-27)

[change/11](../../../../src/content/docs/change/11-upgrade-95-96.md)의 실측은 9.5.7에서 만든 객체를 같은 data path의 9.6.0으로 올린 것이다. 첫 회차는 요청을 손으로 보냈고, 재실행은 같은 호스트의 새 data path에서 스크립트로 처음부터 돌렸다(2026-12-14). 로컬에는 9.5.x Elasticsearch 이미지가 없어 업그레이드 자체와 9.5.7 쪽 결과는 반복할 수 없다. 여기서는 **9.6.0에서 직접 만든 객체**로 9.6.0 쪽 동작만 서로 독립인 새 노드 두 곳에서 한 번씩 확인한다. 결과는 업그레이드 문장을 대신하지 않고 별도 문장으로만 쓴다. 원래 결과 파일은 바꾸지 않는다.

## 환경

- 회차마다 새 컨테이너(볼륨 없음), 로컬에 있던 `elasticsearch:9.6.0`, `--pull never`, `discovery.type=single-node`, `xpack.security.enabled=false`, `xpack.ml.enabled=false`(원래 README 조건), 힙 1g, 루프백 포트만. Kibana 없음.
- 드라이버 `run.sh`는 원래 스크립트(`fixtures.sh`, `ttl-fixtures.sh`, `preferfalse.sh`, `state96.sh`)를 그대로 실행하고, `after-96.sh`와 `../metrics-lifecycle-96.console`의 요청은 같은 본문으로 옮겨 보낸다. 모든 출력은 `results/runN/*.txt`에 블록별로 남긴다.
- 원래 스크립트와 다른 점: (1) `fixtures.sh` 전에 `ingest.pipeline.max_pipeline_size`를 `2mb`로 올려 1.1MB pipeline을 "이미 있는" 상태로 만들고 바로 `null`로 되돌린다(동적 설정이 아니면 응답을 기록하고 그 부분은 시험 불가로 적는다). (2) optout 1단계 직후 data stream 조회를 하나 더 한다. (3) pipeline 개수 제한은 23 고정 대신 필터 없는 `GET _ingest/pipeline` 개수 N으로 정한다(`filter_path=*.description` 개수도 함께 기록). (4) lookup TTL은 `ttl-fixtures.sh` 실행 13분 30초 뒤 lookup 블록을 실행한다.

허용 편차: 시각, 인덱스 날짜 접미사, uuid, 키·인덱스 순서, 기본 pipeline 개수. 정확히 같아야 하는 것: HTTP 상태, `managed_by`·`next_generation_managed_by`, `managed`, `prefer_ilm`, 오류 `type`과 `reason`(숫자만 다를 수 있음).

## 기대값

1. 환경: `GET /` 9.6.0, `_license` basic·active. 기본값 표(본문 기준 7개: `data_streams.lifecycle.prefer_by_default.metrics_enabled` true 등)가 `include_defaults`에 그대로 보인다.
2. `_migration/deprecations` 여섯 범주가 비어 있다.
3. unmanaged TSDS `000001`은 data stream lifecycle이다. metrics policy TSDS(A)의 `000001`은 **data stream lifecycle**이다(9.6.0에서 새로 만든 경우, ECH 콘솔과 같은 방향. 업그레이드 경우의 ILM과 다를 것으로 본다). rollover한 `000002`는 data stream lifecycle, `prefer_ilm: "false"`. `prefer_ilm: true` TSDS(B)는 두 세대 모두 ILM. 일반 data stream(D)은 Unmanaged.
4. `preferfalse.sh`: data stream lifecycle·next data stream lifecycle, `_ilm/explain` `managed: false`. `minimum.enabled: false`면 ILM, `null`로 되돌리면 data stream lifecycle.
5. optout: `metrics_enabled: false` 뒤 rollover한 A의 새 세대는 ILM(`prefer_ilm: true`). `minimum.enabled: false` 뒤 unmanaged는 Unmanaged, 둘 다 `null`로 되돌리면 unmanaged는 data stream lifecycle. 1단계 직후 조회는 기록만 한다.
6. metrics 콘솔: `notes-96-tsds-a` `000001` data stream lifecycle, `notes-96-tsdsilm-a` ILM. `_settings` 200과 `applied_to_data_stream_and_backing_indices`에 `index.lifecycle.prefer_ilm`. rollover 없이 `000001` ILM. rollover 뒤 둘 다 ILM. `_ilm/explain` `managed: true`, policy `metrics`, phase `hot`.
7. lookup(9.6.0에서 정책을 붙여 만든 경우): 생성이 200이면 `_ilm/explain` `managed: false`와 lookup index라 ILM과 호환되지 않는다는 사유, retry·move 400, 13분 30초 뒤 `notes-plain-ttl` 없음·`notes-lookup2` 남음. 생성 자체가 거부되면 메시지를 기록하고 나머지는 시험 불가로 적는다.
8. pipeline: 크기 제한을 올린 상태에서 만든 `notes-big`의 simulate는 `msg: ok`. 제한을 되돌린 뒤 같은 본문 PUT(`notes-big2`, `notes-big`)은 둘 다 400, reason "pipeline request body of size [1mb] exceeds the maximum allowed size of [1mb]; this limit is controlled by the [ingest.pipeline.max_pipeline_size] setting". 작은 정의로 같은 이름 PUT은 `acknowledged: true`.
9. 개수: `max_pipelines`를 N으로 두면 `notes-new` 400("could not create pipeline [notes-new] because the maximum number of pipelines [N] would be exceeded"), 기존 `notes-small` 교체는 ack.
10. `dense_vector`: 기본 fields는 두 문서 모두 `[1.0,2.0,3.0]`, `format: binary`는 둘 다 같은 base64 문자열, `_source`는 입력 형식 그대로.

## 철회 기준

- 3·4·5·6이 다르면 KO102·105·117–121·129(EN99·102·114–118·126)의 9.6.0 쪽 서술을 업그레이드 관측(2026-12-14 두 회차)으로만 한정하고 새 노드 결과를 따로 적는다.
- 7이 다르면 KO32·137–139(EN29·134–136)를 업그레이드한 lookup index 관측으로 한정한다.
- 8·9가 다르면 KO33·148·154·156(EN30·144·150·152)을 고친다. 핵심 판단 박스 안 문장(KO199/EN195)은 바꾸지 않고(독해 시험 자극 고정) 결과를 보고한다.
- 두 회차가 서로 다르면 해당 문장에 "두 회차"를 더하지 않는다.
- 9.5.7 단일 회차 문장(minimum.enabled 400, lookup `move` 뒤 404, 07:31:31 블록)과 binary 행(재실행만)은 반복 결과와 무관하게 회차 범위를 본문에 적는다. 첫 회차 오류 메시지 중 `[1.1mb]`로 표시된 요청이 있으므로 "두 값 모두 1mb" 문장은 이 본문의 재요청으로 한정한다.

## 실행 기록

- 첫 시도(2026-12-27 06:2x UTC)는 드라이버가 아직 없는 `results/`로 이동하려다 출력 경로를 `/run1`로 잡아, 모든 요청 블록이 파일을 열지 못해 실행되지 않았다. 컨테이너를 지우고 경로만 고쳐(`mkdir -p` 뒤 이동) 새 노드에서 처음부터 다시 했다. 기대값과 요청은 바꾸지 않았다.
- 1회차 `00-env`에서 `_license` 응답이 `{ }`(기동 직후), `include_defaults` 조회가 `{}`(flat key에 filter_path가 맞지 않음)로 비어 기대값 1을 확인하지 못했다. 본 실행 결과는 그대로 두고, 같은 이미지의 새 노드 두 곳에서 `env-check.sh`로 라이선스와 기본값 7개만 따로 조회한다(본 실행이 끝나기 전에 작성). 2회차 본 실행의 `00-env`도 같은 요청이라 같은 공백이 날 것으로 본다.
