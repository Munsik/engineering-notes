# 수집 08. Fleet 정책과 Agent 배포 검토

## 편집 전 계획 · 2026-12-22

야간 변경 창에 다음 그룹의 배포를 승인하는 수집 운영 담당자 한 명을 독자로 정했다.

1. 정책을 저장했고 Fleet에는 정상으로 뜨는데 다음 그룹을 시작해도 될까?
2. 카나리만 바꿨다고 생각했는데 운영 정책도 바뀔 수 있을까?
3. 교체 직후 검색 건수가 적으면 바로 되돌려야 할까?
4. Agent가 두 개로 보이면 어느 쪽의 로그인지 어떻게 가릴까?

직접 설치형 Fleet Server 9.x에서 정책 변경과 버전 교체를 구분하고, 관리 상태와 같은 구간의 송신·저장 순번이 함께 맞을 때 다음 그룹을 승인할지 정한다. 03은 출력 변경과 이중화, 04는 UDP, 05는 정합성 계산, 06은 경보와 재집계, 07은 용량 산정을 맡는다. 이 글에서는 다른 정책에 미치는 영향과 다음 그룹 보류·재개를 다룬다.

공식 정책·업그레이드·인증서 문서와 구독표를 대조하고 12월 18일 합성 자료의 정책 조회, 연속 파일, 재등록 결과를 별도로 재계산한다. 재생 불가 입력과 송신 기록 부재는 예외다. 결과물은 정책·Agent 식별자와 비교 구간, 차이, 다음 조치와 담당자를 담은 인계 기록이다. 컨테이너 두 대의 자료로 대규모 소요 시간이나 Fleet 명령의 복구 성능, 다른 배포 형태의 동작을 추정하지 않는다.

## 공개 근거 대조 · 2026-12-22

- [Agent 정책](https://www.elastic.co/docs/reference/fleet/agent-policy)의 공유 통합과 출력 변경, [출력 교체](https://www.elastic.co/docs/reference/fleet/fleet-settings-changing-outputs)의 UUID·registry 설명을 대조했다. 같은 설정을 복제하는 경우와 변경 대상을 공유하는 경우를 나눴다. [설치 제한](https://www.elastic.co/docs/reference/fleet/install-elastic-agents)은 호스트당 한 개와 컨테이너별 상태 볼륨, [확장 가이드](https://www.elastic.co/docs/reference/fleet/fleet-server-scalability)는 공간 전체 1,000개 지원 상한과 long poll을 뒷받침한다.
- [업그레이드](https://www.elastic.co/docs/reference/fleet/upgrade-elastic-agent)의 Restrictions, Auto-upgrade agents enrolled in a policy, Limitations for manual rollback을 대조했다. 수동 즉시 실행의 10대 초과 주의와 자동 업그레이드 대상 10대 이상을 구분했다. [직접 설치](https://www.elastic.co/subscriptions)와 [Hosted](https://www.elastic.co/subscriptions/cloud)의 Fleet 표에서 자동 바이너리 업그레이드와 통합 정책 재사용은 Enterprise 열에 표시된다. 예약과 정책별 출력은 별도 행이다. 롤백 등급은 자동 업그레이드 등급으로 추정하지 않았다.
- [상태](https://www.elastic.co/docs/reference/fleet/agent-health-status), [경보](https://www.elastic.co/docs/reference/fleet/alert-templates), [알려진 문제](https://www.elastic.co/docs/release-notes/fleet-server/known-issues)의 9.5.5 정책 전달 지연과 9.5.3 모니터링 출력 문제를 구분했다. [CA 제약](https://www.elastic.co/docs/reference/fleet/certificates-rotation), [부하 분산](https://www.elastic.co/docs/reference/fleet/add-fleet-server-on-prem), [내부 큐](https://www.elastic.co/docs/reference/fleet/beats-agent-comparison)는 문서 범위로 한정했다.

## 반증과 재검산 · 2026-12-22

[합성 자료와 코드](https://github.com/Munsik/engineering-notes/tree/main/labs/field-validation)를 재계산했다. 새 실행은 없다. policy.json에서 대상 revision과 online의 첫 동시 관측은 3.378~4.410초, 저장 응답은 1.373~1.979초다. 여덟 번 모두 반대편 revision이 유지됐다. rollout.json의 observed에서 start를 빼면 순서대로 20.127, 19.973, 20.031, 19.617초다. 작성·검색 쌍은 308/289, 541/521, 774/758, 1005/990이다. 네 번 모두 같은 ID이며 최종 순번 0~1043은 각 한 건이다. pilot.json과 reenroll.json에서는 두 버전이 함께 online이었다. 두 번째에는 교체 중 입력이 없어 목록만 비교했다.

- 책임자 반론. 19건 차이 때문에 바로 롤백하면 재수집 비용이 생긴다. 마감 구간을 다시 대조한 뒤 해소되면 확대한다. 송신 목록이 없으면 담당자와 재확인 시각을 남긴다.
- 시니어 반론. 정책 이름이 달라도 공유 출력을 고치면 대조군을 오염시킨다. 양쪽 원고에 변경 대상 분리와 대조군 변경 시 중단을 명시했다. 합계가 같아도 한 건 누락과 한 건 중복은 상쇄된다. 순번 대조를 유지했다.
- 남은 범위. [컨테이너](https://www.elastic.co/docs/reference/fleet/elastic-agent-container) 두 대 중 파일을 읽은 한 대의 관측이다. 대규모 재시작, 실제 Fleet 롤백, UDP, CA와 단절 시험은 미검증이다. 실측 효과 비교나 보안 탐지 규칙 평가는 다루지 않는다. 최종 합본의 번역 기준, 링크·화면·권리, 독자 검증과 발행 승인은 별도다.

## 통합 재심 · 2026-12-22

- V01 ingest/08-fleet-at-scale.md 주 브랜치 8261b4a와 Draft 3a88d56, 열린 #101·102 및 변경 경로, 두 언어의 색인과 원고를 확인했다. [기준 차이](project-v1.md)에서 설명한 49개와 추가 5개를 함께 적용한다. 출처·문체·용어·보안 기준은 두 판에서 같았다. LICENSE의 제3자 자료 예외와 공개 시점 권리는 발행 전에 재확인한다.
- V02 ingest/08-fleet-at-scale.md 07에서 산정한 자원과 처리량에 실제 배포 대상과 마감 구간을 더했다. 05의 건수 대조를 재사용하고 08에서 변경·대조 그룹별 재개 기록을 남긴다. [기획](../../collections/02-ingest.md)의 다섯 출처를 확인했다.
- V06 ingest/08-fleet-at-scale.md [합성 집합](../../../labs/editorial-103/receipt-windows/)의 독립 기준은 대상 a와 b 각각 한 건 이상이다. 두 회차 모두 a1·a2가 조회되면 두 건이어도 b 한 대가 빠지고 a1·b1로 복원하면 누락 0대다. 실제 수집 원인은 미확인이다. 중복 ID 실험과 구분한다.
- V10 ingest/08-fleet-at-scale.md 실제 교체 중 관측된 차이를 영구 손실로 보면 최종 순번과 모순된다. 반대로 정책 전파만 믿으면 전송 장애를 놓친다. 송신 기록과 대조군 중 하나라도 없으면 확대 판단을 보류한다. 정책 확인 시간의 회차 간 절대 차이는 켜기 0.380·0.191초, 끄기 0.693·0.267초다. 이미지 교체는 0.096초, 복귀는 0.356초다.
- C05·27·47은 위 출처, 선택 표와 첫 조치, 공유 설정의 적용 범위를 양쪽에서 확인했다. [절 독해](batch-fleet-reader.jsonl) 6/6. 수집 미확인 시 확대 여부의 전이 설명은 두 판 모두 한영 N이었다. 단답은 Y/Y에서 Y/N으로 바뀌었다. 자유 응답의 대조 절차와 한국어 단답이 어긋나 C26을 다시 열었다. 버전별 지원 제약과 측정 범위, 지표 및 모든 수치·문장·링크는 추가 검토한다.
- [출처와 지문](batch-fleet-sources.tsv) · [첫 응답](batch-fleet-first.jsonl) · [재독](../../../labs/editorial-103/reader/after.jsonl) · [단답](../../../labs/editorial-103/reader/transfer/responses.jsonl) · [설명](../../../labs/editorial-103/reader/transfer/explain.jsonl). 첫 판 2d138cf·c8bcab9에서 e6d857f·2c19b01로 바꾸고 다시 물었다. 실험 절은 발췌문과 질문 해시가 일치했다. 모델 시험에 실제 독자는 참여하지 않았다.
