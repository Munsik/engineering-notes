# 변경 관리 세 편의 공통 지침 대조

2026년 12월 21일. [7e5f163](https://github.com/Munsik/engineering-notes/commit/7e5f1635499ebe14d3c241d40497e5e8c2a252d2)의 원고, [질문표](../reader-decisions-103.md), 출처 목록과 실험·독해 검토 기록을 대조했다. 이 세 편의 원고를 다시 편집하거나 과거 실험을 이번 실행으로 기록하지 않았다. 양 언어 해시는 [보완 기록](project-v1.tsv)에 있다.

## 실제로 달라진 판단

| 원고와 근거 | 대조한 부분 | 보류하는 판단 |
| --- | --- | --- |
| 변경 06 [한국어](../../../src/content/docs/change/06-dashboards-as-code.md) · [영어](../../../src/content/docs/en/change/06-dashboards-as-code.md) · [근거](dashboard-time-review.md) | 한국어 70–78행과 영어 67–75행을 확인했다. 두 회차에서 시간 저장 플래그가 true → false → true로 바뀌었다. 한 건을 기준으로 UTC 시작 포함·끝 제외 구간에서 1건과 0건을 구별했다. 운영본과 후보의 비교 순서를 바꾼 셸 시험은 모의 입력이다. | 브라우저가 실제로 고른 시각은 API 응답으로 알 수 없다. 사용자 화면의 결과와 정의 복원을 분리한다. |
| 변경 07 [한국어](../../../src/content/docs/change/07-cluster-config.md) · [영어](../../../src/content/docs/en/change/07-cluster-config.md) · [근거](allocation-reset-review.md) | 한국어 45–67행과 영어 42–64행에서 과거 문서 800건과 별도 시험 1건의 조건을 대조했다. 지연을 0으로 둔 새 두 회차에서는 설정 해제 뒤에도 미할당 1개가 남았다. 이전 값을 복원해야 0개가 됐다. | 속도는 비교하지 않았다. 속도 질문의 초기 단답 오류와 재시험을 나눠 보존했다. 다른 클러스터에 동일 설정을 일괄 권장할 수 없다. |
| 변경 09 [한국어](../../../src/content/docs/change/09-security-advisory.md) · [영어](../../../src/content/docs/en/change/09-security-advisory.md) · [근거](inventory-scope-review.md) | 한국어 64행부터의 비교와 영문 표에서 버전별 대수와 개별 ID 일치를 분리했다. 과거 집계에서 잃은 ID를 재구성하지 않고 기존 셸에 별도 합성 입력을 넣었다. | 집계는 조사 규모에만 쓴다. 미응답은 안전 판정에서 제외하고 조사 대상에 남긴다. 초기 단답과 근거를 요구한 답은 조건이 다르다. |

- V06 change/09-security-advisory.md [두 실행](../../../labs/change/inventory-scope/README.ko.md)의 A와 C를 바꾼 사례에서 대상별 기대 버전, 셸의 정상 종료와 집계 3/3, 실제 대상별 일치 1/3을 대조했다. 대상이 바뀌면 잘못 패치하거나 필요한 호스트를 놓친다. 확인하지 못한 대상은 별도 조사한다. 변경 관리 예제의 결정은 조사 범위이며 패치 완료나 통제 효과를 측정하지 않았다.

## 전체 확인으로 확대할 수 없는 이유

- [기준 대조표](project-v1.md)의 V01–03과 V07에 해당하는 질문, 연계, 자산 이력이 있다. 원고 작성 전에 어떤 자료를 읽었는지, 가장 가까운 글과의 조치 비교, 시리즈 종료 과제, 모든 파생값의 권리를 이 기록만으로 입증할 수 없다.
- V04–06에 필요한 버전별 구현, 수치와 반례의 근거가 있다. 사전 설계 일시, 불확실성 설계나 효과 주장별 독립 연구·반대 근거의 해당 여부는 별도 검토한다. 사후 검산을 사전 계획으로 소급하지 않는다.
- V08에서 [한국어 문체 규칙 5절](../../style-guide.md)은 글 제목에 질문을 허용하고 절 제목에 제한을 둔다. 07의 45행, 09의 22행에는 질문형 절 제목이 남았다. 후속 교정에서 기존 앵커와 들어오는 링크를 함께 확인한다.
- V09–11의 반론과 시험 기록은 존재한다. 작성과 분리한 두 관점의 반론, 조건을 하나씩 제거한 결과, 실습 직행·초기화의 적용 여부와 언어 전환까지 모두 확인했다는 결론은 보류한다. 모델 응답은 사람의 독해 결과로 집계하지 않는다. 검토표에 기록한 상태와 출판 승인도 구분한다.

## 2026-12-26 · 125회차 V 재심

[125회차](batch125-review.md)

- V01 change/06-dashboards-as-code.md · 2026-12-26 PR #100 head e8304af(Draft)와 main bc6c19e를 대조했다. main은 8261b4a보다 9커밋 앞서지만 games·hub 파일만 바뀌었고 labs/replay와 이 글은 같다. 열린 #101·#102는 change/ 파일을 건드리지 않는다. SOURCES·style-guide는 두 리비전이 같고 체크리스트 54항과 LICENSE 고지만 다르다. 한영 색인(한 43·58·60행, 영 44·59·61행)과 기획 4-6, 그림 두 장의 이력(asset-sources 37·38행)을 확인했다. 공개 시점 권리 고지는 다시 본다.
- V02 change/06-dashboards-as-code.md · CI로 dashboard를 배포하는 Kibana 운영자가 묻는 네 질문을 05·01·ingest/06과 비교했다. 운영에서 고친 정의를 덮어써도 되는지, GET 경고가 있을 때 PUT해도 되는지, time_range를 빼고 보내면 어떻게 되는지, dashboard가 열리는데 주문이 맞는지다. 05는 NDJSON 이관과 참조, 01은 저장된 객체 복원을 다룬다. 이 글은 쓰기 전에는 직전 배포본, 쓴 뒤에는 승인본과 비교하도록 판단을 바꾼다. 반례는 후보와 먼저 비교하면 생기는 오탐(guards 1)이다. 기준본 부재·파일 증감·동시 편집은 보류로 남기고 Terraform, 제한 접근 모드 변경, 브라우저 시간 선택은 범위 밖으로 뒀다.
- V03 change/06-dashboards-as-code.md · 색인의 'dashboard를 Git으로 관리하고 싶다'(한 60·영 61행)와 05의 다음 글 링크(05 한 24행)에서 시작해 이 글이 05로 돌아가는 링크(한 32·영 29행)를 대조했다. 독자가 남기는 산출물은 경고 없는 GET 파일, LAST_DEPLOYED_SHA, 쓰기 전후 비교 결과, 문서 ID·시각 조회다. 다음 질문은 정의가 같은데 주문이 안 보일 때의 시간 필터·패널 범위·인덱스 권한(한 84–86행)이다. 관련 글 footer는 KO related(05·01·ingest/06)를 언어별로 바꿔 쓴다. 대표 주소는 언어별 하나이고 옛 앵커(무엇이-달라졌나/what-changed)는 유지된다.
- V04 change/06-dashboards-as-code.md · 2026-12-26 Elastic 원문을 다시 읽었다. 정의·의무(Upsert PUT의 전체 교체 경고와 접근 모드 403, GET warnings 필드, 가져오기 Prerequisites의 Dashboard All·1 MB, 패널 제한 1,000/1,000/100과 총 1,000, range의 gte/lt), 기능 단계(Dashboards API Stack 9.5 GA·9.4 Preview, Export JSON·앱 가져오기 9.6 GA, Terraform 리소스 technical preview), 구독(self-managed Basic·Hosted 첫 등급의 Dashboards·Kibana Spaces)을 구현 관측(9.6.0 self-managed Basic 두 회차, 과거 9.6.0 로컬 objects 기록)과 나눴다. 효과 주장은 없다. 원문에 추가된 'Check warnings before you update a dashboard' 절은 본문과 어긋나지 않는다.
- V06 change/06-dashboards-as-code.md · 업무 결과(운영 주문이 배포한 dashboard에 보이는가), 시스템 판정(HTTP 201·200·409·500, 비교 종료 코드 0·1·2), 실제로 끝난 일과 미확인을 구분했다. 두 회차에서 끝난 일은 저장 플래그 true→false→true와 직접 검색 1건·0건이다. 브라우저가 고른 시간, 패널 표시 숫자, GitHub 운영 배포, 비교와 쓰기 사이 동시 편집은 미확인이다. 판단이 갈리는 사례는 같은 Kibana 다른 공간의 같은 ID(409 → 대상별 ID 201)와 후보와 비교할 때의 오탐(guards 1)이다. 과거 500은 원인 미확정으로 두고 문서상 403과 구분했다. 보안 글이 아니다. API 키와 공간 권한은 '별도로 확인'으로 남겼다.
- V10 change/06-dashboards-as-code.md · 집필 뒤 책임자 관점은 'Git이 기준이니 승인본과 곧바로 비교해 덮어쓰자'이다. 이 조건을 빼면 운영이 직전 배포본과 같아도 guards에서 1이 나와 정상 배포가 막히고, 검사를 건너뛰면 운영에서만 한 수정이 사라진다. 시니어 실무자 관점에서는 세 가지를 검토했다. 경고 없는 GET이면 data를 그대로 PUT해도 된다고 보면 생략한 time_range가 지워진다(두 회차 false). 예제 web-logs-overview.json에도 time_range가 없다. 요점이 data view ID만 대조하고 시간 범위 확인이 빠진 반론은 125회차에 요점을 고쳐 해소했다(시간 필터·패널 범위를 먼저 확인하고 data view는 ID 또는 패널 안의 data_view_spec). 모델이 작성한 반론 검토이며 실제 실무자 검토가 아니다.
- V11 change/06-dashboards-as-code.md · 한영에서 2026-12-01 10:30 UTC, 10:00–11:00(시작 포함·끝 제외)과 11:00–12:00, 1건·0건, 1 MB, 1,000/1,000/100과 총 1,000, 500·403·409·201·200, 비교 종료 코드 0·1·0, guards 9건×2를 확인했다. 부정('GitHub에서 운영 배포를 실행하지 않았습니다', 제한 접근 모드 미시험, 브라우저 선택 미측정)과 보류(기준본 부재·파일 증감 시 중지, 경고 시 교체 안 함), ID·코드(receipt, web-logs-overview, LAST_DEPLOYED_SHA, released/dashboards, config.ref_id, data_view_spec)와 권고 강도도 대조했다. 외부 링크 37개는 같은 집합이고 모두 HTTP 200이다. 저장소 재검산만 했다. 모델 대리(dashboard-time-reader.jsonl)와 실제 독자, 편집 승인, 공개는 별도이며 실제 독자와 승인은 미확인이다. PC·모바일 화면은 조정자 확인 몫이다. 320·1280px 한영 표·언어 전환·직접 진입을 화면 검사(article_tables·direct)로 확인했다.
- V01 change/07-cluster-config.md · 착수 e8304af와 main bc6c19e(병합 기준 8261b4a 이후 9커밋은 games 관련 10파일만 변경)를 대조했다. 이 글·labs/change·labs/repeat-96·SOURCES·style-guide는 main과 같고 LICENSE와 체크리스트 추가 5항만 다르다. 열린 #101·#102는 이 글과 변경 색인·자산을 건드리지 않는다. 한영 변경 색인 44·45행과 자주 묻는 질문 61·62행의 TLS 앵커, change/08의 #plugin·#plugins·#rolling-restart 앵커가 현재 절 제목과 맞는다. main 고정이 아닌 repeat-96 두 링크(트리 7b2bc24, local-restart.json 5b4c067)와 그림 권리는 공개 시점에 다시 본다.
- V02 change/07-cluster-config.md · 변경 작업 승인자에게 동시 교체로 시간을 줄일지, 첫 노드가 돌아오고 주문 조회가 되면 다음 노드를 내려도 되는지, persistent를 null로 지우면 작업 전 상태로 돌아가는지, 일시 재시작과 영구 제거를 같은 절차로 할지 묻는다. 가장 가까운 operations/08은 복제본·스냅샷 설계와 800건 기록, operations/07은 이탈 원인, change/02는 롤백 판단이 목적이다. 이 글은 기존 원고 개정으로 노드 시작값 primaries가 드러나는 반례와 투표 구성 대조를 더했다. 0개 복제본 green은 반례, 재합류 직후 다음 노드 중단은 보류, 관리형 교체·버전 업그레이드·동시 두 대 중단은 범위 밖이다.
- V03 change/07-cluster-config.md · 한영 변경 색인의 읽는 순서(01·02로 틀을 잡은 뒤 문제별 진입)와 07 행, 08의 재시작·plugin 링크를 대조했다. 직행한 독자에게 필요한 마스터·데이터 역할, 현재 투표 구성의 과반, allocation enable의 적용 범위를 본문 24–43/21–40행에서 먼저 설명한다. 남길 산출물은 클러스터·노드별 설정, orders 사본 배치, last_committed_config와 노드 이름 대조, 단계별 미할당 수다. 다음 질문은 related의 operations/08·07, change/02로 이어진다. 언어별 주소는 하나씩이며 리디렉션 정의는 없다.
- V04 change/07-cluster-config.md · 2026-12-26 Elastic 공식 문서 33개 본문을 다시 받아 정의·의무(라이선스 갱신 응답의 acknowledge, 저장소 단일 쓰기·readonly, 투표 제외 조건과 평상시 비움), 구현 동작(설정 우선순위 transient→persistent→yml→기본값과 null 해제, enable의 이후 할당 한정, low 85%·high 90%·max_headroom, 데이터 역할 제거 시 시작 거부, ssl/certificates의 JRE 기본 컨텍스트 제외, PEM 동시 교체와 같은 이름 재로딩, 안정화 plugin API의 메이저 범위, API 키 소유자 권한 스냅샷 갱신, 저장소 분석의 보장 한계)과 9.6.0 Basic 자체 관리형 실측을 나눴다. 문서는 v9 latest이고 사용 기능에 preview·beta 표기가 없다. 효과 주장은 없어 동료 심사 연구 대상이 아니다.
- V06 change/07-cluster-config.md · 업무 기대는 주문 조회 유지와 다음 노드 중단 가능 여부다. 시스템 판정은 각 단계 orders 문서 수 1건과 yellow·미할당 1, null 해제 뒤 두 데이터 노드의 enable NO였다. 실제로 끝난 일은 원래 값 all 복원 뒤 활성 사본 2개다. 조회가 돼도 사본이 하나뿐이면 다음 중단을 보류하고, 복제본 0개 인덱스는 green이어도 같은 판단이 필요하다. 복구 시간, 두 대 동시 중단, 선출 실패, 실주문 영향과 Hosted 9.5.5의 당시 응답은 미확인이다. 인증서·API 키는 문서 근거이며 이 환경에서 실행하지 않았다.
- V10 change/07-cluster-config.md · 모델이 작성한 반론 검토다(실제 실무자 아님). 책임자 관점의 '공식 절차도 null로 재활성화한다'는 반론은 선행 값이 없던 repeat-96에서 null 해제 후 0개, yml에 primaries를 둔 새 실험에서 1개로 갈려 해소했다. 시니어 실무자 관점의 '재합류 직후 yellow는 지연 1m 탓'은 지연 0과 allocation explain의 enable NO로 배제했다. '조회 1건이면 진행'은 사본 하나뿐인 상태라 기각했다. 미해결은 yml에 primaries를 둔 구성이 실무에서 얼마나 흔한지, 같은 장비 두 회의 독립성, 두 대 동시 중단과 선출 실패다.
- V11 change/07-cluster-config.md · 한영의 시험일 2026-12-21과 확인일, '이때는 다음 노드를 내리지 않습니다'/'Keep the next node running', 일시 재시작과 영구 제거의 구분, 85%·90%, 800건과 1건, 투표자 3명의 과반 2명, 0·1·1·1·0, orders·protected·last_committed_config, Console 두 블록 동일, 표 17행, 외부 URL 42개 집합 동일, 핵심 판단 링크 각 2곳을 대조했다. 권고 강도는 권장/recommend와 의무 표현을 원문과 맞췄다. PC·모바일 화면, 모델 대리 시험, 실제 독자와 편집 승인은 별도이며 조정자의 320·1280px 확인이 끝난 경우에만 E로 확정한다. 320·1280px 한영 표·언어 전환·직접 진입을 수정본 화면 검사(article_tables·direct)로 확인했다.
- V09 change/07-cluster-config.md · 한영 요점의 결정(다음 노드를 빼기 전 남은 노드의 선출 가능 여부 확인)이 같다. 기대 Y인 전이 질문에 31b 단답·설명형이 한영 Y로 개정 전후 두 회차 같았다. 320·1280px 한영 화면을 확인했다. 모델 대리 독해이며 실제 독자는 미확인이다.

## 2026-12-26 · 126회차 V 재심

[126회차](batch126-review.md) · [보안 v1.4 점검](batch126-security-v14.md)

- V01 change/09-security-advisory.md · 2026-12-26 PR #100 head bbf2f2f(Draft, OPEN, base 8261b4a)와 main bc6c19e를 대조했다. main의 9커밋은 games·hub 10파일만 바꿨고 #101(16파일)·#102(6파일)는 change/·labs/change·자산을 건드리지 않는다. SOURCES·style-guide·SECURITY·SECURITY-VALIDATION은 base와 같다. 착수 해시가 matrix·project-v1 기록(a3e7e41e…/61eded1f…)과 같았고 인용한 Git 객체 9개(inventory.json 7d7d444, version-inventory.sh a3ee553, inventory.py 4f3d5cb, server.py d6e44cf, inventory-scope README 07d98e5·replay 4a850e9·run1/2 8811c83, ops-checks 트리 d9ef08f)가 inventory-scope-sources.tsv와 같다. 한영 색인(한 46·65행, 영 47·66행), access/05의 링크(한 74·영 71행), 08의 버전 선택 절 앵커와 그림 이력(asset-sources 41행)을 확인했다. blob/main 링크와 PR에서 바뀐 labs/change/README.md(43fd038→c8a4a08, 09 관련 39행은 동일)는 공개 시점에 다시 본다.
- V02 change/09-security-advisory.md · 자체 관리형 9.x 운영 담당자와 보안 승인자의 질문 네 개를 access/05(패치와 지원 72–74행), change/08(최신 patch 선택 214행), change/07(번들 JVM 103행), change/11과 비교했다. 질문표 83행의 '긴급 중단 근거가 충분한가'와 '제품 버전이 같은 두 노드에 JDK 공지를 똑같이 적용할까', 그리고 'Fleet 버전별 대수로 패치 목록을 만들까', 'Kibana에만 공지가 나오면 Kibana만 올릴까'다. 이 글은 설치 파일 대신 노드별 실행 JVM과 공지 조건, 집계 대신 Agent ID별 버전으로 판단을 바꾼다. 반례는 A·C 교환(집계 3/3, ID 1/3)이고 미응답·버전 누락은 보류로 남긴다. 실제 패치, ECH·ECE·ECK, 유료 기능 전환, JDK 공급자 공지의 해석은 범위 밖이다.
- V03 change/09-security-advisory.md · 한영 변경 색인의 구성 표(한 46·영 47행)와 자주 묻는 질문 '보안 공지가 나왔는데 우리가 해당되는지 모르겠다'(한 65·영 66행), 읽는 순서(03·08·09)에서 시작해 직행한 독자에게 필요한 전제(ESA 구성 24/21행, 노드 정보 권한 34/31행, Fleet 권한·기본값 48/45행)를 본문 앞쪽에서 설명함을 확인했다. 남길 산출물은 보안팀 전달 기록 세 항목(89–91/86–88행)이고 다음 질문은 related의 08·11과 access/05로 이어진다. 08에서 들어오는 #어느-버전으로-갈지-고르기·#choosing-which-version-to-go-to는 유지했다. 이번에 바꾼 절 제목 세 개를 가리키는 링크는 저장소에 없다. 언어별 대표 주소는 하나다.
- V04 change/09-security-advisory.md · 2026-12-26 Elastic 원문 15개를 다시 받아 정의·정책(Product Security: ESA는 식별자·CVE·요약·영향 버전·해결과 완화·CVSS 심각도를 담고, 제3자 의존성은 새 CVE 없이 upstream CVE를 참조, 스캐너 결과 문의 경로), 구현 동작(nodes info의 cluster monitor·manage 권한과 jvm.using_bundled_jdk 필드, cat plugins는 사람용이며 앱은 nodes info 사용, Fleet agents의 fleet-agents-read·space 미지정 시 기본 공간·showInactive 기본 false·showAgentless 기본 true·perPage 기본 20, 번들 JVM은 기능 일부만 사용하며 필요하면 ESA 발행, ES_JAVA_HOME, Kibana는 Elasticsearch 뒤 같은 버전, EOL 1.2 Maintenance와 1.3 Support 구분), 구독(self-managed 표 plan-basic 열의 Fleet app·Elastic Agent 체크)을 9.6.0 로컬 보관본과 합성 재실행과 나눴다. 본문에 특정 ESA ID·CVE·CVSS·수정 버전은 없어 해당 대조는 비해당이다(RSS 최신 2026-12-22 Kibana 9.5.8 ESA는 인용하지 않음). API 문서는 v9이며 preview 표기가 없다. 효과 주장은 없어 동료 심사 연구 대상이 아니다.
- V07 change/09-security-advisory.md · 입력(9.6.0 로컬 lab의 inventory.json, node ID는 inventory.py가 node1로 치환), 합성 입력과 파생값(replay.py가 만든 run1/2.json), 코드(저장소의 version-inventory.sh·inventory.py·server.py·replay.py, MIT)의 Git 객체를 확인했다. 그림 fleet-agent-versions.jpg(53bcaee2…, 800×217)는 fc53c51에서 추가됐고 같은 커밋의 캡처 목록(planning/captures/change-captures.md 40·47·56행, 4c8f597b에서 삭제)에 2026-11-28 ECH 9.5.5, KQL 필터로 촬영했다는 기록이 있다. 화면에는 lab-host-01·lab-recv-01/02와 lab 정책 이름만 보인다. 126회차에 한영 본문(한 56·영 53행)에 촬영 배포·버전·날짜를 적었다. 게시 권한은 asset-sources의 2026-12-20 저자 확인 범위이고 Elastic 화면의 제3자 권리는 별도 허가서가 없다는 기록을 유지한다.
- V08 change/09-security-advisory.md · 한영 모두 스캐너 상황 → 공지 범위·조건 표 → 실행 JVM → 인벤토리 범위 → 원본 대조 → 버전 선택 → 전달 기록 순으로 재독했다. 126회차에 문체 기준 5절에 맞춰 질문형 절 제목 셋(한 22행, 영 19·29행)을 서술형으로 바꾸고, 같은 글 안의 Agent/에이전트리스 혼용을 agentless로 맞췄다(한 48행). 영어는 maintenance가 작업 시간과 유지보수 기간 두 뜻으로 쓰여 80행을 'maintenance term'으로 구분했다. 영국식 철자는 없고 아포스트로피 표기가 같다. 남은 차이는 다른 파일인 변경 색인 46행의 'patch 버전 선택'과 본문 '패치'의 표기다.
- V10 change/09-security-advisory.md · 모델이 작성한 반론 검토다(실제 실무자 아님). 책임자 관점의 '집계가 맞고 셸도 성공했으니 ID 재대조는 비용'은 A·C 교환에서 집계 3/3·ID 1/3으로 기각했다. '확인된 대상은 전체 조사 완료를 기다릴 필요가 없다'는 표 첫 행과 맞다. '번들 JVM 이슈는 대개 해당 없고 필요하면 ESA가 나온다고 Elastic이 밝혔으니 ESA가 없으면 종결'은 본문이 이유 없이 부정만 해 일부 미해결이다. 시니어 실무자 관점의 '스크립트 보고서로 미응답 노드를 볼 수 있나'는 version-inventory.sh 13행 filter_path에 _nodes가 없어 볼 수 없고, 본문에 그 사실과 `_nodes`로 실패 수를 확인하라는 문장을 넣어 해소했다. 스크립트가 showInactive 없이 조회해 비활성 Agent가 빠지는 점은 48/45행에서 해소했다. 요점에 Agent ID 재대조와 판단을 뒤집는 조건이 없는 점은 조정자가 요점을 고쳐 해소했다. 모델이 작성한 반론 검토이며 실제 실무자 검토가 아니다.
- V11 change/09-security-advisory.md · 한영에서 2026-12-21 기준, 2026-12-18 실행, 2026-11-28 캡처, 9.6.0·Hosted 9.5.5·9.5.4/9.5.5, 27.0.1.1, 10분, 0.218·0.208·0.010초, 3/3·1/3과 분모 3, perPage=100, A·B·C, monitor·manage·fleet-agents-read, jvm.using_bundled_jdk·ES_JAVA_HOME을 대조했다. 부정('실제 패치나 유료 기능 전환을 시험하지 않았습니다'/'did not install a patch or change subscription tiers', ESA 미발견은 안전이 아님)과 보류(미확인 노드, 버전 누락)가 같다. 권고 강도는 한국어 '확인해야 합니다'에 맞춰 영어 37행을 지시문으로 바꿨다. 외부 링크 25개가 같은 집합이고 모두 HTTP 200이다. check_pairs·check_collections는 종료 0이다. 저장소 검사, 모델 대리 시험, 실제 독자(미확인), 편집 승인과 공개는 별도다. 320·1280px 한영 표·언어 전환·직접 진입은 수정본 화면 검사(article_tables·direct)로 확인했다.
- V09 change/09-security-advisory.md · 한영 요점의 결정(공지 적용 여부는 실제 실행 중인 구성 요소별로 판단), 근거(번들 JDK는 제품 버전만으로 확정 불가), 첫 기록(노드별 런타임과 공지 조건), 전환 조건(작업 직전 Agent ID·버전 재대조, 기능을 켜거나 공지 조건이 바뀌면 재판단)이 같다. 기대 Y인 전이 질문에 31b 단답·설명형이 한영 Y로 개정 전후 두 회차 같았다. 320·1280px 한영 화면을 확인했다. 모델 대리 독해이며 실제 독자는 미확인이다.

## 2026-12-26 · 127회차 정정

- V07 change/09-security-advisory.md 정정 · 126회차의 V07 확인을 철회한다. 촬영 환경(ECH 9.5.5, 2026-11-28)은 캡처 결과 기록으로 확인했지만 Fleet Agents 화면은 Elastic 제품 화면이고 제3자 공개 권한 허가 기록이 없다. 다른 글의 Kibana 화면과 같은 기준으로 미확인에 둔다. [127회차](batch127-review.md)

## 2026-12-26 · 134회차 용어 재심

[134회차](batch134-review.md)

- V08 change/06-dashboards-as-code.md · 문체 기준 1절(dashboard 영어 그대로, 한 글 안 혼용 금지)에 맞춰 한국어 본문의 대시보드 12곳과 데이터 뷰 2곳을 dashboard·data view로 바꿨다. 코드·링크 주소는 바꾸지 않았고 요점은 이미 영어 표기라 그대로다. 영어 본문은 바뀌지 않았다. 다른 V 항목은 125회차 판정을 유지한다.
- V08 change/07-cluster-config.md · 문체 기준 1절(shard·rolling restart 영어 그대로, 한 글 안 혼용 금지)에 맞춰 한국어 본문의 샤드 15곳, 마스터 8곳, 플러그인 3곳, 순차 재시작 2곳을 영어 표기로 바꿨다. master·plugin은 표에 없어 같은 원칙을 적용했고 변경 08이 링크하는 #plugin 앵커와도 맞다. 기본 shard·복제본·사본은 글 안에서 한국어로 일관돼 바꾸지 않았다(사본은 primary와 replica를 함께 가리켜 replica로 바꾸면 뜻이 달라진다). 요점은 바뀌지 않았다.


## 2026-12-27 · [143회차 재심](batch143-review.md)

- V05 change/06-dashboards-as-code.md 직전 결과를 읽고 9bf800f에 새 시험의 입력·독립 기대값·철회 조건을 먼저 고정했다. Basic 9.6.0 두 환경에서 주문 ID와 시각을 고정하고 같은 패널의 시간만 지정·생략·복원했다. GET과 내보내기는 두 번 모두 참·거짓·참이다. 독립 검색 두 구간의 건수는 각각 1건과 0건이며 회차 간 편차는 0이다. 두 응답의 셸 재생은 각각 9건으로 별도 집계했다. 브라우저가 선택한 시간·실제 배포는 범위 밖이다. [새 원본](../../../labs/change/dashboard-time/repeat143)과 [실행 전 기준](../../../labs/change/dashboard-time/PLAN-143.md)을 대조했다.
- V09 change/06-dashboards-as-code.md 운영 주문 ID와 시각을 대조하며 제목 일치만으로 배포 완료를 판단하지 않는다. 두 언어와 두 회차에서 31b 설명·단답, 자유 단답이 모두 N이며 서술형은 운영 주문을 먼저 확인했다. 작은 모델의 한국어 제한 단답 Y는 그대로 남겼다. 도입과 실험 뒤의 링크를 사용한다. 브라우저 예측 실습이 없는 글이다. [원문과 재시험](../../../labs/editorial-103/reader/retest143)을 참고한다.
- V11 change/06-dashboards-as-code.md 개정본의 양 언어에서 10:30 UTC 주문, 두 시간대, 시간 복원 플래그, 정의와 실제 표시를 각각 확인할 조건을 대조했다. 일반·직행·언어 이동은 143회차 화면 검사에 기록한다. 실제 독자 참여와 최종 승인은 미확인이다.

## 153회차 기존 원본 재검산

[반례와 원자료](batch153-review.md) · [인용 대조](batch153-sources.tsv)

- V05 change/06-dashboards-as-code.md [두 묶음](../../../labs/change/dashboard-time)의 raw와 repeat143을 check.py로 따로 검산했다. 모든 회차에서 timeRestore는 참·거짓·참이고 구간별 조회는 1건과 0건이었다. 기본 비교의 결과와 사전 계획을 별도로 고정한 반복을 나눴다. 브라우저 자동 선택과 운영 배포는 검증하지 않았다.
- V07 change/06-dashboards-as-code.md 예전 화면 두 장 대신 저장소의 [예시 JSON](../../../labs/change/dashboards-as-code/dashboards/web-logs-overview.json)에서 두 패널의 data_source와 metrics를 읽어 표를 만들었다. median은 bytes를, unique_count는 clientip를 쓴다. IP 수는 방문자 수와 다를 수 있다. 주문 receipt와 그 시간은 실행기에 선언한 합성 입력이다. Web logs의 실데이터나 제품 화면을 새로 배포하지 않는다.
- V09 change/06-dashboards-as-code.md 원래 핵심 판단의 두 언어 해시는 그대로다. 제목 일치만으로 운영 데이터임을 증명할 수 없다는 답과 첫 조치를 다시 확인했다. 제한 단답의 오류는 아래에 남긴다.
- V11 change/06-dashboards-as-code.md 두 언어에서 39개 주소를 각각 42회 인용한다. 새 표의 집계 연산과 필드, 도식, 경고가 있는 GET과 전체 교체 PUT의 구별을 확인했다. 두 폭에서 3개 표의 끝과 두 경로의 요점 진입을 확인했다.
