# 메시지 끝과 예측 결과 만료

[English](README.md) · [실행 전 계획](plan.ko.md)

이 폴더에서 `python3 -B udp.py`와 `python3 -B forecast.py`로 저장 결과를 검산한다. 새 실행은 네 출력 파일이 없는 별도 사본에서 각각 `--capture`를 붙인다. UDP는 Linux 루프백, ML은 Docker와 [격리 실행기](../forecast-and-limits/trial.py)의 로컬 9.6.0 이미지를 쓴다.

[UDP 1](udp1.json)과 [UDP 2](udp2.json)의 각 행은 읽기 한도, 송신 길이, 반환 길이(바이트), 첫 글자, 마지막 세 글자, 잘림 여부와 수신 SHA-256이다. 양쪽 한도 모두 순번 세 개가 남았다. 10,241바이트를 10,240바이트 한도로 읽을 때만 끝 한 바이트가 사라졌다. recvmsg 시험이며 Filebeat와 Elastic Agent는 쓰지 않았다.

[Trial 1](run1.json)과 [Trial 2](run2.json)는 외부 네트워크를 끈 별도 단일 노드에서 각각 실행했다. 두 작업 모두 서로 다른 시간대별 시각 24개를 생성했다. forecast_expiry_timestamp에서 forecast_create_timestamp를 빼고 86,400,000으로 나누면 기본 14일, expires_in이 30d이면 30일이다. 두 회차의 판정과 수치 차이는 없다. 시험용 내부 문서의 만료 예정 시각만 확인했다. 실제 삭제와 정확도는 미확인이다.
