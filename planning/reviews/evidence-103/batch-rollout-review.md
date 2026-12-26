## 수집 08 추가 검토 · 2026-12-22

- 06:33:57 KST 착수. 4ee94ad0082a5a66ce6cf373538e89c17e0969f5. 수정 전 계획. 야간 배포 담당자가 정책을 받았지만 실제 저장량은 모를 때 다음 그룹을 승인할까? 조회가 느린 것과 실제 누락은 어떻게 구별할까? 같은 총량이면 충분할까?
- 수집 07에서 확보한 용량과 05의 순번 대조를 전제로 변경군 확대를 결정한다. 03의 출력 교체 절차는 연결만 한다. 기존 교체 관측값과 대상별 반례를 대조해 마감 구간별 확인·보류·재개 요건을 양쪽에 맞추고 인계 기록에 남긴다. 대규모 성능 추정과 원인 확정은 범위 밖이다.

### 재대조와 반례

- C15. [기존 교체 기록](../../../labs/field-validation/rollout.json)의 changes와 polls를 [기록 코드](../../../labs/field-validation/rollout.py)와 대조했다. 9.5.5 교체와 9.5.4 복귀를 번갈아 수행한 한 파일의 연속 관측이다. 교체 직전 작성량 113·347·580·814건을 검색 건수가 넘고 목표 버전이 online인 첫 조회 시각에서 교체 시작 시각을 빼면 20.127·19.973·20.031·19.617초다. 첫 조회에서 검색 후 작성량을 읽었다. 작성/검색은 308/289·541/521·774/758·1,005/990으로 차이는 19·20·16·15건이다. send_s의 길이는 1,044이며 received의 순번 목록이 0부터 1,043까지의 정수열과 같았다. 합계가 같은 누락·중복과 순차 조회의 시차를 구별했다. 관측 대기시간이 짧아도 수집 완료를 보장하지 않는다. 차이가 클 때 확인할 읽기·전송·검색 갱신을 추가했다. 원본 재계산이며 추가 교체 실행이 아니다.
- C26. 배포 책임자는 정상 상태와 정책 수신으로 확대를 승인할 수 있다고 반론할 수 있다. 첫 교체의 두 조건을 충족해도 당시에 작성한 줄이 모두 검색되지는 않았다. 시니어 운영자는 반대로 차이가 곧 손실이라고 우려할 수 있다. 보존한 파일의 마지막 순번 대조에서 그 해석이 깨졌다. 송신 목록이나 비교할 새 이벤트가 없을 때는 보류하고, 대상별 마감 구간의 순번과 정책·버전 및 대조군 확인 뒤 재개하도록 두 언어를 고쳤다. 무발생과 미수집의 구별은 송신 근거 없이는 미확인이다. 이전 단답 오답은 유지하며 이번 모델 재독과 실제 독자 시험은 별도다.
- 2026-12-22 [내장 경보](https://www.elastic.co/docs/reference/fleet/alert-templates) L22의 설치·업그레이드 전 구독 또는 평가판 적용 조건을 추가했다. [상태](https://www.elastic.co/docs/reference/fleet/agent-health-status)의 5분과 9.2 경계, [업그레이드](https://www.elastic.co/docs/reference/fleet/upgrade-elastic-agent)의 즉시 실행 10대 초과 주의, 자동 대상 10대 이상과 0.03초 산식, 직전·현재 9.3.0 이상과 7일 이내·파일 잔존 및 DEB/RPM 제외를 재확인했다. [알려진 문제](https://www.elastic.co/docs/release-notes/fleet-server/known-issues) 중 9.4.8은 시험 버전이 아니므로 한국어를 명확히 했다.
- [확장](https://www.elastic.co/docs/reference/fleet/fleet-server-scalability)의 전 공간 합계 정책 상한 1,000개, [부하 분산](https://www.elastic.co/docs/reference/fleet/add-fleet-server-on-prem)의 기본 5분과 10분, [CA](https://www.elastic.co/docs/reference/fleet/certificates-rotation)의 재시작, [재사용 정책](https://www.elastic.co/docs/reference/fleet/agent-policy)의 구독 제약, [출력 교체](https://www.elastic.co/docs/reference/fleet/fleet-settings-changing-outputs)의 registry 재생성을 확인했다. [메모리 큐](https://www.elastic.co/docs/reference/beats/filebeat/configuring-internal-queue)는 Filebeat 범위다. 파일 회전만으로 유실을 단정한 문장을 읽지 못한 구간의 위험으로 줄였다.
- 두 구독표의 자동·예약 기능 행은 확인했지만 텍스트 추출본에서 열별 표시가 사라져 기존 등급 판정을 독립 재확인하지 못했다. Agent 디스크 큐 설정, 기능별 GA 이력, 화면·권리, 전체 사실·번역·출처 검사는 이 검토만으로 종결하지 않는다. 새 실행과 최종 판정은 조정자 검토 대상이다.
- 06:38:12 KST 분담 검토 종료.

### 합본 재심

- V01 ingest/08-fleet-at-scale.md [이전 근거](batch-fleet-review.md)와 2-8 계획, 양쪽 색인과 [수집 환경](../../../labs/field-validation/README.md)을 다시 열었다. 직접 설치와 컨테이너 교체, 실행 시점과 현재 구독 조건을 구분했다.
- V02 ingest/08-fleet-at-scale.md 05에서 송신·저장 순번을 맞추고 07에서 용량을 결정해도 정책이 실제로 적용됐는지는 알 수 없다. 08의 산출물은 변경군·대조군의 정책 확인과 마감 구간별 순번, 보류 담당자와 재확인 시각이다.
- V06 ingest/08-fleet-at-scale.md 기대 목록은 a·b 각각 1번과 2번이다. 0ms 이상 1,000ms 미만에는 네 건과 두 호스트 모두 맞아도 b의 1번이 두 번이고 2번이 없다. 상한만 1,001ms 미만으로 바꾸면 2번이 보이지만 중복은 남는다. 두 경우 모두 확대 보류다. 추가 수신 한 건은 중복 제거가 아니다. 중복 원인과 실제 배포 결과는 미확인이다.
- V10 ingest/08-fleet-at-scale.md [기존 계산](../../../labs/field-validation/report.py)과 [검산](../../../labs/editorial-103/receipt-windows/historical.py), 같은 폴더의 check.py를 다시 실행했다. 첫 차이 19건과 마지막 순번 전수 일치는 양립한다. 교체·복귀 관측 시간의 회차 간 절대 차이는 0.096초와 0.356초다. 대조군을 생략하면 공유 정책의 의도치 않은 변경을 놓치고, 송신 기록을 빼면 새 이벤트 미발생과 누락을 가를 수 없다.
- [직접 설치](https://www.elastic.co/subscriptions)와 [Hosted](https://www.elastic.co/subscriptions/cloud)의 자동 바이너리 업그레이드와 통합 정책 재사용 행은 Enterprise 열에 표시됐다. 선택적 업데이트와 예약, 자동 갱신의 표시가 서로 달랐다. 내장 경보 지원을 일반 알림 행만으로 추정하지 않았다. [내부 큐](https://www.elastic.co/docs/reference/fleet/beats-agent-comparison)의 사용자 설정은 두 관리 방식 모두 메모리 큐만 지원한다. [9.6.0 변경 기록](https://www.elastic.co/docs/release-notes/elastic-agent)과 현행 업그레이드 안내의 Stack 9.1 자동, 9.3 수동 롤백 표기를 구별했다. 이번에 제품 업그레이드를 다시 실행하지 않았다.
- C15를 확인했다. C26은 보류한다. 절 독해 6/6과 요점 전이 설명 N/N은 기대와 일치했다. 단답은 한국어 Y, 영어 U였고 한국어 자유 응답은 대조 요건을 언급했으나 확대를 중지하라는 결정을 명시하지 못했다. 영어 자유 응답은 중단 조건을 짚었다.

### 판정 범위

기준 4ee94ad0082a5a66ce6cf373538e89c17e0969f5와 main 8261b4abce6278db30227b168e53723195e7247f. PR #101·102와 진행 중인 별도 수정에는 손대지 않았다. main의 49개와 PR의 54개 중 PR 기준을 적용했다. 양 언어의 출처·문체·용어와 권리 고지를 비교했다. 본문 CC BY 4.0과 코드 MIT, 제3자 자료 예외는 유지하고 공개 시점의 권리 대조는 남겼다. 보안 특수 기준이 필요한 통제 효과 주장은 추가하지 않았다.

2026-12-22 [원전과 지문](batch-rollout-sources.tsv) · [비교 전 조건](../../../labs/editorial-103/query-and-rollout/plan.ko.md) · [두 응답과 검증 코드](../../../labs/editorial-103/query-and-rollout/) · [절 독해](batch-rollout-reader.jsonl) · [자유 응답](../../../labs/editorial-103/reader/after.jsonl) · [단답](../../../labs/editorial-103/reader/transfer/responses.jsonl) · [설명](../../../labs/editorial-103/reader/transfer/explain.jsonl).

독립 노드 두 곳의 합성 검색에서 ID 집합과 순번별 건수 편차는 0이다. 원본의 실행 환경과 입력을 고정했으며 시간 성능 비교는 하지 않았다. 2024~2026년 ACM·USENIX 등 공개 검색에서 같은 조건의 효과를 확인해 줄 동료 심사 비교를 확보하지 못했다. 제품 문서를 독립 효과 연구에 포함하지 않았다.

실험 2ec3a6280cf06df1390dd62508e5f6706cc7ff9e, 한국어 da22bbc7f203e52a4b9a6dc21c16995be9f679e9, 영어 8c660e6c73e4a2f9b4a2573dbcf7a973aa602701. 원고 SHA-256은 다음과 같다.

| 언어 | 직전 | 합본 |
| --- | --- | --- |
| KO | 01be42c67d3710a2b5686c47de668fe84112280509529ba1b6c8a474753d16d4 | 1072b6bd1ec502a8d02842719cb0a1b487811b7485d914cbda3fba62b552faa4 |
| EN | 0bdb5aada1f13ade0374c360e7eab5a04d562b1365d47450e054bf700494ee76 | 8cf7f2d0e29e38dd93b2e0161be97ef96971fe2b508917bccaeb4eb673bd3d2a |

V01·02·06·10만 재확인했다. C06, C08, C12, C13, C21, C26, C42, C43, C44, C45 및 V03·04·05·07·08·09·11을 보류했다. 전체 문장과 링크가 뒷받침하는 범위, 과거 조건의 독립 반복, 버전·구독별 예외와 실제 독해는 미결이다. 모델 결과로 실제 독자를 대신하지 않았다. 새 비교는 정적 원본과 코드로 제공해 직접 진입할 대화형 예측·초기화 화면이 없다. 발행 보류.

### 화면과 공통 검사

2026-12-22 로컬 빌드에서 Chrome 320·1280px로 한영 일반 진입, 표 끝 열, 요점 링크 두 개와 언어 전환을 확인했다. #key-takeaway 직접 진입에서 가로 넘침 없이 이미지가 언어별로 한 개 로드됐다. 390px에서는 두 언어의 요점 캡처를 읽고 본문과 코드 표기의 잘림이 없는지 확인했다. 빌드·내부 링크·SEO·번역·원본 재검산은 통과했다. 완결 검사는 375건 미결로 종료 코드 1이다. 실사이트 확인은 하지 않았다.
