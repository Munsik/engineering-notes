# 수집 08 · 다음 그룹을 배포할 조건

## 개정 전 기록 · 2026-12-22 15:37:30 KST 착수

- V01 ingest/08-fleet-at-scale.md a8207d9의 [직전 근거](batch-rollout-review.md)와 [기획](../../collections/02-ingest.md), [한국어](../../../src/content/docs/ingest/index.md)·[영어](../../../src/content/docs/en/ingest/index.md) 색인, 한영 원고와 9.x 제약을 대조한다.
- V02 ingest/08-fleet-at-scale.md 수집 담당자가 카나리 다음 그룹을 배포할지 결정한다. 정상 표시만으로 도착을 알 수 있는가? 늦게 도착하면 최초 차이는 어떻게 해석하는가? 대조군도 바뀌면 어떻게 할까? 05는 대조할 순번을 찾고 07은 처리량을 산정한다. 여기서는 2대의 정책 변경과 한 호스트의 이미지 교체 기록을 대조한다. 대규모 소요 시간과 실환경 복구는 추정하지 않는다.
- V03 ingest/08-fleet-at-scale.md 01에서 입력 특성에 맞는 수집기를 선택하고 07에서 자원을 산정한 뒤 08에서 배포 인계 기록을 완성한다. 두 색인의 08이 언어별 대표 주소다. 바로 온 독자는 변경군과 대조군을 정하고 05의 송신 목록을 확보한다. 다음 그룹의 확대·중단과 담당자를 결정하면 시리즈를 마친다. 입력·출력 차이는 06, 재수집은 03으로 돌아간다.

## 수치와 반례 · 2026-12-22

- [기존 실행](../../../labs/field-validation/) 2ec3a62와 기준본의 해당 경로 차이가 없다. 환경 파일의 평가판, arm64, 2 vCPU와 6,212,427,776바이트(5.79 GiB), 9.6.0·9.5.5·9.5.4 이미지와 12월 18일 기록을 확인했다. policy.py의 정책 응답과 policy.json의 목표 revision 및 online 첫 관측을 두 번 검산했다. 응답은 1.373~1.979초, 관측은 실행 순서대로 3.378·3.950·4.410·3.669초와 3.758·4.141·3.717·3.936초다. 반대편 revision은 모든 조회에서 그대로였다.
- rollout.py는 6자리 순번, 구분 문자, 248자, 줄바꿈으로 256바이트를 쓰고 약 0.1초 대기한다. 교체 직전 조회의 113·347·580·814줄을 넘고 목표 버전이 online인 첫 회차에서 작성/검색은 308/289·541/521·774/758·1,005/990건이다. rollout.json의 시간 차이는 20.127·19.973·20.031·19.617초, 교체와 복귀 각각 회차 차이는 0.096·0.356초다. poll 함수에서 시각 기록이 Fleet 조회보다 앞서므로 반영 완료 시각으로 읽히던 설명을 고쳤다. 네 번 모두 same_id가 참이며 9.5.4의 600건과 9.5.5의 444건은 합쳐서 0~1,043을 한 번씩 포함했다. 두 번 검산한 차이는 0이며 새 교체 실행은 아니다. pilot.json과 reenroll.json은 각각 revision 6에서 두 버전이 online이다. 후자는 이전 시험의 집계가 남아 있어 두 집계를 비교하지 않았다.
- [화면](../../../src/assets/ingest/ingest-fleet-upgrade.jpg)에는 3대, 목표 9.5.7, 2시간이 보인다. 전체 시간 선택지와 Kibana 버전은 화면으로 확인할 수 없어 뺐다. 하루·10%·50%·100%는 운영 예시이며 2대 이상은 배치 권고다.
- [정책 한도](https://www.elastic.co/docs/reference/fleet/agent-policy)의 Policy scaling recommendations에서 인스턴스 1,000개와 Serverless 500개를 구분했다. [상태](https://www.elastic.co/docs/reference/fleet/agent-health-status)의 조정 가능한 5분과 9.2 이전 별도 설정, [내장 경보](https://www.elastic.co/docs/reference/fleet/alert-templates)의 사전 구독, [부하 분산](https://www.elastic.co/docs/reference/fleet/add-fleet-server-on-prem)의 기본 5·10분과 권장 10분을 확인했다.
- [업그레이드](https://www.elastic.co/docs/reference/fleet/upgrade-elastic-agent)의 Restrictions, Auto-upgrade agents enrolled in a policy, Limitations for manual rollback에서 패치 예외, 즉시 10대 초과 주의와 자동 10대 이상, 10분과 대수×0.03초 중 큰 값, 자동 작업 기본 30분, 양 버전 9.3.0 이상·7일과 패키지 예외를 대조했다. [설치](https://www.elastic.co/docs/reference/fleet/install-elastic-agents)의 바이너리 디스크 두 배와 [알려진 문제](https://www.elastic.co/docs/release-notes/fleet-server/known-issues)의 9.4.8·9.5.5 및 9.4.6·9.5.3을 구분했다. 두 구독표의 기능명은 다시 확인했으나 등급 체크 표시는 추출되지 않아 직전 기록에 의존한다. 9.1·9.3 GA 표식도 별도 확인이 필요하다.
- V06 ingest/08-fleet-at-scale.md receipt-windows/check.py와 query-and-rollout/check.py를 각각 두 번 실행해 보관 응답을 검산했다. a·b가 a·a로 바뀌면 합계 2가 유지된다. b의 2번이 1,000ms에 들어와도 b의 1번 중복은 남는다. 대조표가 불일치하면 보류한다. 실제 지연 원인과 운영 배포 결과는 미확인이다.
- V10 ingest/08-fleet-at-scale.md 배포 책임자가 기간 설정만으로 완료를 주장해도 원래 대상의 실제 버전과 도착 기록이 빠져 있다. 시니어 수집 담당자가 첫 차이 19건을 손실로 볼 때는 마지막 순번 전수 대조가 반례다. 송신 원장 없이는 결론을 유보하고, 대조군까지 바뀌면 할당부터 다시 확인한다. 용량과 자동화 비율로 성공률을 추정하지 않는다.
2026-12-22 15:41:27 KST 분담 검토 종료

## 통합 대조 · 2026-12-22

[출처별 확인 기록](batch-fleetcheck-sources.tsv) · [계획과 원본](../../../labs/editorial-103/identity-check/) · [절별 응답](batch-fleetcheck-reader.jsonl) · [전이 시험](../../../labs/editorial-103/reader/transfer/)

열린 PR #100·101·102와 공유 작업 트리를 확인했다. main 8261b4a와 시작점 a8207d9에서 출처·문체·용어·보안 지침은 같았다. PR의 추가 다섯 항목과 제3자 권리 고지를 적용했다. 이번 개정의 V01·02·03·06·10만 기록했다. 추가 문헌, 과거 실험의 설계, 공개 시점 권리, 전 문장 문체, 요점과 독자 검증은 보류한다.

정책 한도는 agent-policy의 Policy scaling recommendations에서 Serverless 500과 일반 1,000을 다시 확인했다. 분담 검토에서 보류한 upgrade-elastic-agent의 Stack GA 9.1+·9.3+ 표식과 양 구독표의 Automatic agent binary upgrades 행을 통합 때 열별로 확인했다. 직접 설치형과 Hosted에서 Enterprise에 표시됐다. 예약과 수동 롤백에 같은 등급을 추정하지 않았다. 정책 반영 8건과 rollout의 네 조회 시각, 1,044개 순번과 각 버전 건수를 다시 검산했다. 화면의 선택값과 운영 권고, 수집 종료를 구분해 C45를 확인하고 V03을 추가했다.

합성 입력 두 회차 모두 저장 문서 두 건의 순번은 1과 1이었다. 송신자까지 비교하면 A/B → A/A → A/B였다. 기존 시간창 실험에 순번이 서로 다른 송신자 사이에서 반복되는 조건을 추가했다. 실제 Agent 재시도 횟수는 알 수 없다.

절별 모델 응답은 5/6 일치했다. 실제 Agent가 세 번 재시도했는지 묻는 영어 문항은 예상 U와 응답 N이 달랐다. 합성 시험에 실제 Agent가 없다는 의미로도 읽혀 점수를 조정하지 않았다. 요점의 자유 답변은 대조와 보류를 언급했으나 새 상황의 단답은 한국어 Y, 영어 U로 예상 N과 달랐다. 설명형은 둘 다 N이었다.

실제 초독자 시험과 최종 승인은 미확인이다. C26을 유지한다.

Chrome에서 한영 각각 320px·1280px의 일반 진입, 표 마지막 열, 이미지, 언어 전환과 핵심 판단 직접 진입을 확인했다. 문서 가로 넘침이 없었다. 390px에서도 요점을 읽었다. 두 글에는 예측·초기화 버튼을 누르는 실습이 없다. 별도 실습 및 실제 초독자 확인으로 확대하지 않는다.

## 2026-12-23 · 재등록과 실제 수집

출발점은 e2c89ed이다. 앞선 두 대의 시험 자료를 [합성 대조 및 재집계](../../../labs/editorial-103/collector-and-alert/README.ko.md)와 구분했다. 이번 원고는 07에서 용량을 확보한 뒤 08에서 배포를 결정하려는 담당자가 읽는다. [이번에 연 원문과 해시](batch-fleetcheck-sources.tsv)에서 공식 문서의 해당 절을 다시 읽었다.

### C08 · 2-8 확인 목록

1. Fleet Server certificate rotation의 Option 2와 Limitations를 대조했다. 같은 경로에 CA를 교체할 때도 Agent 재시작이 필요하다. 신뢰 기간을 겹치게 하고 mTLS의 역방향 신뢰까지 확인하도록 보완했다.
2. v9 Bulk upgrade agents의 Headers와 Body를 대조했다. agents와 version, 권한과 요청 헤더, 지정 시 최소 600초인 rollout_duration_seconds를 확인했다. batchSize를 동시 설치 상한으로 해석하지 않는다. Upgrade Elastic Agent의 자동 배포 계산식은 대상 10대 이상일 때 적용한다. 수동 롤백은 두 버전 모두 9.3.0 이상, 직전 파일과 7일 제한, DEB·RPM 제외를 남겼다. 이미지 교체를 이 기능의 시험으로 세지 않았다.
3. Add Fleet Server on-premises의 load balancer 절에서 복수 서버, 인증서 DNS, TLS 전달과 상태 확인, 요청과 쓰기 시간 제한을 대조했다. 분산기 시간은 예시 설정에 한정한다.
4. Monitor Elastic Agents와 Fleet Server scalability의 server.timeouts를 대조했다. 기본 long poll 5분과 Offline 기준 5분은 별개다. Healthy와 목표 버전 일치를 분리했고 Unhealthy의 오류와 기능 저하를 남겼다. Fleet Server known issues의 9.5.5·9.4.8 정책 전달 문제를 모든 버전으로 확대하지 않는다.

구독표의 자동 바이너리 업그레이드와 통합 정책 재사용은 자체 설치형·Hosted 모두 Enterprise다. 예약과 정책별 출력은 자체 설치형 Platinum·Enterprise, Hosted Gold·Platinum·Enterprise다. 실제 계약과 수동 롤백 제공 등급은 확인 필요다. UI의 9.5.7 설정 화면은 완료 증거가 아니다.

### 반례와 조치

배포 책임자는 두 버전이 모두 online이고 최종 순번이 맞으면 충분하다고 볼 수 있다. pilot과 reenroll의 목록에는 9.5.4와 9.5.5가 모두 revision 6으로 남았지만 등록 ID가 없다. 첫 시도의 시간 초과와 두 번째의 쓰기 종료를 분리했다. 두 번째의 600건과 444건은 앞선 이미지 교체에서 남은 기록이다. 정책 변경 8회와 이미지 교체 4회를 다시 읽었다. 첫 조건 충족 조회의 쓰기와 검색 차이는 차례로 19·20·16·15건이었으나 마지막 1,044개 순번은 각각 한 번이었다. 중간 차이로 유실을 단정할 수 없다.

시니어 실무자의 반론은 agent.id가 다른 구성 요소의 ID일 수 있다는 것이다. 단독 로그로 매핑을 확인하고 실행·호스트·파일에서 먼저 찾아 이전 등록의 문서도 보이도록 했다. 등록 대조를 빼면 합성 6건 중 정상과 이전 ID, ID 누락이 모두 순번 검사를 통과한다. 등록 정보가 없거나 다르면 보류하되 이미 저장된 로그를 다시 보내지 않는다. 대조군과 새 실행에서 수집자와 순번을 모두 확인한 뒤 확대한다.

- V08 ingest/08-fleet-at-scale.md 같은 호스트의 두 등록으로 시작한다. 한국어와 영어의 절 제목, 실행 순서와 표, 용어를 다시 읽고 배포 기간과 실제 완료, 두 주기와 추가 반복을 구분했다. 구현과 배포 판단을 나눴다.

[발췌문 응답](section52-fleetcheck-reader.jsonl)은 이전 등록, ID 없음, 3초 근거 유무에서 두 언어 모두 N·Y·U였다. 전이 단답은 한국어 N과 영어 U로 갈렸다. 설명형은 둘 다 N이다. C26은 계속 보류한다. 실제 독자와 대규모 실측, CA 전환, 단절과 Fleet 롤백은 미확인이다. V04·05·07·09·11도 남아 있다.

전이 단답의 한국어는 이전 Y에서 N으로 바뀌었지만, 영어 U는 그대로다. [단답](../../../labs/editorial-103/reader/transfer/responses.jsonl)과 [설명형](../../../labs/editorial-103/reader/transfer/explain.jsonl)을 모두 유지한다. 정책 수신만으로 확대할 수 있는지를 영어 초독자에게 다시 확인해야 한다.

기존 검토의 출처 스냅샷은 [e2c89ed의 기록](https://github.com/Munsik/engineering-notes/blob/e2c89ed66e631149f5878e0abb0ee487c9487f3d/planning/reviews/evidence-103/batch-fleetcheck-sources.tsv)에 남아 있다. 현재 표는 이번 대조본이다.

## 2026-12-25 · 수집자 대조와 메모리 추정 재심

- V11 ingest/08-fleet-at-scale.md · 두 구독표, 정책 변경 8회와 교체 4회, 두 재등록의 ID 부재와 전환 후 2건 중 한 건의 불일치·누락을 구별했다. 정책 수신만으로 확대하지 않는 조건을 양쪽에 명시했다. 모델 단답이 갈려 C26과 V09를 유지한다. 320·1280px 일반 진입·언어 전환·요점 링크와 직행·표를 확인했다. 별도 조작형 웹 실습은 없다. V04·05·07 및 실제 독자와 최종 승인은 미확인이다. [공식 근거·실험과 반론](batch96-review.md).

## 2026-12-26 · 출처 범위와 요점 재심

- V04 ingest/08-fleet-at-scale.md · 문서 정의와 로컬 관측을 나눠 버전(9.4 정책 재할당)·배포·기능 단계를 출처와 함께 남겼다. [116회차](batch116-review.md)
- V09 ingest/08-fleet-at-scale.md · 한영 요점의 결정·사례·첫 기록·전환 조건이 같다. 기대 N인 전이 질문에 31b 단답·설명형이 한영 N으로 두 회차 같았다. 320·1280px 한영 화면을 확인했다. 모델 대리 독해이며 실제 독자는 미확인이다.
