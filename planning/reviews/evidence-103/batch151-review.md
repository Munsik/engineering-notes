# 151회차 업무 복구와 검색 범위 재검증

2026년 12월 27일. [직전 상태](pr100-history-07ccae8.md) · [판정별 원문과 원자료](batch151-sources.tsv) · [새 실험 원본](https://github.com/Munsik/engineering-notes/commit/f929633b725a9cbb71803496655ccee6d5794d72) · [실험 안내](https://github.com/Munsik/engineering-notes/commit/ed10811f664e73fa8008bfc004dc72a549298267).

두 글의 현재 판단을 각각 복귀를 보류할 때와 frozen 이전을 보류할 때로 좁혔다. 새로 수행한 여덟 독립 회차의 원자료와 이전 실험의 기록을 구분했다. 원고에서 인용한 외부 자료는 두 글에서 57개이며 두 글에 모두 쓰인 자료는 한 번씩만 셌다. 출처표의 행 번호는 해당 언어에서 링크가 처음 나오는 위치다. 근거와 예외는 별도 열에 적었다. 과거 GitHub 링크 26개는 해당 리비전 파일 또는 디렉터리의 대표 파일과 원격 바이트가 일치했다. main의 두 실험 안내가 작업본과 달라 업그레이드 점검의 생략 범위와 저장소 환경을 main의 bc6c19e에서도 다시 읽었다.

계획은 결과를 얻기 전에 별도 작업본에서 고정했다. 여기에는 계획과 결과를 순서대로 가져왔다. 두 계획 디렉터리와 실험 결과의 Git 트리 식별자를 최초 기록과 대조했다. 이 브랜치에서 계획과 결과를 가져온 시각을 시험 시각으로 해석하지 않는다. 실험과 검산에서 고객 데이터를 사용하지 않았다. 외부 자료의 설정과 구독은 확인일의 지원 조건이며, 계약별 세부 사항이나 사용자의 실제 환경을 확인한 결과는 아니다.

## 변경 관리 08 · 스냅샷 성공과 주문 복구를 따로 확인하기

2026년 12월 27일 KST. [한국어](../../../src/content/docs/change/08-major-upgrade.md)와 [영어](../../../src/content/docs/en/change/08-major-upgrade.md)의 이전 근거는 [115차](batch115-review.md)·[편별 검토](batch-upgrade-review.md)에 있다. 독립 재검산에는 이미 수집한 원본을 사용했다.

### 계획과 실제 자료

[한국어 계획](https://github.com/Munsik/engineering-notes/blob/eb1ddc22bb3efcd7eecdc6cfb618f93c289baad4/labs/change/restore-gate/confirm151/PLAN.ko.md) · [English plan](https://github.com/Munsik/engineering-notes/blob/eb1ddc22bb3efcd7eecdc6cfb618f93c289baad4/labs/change/restore-gate/confirm151/PLAN.md) · [입력](../../../labs/change/restore-gate/confirm151/cases.py) · [실행기](../../../labs/change/restore-gate/confirm151/run.py) · [오프라인 검산](../../../labs/change/restore-gate/confirm151/verify.py) · [네 회차 원자료](https://github.com/Munsik/engineering-notes/tree/f929633b725a9cbb71803496655ccee6d5794d72/labs/change/restore-gate/confirm151/raw)

결과를 알기 전에 고정한 후속 계획은 기존 관측과 소스 차이로 예상값을 정했다. 기존 리허설을 사전 등록한 자료로 소급하지 않는다. 계획 두 파일과 코드 세 파일의 SHA-256이 네 원본의 첫 줄에 든 manifest와 모두 일치했다. 완료 표지, 실행 순서, 버전·환경, 주문별 응답, 분석 결과를 독립적으로 대조했다. 기존 검산 로그 두 파일도 바이트가 같았다. 같은 자료의 검산 횟수를 실험 횟수에 더하지 않는다.

| 버전 | 1회차 | 2회차 | 회차당 고정 단계 | 회차당 응답 | HTTP 200 / 201 / 400 |
| --- | --- | --- | ---: | ---: | --- |
| 9.5.5 | [1회](../../../labs/change/restore-gate/confirm151/raw/9.5.5-run1.jsonl) | [2회](../../../labs/change/restore-gate/confirm151/raw/9.5.5-run2.jsonl) | 28 | 30 | 25 / 3 / 2 |
| 9.6.0 | [1회](../../../labs/change/restore-gate/confirm151/raw/9.6.0-run1.jsonl) | [2회](../../../labs/change/restore-gate/confirm151/raw/9.6.0-run2.jsonl) | 34 | 35 | 32 / 3 / 0 |

- 한 회차는 새로 만든 자체 관리형 Elasticsearch 단일 노드 한 대다. 네 UUID가 서로 달랐다. 각 버전에서 두 회차의 이미지 ID와 서버 빌드 SHA가 같았다. 공통 환경은 Linux용 Docker 이미지의 aarch64, Python 3.15.0, Basic 활성, CPU 1개, 컨테이너 메모리 2,160 MiB, 최대 힙 805,306,368바이트(768 MiB), 보안·ML 비활성이다. 요청은 컨테이너 안의 루프백으로만 보냈다. 노드 내부의 임시 저장소를 운영 장애 대책으로 제안하지 않는다.
- 시작 확인과 각 파일 첫 줄의 환경, 마지막 완료 표지를 제외하면 130개 응답이다. 계획의 124개 단계에서 스냅샷 조회를 6회 더 했다. 여덟 스냅샷 중 여섯은 첫 조회에서 IN_PROGRESS, 두 개는 이미 SUCCESS였다. 9.5.5의 short·full 네 건과 9.6.0의 short 두 건을 한 번씩 더 조회했다. 재조회 차이로 완료 속도를 비교할 수 없다.
- [GET /](https://www.elastic.co/docs/api/elasticsearch/operation/operation-info)의 version.build_hash는 Elasticsearch가 보고한 빌드의 Git 커밋 SHA다. Engineering Notes의 커밋, Docker 이미지 ID, 태그 소스의 SHA-256과 구분한다. 9.5.5는 `48acba663b09e70b115dd879329141506c377890`(Lucene 10.5.1, JVM 27), 9.6.0은 `652adcbb4f0ec11fa3948fb0a1a1192149dcc5cf`(Lucene 10.5.2, JVM 27.0.1.1)이다. 9.6.0 값은 이전 분석기 기록 및 144차의 9.6.0 환경 응답과도 같았다.
- 캡처하려면 공식 이미지 두 개와 로컬 Unix 소켓의 Docker를 갖춘 새 사본에서 `python3 -B verify.py --plan`으로 입력을 확인하고 `python3 -B run.py --capture fresh`를 실행한 뒤 `python3 -B verify.py --raw fresh`로 대조한다. fresh는 기존에 없어야 한다. 보관한 자료만 확인하려면 실행기 없이 `python3 -B verify.py --raw raw`를 사용한다. 실행 실패·미완·환경 불일치는 보류하고 하나라도 예상을 벗어나거나 같은 버전의 두 결과가 다르면 해당 일치 주장을 철회한다.

### 복구 판단을 바꾸는 두 반례

[스냅샷 생성](https://www.elastic.co/docs/api/elasticsearch/operation/operation-snapshot-create)에서 비동기 요청이 접수된 단계, [스냅샷 조회](https://www.elastic.co/docs/api/elasticsearch/operation/operation-snapshot-get)의 완료 상태, 변경 책임자의 업그레이드 승인은 별개다. 네 노드 모두 합성 주문 인덱스와 접수 데이터 스트림을 필수로 정한 뒤 쓰기를 멈추고 선택 범위만 바꿨다. 여덟 PUT 모두 HTTP 200과 accepted=true였다. 각 조건의 최종 결과는 회차 간 차이가 없었다.

| 선택한 범위 | 완료한 스냅샷 | 회차당 성공 샤드 | 필수 대상 충족 | 변경 판단 |
| --- | ---: | ---: | ---: | --- |
| short · 주문만 | 4/4 | 1/1 | 0/4 | 접수 스트림이 빠져 보류 |
| full · 주문과 스트림 | 4/4 | 2/2 | 4/4 | 목록 확인 후 복원·조회 시험으로 진행 |

원본의 각 13행과 16행은 접수, 14~15행은 short의 조회다. full의 완료 응답은 9.5.5에서 18행, 9.6.0에서 17행이다. full에 실제 목록에서 읽은 백킹 인덱스와 스트림 이름이 들어 있다. 두 조건 모두 실패 샤드는 없고 전역 상태와 기능 상태를 제외했다. short의 SUCCESS는 요청 범위 안에서 맞다. 스냅샷이 PARTIAL이거나 실패했다는 설명은 틀리다. 범위를 미리 좁힌 네 건이므로 4/8을 운영 누락 확률로 추정하지 않는다.

[복원](https://www.elastic.co/docs/api/elasticsearch/operation/operation-snapshot-restore)은 매번 full에서 주문 인덱스만 이름을 바꿔 같은 노드로 수행했다. 네 번 모두 샤드 1/1, green이었다. 송신 중인 주문을 포착한 시험이 아니다. 별도 입력으로 정한 마감 원장은 A 취소 순번 2, B 결제 순번 1이다. 각 단계 네 회차, 전체·결제 두 조회로 총 24개 응답에서 합계·ID·순번·상태·샤드 실패와 시간 초과 여부를 대조했다.

| 복원본 | 전체 조회 | 결제 조회 | 마감 원장 대조 |
| --- | --- | --- | --- |
| 복원 직후 | A 결제 1 | A | B 누락, A 취소 누락 |
| B만 추가 | A 결제 1, B 결제 1 | A, B | 전체 2건과 ID는 맞지만 A 상태와 순번이 다름 |
| A 취소도 적용 | A 취소 2, B 결제 1 | B | 두 조회와 주문별 상태 모두 일치 |

책임자가 성공한 샤드만으로 승인하면 short를 놓친다. 실무자가 전체 건수와 ID만 맞추면 B를 추가한 단계에서 A의 미반영 취소를 놓친다. 두 반례의 조치는 각각 필요한 스냅샷 목록 보완과 누락 변경의 재생이다. 실제 전환은 호환되는 이전 버전 환경에서 기한 안에 업무 조회까지 성공해야 한다. 스트림 재개, 전역 상태·라이선스, Kibana 기능 복원, 처리 중이던 주문, 다운그레이드 및 서비스 중단 시간은 이 네 회차에서 확인하지 않았다.

### 분석기 경고와 빌드별 관측

[알려진 문제](https://www.elastic.co/docs/release-notes/elasticsearch/known-issues)의 9.6.0 절은 두 식의 실패와 기존 샤드가 열리지 않을 위험을 설명한다. [#164857](https://github.com/elastic/elasticsearch/issues/164857)은 9.5.5·9.5.6의 사례를, [#164859](https://github.com/elastic/elasticsearch/pull/164859)는 정규식으로 만든 자동자의 결정화 변경을 설명한다. [릴리스 기록](https://www.elastic.co/docs/release-notes/elasticsearch)의 9.5.7에도 수정 항목이 있다. 수정 버전 목록만으로 이번 9.6.0 결과를 단정하지 않았다.

- 2026년 12월 27일 확인한 [v9.5.5](https://raw.githubusercontent.com/elastic/elasticsearch/v9.5.5/modules/analysis-common/src/main/java/org/elasticsearch/analysis/common/SimplePatternTokenizerFactory.java)의 SimplePatternTokenizerFactory는 문자열을 그대로 전달한다. 원문 SHA-256은 `3f455f66fd358d0f22c5908ffcda417f53d6adc5a123cde6c212e19698b58db1`이다.
- [v9.6.0](https://raw.githubusercontent.com/elastic/elasticsearch/v9.6.0/modules/analysis-common/src/main/java/org/elasticsearch/analysis/common/SimplePatternTokenizerFactory.java)에서는 필요할 때 Operations.determinize를 적용한 뒤 dfa.get()을 전달한다. 원문 SHA-256은 `af164daa4612fb94b99cf54b4e5bb911a535db45274ae6d25c9ba65d589ac8b0`이다.
- 이 소스는 실행 전 가설의 근거다. 실제로 반환된 토큰과 HTTP 상태는 아래 요청 원문에서 독립적으로 확인했다. 두 버전에서 JVM과 Lucene도 달라 이 한 변경만의 인과 효과나 모든 9.6.0 배포의 동작을 분리하지 못한다.

| [분석 API](https://www.elastic.co/docs/api/elasticsearch/operation/operation-indices-analyze)와 입력 | 9.5.5 두 회차 | 9.6.0 두 회차 |
| --- | --- | --- |
| 단독 대조군 `[a-z]+`, 입력 `abac xx ab` | 200, abac·xx·ab | 200, abac·xx·ab |
| 단독 문자식 `ab\|ac`, 입력 `abac xx ab` | 400, 결정화 오류 | 200, ab·ac·ab |
| 단독 날짜식, 입력 `on 12/14/2026 and 2026-12-14` | 400, 결정화 오류 | 200, 12/14/2026·2026-12-14 |
| 새 인덱스 문자식, 입력 `abac` | 미실행 | 200, ab·ac |
| 새 인덱스 날짜식, 단독 분석과 같은 입력 | 미실행 | 200, 12/14/2026·2026-12-14 |

9.5.5는 각 파일 29~31행, 9.6.0은 28~36행이다. 단독 문자식과 날짜식의 네 요청이 모두 9.5.5에서 HTTP 400과 `please determinize the incoming automaton first`, 9.6.0에서 HTTP 200을 반환했다. 9.6.0 새 분석기 인덱스는 두 노드 × 두 식으로 4개다. 생성·샤드 승인과 green을 모두 확인했다. 단독과 인덱스 문자식 토큰 수가 다른 이유는 입력 길이다. 기존 인덱스를 업그레이드한 뒤 재개방하는 시험은 없었다. 호환성 판단은 실제 대상 빌드에서 같은 기존 샤드와 분석 결과를 검증할 때까지 보류한다.

### 기존 자료의 보존 범위

- [11월 30일 Hosted 9.5.5 요약](../../../labs/change/README.md)에서는 공용 Kibana의 복원 요청을 생략했다. [12월 14일 Hosted 9.6.0 주석](../../../labs/change/simple-pattern-96.console)은 두 단독 분석과 문자식 인덱스만 다룬다. 두 자료 모두 원응답이 없는 단회 이력으로 보존한다. [앞선 로컬 9.6.0 두 회차](../../../labs/editorial-103/receipt-and-analysis)는 긴 문자 입력을 양쪽에 똑같이 사용했다. 과거 결과와 새 결과는 합산하지 않는다.
- 144차의 [9.5.7 → 9.6.0](../../../labs/change/upgrade-95-96/confirm144) 점검은 여섯 경고 분류만 골라 조회했다. 이번에는 경고 응답을 필터링하지 않았다. 9.5.5에서 여섯 분류, 9.6.0에서 repositories까지 일곱 분류가 비어 있었다. [8.19의 ml_settings](https://www.elastic.co/docs/api/elasticsearch/v8/operation/operation-migration-deprecations)나 [Kibana 준비 상태](https://www.elastic.co/docs/api/kibana/v8/operation/operation-get-upgrade-status)를 검증한 결과는 없다. 8.x에서 9.1 이상으로 가려면 [지원 경로](https://www.elastic.co/docs/deploy-manage/upgrade)와 [최신 8.19의 Upgrade Assistant](https://www.elastic.co/docs/deploy-manage/upgrade/prepare-to-upgrade/upgrade-assistant)를 확인한다.
- [8.19.10 복원 1회](../../../labs/replay/results/major1.json)·[2회](../../../labs/replay/results/major2.json)는 해당 버전에서 복원 요청 0.50/0.61초, 샤드 11/11과 문서 12건을 기록했다. 9.6.0으로 올린 뒤 순번 0~11, 같은 클러스터라는 비교 결과와 fixture* Data View를 확인했다. 각 컨테이너 시작부터 Elasticsearch 준비 12.22/10.83초와 Kibana 준비 16.16/12.96초는 별개다. [예비 시도](../../../labs/replay/results/major-timeout.json)는 시작 정보만 있어 [설명](../../../labs/replay/README.md)의 45초 시간 초과를 재현 수치로 쓰지 않았다. 그때의 실행 코드와 실패 응답은 없다.
- 취소를 삭제로 처리한 [기존 시험](../../../labs/editorial-103/routing-and-restore), 순서가 뒤바뀐 [결제·취소 재적용](../../../labs/editorial-103/recovery-and-arrays), 같은 순번의 잘못된 결제를 바로잡지 못한 [409 응답](../../../labs/editorial-103/replay-and-precision)도 각각 별도 입력이다. 동일한 A·B 표기를 서로 다른 실험의 주문 이력으로 이어 붙이지 않는다.

### 판단과 편집 확인

- C12·C13은 이번 네 노드에서 반복한 동작과 현행 원본을 기준으로 재심한다. 전환 전 스냅샷, 새 쓰기 보존, 주문별 대조, 대표 조회와 기한을 보존했다. 과거 Hosted 자료와 예비 결과의 미수집 항목을 새 원본으로 채우지 않았다. 예전 기록에서 수집하지 않은 수치는 이번 결론의 근거에서 제외했다.
- V05 change/08-major-upgrade.md 후속 비교는 계획 eb1ddc2과 결과 f929633를 구분한다. 필수 목록·합성 마감 원장·정규식별 기대값과 철회 조건을 미리 고정했다. 9.5.5와 9.6.0 각각 새 노드 두 곳에서 스냅샷의 선택 범위와 주문을 대조했다. 8건 모두 SUCCESS였지만 네 건은 필수 스트림이 빠졌다. 네 복원본 모두 B만 반영하면 건수가 맞아도 A가 결제로 남았다. 단독 두 식의 결과는 버전 내 같았고 버전 간 갈렸다. 이 확인은 기존 8.19.10 리허설의 소급 사전 등록이나 Hosted 실험의 반복으로 세지 않는다.

## 데이터 05의 이전 여부를 가르는 두 기록

대상은 `data/05-tiers-and-retention.md` 한영 한 쌍이다. 2026년 12월 27일에 후속 실험의 사전 계획과 원본을 대조했다.

지난달 로그를 매시간 조회하는 룰에는 장부가 하나라도 빠지거나 첫 실행이 기한을 넘기면 이전을 보류한다. 빠른 반복 검색이나 부분 실패가 표시되지 않는 HTTP 200으로 대체할 수 없는 증거가 둘이다. 필요한 문서를 실제로 읽었는지는 감사 목록과 결과의 출처로, 기한을 지켰는지는 캐시에 없는 데이터를 읽은 첫 룰의 완료 이력으로 판단한다. 이번 실험은 첫 항목의 반례와 복구를 검증했다. 실제 룰의 기한은 미측정이다.

### 범위와 직접 근거

- [사전 계획](https://github.com/Munsik/engineering-notes/tree/3c90822c4c6ec120cbcbf8a7d723344af80e3b2d/labs/data/tiers-and-retention/confirm151)에 고정한 `PLAN.ko.md`, `PLAN.md`, `input.json`, `capture.py`, `verify.py`의 SHA-256이 [지정된 결과 리비전](https://github.com/Munsik/engineering-notes/tree/f929633b725a9cbb71803496655ccee6d5794d72/labs/data/tiers-and-retention/confirm151)에 대응하는 네 JSONL 첫 행의 파일 목록과 일치했다. 원본 첫 행이 증명하는 범위는 다섯 파일의 바이트 일치다. 커밋 순서는 위에서 별도로 대조했다.
- 신규 수집은 9.5.5 A, 9.6.0 A, 9.6.0 B, 9.5.5 B 순으로 기록됐다. 버전별 이미지와 빌드 식별자가 동일하고 클러스터 식별자 네 개는 모두 다르다. 버전 응답은 시작과 종료 시 일치했다. Python 3.15.0, 공식 이미지로 구동한 자체 관리형 Trial, 회차마다 단일 노드, CPU 1개, 컨테이너 메모리 3GiB, 힙과 공유 캐시 각 1GiB, 로컬 `fs` 저장소다. 모든 티어 역할이 한 노드에 있어 물리적 티어 분리와 네트워크 저장소 효과는 검증할 수 없다.
- 준비 단계 `probe`에서 첫 HTTP 200에 앞선 전송 실패는 A·B 순으로 9.5.5에서 15·17회, 9.6.0에서 15·15회다. 라이선스 확인은 각 노드에서 초기 404 두 번 뒤 HTTP 200과 active Trial을 확인했다. 준비 중 시도와 단계 확인을 감사 검색 분모에 더하지 않았다. 두 기존 검산 로그의 SHA-256은 모두 `54b86cd2bb04b40a04e219f4baced39bc663d53309006b3760e876f99252a89a`였다. 원자료 재집계나 같은 자료의 재검산은 새 실행이 아니다.
- 원본 독립 검산에서는 수집기나 모델을 다시 실행하지 않고, 합성 입력으로부터 독립적으로 정한 목록과 저장된 요청별 응답, 샤드 상태, 복원 전후 문서와 시간을 재계산했다. 실험 실패와 재실행을 섞지 않는다. 구성·입력·버전 불일치, 예상하지 않은 응답, 독립 회차의 판정 차이나 중복이 발견되면 관련 결론을 철회하고 사전 계획을 새로 고정한 뒤 재확인한다.

| 기록 | 행 수 | 저장량 | 검색 요청 구간 | 할당 설명 | r1 거절 → 성공 | ILM 문서 확인 |
| --- | ---: | ---: | --- | ---: | --- | ---: |
| `955-a.jsonl` | 152 | 43 | 48–87 | 59 | 95 → 99 | 150 |
| `955-b.jsonl` | 160 | 45 | 50–89 | 61 | 97 → 101 | 158 |
| `960-a.jsonl` | 158 | 43 | 48–87 | 59 | 95 → 99 | 156 |
| `960-b.jsonl` | 158 | 43 | 48–87 | 59 | 95 → 99 | 156 |

행 번호는 1부터 센다. 검색 구간에는 조작과 상태 확인도 있다. 네 상태의 `dsl` 또는 `esql` 검색만 회차당 24건이다.

### 실패 신호와 감사 범위

세 장부의 필수 항목은 일반 `tier151-hot`의 h1, 전체 마운트 `tier151-full`의 c1, 부분 마운트 `tier151-part`의 f1과 f2다. 세 인덱스에 각각 기본 샤드 하나, 복제본 0개다. 전체 마운트의 원본은 `tier151-csrc`다. 모든 문서는 2026년 11월 UTC에 속한다. 시간 필터 없이 세 이름을 명시하고 조회 상한을 20건으로 고정했다. `_index`, `_id`, `entry` 각각의 조합과 출현 횟수를 대조했다. 운영 로그의 시간 경계, 누락 레코드 추정과 페이지 순회는 이 입력으로 시험할 수 없다.

[Search](https://www.elastic.co/docs/api/elasticsearch/operation/operation-search)는 `allow_partial_search_results`, [ES|QL](https://www.elastic.co/docs/api/elasticsearch/operation/operation-esql-query)은 `allow_partial_results`를 사용한다. 각 상태에서 전체 대상·부분 허용 요청을 기준으로 부분 허용만 끄거나, 허용은 두고 `data_frozen`만 제외했다. 후자는 [첫 번째 티어 선호 값](https://www.elastic.co/docs/reference/elasticsearch/mapping-reference/mapping-tier-field)을 보는 `must_not`을 검색 쿼리 또는 ES|QL 본문의 `filter`에 넣었다. 요청 조건은 세 가지다. 부분 금지와 제외를 함께 쓴 조건은 미시험이다.

[할당 필터](https://www.elastic.co/docs/reference/elasticsearch/index-settings/shard-allocation)로 유일한 노드를 부분 마운트의 할당 대상에서만 제외하고 닫았다가 [다시 열었다](https://www.elastic.co/docs/api/elasticsearch/operation/operation-indices-open). `explain`에서 `filter`의 NO를 확인했다. 네 상태에서 요청 묶음 전후 모두 정상과 복구 시 세 샤드가 STARTED였다. 미할당과 복구 전 재시도에서는 나머지 두 샤드는 STARTED, 해당 기본 샤드만 UNASSIGNED였다. 재시도는 같은 상태를 한 번 더 본 것이며 독립 회차가 아니다. 노드를 재시작하지 않았고 저장소 장애도 만들지 않았다.

| 상태와 조건 | 9.5.5 응답 수 | 9.6.0 응답 수 | HTTP와 내용 |
| --- | ---: | ---: | --- |
| 정상·복구 후, 필터 없음, 허용 및 금지 | 16 | 16 | 200, 네 건 모두 일치. 실패 0, skipped 0, `is_partial: false` |
| 미할당·재시도, 필터 없음, 허용 | 8 | 8 | 200, h1·c1뿐. 실패 1, skipped 0, `is_partial: true` |
| 미할당·재시도, 필터 없음, 금지 | 8 | 8 | 503, 두 API 모두 결과 없음 |
| 네 상태 모두, frozen 제외, 허용 | 16 | 16 | 200, h1·c1뿐. 실패 0, skipped 1, `is_partial: false` |

버전별 4상태 × 3조건 × 2API × 2개 독립 노드로 48건이다. 샤드 수치는 Search, `is_partial`은 ES|QL의 응답이다. 503은 Search에서 `search_phase_execution_exception`, ES|QL에서 `no_shard_available_action_exception`이었다. 계획은 샤드 관련 오류와 결과 없음을 요구했다. 503과 두 오류명은 관찰값이다. 다른 버전과 장애 경로에 같은 상태 코드를 요구하지 않는다. 회차별 판정과 확인한 표시의 차이는 없었다.

**반례와 대응.** 필수 장부를 검색 범위에서 빼면 정상일 때도 2/4건이 빠졌다. 무조건 재시도해도 미할당이 계속되면 부분 응답 또는 실패가 반복됐다. 할당 제외를 해제하고 green을 확인한 뒤 필터 없는 두 방식에서만 네 건이 돌아왔다. [탐지 룰 데이터 소스](https://www.elastic.co/docs/solutions/security/detect-and-alert/set-rule-data-sources)의 지침대로 담당자는 실제 영향을 받은 구간과 샤드를 확인하고 복구 후 해당 구간의 룰을 수동 재실행한다. 직접 API의 `filter` 예를 ES|QL·ML 룰의 개별 Query DSL 필터로 옮길 수 없다. 이 실험으로 탐지 성공률, 누락률 또는 실제 알림 전달을 추정하지 않는다.

### 별도 대조군과 복원

- [마운트](https://www.elastic.co/docs/api/elasticsearch/operation/operation-searchable-snapshots-mount)의 저장량 비교에는 `tier151-fsrc`, 그 전체 마운트 `tier151-control`, 그 부분 마운트 `tier151-part`를 사용했다. 세 곳에서 f1과 f2를 확인했고 두 마운트는 같은 스냅샷의 같은 원본을 가리켰다. 앞의 감사에서 c1을 가진 전체 마운트는 여기에 포함하지 않는다. 첫 대조 검색 전 기본 샤드의 저장 바이트는 9.5.5에서 두 번 모두 5,641·5,641·0, 9.6.0에서 두 번 모두 5,894·5,894·0이었다. 버전별 각 열의 B−A는 0이다. [공유 캐시](https://www.elastic.co/docs/deploy-manage/tools/snapshot-and-restore/searchable-snapshots) 크기는 검색 전과 복구 후 모두 1GiB다. 부분 마운트의 저장 바이트가 0이어도 노드 디스크 전체 또는 캐시 사용량이 0이라는 근거가 되지 않는다.
- [일반 인덱스로 복원](https://www.elastic.co/docs/deploy-manage/tools/snapshot-and-restore/restore-searchable-snapshot-to-regular-index)할 때는 `index.store.snapshot.index_name`에서 확인한 `tier151-fsrc`를 사용했다. 마운트와 같은 원본을 hot의 새 `tier151-restored`로 복원했다. 원본에서 스냅샷 생성 전 `index.blocks.write=true`를 지정했고, [복원 무시 목록](https://www.elastic.co/docs/api/elasticsearch/operation/operation-snapshot-restore)에는 `index.lifecycle.name`만 넣었다. 새 일반 인덱스의 [쓰기 차단](https://www.elastic.co/docs/reference/elasticsearch/index-settings/index-block)이 유지되어 green과 f1·f2 조회 직후 r1 생성은 4회 모두 HTTP 403 `cluster_block_exception`이었다. 두 인덱스에서 f1·f2만 보였다. 복원한 실험용 일반 인덱스만 차단을 풀고 같은 메서드·경로·입력으로 재시도하자 4회 모두 HTTP 201이었고 r1은 복원한 쪽에만 있었다. 모든 복원에서 쓰기가 막힌다는 결론이나 운영 차단 해제 권고로 확대하지 않는다.
- 별도 데이터 스트림에 i1·i2를 넣었다. [ILM 롤오버](https://www.elastic.co/docs/reference/elasticsearch/index-lifecycle-actions/ilm-rollover) 기준은 문서 두 건, 폴링은 5초, 롤오버 후 최소 20초였다. [ILM searchable snapshot](https://www.elastic.co/docs/reference/elasticsearch/index-lifecycle-actions/ilm-searchable-snapshot) 처리 후 `partial-`로 바뀐 첫 배킹 인덱스의 부분 마운트 설정, frozen 완료, 두 문서의 출처와 새 쓰기 인덱스 `000002`를 모두 확인했다. 관찰 간격 약 2초, 확인 횟수는 A·B 순으로 9.5.5에서 21·24회, 9.6.0에서 24·24회다. [DLM의 frozen_after](https://www.elastic.co/docs/manage-data/lifecycle/data-stream/dlm-searchable-snapshots)는 생성 시각, [유효 보존 기간의 generation_time](https://www.elastic.co/docs/manage-data/lifecycle/data-stream)은 보통 롤오버 기준이다. 이는 문서 대조이며 새로 DLM을 실행하지 않았다.

| 경과 시간, ms | 9.5.5 A | B | B−A | 9.6.0 A | B | B−A |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 스냅샷 생성 | 127.733 | 291.827 | +164.094 | 127.844 | 153.242 | +25.398 |
| 감사용 전체 마운트 c1 | 159.216 | 190.356 | +31.140 | 189.566 | 139.236 | −50.330 |
| 대조군 전체 마운트 f1·f2 | 96.542 | 90.748 | −5.794 | 102.835 | 85.770 | −17.065 |
| 부분 마운트 f1·f2 | 263.153 | 243.876 | −19.277 | 173.253 | 163.841 | −9.412 |
| 일반 인덱스 복원 | 117.974 | 119.482 | +1.508 | 125.903 | 182.286 | +56.383 |
| 첫 생성 요청부터 ILM 교체 확인 | 40,453.978 | 46,590.695 | +6,136.717 | 46,548.933 | 46,511.775 | −37.158 |

단조 시계의 나노초 차를 1,000,000으로 나누고 소수 셋째 자리로 반올림한 값에서 B−A를 구했다. HTTP는 요청 직전부터 본문 수신까지이며 이후 별도 green 대기는 빠진다. ILM은 첫 생성 요청 직전부터 마지막 배킹 인덱스 응답까지다. 버전별 2회만으로 절감률, 상위 지연 백분위, 처리량, S3 지연, 운영 마감 또는 버전 간 성능을 판단하지 않는다.

### 과거 근거와 편집 범위

- [이전 코드와 기록](https://github.com/Munsik/engineering-notes/tree/f929633b725a9cbb71803496655ccee6d5794d72/labs/data/tiers-and-retention)은 별도 관찰로 보존한다. 2026년 11월 26일 로컬 9.5.5는 README 환경이며 당시 버전 응답이 없다. `setup.jsonl`과 `restore.jsonl`의 3.2초는 각각 한 번의 생성과 복원이다. 100만 건의 110·110·0MB와 전체·부분 마운트 0.5·0.3초는 green 대기까지 포함한 이전 기준이다. `ilm.jsonl`의 12만 건 입력과 10만 건 롤오버에서 완료를 처음 본 73.5초는 74초로 표시했다. 새 실험과 입력·시간 경계가 다르다.
- `latency.jsonl` 18개 요약과 `latency_ech_s3.jsonl`의 18개 조회 요약을 각 언어의 72개 숫자에 다시 대조했다. 로컬은 클라이언트 왕복, 12월 4일 ECH는 서버 `took`이다. 부분 마운트 100건 첫 서버 1,832·1,789ms 및 반복 중앙값 64.5·53ms, Kibana 왕복 1,886·1,854ms를 각각 유지했다. 로컬 회차별 캐시 쓰기 증가는 7회·115,769,344바이트, ECH의 2차와 1차 종료 차는 7회·116,895,744바이트다. 양쪽 반복 개별 시간, ECH 첫 카운터와 빈 캐시 여부, 원응답은 확인하지 못한다.
- 이전 `tier.jsonl` 한 회차에서는 동일한 입력의 복사본을 조회했다. 과거 Hosted의 샤드 비교는 노드를 실제로 재시작하지 않은 단회 요약이다. 부분 금지 요청은 Query DSL뿐이며 마지막 행에 HTTP 상태, 샤드 상태, 실제 누락 수와 원복 후 검색이 없다. 새 로컬 결과로 빈칸을 채우지 않는다. 신규 검증과 무관한 역사적 시계열은 C12·C13·V05의 반복 측정으로 세지 않는다.
- [자체 관리형 구독](https://www.elastic.co/subscriptions)에서 `Searchable snapshots`는 Basic·Platinum·Gold가 비어 있고 Enterprise에만 표시된다. [Hosted 구독](https://www.elastic.co/subscriptions/cloud)은 Standard·Gold·Platinum·Enterprise 순으로 마지막 열에만 표시된다. 현행 공식 페이지에 해당 항목이 있으며, 확보한 표의 HTML에서 열과 아이콘을 대조했다. 일반 백업 기능 또는 Trial 활성 상태를 운영 구독으로 해석하지 않는다.

### 원고와 재시험

- V01 data/05-tiers-and-retention.md 한영 색인, 기획 질문과 원고를 읽었다. 운영자가 비용과 매시간 실행하는 룰의 기한을 함께 판단하는 기존 원고 보완이다. 다른 열린 PR의 변경 목록에 두 원고 경로가 없었다.
- V02 data/05-tiers-and-retention.md 비용을 줄이려는 담당자는 되풀이한 조회가 빠르면 이전할 수 있는가, 빠진 장부를 어떻게 아는가, 복원한 자료를 수정할 수 있는가를 구분한다. 03의 저장량, 운영 08의 장애 복구, 탐지 01의 통지 추적과 질문이 다르다.
- V03 data/05-tiers-and-retention.md 양언어 데이터 색인의 05와 첫 조회·룰 절 연결, 본문의 03 및 02 강제 병합 절 링크를 대조했다. 독자는 필수 출처 목록, 누락 구간과 복구 후 결과, 첫 실행 시각과 마감 기록을 남긴다. 기존 주소와 절 제목은 유지했다.
- V04 data/05-tiers-and-retention.md 위 API·할당·티어·ILM과 DLM·복원·탐지 자료를 기능 정의로 사용했다. 503·403·201과 문서 조합은 지정된 두 빌드에서만 관찰한 값이다. 비용 효과와 탐지 효율은 판단하지 않았다.
- V05 data/05-tiers-and-retention.md 사전 계획의 고정 입력, 같은 문서 대조군, 각 버전의 두 독립 회차·48개 검색, 복원과 ILM의 결과 및 편차를 위에서 대조했다. 동일 상태의 재시도와 독립 실행은 구분한다. 실제 기한이나 ECH 효과를 주장하면 근거 부족으로 보류한다.
- V06 data/05-tiers-and-retention.md 전체 검색 4건, 이력에 부분 실패를 표시한 2건, 표시 없이 2건, 503으로 결과 없음의 네 경우를 분리했다. 제외와 미할당은 대응이 다르다. 정상 복원과 쓰기도 분리했다.
- V07 data/05-tiers-and-retention.md 사전 입력은 고정 합성 문서이며 도식은 본문의 의사결정 조건을 직접 표현한다. 외부 이미지와 고객 자료를 추가하지 않았다. 합성 응답의 오류와 환경 정보에 계정 인증 정보나 고객 식별자가 포함되지 않았는지 점검했다.
- V08 data/05-tiers-and-retention.md 한영 도입은 사람이 드물게 보는 장부를 룰은 매시간 읽는 상황으로 시작한다. 1인칭이 섞인 ECH 설명을 실험의 조작과 관측으로 바꿨다. 닫힌 장부 예상 문제는 검색 실패와 반환 항목을 각각 묻는다.
- V09 data/05-tiers-and-retention.md 요점 근거를 이전 Hosted 지연 수치에서 추가 로컬 실험에서 샤드가 정상일 때도 누락된 두 건으로 바꿨다. 한영 두 링크와 한 개의 본문 대상은 유지했다. 첫 실행만 기한을 넘기는 기존 전이 질문은 이전 보류가 기대값이다. 미측정일 때도 기록 없이는 승인할 수 없다. 예전 모델 성적은 새 판단 박스의 결과가 아니다.
- V10 data/05-tiers-and-retention.md 비용 담당자의 연 1회 조회 주장에는 복원 기한을, 운영자가 제안하는 부분 결과 금지에는 닫힌 장부와 hidden·spare 사례를 대조한다. 잘못된 장부의 같은 ID도 잡으려면 출처가 필요하다. 복원 완료를 쓰기 가능으로 해석하면 403을 놓친다. 필수 장부에 frozen이 없으면 제외 자체가 감사 실패를 뜻하지 않는다.
- V11 data/05-tiers-and-retention.md 메모리상 미리보기에서 언어별 절 제목 19개, 표 61행의 열 수, 외부 URL 36종·52회와 기존 앵커·콘솔 예제를 확인했다. 한영의 각 외부 URL 출현 횟수가 같다. 원고 불일치와 잘못된 결과 SHA를 거부했다. 새 그림은 frozen 후보 직전에 모든 필수 기록과 첫 실행 기한을 확인하고 미확인도 현 티어 유지로 보낸다.

## 한영 최종 교정과 재시험

- 변경 관리 08 [한국어](https://github.com/Munsik/engineering-notes/commit/78c2fd4262d9ec85401b6cff86407e10033a1872) · [영어](https://github.com/Munsik/engineering-notes/commit/49afa71da4f2e07603a41e38ba251a173865d5da). 스냅샷이 성공해도 복귀할 수 없는 반례를 먼저 보였다. 분석기용 인덱스와 주문 인덱스, 두 회차의 복원본 수를 구분했다. 클러스터 간 구독 등급 일치, 유지보수 시간대 등급, 8.x에서 Enterprise Search 이전과 제거, Azure 저장소의 복원 위험, S3 호환성 오류 두 가지와 패턴별 경고를 공식 문서에 대조했다. 성공 표시가 같아도 필수 자료가 빠진 실험과 저장소 제품 오류는 서로 다른 원인이다.
- 데이터 설계 05 [한국어](https://github.com/Munsik/engineering-notes/commit/5781594611315663f19ab608b754abe36a7dcfb4) · [영어](https://github.com/Munsik/engineering-notes/commit/90a091490c45f1f4282817b5cbe57b961fdf478b). hot의 읽기 전용 전체 마운트, 복제본을 포함한 복원 공간, 복원 후 ILM과 별칭·데이터 스트림 확인, 보안 원본의 최소 기간과 경보 인덱스, 기본 저장소와 쓰기 경로, 아카이브 공급자별 절차를 보완했다. 운영 절차는 문서 대조이며 실험 중 기본 저장소 교체, 운영 탐지 실행이나 실제 전환을 수행하지 않았다.
- [최초 수정](https://github.com/Munsik/engineering-notes/commit/ed2ebd432c9635269dd8bc9dc627746429298581)과 [두 번째 수정](https://github.com/Munsik/engineering-notes/commit/90a091490c45f1f4282817b5cbe57b961fdf478b)을 보존했다. [원고별 모델 응답](../../../labs/editorial-103/reader/retest151)은 수정 전 40개와 교정 세 단계 각 48개로 총 184개다. 동일 설정에서 두 차례씩 실행했고 같은 단계의 결과 파일은 같았다. 실제 독자 수나 독립적인 사람의 답으로 세지 않는다.
- [기존 질문](../../../labs/editorial-103/reader/transfer/scenarios.tsv)은 바꾸지 않았다. 아래 네 글자는 왼쪽부터 변경 관리 08 한국어·영어, 데이터 설계 05 한국어·영어다. 대표 업무 조회가 실패하거나 첫 탐지 실행만 기한을 넘겼다면 전환 또는 이전을 보류하는 N이 기대값이다. Y는 오답이다.

| 단계 | 단답 | 선택지 형식 미지정 | 설명형 | 큰 모델 단답 |
| --- | --- | --- | --- | --- |
| 수정 전 | NNYN | NNNN | NNNN | NNNN |
| 첫 교정 | NNNN | NNNN | NNNN | NNNN |
| 두 번째 교정 | YNNN | NNNN | NNNN | NNNN |
| 최종 | NNNN | NNNN | NNNN | NNNN |

첫 교정의 31b 한국어 서술형은 스냅샷 성공으로 복귀가 보장되는지 알 수 없다고 했다. 성공해도 주문이 빠진 사례와 직접적인 답을 보완했다. 두 번째 교정에서는 작은 모델이 업무 조회 실패에도 전환하겠다고 답했다. 실패하면 건수가 맞아도 보류하도록 두 언어에서 행동을 앞에 뒀다. 최종 단답과 설명형은 두 번 모두 기대한 보류를 골랐다.

최종 서술형에서는 작은 모델이 한국어 두 글 모두 첫 조치는 짚었지만, 복귀 보장 여부와 반복 검색만으로 이전할 수 있는지에 대한 답이 빠졌다고 덧붙였다. 31b는 복귀가 보장되지 않고 기한과 필수 장부를 확인해야 한다고 답했다. 영어 답변은 복원에서 주문별 최신 상태를 먼저 확인하겠다고 했으며 업무 조회도 요구하는지는 단답과 설명형에서 확인했다. 정답 수만 보고 사람의 이해도를 추정하지 않는다.

두 언어에서 제목과 기존 코드 블록, 새 표의 마지막 열, 본문 가로 넘침, 도입과 결과의 요점 링크, 요점으로 바로 들어가기와 언어 전환을 확인했다. 320·1280px에서 두 글의 도식을 열었고 데이터 05의 ‘아니오 또는 미확인’이 현재 티어 유지로 이어지는지 확인했다. 원고에 추가한 동작 설명과 보류 조건에 한해 공통 C12·C13, 추가 V05를 확인했다. C25·C26, V09·V11도 다시 읽었다. Hosted의 누락된 과거 자료, 운영 기한과 비용, 실제 독자 검증과 최종 편집 승인은 이 판정에 포함하지 않는다.
