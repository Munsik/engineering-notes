---
title: 보안과 접근 통제
description: Elastic을 여러 조직이 함께 쓰거나 민감한 데이터를 넣을 때 필요한 접근 통제를 다룹니다. role과 space 설계, DLS와 FLS로 문서와 필드 가리기, audit log, API key 수명 관리, 보안성 심의 질문에 답하는 방법을 lab 실측과 함께 정리합니다.
sidebar:
  label: 개요
  order: 0
---

처음 도입할 때는 관리자 계정 몇 개로 시작합니다. 사용하는 부서가 늘고 개인정보나 보안 로그가 들어오면 질문이 바뀝니다. 누가 어떤 데이터를 볼 수 있는지, 그것을 무엇으로 보여 주는지, 퇴사자의 key가 아직 살아 있지 않은지입니다.
이 시리즈는 그 질문에 답하는 설정과 운영 방법을 다룹니다. 대기업과 금융권의 보안성 심의에서 실제로 묻는 항목을 기준으로 골랐습니다.

:::note[기준]
- Elasticsearch, Kibana 9.x 기준입니다. 배포 형태는 self-managed와 Elastic Cloud Hosted(ECH)를 기준으로 하고, 둘이 다른 곳은 본문에 적었습니다.
- 글마다 맨 위에 기준 버전과 실측 환경을 따로 적었습니다. 실측 코드와 결과는 저장소의 [`labs/access/`](https://github.com/Munsik/engineering-notes/tree/main/labs/access)에 있습니다.
- 인증 연동(SAML, OIDC, LDAP)의 설정 절차는 공식 문서로 충분해 따로 쓰지 않았습니다. 이 시리즈는 인증 뒤의 권한과 감사를 다룹니다.
:::

## 구성

| # | 주제 | 다루는 내용 |
| --- | --- | --- |
| 01 | [role과 space 설계](01-roles-and-spaces/) | 조직과 데이터 경계로 role을 나누는 방법, Kibana space와 feature 권한, role mapping, 여러 role이 합쳐질 때 |
| 02 | [DLS와 FLS](02-dls-fls/) | 문서와 필드를 가리는 설정, 200만 건 index에서 잰 성능, 집계와 메타데이터로 새는 정보, 여러 role이 합쳐질 때 |
| 03 | [audit log](03-audit-log/) | 무엇을 남길지, Elasticsearch와 Kibana audit의 차이, ECH에서 켜는 방법, 보관과 검색 |
| 04 | [API key 수명 관리](04-api-keys/) | 사람용, 서비스용, Kibana가 만드는 key, 만료와 무효화, 담당자가 바뀔 때 |
| 05 | [보안성 심의 질문에 답하기](05-security-review/) | 심의에서 자주 묻는 항목과 답, 근거로 낼 설정과 기록 |

## 자주 묻는 질문

| 질문 | 짧은 답 | 자세히 |
| --- | --- | --- |
| 부서마다 자기 데이터만 보게 하려면 | 데이터를 index로 나눌 수 있으면 index 권한으로, 한 index 안에 섞여 있으면 DLS로 가립니다. | [01](01-roles-and-spaces/), [02](02-dls-fls/) |
| DLS를 걸면 느려지나 | 첫 요청 시간은 실행 순서에 따라 달랐습니다. 읽을 수 있는 문서와 집계 결과가 같은 조건에서 순서를 바꿔 비교하세요. | [02](02-dls-fls/#성능) |
| 가린 문서의 정보가 새지는 않나 | 문서와 field 값은 가려지지만, 점수 계산과 field 목록 같은 index 단위 정보는 남습니다. | [02](02-dls-fls/#새는-정보) |
| 누가 무엇을 조회했는지 남기려면 | audit log를 켭니다. 기본으로 꺼져 있고, ECH에서는 monitoring deployment로 보내야 볼 수 있습니다. | [03](03-audit-log/) |
| 퇴사자의 API key는 | 계정을 비활성화해도 그 사람이 저장한 rule과 workflow가 쓰는 key는 그대로 남아 동작합니다. rule과 workflow를 운영 계정으로 다시 저장한 뒤, 그 사람 이름의 key를 찾아 무효화합니다. 순서가 바뀌면 rule과 workflow가 실패합니다. | [04](04-api-keys/) |

## 읽는 순서

01과 02를 먼저 읽기를 권합니다. role을 어떻게 나눌지와 같은 index 안에서 무엇을 가릴지가 정해져야 나머지를 설계할 수 있습니다. 02는 01의 "여러 role이 합쳐질 때"를 전제로 합니다.
04는 사람과 서비스, Kibana가 쓰는 key를 다룹니다. 01에서 정한 role이 key에 어떻게 이어지는지 함께 봅니다.
03의 audit log는 앞의 설정이 의도대로 동작하는지 기록으로 남기는 단계입니다. 05는 01에서 04를 보안성 심의 항목에 맞춰 다시 묶은 글이라 마지막에 읽습니다. 심의가 바로 앞이라면 05부터 읽고 필요한 글로 넘어가도 됩니다.
