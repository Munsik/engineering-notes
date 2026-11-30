# 탐지와 알림 Labs

[Alerting 설계](https://munsik.github.io/engineering-notes/detection/) 컬렉션의 실험 자료입니다.

| 경로 | 내용 | 설명 페이지 |
| --- | --- | --- |
| [`trustworthy-alerting/`](trustworthy-alerting/) | 40분 동안 튐, 수집 끊김, 4분 지연, 반복, 지속, 수집기 중단을 만드는 생성기. no data 동작, alert delay, rule별 flapping이 다른 custom threshold rule 4개, 건수 미만 ES query rule, 일부러 실패하는 ES\|QL rule, 깨진 webhook, event log 감시 rule 2개 | [01. 조용한 실패 막기](https://munsik.github.io/engineering-notes/detection/01-trustworthy-alerting/) |

## 환경과 실행

- Elastic Cloud Hosted 9.5.5. Kibana에 로그인한 브라우저의 개발자 도구 콘솔에서 실행합니다.
- `run_in_kibana.js`를 붙여 넣고 `await LAB.setup()`, `LAB.startGenerator()`를 실행합니다. 브라우저 탭을 40분 동안 열어 둡니다. 탭이 백그라운드로 가면 timer가 느려질 수 있으니 앞에 둡니다.
- 끝나면 `await LAB.notifications()`, `await LAB.eventLog('<시작 시각 UTC>')`로 결과를 모으고 `await LAB.cleanup()`으로 지웁니다.
- 결과는 [`trustworthy-alerting/results/ech-9.5.5.json`](trustworthy-alerting/results/ech-9.5.5.json)입니다. 알림 시각은 UTC와 시작 후 분(`t_plus_min`)으로 적었습니다.
