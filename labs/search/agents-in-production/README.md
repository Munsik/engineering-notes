# Agent와 Workflow 운영 실험

2026-12-18 추가 실측 · 09의 서비스 계정과 쓰기 권한을 [9.6.0 로컬 실험과 원본 결과](../../ops-checks/)에서 확인할 수 있습니다.

[09. Agent와 Workflow 운영](https://munsik.github.io/engineering-notes/search/09-agents-in-production/)에 쓴 실험입니다. heartbeat workflow로 API key 무효화가 실행 실패로 드러나는지, concurrency `queue` 설정이 겹친 실행을 어떻게 다루는지, 정의를 내보낸 뒤 같은 id로 다시 만들면 무엇이 남는지 확인합니다.

## 파일

- `lab-wf-heartbeat.yaml`: heartbeat workflow
- `lab-wf-concurrency.yaml`: concurrency `queue` 실험 workflow
- `results/ech-9.5.5.json`: 실측 결과와 환경

## 환경

Elastic Cloud Hosted 9.5.5. workflow YAML은 Workflows 검증 API로 확인했습니다.

## 실행

Kibana Workflows 화면에서 YAML을 붙여 넣어 만들거나 Workflows API로 만듭니다. 만료 1일 API key를 만들어 쓰고, 실험 뒤 key와 workflow를 지웁니다. 절차는 상위 [README](../README.md#06에서-09-실행)를 따릅니다.
