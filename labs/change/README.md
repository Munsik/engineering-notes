# 변경 관리 labs

[9.6.0 후속 실험](../replay/) · 03의 logs@custom 변경, 05·06의 셸 실행, 08의 8.19.10 복원과 9.6.0 업그레이드를 각각 두 번 확인했습니다. 아래 9.5.5의 실행 범위와 구분합니다.

2026-12-18 추가 실측 · 09의 버전 인벤토리 스크립트 실행을 [9.6.0 로컬 실험과 원본 결과](../ops-checks/)에서 확인할 수 있습니다.

[변경 관리 컬렉션](https://munsik.github.io/engineering-notes/change/)의 명령 모음과 스크립트입니다. `.console` 파일은 Kibana Dev Tools에 붙여 넣어 씁니다. 이름이 `my-`, `logs-app-`, `prod-repo`인 부분은 환경에 맞게 바꿉니다.

| 파일 | 글 |
| --- | --- |
| [`change-map.console`](change-map.console) | 01. 변경 대상과 관리 기준. drift 확인 |
| [`change-process.console`](change-process.console) | 02. 변경 절차. 사전, 사후 점검 |
| [`managed-assets.console`](managed-assets.console) | 03. managed 자산. 찾기와 `@custom`으로 덧붙이기 |
| [`metrics-lifecycle-96.console`](metrics-lifecycle-96.console) | 03. managed 자산. 9.6.0 `metrics` data stream의 data stream lifecycle 전환과 `prefer_ilm` |
| [`data-definitions.console`](data-definitions.console) | 04. 데이터 정의 변경. simulate, rollover, ILM explain, 영향 분석 |
| [`kibana-objects/`](kibana-objects/) | 05. Kibana 객체. saved objects export, import 스크립트 |
| [`dashboards-as-code/`](dashboards-as-code/) | 06. Dashboard CI/CD. export, deploy, verify, drift 스크립트와 GitHub Actions 예시 |
| [`cluster-config.console`](cluster-config.console) | 07. 클러스터 구성 변경 |
| [`upgrade-precheck.console`](upgrade-precheck.console) | 08. 메이저 업그레이드 사전 점검과 전용 snapshot |
| [`simple-pattern-96.console`](simple-pattern-96.console) | 08. 메이저 업그레이드. `simple_pattern` tokenizer known issue가 9.6.0에서 고쳐졌는지 확인 |
| [`version-inventory.sh`](version-inventory.sh) | 09. 보안 공지 대응. 구성 요소 버전 인벤토리 |
| [`data-migration.console`](data-migration.console) | 10. 데이터 이관. reindex from remote와 검증 |
| [`upgrade-95-96/`](upgrade-95-96/) | 11. 9.6 업그레이드. 업그레이드 전 점검 스크립트, 9.5.7에서 9.6.0으로 올린 로컬 실측 스크립트와 결과 |

## 실행 확인

2026년 11월 30일 Elastic Cloud Hosted 9.5.5 lab에서 `.console` 파일의 요청을 순서대로 실행했습니다. 셸 스크립트는 같은 API를 Kibana에서 호출해 응답을 확인하고, 스크립트 자체는 `bash -n`과 ShellCheck로 문법만 검사했습니다. 공용 lab이라 아래처럼 바꿔 실행한 요청이 있습니다.

| 파일 | 결과 | 바꾸거나 실행하지 않은 것 |
| --- | --- | --- |
| `change-map.console` | 6건 200 | 없음. 만든 component template은 확인 뒤 지움 |
| `change-process.console` | 13건 200 | 저장소와 snapshot은 lab 것(`found-snapshots`)으로. data stream을 지운 뒤 같은 요청으로 복원 |
| `managed-assets.console` | 12건 200, 1건 404(`logs@custom`이 아직 없음. 의도한 결과) | `logs@custom`과 nginx `@custom` pipeline은 다른 이름으로 만들고 pipeline은 `_simulate`로 동작 확인. rollover는 lab data stream으로 |
| `data-definitions.console` | 13건 200 | 당시 ID를 생략한 예에서 문서 오류를 관찰했다. [9.6.0 격리 실험](write-generation/README.ko.md)은 별도 기록이다. |
| `kibana-objects/` | data view, space 복사, export, import 200 | 대상 space는 `lab-recheck`. 당시 복사에서 새 ID를 관찰한 요약만 남음. [9.6.0 가져오기 시험](import-identity/README.ko.md)은 별도 기록 |
| `dashboards-as-code/` | `PUT` 200, 201. 되읽어 비교 | 손으로 쓴 정의는 기본값이 채워져 비교가 항상 실패해서, 예시 파일을 export된 형태로 바꿈 |
| `cluster-config.console` | 12건 200 | 클러스터 설정 변경은 값 대신 `null`로 보내 설정 이름만 확인. voting configuration exclusion 2건은 실행하지 않음. repository analysis는 작은 값(`blob_count=10`)으로 |
| `upgrade-precheck.console` | 15건 200 | snapshot은 lab data stream과 feature state로 범위를 줄임. Kibana feature state 복원은 공용 Kibana를 덮어써 실행하지 않음 |
| `version-inventory.sh` | 부르는 API 4개 200 | 스크립트는 문법 검사만 |
| `data-migration.console` | 4건 200 | 원천 클러스터가 없어 `remote` 절을 빼고 lab data stream 사이에서 reindex |

### Elastic Cloud Hosted 9.6.0 (2026-12-14)

`-96`이 붙은 두 파일은 9.6.0 lab에서 만든 파일입니다. 처음부터 끝까지 그대로 실행했고, 결과는 각 요청 위 주석과 같았습니다. 만든 template, data stream, index는 파일 끝 요청으로 지웠습니다.

| 파일 | 결과 |
| --- | --- |
| `metrics-lifecycle-96.console` | `metrics_enabled`는 `true`. TSDS로 만든 data stream은 `Data stream lifecycle`, `prefer_ilm: true`를 준 것은 `Index Lifecycle Management`가 관리. 업그레이드 전부터 있던 `metrics-*` data stream은 모두 ILM 그대로. `PUT _data_stream/<이름>/_settings`로 `prefer_ilm: true`를 주면 rollover 없이 기존 backing index도 바로 ILM으로 바뀜 |
| `simple-pattern-96.console` | `_analyze` token이 기대한 대로 나오고, index를 만든 뒤 상태가 green |

### 로컬 9.5.7에서 9.6.0으로 (2026-12-14)

`upgrade-95-96/`은 로컬 단일 노드에서 9.5.7을 9.6.0으로 in-place 업그레이드하며 실행했습니다. 실행 순서와 결과 파일은 [`upgrade-95-96/README.md`](upgrade-95-96/README.md)에 있습니다.

2026-12-18에 04의 multi-field, 07의 할당 설정, 10의 원격 reindex와 충돌 재시도를 [9.6.0에서 반복 측정](../repeat-96/)했습니다. ECH에서는 동적 클러스터 설정을 변경하지 않았습니다.
