# 탐지와 알림 Labs

[9.6.0 후속 실험](../replay/) · 두 서비스 그룹에서 Classic과 V2를 비교했습니다. 정책의 fire·notified와 로컬 Workflow 영수증을 구분했습니다.

2026-12-18 추가 실측 · 03의 scope 생략과 V2 명시 비교를 [9.6.0 로컬 실험과 원본 결과](../ops-checks/)에서 확인할 수 있습니다.

[Alerting 설계](https://munsik.github.io/engineering-notes/detection/) 컬렉션의 실험 자료입니다.

| 경로 | 내용 | 설명 페이지 |
| --- | --- | --- |
| [`trustworthy-alerting/`](trustworthy-alerting/) | 40분 동안 튐, 수집 끊김, 4분 지연, 반복, 지속, 수집기 중단을 만드는 생성기. no data 동작, alert delay, rule별 flapping이 다른 custom threshold rule 4개, 건수 미만 ES query rule, 일부러 실패하는 ES\|QL rule, 깨진 webhook, event log 감시 rule 2개 | [01. 조용한 실패 막기](https://munsik.github.io/engineering-notes/detection/01-trustworthy-alerting/) |
| [`universal-alerting/`](universal-alerting/) | 응답 시간 생성기(`gen.py`), 같은 조건의 Universal Alerting rule 3개(`keep_last`, `ignore`, `signal`)와 Classic ES\|QL rule, action policy, 받은 payload를 index에 쓰는 workflow, 결과 조회 query | [02. Universal Alerting으로 옮길 때](https://munsik.github.io/engineering-notes/detection/02-universal-alerting/) |
| [`silencing/`](silencing/) | 02의 두 번째 실험과 03 실험. 서비스 5개 응답 시간 생성기(`gen.py`), Universal Alerting rule, 감시 rule 2개, Classic ES\|QL rule, 알림 빈도가 다른 action policy 4개, acknowledge, resolve, alert snooze, action policy snooze, Classic snooze, maintenance window 요청, maintenance window 안에서 열리고 닫히는 alert 생성기(`gen2.py`), snooze 뒤 새로 열린 alert 실험(`gen3.py`), window 안에서 닫힌 alert의 회복 알림을 `group_hash` scope로 멈추는 실험(`gen4.py`), 걸려 있는 멈춤을 찾는 query | [02. Universal Alerting으로 옮길 때](https://munsik.github.io/engineering-notes/detection/02-universal-alerting/), [03. 알림을 잠시 멈출 때](https://munsik.github.io/engineering-notes/detection/03-silencing/) |

## 환경과 실행

### trustworthy-alerting

- Elastic Cloud Hosted 9.5.5. Kibana에 로그인한 브라우저의 개발자 도구 콘솔에서 실행합니다.
- `run_in_kibana.js`를 붙여 넣고 `await LAB.setup()`, `LAB.startGenerator()`를 실행합니다. 브라우저 탭을 40분 동안 열어 둡니다. 탭이 백그라운드로 가면 timer가 느려질 수 있으니 앞에 둡니다.
- 끝나면 `await LAB.notifications()`, `await LAB.eventLog('<시작 시각 UTC>')`로 결과를 모으고 `await LAB.cleanup()`으로 지웁니다.
- 결과는 [`trustworthy-alerting/results/ech-9.5.5.json`](trustworthy-alerting/results/ech-9.5.5.json)입니다. 알림 시각은 UTC와 시작 후 분(`t_plus_min`)으로 적었습니다.

### universal-alerting

- Elastic Cloud Hosted 9.6.0. Kibana Dev Tools console에서 실행합니다. 알림까지 보려면 Enterprise license가 필요합니다.
- `python3 gen.py 01-data.console`로 지금 시각 기준 데이터를 만들고 console에서 실행합니다. T0는 생성 시각 2분 뒤이고, 문제 구간은 T0 3분 뒤에 시작합니다.
- 이어서 `02-rules-policy.console`, `03-workflow.console`을 실행합니다. 실측은 workflow를 3분 늦게 만들어 첫 알림이 빠지는 것까지 기록했습니다. 정상 경로를 보려면 `03`을 `02`보다 먼저 실행합니다.
- T0에서 40분쯤 지난 뒤 `05-results.console`로 결과를 모으고 `04-cleanup.console`로 지웁니다. 지운 뒤 같은 파일의 GET이 모두 404인지 봅니다.
- 결과는 [`universal-alerting/results/ech-9.6.0.json`](universal-alerting/results/ech-9.6.0.json)입니다. 시각은 UTC입니다.

### silencing

- Elastic Cloud Hosted 9.6.0. Kibana Dev Tools console에서 실행합니다. 알림까지 보려면 Enterprise license가 필요합니다. console에서는 요청을 하나씩 골라 보냅니다.
- `python3 gen.py`로 `01-data.console`, `03-timed.console`, `plan.json`을 만듭니다. T0는 생성 시각 5분 뒤이고, 문제 구간은 T0 2분 뒤부터 24분입니다. `plan.json`에 조작할 시각이 있습니다.
- `01-data.console`, `02-setup.console`을 실행합니다. `03-timed.console`의 maintenance window와 Classic snooze 일정은 바로 만들어도 되고, action policy snooze는 계획한 시각에 보냅니다.
- `04-alert-actions.console` 첫 요청으로 서비스별 alert id를 찾고, 계획한 시각에 acknowledge, resolve, unacknowledge를 보냅니다. eps의 alert snooze는 Alerts 화면에서 걸었습니다.
- 두 번째 실험은 첫 실험의 rule과 policy가 남아 있을 때 `python3 gen2.py`로 `05-data2.console`, `06-mw2.console`을 만들어 차례로 실행합니다.
- 세 번째 실험은 `python3 gen3.py`로 `10-snooze-new-episode.console`, `plan3.json`을 만들어 실행합니다. 서비스 둘이 T0 2분 뒤부터 5분, T0 12분 뒤부터 5분 기준을 넘습니다. 첫 구간 안에 `notes96-snz`만 Alerts 화면에서 snooze하고, T0 22분 뒤 `11-snooze-results.console`로 결과를 봅니다. 같은 파일 4번부터 6번은 Indefinitely snooze와 Unsnooze를 한 뒤 기록과 찾기 쿼리를 비교합니다.
- 네 번째 실험은 앞 실험과 따로 돌립니다. `python3 gen4.py [T0까지 분]`으로 `12-recovery-scope.console`, `plan4.json`을 만들어 실행합니다. 서비스 셋이 T0 4분 뒤부터 3분 기준을 넘고, maintenance window는 T0 2분 뒤부터 14분입니다. scope는 `notes96-mw1`을 `data.service.name`으로만, `notes96-mw2`는 `group_hash`까지 넣어 잡습니다. T0 20분 뒤 `13-recovery-results.console`로 결과를 봅니다. 이 파일의 시각 조건은 실측 시작 시각이라 다시 돌릴 때 바꿉니다.
- 끝나면 `07-find-silences.console`로 남은 멈춤을 찾고, `08-results.console`로 결과를 모은 뒤 `09-cleanup.console`로 지웁니다. 지운 뒤 같은 파일의 GET이 모두 404인지 봅니다.
- 결과는 [`silencing/results/ech-9.6.0.json`](silencing/results/ech-9.6.0.json)입니다. 시각은 UTC이고, 실제 조작 시각은 계획보다 늦은 것이 있어 결과 파일에 실제 시각을 적었습니다.
