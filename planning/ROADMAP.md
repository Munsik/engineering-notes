# Roadmap

Elastic을 도입하고 운영하는 사람이 실제로 마주치는 순서대로 주제를 나눴습니다.
최상위 분류는 제품 기능이 아니라 실무자가 묻는 질문입니다.

마지막 계획 갱신: 2026-12-20

[103편 한영 검토와 54개 항목별 근거](reviews/evidence-103/README.md) · 기존 원고 개정이다. 발행 수는 유지하며 미확인 항목을 닫을 때까지 병합을 보류한다.

[보안 집필 계획 36편](SECURITY.md)에서 6개 컬렉션별 글 번호와 4단계 발행 순서를 확인합니다. 보안 03~36편을 포함한 한영 103편을 [공통 작성 기준으로 재검토](reviews/evidence-recheck.md)하고 있습니다. 추가로 예고할 주제는 없습니다.

[12월 20일 재심](reviews/review-103.md)에서 저자에게 기존 글·코드 및 그림의 공개 범위를 확인했다. 문장별 원전 대조와 최종 판정은 진행 중이다.

## 현재 상태

| 구분 | 대상 |
| --- | --- |
| 완료 | 설계 1-1에서 1-7, 수집 2-1에서 2-8, 안정성 운영 3-1에서 3-10, 변경 관리 4-1에서 4-11, Anomaly Detection 01에서 11, Alerting 설계 5-2에서 5-4, 검색 6-1에서 6-12, 보안과 접근 통제 7-1에서 7-5, 보안 탐지 설계 8-1과 보안 아키텍처 9-1까지 10개 컬렉션, 글 69편 |
| 진행 중 | 기존 69편과 보안 후속 34편의 한영 원고 재심. 한 언어당 14개 컬렉션, 글 103편. 병합 보류 |
| 다음 착수 | 없음 |
| 예정 | 없음 |
| 보류 | 없음 (agent 운영 글은 2026-11-30에 해제하고 6-9로 번호 변경) |
| 영어판 | 이 브랜치에 글 103편과 개요 등 125개 페이지를 한국어·영어로 수록 |
| 남은 재검증 | [편별 근거와 미결 항목](reviews/evidence-recheck.md)에 따라 한영 사실 문장과 실측 범위, 독자 관점, 지침별 판정을 재검토 중 |
| 과거 스크립트 검증 | 2026-11-30 9.5.5 실행 요약은 [운영](../labs/operations/README.md)과 [변경 관리](../labs/change/README.md)에 있다. 운영 3-9·3-10은 당시 요청별 응답이 없어 [9.6.0 격리 실험](../labs/operations/incident-evidence/README.ko.md)을 별도로 기록했다. |

사이트 구조는 영역 > 컬렉션 > 글입니다. Elastic Stack과 보안을 제품 운영과 보안 실무 관점으로 구분합니다([0-6](collections/00-site-structure.md#0-6-영역-단계-도입)).

홈의 "다음에 쓸 글" 목록(`src/site-upcoming.mjs`)은 위 "다음 착수"와 "예정"을 같은 순서로 보여 줍니다. 이 표를 바꾸면 그 파일도 같이 바꿉니다. 둘 다 없을 때는 홈에서 그 절을 뺍니다.

## 주제 tree

```
Engineering Notes
│
├─ 보안   (영역. 개요 /security/)
│   ├─ 8. 무엇을 탐지하고 어떻게 검증할 것인가   (보안 탐지 설계)
│   │   └─ 8-1~8-7. SIEM 탐지 시나리오 설계부터 룰 재검증까지
│   ├─ 9. 보안 아키텍처 (9-1~9-6)
│   └─ 10~13. 계정과 권한, 내부 정보 유출, 보안 통제 효과 검증, AI 에이전트 보안 (총 23편)
└─ Elastic Stack   (영역. 개요 /elastic/, 컬렉션 URL은 영역 도입 전 그대로)
    ├─ 1. 데이터를 얼마나, 어디에, 어떤 모양으로 둘 것인가   (설계)
    │   ├─ 1-1. Shard 안의 Lucene: segment가 생기고 사라지기까지 (발행)
    │   ├─ 1-2. Merge와 force merge: 언제 하고 언제 하지 말아야 하나 (발행)
    │   ├─ 1-3. 로그 저장 용량은 무엇과 비교해 몇 % 줄어드는가 (발행)
    │   ├─ 1-4. Shard 수와 크기, bulk 형태를 어떻게 정할 것인가 (발행)
    │   ├─ 1-5. 오래된 데이터는 어디에 보관하고 어떻게 조회할 것인가 (발행)
    │   ├─ 1-6. 필드 수와 mapping은 어떻게 관리할 것인가 (발행)
    │   └─ 1-7. 메트릭은 로그와 어떻게 다르게 저장되는가 (발행)
    │
    ├─ 2. 데이터를 어떻게 안정적으로 들여올 것인가   (수집)
    │   ├─ 2-1. 수집기는 무엇으로 고를 것인가 (발행)
    │   ├─ 2-2. 파싱은 어디서 할 것인가 (발행)
    │   ├─ 2-3. 수집기가 멈춰도 로그가 끊기지 않게 하려면 (발행)
    │   ├─ 2-4. UDP syslog를 유실 없이 받으려면 (발행)
    │   ├─ 2-5. 수집 누락이 없다는 것을 어떻게 확인하는가 (발행)
    │   ├─ 2-6. 수집 흐름을 대시보드로 어떻게 보는가 (발행)
    │   ├─ 2-7. 수집 계층에 자원은 얼마나 필요한가 (발행)
    │   └─ 2-8. 수백에서 수만 대 Agent를 어떻게 운영할 것인가 (발행)
    │
    ├─ 3. 클러스터가 죽지 않게, 죽어도 돌아오게   (운영)
    │   ├─ 3-1. 평소에 무엇을 보고 있어야 하는가 (발행)
    │   ├─ 3-2. 클러스터가 RED나 YELLOW일 때 무엇부터 보는가 (발행)
    │   ├─ 3-3. 노드가 왜 죽었는지 어떻게 좁혀 가는가 (발행)
    │   ├─ 3-4. 디스크가 차면 무슨 일이 생기고 어떻게 푸는가 (발행)
    │   ├─ 3-5. 클러스터가 느려질 때 병목을 어떻게 찾는가 (발행)
    │   ├─ 3-6. 무거운 query로부터 클러스터를 어떻게 보호하는가 (발행)
    │   ├─ 3-7. 노드가 클러스터에서 자꾸 빠질 때 (발행)
    │   ├─ 3-8. 노드 하나를 잃어도 데이터를 잃지 않으려면 (발행)
    │   ├─ 3-9. 진단 파일을 밖으로 낼 수 없을 때 어떻게 점검하는가 (발행)
    │   └─ 3-10. 장애가 났을 때 첫 30분에 무엇을 하는가 (발행)
    │
    ├─ 4. 바꿀 때   (변경 관리)
    │   ├─ 4-1. 변경 대상과 관리 기준: 네 계층과 source of truth (발행)
    │   ├─ 4-2. 안전한 변경 절차 (발행)
    │   ├─ 4-3. managed 자산은 직접 고치지 않는다 (발행)
    │   ├─ 4-4. Elasticsearch 데이터 정의를 바꿀 때 (발행)
    │   ├─ 4-5. Kibana 객체와 설정을 바꿀 때 (발행)
    │   ├─ 4-6. Dashboard를 코드로 관리하고 CI/CD로 배포하기 (발행)
    │   ├─ 4-7. 버전은 그대로 두고 클러스터 구성을 바꿀 때 (발행)
    │   ├─ 4-8. 롤백할 수 없다는 전제로 준비하는 메이저 업그레이드 (발행)
    │   ├─ 4-9. 보안 공지가 나왔을 때 업그레이드 버전 정하기 (발행)
    │   ├─ 4-10. 다른 플랫폼과 구버전 데이터 이관 (발행)
    │   └─ 4-11. 9.5에서 9.6으로 올릴 때 바뀌는 기본 동작 (발행)
    │
    ├─ 5. 데이터에서 신호를 뽑아 행동으로 연결하기   (탐지와 알림)
    │   ├─ 5-1. Anomaly Detection in Production (01에서 11 발행)
    │   │   ├─ 10. 켜 놓은 AD를 운영 루프에 정착시키기 (발행)
    │   │   └─ 11. job이 수백 개를 넘을 때 (발행)
    │   ├─ 5-2. "alert가 없다 = 정상"을 보장하는 alerting 설계, Classic Alerting 기준 (발행)
    │   ├─ 5-3. Universal Alerting으로 옮길 때 (발행)
    │   └─ 5-4. 알림을 잠시 멈출 때: snooze, maintenance window, acknowledge (발행)
    │
    ├─ 6. 원하는 데이터를 빠르고 정확하게 찾기   (검색)
    │   ├─ 6-1. 어떤 query language로 물어볼 것인가 (발행)
    │   ├─ 6-2. Query DSL: bool 절과 mapping으로 검색 비용 줄이기 (발행)
    │   ├─ 6-3. ES|QL로 검색할 때 빠르게 쓰는 법 (발행)
    │   ├─ 6-4. 한국어 분석기 설계: Nori와 사용자 사전 (발행)
    │   ├─ 6-5. 사전에 없는 말은 synonym으로: Synonyms API 운영 (발행)
    │   ├─ 6-6. semantic search와 RAG의 검색 계층 구성: 문서 준비, chunking, embedding, hybrid (발행)
    │   ├─ 6-7. 검색 결과를 LLM context로 조립하기: context engineering layer (발행)
    │   ├─ 6-8. 외부 embedding, LLM 제공자가 바뀌어도 버티는 설계 (발행)
    │   ├─ 6-9. Agent Builder, Workflows를 프로덕션에 올릴 때 (발행)
    │   ├─ 6-10. RAG와 agent 답 품질 평가: 결정론적 검사, LLM judge, 회귀 알림 (발행)
    │   ├─ 6-11. Agent 실행을 trace로 관측하고 알림 걸기 (발행)
    │   └─ 6-12. 검색 지표와 context 평가 (발행)
    │
    └─ 7. 누가 무엇을 보고, 누가 무엇을 했는지 남기기   (보안과 접근 통제)
        ├─ 7-1. 역할과 space를 어떻게 나눌 것인가 (발행)
        ├─ 7-2. 같은 index 안에서 문서와 필드를 가리려면: DLS와 FLS (발행)
        ├─ 7-3. audit log는 무엇을 남기고 얼마나 보관할 것인가 (발행)
        ├─ 7-4. API key와 서비스 계정의 수명 관리 (발행)
        └─ 7-5. 보안성 심의에서 받는 질문에 답하는 방법 (발행)
```

## 진행 단계

| 단계 | 대상 | 이유 | 상태 |
| --- | --- | --- | --- |
| 0 | 사이트 구조와 공통 규칙 | 새 컬렉션을 넣을 자리와 URL 정책을 먼저 정해야 글을 옮길 일이 없음 | 부분 완료. 0-1 결정, 0-5 구현. 0-2 완료, 0-3은 일부, 0-4는 남음 |
| 1 | 1-1, 1-2, 1-3, 1-4, 1-5 | 1-1, 1-2가 shard 내부 구조를 먼저 설명하고, 나머지는 같은 synthetic 로그 데이터셋과 labs 환경을 이어서 씀. 이후 단계의 기반 | 완료 |
| 2 | 3-1, 3-2, 5-1 10편 | 1단계 labs 환경을 재사용. 운영 관점 독자에게 가장 수요가 큼 | 완료 |
| 3 | 2-1에서 2-8, 3-3, 5-2 | 수집과 보호 장치. 2-3에서 2-6은 같은 송신기와 유실 측정 방법을 공유. Fleet labs는 별도 환경이 필요. 5-2는 lab에서 검증할 수 있는 Classic Alerting 기준으로 범위를 바꿈(2026-11-30) | 완료 |
| 4 | 4-1에서 4-10, 3-4, 5-1 11편 | 서로 독립적이라 시기에 맞춰 끼워 넣기 | 완료. 변경 관리 10편은 managed 자산, Kibana 객체, dashboard CI/CD, 클러스터 구성 변경으로 범위를 넓혀 발행 |
| 4-1 | 6-1에서 6-5(검색 효율화) | semantic search와 RAG 구성(6-6에서 6-9) 전에 query language, Query DSL, ES\|QL, 한국어 분석기, synonym 운영을 먼저 정리 | 완료 |
| 5 | 6-6에서 6-9 | semantic search와 RAG를 구성하는 순서: 검색 계층(chunking, embedding, hybrid), context 조립, 모델 의존성, agent 운영. 측정보다 구성과 진행 방법을 중심에 둠. 6-9는 Agent Builder GA 9.3+, Workflows GA 9.4+로 착수 조건 1을 충족(2026-11-30) | 완료 |
| 6 | 7-1에서 7-5 | 한국 엔터프라이즈 고객이 도입 전에 먼저 묻는 접근 통제와 감사. 새 문제 축(2026-11-30 추가) | 완료 |
| 7 | 5-3 | Universal Alerting은 Stack GA 9.6+. 9.5는 experimental이고 9.6에서 크게 바뀜. 9.6.0 ECH lab에서 실측해 발행(2026-12-14) | 완료 |
| 8 | 5-4 | 알림을 멈추는 다섯 가지 방법을 5-3과 같은 9.6.0 ECH lab의 rule과 action policy에 걸어 실측해 발행(2026-12-14) | 완료 |
| 9 | 6-10, 6-11 | RAG와 agent를 운영에 올린 뒤 답 품질과 실패를 지켜보는 방법. 9.6.0 ECH lab에서 미리 설정된 EIS 모델로 평가 실행과 trace를 실측해 발행(2026-12-15) | 완료 |
| 10 | 6-12 | 06과 07의 기록으로 검색 지표와 전달 근거 비교, 한·영 실습 (2026-12-18) | 완료 |
| 11 | 8-1 | 보안 탐지 설계. 정상 업무와 위반을 구분하고 같은 사례에 조건을 바꿔 검증 | 완료 |
| 12 | 8-2 이후 및 9~13 | [보안 4단계 발행 순서](SECURITY.md) | 후속 34편 검토 |

## TO-DO 요약

상세 계획은 각 컬렉션 문서에 있습니다. 공통 진행 항목은 [ARTICLE-CHECKLIST.md](ARTICLE-CHECKLIST.md)를 따릅니다.

### 0. 사이트 구조 ([상세](collections/00-site-structure.md))

- [x] 0-1. 최상위 sidebar와 URL 정책: 기존 AD URL 유지, 새 컬렉션은 문제 축 폴더. 공개 목록은 한 곳에서 관리 `결정` (sidebar 구조는 0-6으로 대체)
- [x] 0-6. 영역 단계 도입: 영역 > 컬렉션 > 글, 화면에는 한 영역만, 기존 URL 유지, 목록은 `src/site-areas.mjs` `결정`
- [x] 0-2. 컬렉션별 `index.md`(draft) 뼈대 만들기 `완료` (공개한 9개 컬렉션 모두)
- [ ] 0-3. `labs/` 디렉터리 규칙과 공통 docker compose 환경 만들기 `부분 완료` (폴더 규칙, `labs/_datagen/`, 수집용 compose 완료. 공통 `labs/_env/`와 MinIO는 남음)
- [ ] 0-4. `templates/use-case.md`에 출처 등급과 경험 서술 안내 반영 `미착수`
- [ ] 0-5. 검색 유입과 AI agent 대응: 구조화 데이터, sitemap lastmod, RSS, llms.txt, .md 원문, 영문판 구현. Search Console 등록과 root 파일은 남음 `부분 결정`

### 1. 설계 ([상세](collections/01-data-design.md))

- [x] 1-1. Shard 안의 Lucene: segment가 생기고 사라지기까지 `발행` (`data/01-segments.md`)
- [x] 1-2. Merge와 force merge: 언제 하고 언제 하지 말아야 하나 `발행` (`data/02-merge-and-force-merge.md`)
- [x] 1-3. 로그 저장 용량은 무엇과 비교해 몇 % 줄어드는가 `발행` (`data/03-storage-footprint.md`)
- [x] 1-4. Shard 수와 크기, bulk 형태를 어떻게 정할 것인가 `발행` (`data/04-shards-and-bulk.md`)
- [x] 1-5. 오래된 데이터는 어디에 보관하고 어떻게 조회할 것인가 `발행` (`data/05-tiers-and-retention.md`)

### 2. 수집 ([상세](collections/02-ingest.md))

- [x] 2-1. 수집기는 무엇으로 고를 것인가 `발행` (`ingest/01-choose-collector.md`)
- [x] 2-2. 파싱은 어디서 할 것인가 `발행` (`ingest/02-where-to-parse.md`)
- [x] 2-3. 수집기가 멈춰도 로그가 끊기지 않게 하려면 `발행` (`ingest/03-no-gap-ingest.md`)
- [x] 2-4. UDP syslog를 유실 없이 받으려면 `발행` (`ingest/04-syslog-udp.md`)
- [x] 2-5. 수집 누락이 없다는 것을 어떻게 확인하는가 `발행` (`ingest/05-count-reconciliation.md`)
- [x] 2-6. 수집 흐름을 대시보드로 어떻게 보는가 `발행` (`ingest/06-flow-dashboard.md`)
- [x] 2-7. 수집 계층에 자원은 얼마나 필요한가 `발행` (`ingest/07-collector-sizing.md`)
- [x] 2-8. 수백에서 수만 대 Agent를 어떻게 운영할 것인가 `발행` (`ingest/08-fleet-at-scale.md`)

### 3. 안정성 운영 ([상세](collections/03-cluster-stability.md))

- [x] 3-1. 평소에 무엇을 보고 있어야 하는가 `발행` (`operations/01-daily-checks.md`)
- [x] 3-2. 클러스터가 RED나 YELLOW일 때 무엇부터 보는가 `발행` (`operations/02-red-yellow.md`)
- [x] 3-3. 노드가 왜 죽었는지 어떻게 좁혀 가는가 `발행` (`operations/03-node-failure-triage.md`)
- [x] 3-4. 디스크가 차면 무슨 일이 생기고 어떻게 푸는가 `발행` (`operations/04-disk-full.md`)
- [x] 3-5. 클러스터가 느려질 때 병목을 어떻게 찾는가 `발행` (`operations/05-slow-cluster.md`)
- [x] 3-6. 무거운 query로부터 클러스터를 어떻게 보호하는가 `발행` (`operations/06-expensive-queries.md`)
- [x] 3-7. 노드가 클러스터에서 자꾸 빠질 때 `발행` (`operations/07-unstable-cluster.md`)
- [x] 3-8. 노드 하나를 잃어도 데이터를 잃지 않으려면 `발행` (`operations/08-recoverability.md`)
- [x] 3-9. 진단 파일을 밖으로 낼 수 없을 때 어떻게 점검하는가 `발행` (`operations/09-offline-diagnostics.md`)
- [x] 3-10. 장애가 났을 때 첫 30분에 무엇을 하는가 `발행` (`operations/10-incident-runbook.md`)

### 4. 변경 관리 ([상세](collections/04-change-management.md))

- [x] 4-1. 변경 대상과 관리 기준 `발행` (`change/01-change-map.md`)
- [x] 4-2. 변경 절차 `발행` (`change/02-change-process.md`)
- [x] 4-3. managed 자산 `발행` (`change/03-managed-assets.md`)
- [x] 4-4. 데이터 정의 변경 `발행` (`change/04-data-definitions.md`)
- [x] 4-5. Kibana 객체와 설정 `발행` (`change/05-kibana-objects.md`)
- [x] 4-6. Dashboard CI/CD `발행` (`change/06-dashboards-as-code.md`)
- [x] 4-7. 클러스터 구성 변경 `발행` (`change/07-cluster-config.md`)
- [x] 4-8. 메이저 업그레이드 `발행` (`change/08-major-upgrade.md`)
- [x] 4-9. 보안 공지 대응 `발행` (`change/09-security-advisory.md`)
- [x] 4-10. 데이터 이관 `발행` (`change/10-data-migration.md`)
- [x] 4-11. 9.6 업그레이드 `발행` (`change/11-upgrade-95-96.md`, 로컬 9.5.7에서 9.6.0 in-place 실측, 2026-12-14)
- [x] 4-x 화면 캡처 17장 `완료`
- [x] 4-x labs 실행 확인 `완료` (2026-11-30 9.5.5 lab, `labs/change/README.md`)

### 5. 탐지와 알림 ([상세](collections/05-detection-alerting.md))

- [x] 5-1. Anomaly Detection in Production 01에서 09 `발행`
- [x] 5-1-10. 켜 놓은 AD를 운영 루프에 정착시키기 `발행` (`ml/anomaly-detection/10-operating-loop.md`)
- [x] 5-1-11. job이 수백 개를 넘을 때 `발행` (`ml/anomaly-detection/11-many-jobs.md`)
- [x] 5-2. "alert가 없다 = 정상"을 보장하는 alerting 설계 `발행` (Classic Alerting 기준, 새 컬렉션 `detection/`)
- [x] 5-3. Universal Alerting으로 옮길 때 `발행` (`detection/02-universal-alerting.md`)
- [x] 5-4. 알림을 잠시 멈출 때: snooze, maintenance window, acknowledge `발행` (`detection/03-silencing.md`, ECH 9.6.0 실측, 2026-12-14)
- [x] 9.6 릴리스 뒤 재확인 `완료` (2026-12-14, Elastic Cloud Hosted 9.6.0). 각 글의 기준 블록에 9.6.0에서 직접 실행한 범위를 적었습니다.
  - Anomaly Detection 04, 08(`.ml-anomalies` ES|QL view), 06(rule이 `event.ingested`로 지난 실행 뒤 결과만 평가, Alert delay와 check interval), 09와 07(APM module의 `low_count` detector 정의), 10(Agent Builder로 job 만들기)
  - 검색 03(runtime search), Alerting 02, 03(Universal Alerting), 변경 관리 11(로컬 9.5.7에서 9.6.0 in-place 업그레이드)
  - lab에서 재지 못하고 공식 문서로만 둔 것: 검색 09의 workflow `settings.run_as`(service account가 필요), Anomaly Detection 09의 `low_count` detector가 실제 APM 데이터에서 내는 결과

### 6. 검색 ([상세](collections/06-search.md))

- [x] 6-1. 어떤 query language로 물어볼 것인가 `발행` (`search/01-query-languages.md`)
- [x] 6-2. Query DSL: bool 절과 mapping으로 검색 비용 줄이기 `발행` (`search/02-query-dsl.md`)
- [x] 6-3. ES|QL로 검색할 때 빠르게 쓰는 법 `발행` (`search/03-esql.md`)
- [x] 6-4. 한국어 분석기 설계: Nori와 사용자 사전 `발행` (`search/04-korean-analysis.md`)
- [x] 6-5. 사전에 없는 말은 synonym으로: Synonyms API 운영 `발행` (`search/05-synonyms.md`)
- [x] 6-1에서 6-5 화면 캡처 13장 `완료`
- [x] 6-1에서 6-5 영문판 `완료`
- [x] 6-6. semantic search와 RAG의 검색 계층 구성 `발행` (2026-11-30 측정 중심에서 구성 중심으로 변경)
- [x] 6-7. 검색 결과를 LLM context로 조립하기 `발행` (2026-11-30 추가)
- [x] 6-8. 외부 embedding, LLM 제공자가 바뀌어도 버티는 설계 `발행` (6-7에서 번호 변경)
- [x] 6-9. Agent Builder, Workflows를 프로덕션에 올릴 때 `발행` (2026-11-30 보류 해제, 6-8에서 번호 변경)
- [x] 6-10. RAG와 agent 답 품질 평가 `발행` (`search/10-rag-evaluation.md`, 2026-12-15)
- [x] 6-11. Agent 실행을 trace로 관측하고 알림 걸기 `발행` (`search/11-agent-traces.md`, 2026-12-15)
- [x] 6-12. 검색 지표와 context 평가 `발행` (`search/12-context-metrics.md`, 2026-12-18)

### 7. 보안과 접근 통제 ([상세](collections/07-security-access.md))

- [x] 7-1. 역할과 space를 어떻게 나눌 것인가 `발행`
- [x] 7-2. 같은 index 안에서 문서와 필드를 가리려면: DLS와 FLS `발행`
- [x] 7-3. audit log는 무엇을 남기고 얼마나 보관할 것인가 `발행`
- [x] 7-4. API key와 서비스 계정의 수명 관리 `발행`
- [x] 7-5. 보안성 심의에서 받는 질문에 답하는 방법 `발행`

### 8. 보안 탐지 설계 ([상세](collections/08-security-detection.md))

- [x] 8-1. 무엇을 탐지해야 하나? SIEM 탐지 시나리오 설계 방법 `발행` (`security-detection/01-what-to-detect.md`)

### 9. 보안 아키텍처 ([상세](collections/09-security-architecture.md))

- [x] 9-1. 가장 중요한 서버부터 보호하면 될까? `발행`

후속 글과 10~13의 전체 목록은 [보안 집필 계획](SECURITY.md)에서 관리합니다.

### 보안 후속 원고 (브랜치 기준, 공개 여부는 별도 확인)

- [8. 보안 탐지 설계](collections/08-security-detection.md)
- [9. 보안 아키텍처](collections/09-security-architecture.md)
- [10. 계정과 권한](collections/10-security-identity.md)
- [11. 내부 정보 유출](collections/11-security-data-loss.md)
- [12. 보안 통제 효과 검증](collections/12-security-assurance.md)
- [13. AI 에이전트 보안](collections/13-security-agents.md)
