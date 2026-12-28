# 보안과 접근 통제 Labs

[English](README.md)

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
- 기본 만료는 1일입니다. 수명 시험용 단기 키는 1분, Discover 시험용 키는 1시간입니다. 실험 뒤 `cleanup()`으로 실험 키와 lab-acl을 정리하세요. 이 이름의 기존 자료가 없는 격리 환경에서만 실행하세요.

## 12회 반복의 중앙값 정정과 독립 대조

2026년 12월 20일. [9.5.5 요약](results/ech-9.5.5.json)의 `dls_perf`에서 `median`으로 남긴 값은 [이전 코드](https://github.com/Munsik/engineering-notes/blob/96f74870e018d9a5658c70aa3fb4a738cc7e42ce/labs/access/run_in_kibana.js#L55-L59)가 정렬한 12개 중 7번째다. 6번째 값이 없어 두 값의 평균을 복원할 수 없다. 원래 JSON은 보존했다. 현재 수집기는 첫 요청과 이후 12개를 실행 순서대로 보관하고, 6·7번째 평균과 7번째 값, 최근접 순위 p90(11번째)을 따로 계산한다. `took`은 서버가 보고한 밀리초다. 0ms가 처리 비용 0을 뜻하지 않는다.

[새 실험](replay.py)은 Rancher Desktop의 서로 다른 Elasticsearch 9.6.0 trial 컨테이너 두 개를 한 번에 한 개씩 실행했다. 컨테이너당 CPU 2개, 메모리 한도 2,050 MiB, heap 768 MiB, 외부 네트워크와 공개 포트 없음. 1 primary와 0 replica에 합성 문서 20,000건을 넣었다. n은 0부터 19,999까지이며 부서는 n을 20으로 나눈 나머지, 급여는 3,000에 n을 7,000으로 나눈 나머지를 더한 값이다. 다섯 가지 권한 조합에서 한 건을 반환하고 전체 건수와 평균 급여를 구했다. 조합별로 query cache와 request cache를 비운 뒤 request cache를 끄고 13회씩 호출했다. [2회차](results/access-9.6.0-2.json)는 [1회차](results/access-9.6.0-1.json)의 역순이다. 첫 요청은 따로 보고 이후 12회로 분포를 계산한다.

두 회차 모두 부서 3만 허용하고 급여를 가리면 1,000건과 평균 null, 같은 index의 제한 없는 읽기 권한을 추가하면 20,000건과 평균 6,349.5였다. 스크립트는 각 응답의 건수·평균·첫 문서와 실패 여부를 입력식에서 계산한 기대값과 비교한다. 첫 요청은 각 회차에서 가장 먼저 실행한 조합이 가장 느렸다. 9.5.5의 누락된 표본을 복구하거나 운영 성능을 추정한 결과가 아니다.

저장소 최상위에서 다음 명령을 실행한다. 마지막 명령만 로컬 Docker 이미지와 새 출력 경로가 필요하다.

```sh
node labs/access/check-perf.mjs
python3 -B labs/access/replay.py
python3 -B labs/access/replay.py new-access-run
```
