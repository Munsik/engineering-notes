# UDP syslog 수집

[9.6.0 후속 실험](../../replay/) · 독립형 Filebeat 9.5.5와 256바이트 합성 UDP로 두 속도와 세 경로를 반복했습니다. 아래 relay나 sysctl 설정을 검증한 결과는 아닙니다.

[04. UDP syslog](https://munsik.github.io/engineering-notes/ingest/04-syslog-udp/)에 쓴 실험입니다. UDP syslog가 커널에서 버려지는 것을 막고 확인하는 설정입니다. rsyslog relay, nginx UDP 부하 분산, 커널 버퍼 sysctl, Custom UDP Logs 고급 설정, drop 확인 스크립트를 담았습니다.

## 파일

- `rsyslog-relay.conf`: 장비에서 받은 UDP를 TCP로 넘기는 relay
- `nginx-udp.conf`: UDP 부하 분산
- `90-udp-syslog.conf`: 커널 수신 버퍼 sysctl
- `udp-advanced.yml`: Custom UDP Logs integration 고급 설정
- `check-drops.sh`: `RcvbufErrors` 증가를 확인하는 스크립트

## 환경

`check-drops.sh`는 Linux에서 느린 수신기로 drop을 일으켜 `RcvbufErrors`가 늘어나는 것을 확인했습니다. 나머지는 공식 문서 기준이고 실행하지 않았습니다.

## 실행

```bash
./check-drops.sh      # 수집 전후로 실행해 RcvbufErrors 차이를 봄
```
