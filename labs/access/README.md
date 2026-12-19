# 보안과 접근 통제 Labs

[9.6.0 후속 실험](../replay/) · API 키의 역할 조합과 space 권한, 계정 삭제 후 소유 키의 인증을 두 번씩 확인했습니다.

[보안과 접근 통제](https://munsik.github.io/engineering-notes/access/) 컬렉션의 실험 자료입니다.

| 경로 | 내용 | 설명 페이지 |
| --- | --- | --- |
| [권한과 감사 대조](../field-validation/) | 로컬 9.6.0 trial의 DLS·FLS, 쓰기 거부, 키 무효화, 감사 이벤트 | 05 |
| [`run_in_kibana.js`](run_in_kibana.js) | 200만 건 index(`lab-acl`) 만들기, DLS와 FLS 조합별 API key, 질의 3종 took, 가려지는 것과 새는 것, role descriptor 두 개의 합쳐짐, key 만료와 무효화와 파생 key, Discover 권한의 옛 이름과 새 이름 확인(`discoverPrivilege()`) | [01](https://munsik.github.io/engineering-notes/access/01-roles-and-spaces/), [02](https://munsik.github.io/engineering-notes/access/02-dls-fls/), [04](https://munsik.github.io/engineering-notes/access/04-api-keys/) |
| [`03-audit-log.console`](03-audit-log.console) | audit 켜기, 시험 event 만들기, 감사 query 다섯 개(ECH `elastic-cloud-logs-*` 기준) | [03](https://munsik.github.io/engineering-notes/access/03-audit-log/) |
| [`results/ech-9.5.5.json`](results/ech-9.5.5.json) | 위 실험의 결과와 공용 lab의 API key 통계 | |

[인덱스 이름을 펼친 뒤의 행 수](../editorial-103/counting/)와 [요청 ID 누락, 사용자별 집계](../editorial-103/grouping/)는 로컬 9.6.0의 합성 입력으로 대조했습니다. 과거 ECH 감사 이벤트 원문은 이 저장소에 없습니다.

## 환경과 실행

- Elastic Cloud Hosted 9.5.5. Kibana에 로그인한 브라우저의 개발자 도구 콘솔에서 실행합니다.
- API key의 `Authorization: ApiKey` 헤더를 붙이고 `credentials: 'omit'`으로 Kibana console proxy를 부르면, 로그인한 사용자가 아니라 그 key의 권한으로 Elasticsearch에 요청합니다. key에는 console을 쓸 수 있는 Kibana 권한(`feature_dev_tools.all`)을 함께 줍니다.
- `buildIndex()`에는 원본 index 이름을 넘깁니다. lab에서는 syslog 데이터 200만 건을 썼습니다. `message`와 `@timestamp`만 있으면 됩니다.
- 모든 key는 만료 1일로 만들고 `cleanup()`에서 무효화합니다.
