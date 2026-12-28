# 작업 수와 재할당 시간 검산

[ML 11](https://munsik.github.io/engineering-notes/ml/anomaly-detection/11-many-jobs/)의 ECH 9.5.5 자료는 32 GB ML 노드 한 대에서 2026년 11월 30일 Kibana Console 프록시로 관찰한 [요약](results/ech-9.5.5.json)이다. 요청별 원본은 없다. 다음 명령은 보관된 수치와 양쪽 원고를 대조한다. 클러스터에 접속하지 않는다. 저장소 최상위에서 실행한다.

```bash
python3 -B labs/anomaly-detection/many-jobs/verify.py
node labs/repeat-96/verify.mjs
```

- 기존 13개를 포함해 512개까지 할당됐다. 시험 작업은 499개이며 600개 중 101개가 기다렸다. 병렬 요청의 ID 순서는 알 수 없다. 4단계 메모리 값은 없다.
- 14개가 열린 경우 전체 재할당을 확인했다. 494개가 열린 두 회차는 480개만 추적했다. 첫 회차에서 도구가 45초를 넘겨 응답 대기를 중단했다. 이를 활성화 완료 시간이나 API의 기본 제한으로 쓰지 않는다. 탐지 재개 시각은 측정하지 않았다.
- 9.5.5의 분리 작업 합계는 단위 변환 과정이 남아 있지 않다. 9.6.0의 배율은 [두 환경의 저장된 작업 통계](../../repeat-96/)에서 50개의 model_bytes 합을 통합 작업의 model_bytes로 나눈다. 두 환경에서 각각 두 회차를 검산한다.

## 기존 스크립트를 사용할 때

`many_jobs.py`는 같은 종류의 실험을 위한 도구다. 당시 콘솔 요청을 그대로 재생하지 않는다. `alloc`은 한 번에 지정한 개수를 요청하고 `upgrade`는 클러스터 전체에 영향을 준다. `cleanup`은 생성 이력을 확인하지 않고 `lab-many-*`와 `lab-split-*`에 해당하는 기존 작업까지 강제로 종료하고 삭제한다. 공유 배포에서는 실행하지 않는다.

격리된 빈 시험 배포에서 Python 3과 requests를 사용한다. 환경 변수 ES와 ES_API_KEY를 별도로 설정한다. 먼저 접두사가 겹치는 작업이 없는지 확인한다. 아래 예는 작은 입력을 위한 별도 명령들이다. 하나씩 실행하고 매번 오류와 할당 상태를 확인한다. 분리 실험에는 [데이터 생성기](../operating-loop/gen_metrics.py)로 만든 lab-loop-metrics가 필요하다.

```bash
python3 many_jobs.py alloc --count 10
python3 many_jobs.py split
```

업그레이드 모드는 별도의 변경 시험이다. 실행이 중단되면 `GET _ml/info?filter_path=upgrade_mode`로 상태를 확인하고 이 시험에서 활성화했다면 `POST _ml/set_upgrade_mode?enabled=false`로 해제한다. 실행 전과 해제 후 작업과 데이터 피드 상태를 비교한다. [공식 API](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-set-upgrade-mode)
