# 9.6.0 새 노드 두 곳에서 반복한 점검 (2026-12-27)

[11. 9.5에서 9.6으로](https://munsik.github.io/engineering-notes/change/11-upgrade-95-96/)의 9.6.0 쪽 동작을 **업그레이드 없이** 9.6.0에서 처음 만든 객체로 다시 확인했습니다. 9.5.7 이미지가 로컬에 없어 업그레이드 경로(9.5.7 → 9.6.0)는 반복하지 않았습니다. 기대값과 철회 기준은 실행 전에 [PLAN.md](PLAN.md)에 적었습니다. 원래 결과(`../results/`)는 바꾸지 않았습니다.

- 환경: `docker.elastic.co/elasticsearch/elasticsearch:9.6.0`(로컬 이미지, `--pull never`), 단일 노드, security·ML 끔, 힙 1g, 볼륨 없음. 회차마다 새 컨테이너([node.sh](node.sh)). Basic 라이선스.
- 요청: [run.sh](run.sh)가 원래 [`fixtures.sh`](../fixtures.sh), [`ttl-fixtures.sh`](../ttl-fixtures.sh), [`preferfalse.sh`](../preferfalse.sh), [`after-96.sh`](../after-96.sh), [`metrics-lifecycle-96.console`](../../metrics-lifecycle-96.console)의 요청을 순서대로 보냅니다. pipeline 크기 제한은 `notes-big`을 만들 때만 2mb로 올렸다가 되돌립니다. 개수 제한은 필터 없이 센 개수 N으로 둡니다.
- 결과: `results/run1/`, `results/run2/`(본 실행), `results/env-check1.txt`, `env-check2.txt`(라이선스와 기본값 보충 조회, 별도 새 노드), `results/summary.json`([analyze.py](analyze.py) 판정).

## 결과

두 회차 모두 기대값 2–10이 맞았습니다. 차이는 응답 키 순서와 시각뿐이었습니다.

| # | 확인 | 두 회차 |
| --- | --- | --- |
| 1 | 9.6.0, Basic active, 기본값 7개가 본문 표와 같음 | 보충 조회 두 곳에서 일치. 본 실행 `00-env`의 기본값 조회는 filter_path가 맞지 않아 `{}`, 1회차 라이선스 조회는 기동 직후라 `{ }` |
| 2 | `_migration/deprecations` 비어 있음 | 일치 |
| 3 | 9.6.0에서 새로 만든 `notes-tsds-metrics`는 `000001`부터 data stream lifecycle, rollover한 `000002`도 data stream lifecycle(`prefer_ilm: false`). `ilmpinned`는 두 세대 모두 ILM, 정책 없는 TSDS는 data stream lifecycle, 일반 스트림은 Unmanaged | 일치 |
| 4 | `preferfalse`: data stream lifecycle, `managed: false` → `minimum.enabled: false`면 ILM → `null`이면 data stream lifecycle | 일치 |
| 5 | `metrics_enabled: false` 뒤 rollover: 1단계 직후 `000003`만 ILM, `000001`·`000002`는 data stream lifecycle. `minimum.enabled: false`까지 넣으면 세 세대 모두 ILM, 정책 없는 TSDS는 Unmanaged. 둘 다 `null`이면 정책 없는 TSDS는 data stream lifecycle | 일치 |
| 6 | 콘솔 요청: `_settings`로 `prefer_ilm: true`를 넣자 rollover 없이 `000001`이 ILM, rollover 뒤 두 세대 ILM, 정책 `metrics` | 일치. 새 `000002`의 phase는 `new`(만든 직후) |
| 7 | lookup index에 정책을 붙인 생성은 200. `unmanaged_reason` lookup, retry·move 400, 13분 30초 뒤 `notes-plain-ttl` 없음·`notes-lookup2` 남음 | 일치 |
| 8 | 제한을 되돌린 뒤 1.1MB 본문 PUT 두 번 모두 400, 메시지의 두 크기 모두 `[1mb]`. 저장된 정의의 simulate는 `msg: ok`, 작은 정의는 승인 | 일치 |
| 9 | 필터 없이 센 23개를 한도로 두면 `notes-new` 400, `notes-small` 교체 승인 | 일치(N = 23, 설명 있는 정의 18개) |
| 10 | `fields` 기본 형식은 두 문서 모두 `[1.0, 2.0, 3.0]`, `format: binary`는 둘 다 `"P4AAAEAAAABAQAAA"`, `_source`는 입력 형식 그대로 | 일치 |

## 실행 기록

- 첫 시도는 출력 경로 오류로 요청이 하나도 실행되지 않아 지웠고, 경로만 고쳐 새 노드에서 다시 했습니다(PLAN.md).
- 비밀번호나 토큰은 쓰지 않았습니다(security 끔, 로컬 루프백 포트).
