---
title: 보안
description: 어떤 반출을 먼저 조사하고 어디서 승인을 다시 확인할지 결정합니다. 세 경로의 수신 기록을 비교해 통제에서 빠진 작업을 찾습니다.
---

감사팀이 승인을 받고 거래 내역 8만 건을 회계법인에 전달했습니다. 영업점 직원은 고객 거래 내역 20건을 개인 클라우드에 올렸습니다. 어느 쪽을 먼저 조사해야 할까요?

답을 찾으려면 누가 어떤 자료를 어디까지 보낼 수 있는지, 그 차이가 로그에 남는지부터 확인해야 합니다. 이 영역에서는 어떤 SIEM을 쓰더라도 보안 담당자가 먼저 결정해야 할 문제를 다룹니다.

## [보안 탐지 설계](../security-detection/)

첫 글 [무엇을 탐지해야 하나?](../security-detection/01-what-to-detect/)에서는 협력사 계정 도용, 직원의 고객정보 반출, AI 에이전트의 권한 오용을 같은 기준으로 살펴봅니다.

| 궁금한 점 | 먼저 볼 내용 |
| --- | --- |
| 어떤 행위부터 탐지해야 할까? | [탐지 시나리오 선정](../security-detection/01-what-to-detect/)에서 정상 업무와 정책 위반을 구분할 수 있는 로그를 찾습니다. |
| 승인 이력을 조회할 수 없을 때도 경보를 띄워야 할까? | [경보 분류 실습](../security-detection/01-what-to-detect/#triage-lab)에서 차단된 시도와 실제로 전송된 경우를 비교합니다. |
| 조건을 추가하면 오탐이 줄어들까? | [룰 비교 실습](../security-detection/01-what-to-detect/#rule-lab)에서 조건을 바꾸며 새로 탐지한 건과 놓친 건을 확인합니다. |

실습에는 가상 데이터를 씁니다. 로그인이나 별도 클러스터 없이 브라우저에서 바로 실행할 수 있습니다.

## [보안 아키텍처](./architecture/)

접수 때 유효했던 승인이 대기 중에 만료됐습니다. [어디서 승인을 다시 확인할지](./architecture/01-control-placement/) 정하고, [통제 위치 실습](./architecture/01-control-placement/#placement-lab)에서 업무 화면, 예약 배치, 직접 연동의 수신 기록을 비교합니다.

## 결정별 실습 찾기

각 글의 실습으로 바로 이동합니다. 표의 조건을 읽고 먼저 판단한 뒤 실행 기록과 비교해 보세요.

### [보안 탐지 설계](../security-detection/)

- [공격 경로가 길수록 더 위험할까?](../security-detection/02-path-length/#decision-03)
- [정상 로그인인데 어떻게 계정 탈취를 의심할 수 있을까?](../security-detection/03-after-sign-in/#decision-09)
- [단일 이벤트와 상관분석, 언제 어떤 것을 써야 할까?](../security-detection/04-event-link/#decision-08)
- [오탐을 줄이면 좋은 탐지 룰이 될까?](../security-detection/05-alert-exceptions/#decision-10)
- [MITRE ATT&CK 매핑이 많으면 탐지 범위도 넓을까?](../security-detection/06-technique-evidence/#decision-16)
- [탐지 룰에도 수명이 있을까?](../security-detection/07-rule-lifetime/#decision-31)

### [보안 아키텍처](./architecture/)

- [보안 장비를 하나 더 추가하면 얼마나 안전해질까?](./architecture/02-second-control/#decision-21)
- [네트워크를 분리하면 어디까지 보호할 수 있을까?](./architecture/03-network-boundary/#decision-22)
- [보안 시스템이 장애를 일으키면 업무를 멈춰야 할까?](./architecture/04-outage-policy/#decision-13)
- [차단해야 할까, 탐지하고 조사해야 할까?](./architecture/05-intervene/#decision-20)
- [백업에 성공했다면 복구도 가능할까?](./architecture/06-restore-test/#decision-35)

### [계정과 권한](./identity/)

- [계정을 비활성화하면 접근도 즉시 차단될까?](./identity/01-account-cutoff/#decision-04)
- [최소 권한은 어떻게 검증할 수 있을까?](./identity/02-needed-rights/#decision-15)
- [권한이 각각 적절해도 합쳐지면 문제가 될까?](./identity/03-combined-roles/#decision-23)
- [서비스 계정은 누가 책임져야 할까?](./identity/04-service-owner/#decision-24)
- [임시로 부여한 관리자 권한은 정말 임시일까?](./identity/05-temporary-admin/#decision-25)

### [내부 정보 유출](./data-loss/)

- [조회할 수 있는 정보는 외부로 보내도 될까?](./data-loss/01-read-vs-send/#decision-05)
- [대량 다운로드만 감시하면 충분할까?](./data-loss/02-small-exports/#decision-11)
- [승인받은 파일인데 왜 반출을 차단해야 할까?](./data-loss/03-changed-file/#decision-14)
- [파일 전송에 성공했다면 정보 유출이 발생한 것일까?](./data-loss/04-receipt-evidence/#decision-26)
- [퇴직 예정자의 정보 반출은 어떻게 조사해야 할까?](./data-loss/05-handover/#decision-27)
- [유출된 파일의 접근 권한을 회수하면 대응이 끝날까?](./data-loss/06-existing-copies/#decision-33)

### [보안 통제 효과 검증](./assurance/)

- [보안 정책이 설정되어 있으면 통제도 작동하고 있을까?](./assurance/01-enforcement-proof/#decision-06)
- [보안 로그가 수집되고 있다는 것을 어떻게 검증할까?](./assurance/02-log-receipts/#decision-12)
- [탐지율 95%라는 수치를 믿어도 될까?](./assurance/03-denominator/#decision-17)
- [보안 시스템 두 개가 같은 위협을 탐지하면 더 안전할까?](./assurance/04-joint-misses/#decision-28)
- [보안 예외는 언제부터 위험해질까?](./assurance/05-exception-expiry/#decision-32)
- [지난 분기 동안 보안 통제가 정상적으로 작동했다고 어떻게 입증할까?](./assurance/06-quarter-evidence/#decision-36)

### [AI 에이전트 보안](./agents/)

- [사용자가 할 수 있는 일은 AI 에이전트도 해도 될까?](./agents/01-agent-scope/#decision-07)
- [AI 에이전트가 읽은 문서를 어디까지 신뢰해야 할까?](./agents/02-document-boundary/#decision-18)
- [사람이 승인하면 AI 에이전트의 실행을 신뢰할 수 있을까?](./agents/03-approval-drift/#decision-19)
- [여러 AI 에이전트가 협업하면 권한은 어떻게 전달해야 할까?](./agents/04-delegation-chain/#decision-29)
- [AI 에이전트가 실행한 작업은 어디까지 추적할 수 있을까?](./agents/05-trace-outcomes/#decision-30)
- [AI 에이전트를 중지하면 이미 시작된 작업도 멈출까?](./agents/06-agent-stop/#decision-34)

## Elastic Stack에서 구현할 때

권한 설정과 감사 로그 수집은 [보안과 접근 통제](../access/)에서, 룰 실행과 알림 전송은 [Alerting 설계](../detection/)에서 다룹니다.
