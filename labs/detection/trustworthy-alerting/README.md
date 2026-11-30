# 조용한 실패 막기 실험

[01. 조용한 실패 막기](https://munsik.github.io/engineering-notes/detection/01-trustworthy-alerting/)에 쓴 실험입니다. 40분 동안 튐, 수집 끊김, 4분 지연, 반복, 지속, 수집기 중단을 만들고, no data 처리와 alert delay, flapping 설정이 다른 rule과 일부러 실패하는 rule, 깨진 webhook, event log 감시 rule이 각각 언제 알림을 보내는지 기록합니다.

## 파일

- `run_in_kibana.js`: 생성기와 rule, connector 설정, 결과 수집, 정리(`LAB` 객체)
- `results/ech-9.5.5.json`: 알림 시각(UTC와 시작 후 분)과 event log

## 환경

Elastic Cloud Hosted 9.5.5. Kibana에 로그인한 브라우저의 개발자 도구 콘솔에서 실행합니다.

## 실행

```js
await LAB.setup()
LAB.startGenerator()      // 탭을 앞에 두고 40분 유지
await LAB.notifications()
await LAB.eventLog('<시작 시각 UTC>')
await LAB.cleanup()
```
