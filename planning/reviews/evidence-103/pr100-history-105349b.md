# PR 100 · 105349b부터 b9c9e02까지의 검토 기록

94deedb 시점의 PR 본문에서 옮긴 과거 검토 기록이다. 현재 판정은 [검토표](matrix.tsv)를 따른다.

## 105349b 당시 검토

2026년 12월 20일 · [운영 05 재심](https://github.com/Munsik/engineering-notes/blob/105349b23818f7b210588362382244897179a0c4/planning/reviews/evidence-103/search-burst-review.md) · [원전과 실험 자료](https://github.com/Munsik/engineering-notes/blob/105349b23818f7b210588362382244897179a0c4/planning/reviews/evidence-103/search-burst-sources.tsv) · [검토표](https://github.com/Munsik/engineering-notes/blob/105349b23818f7b210588362382244897179a0c4/planning/reviews/evidence-103/matrix.tsv) · [결정 사유](https://github.com/Munsik/engineering-notes/blob/105349b23818f7b210588362382244897179a0c4/planning/reviews/evidence-103/decisions.tsv) · [GitHub 검사](https://github.com/Munsik/engineering-notes/actions/runs/50633250373)

**운영 05의 미결 12건을 확인해 52편 601건이 남았습니다.** 보안 36편을 포함해 51편에 미결이 없습니다. 구독 조건 한 건도 적용 대상으로 재분류해 확인했습니다. 전체 5,562건 중 근거 확인 3,806건, 비해당 1,155건입니다. `--require-complete`는 미결로 실패했습니다.

- 번역 기준 c6f6e02. 9.6.0 Basic에서 두 번 모두 동시 검색 전후 대기열이 비어 있었지만 요청 10건 중 6건이 거부됐습니다. 과거 1,513건은 별도로 검산했습니다. 쿼리 로그 임계값이 문서와 달라 추가 노드 두 대와 릴리스 소스를 대조했습니다.
- 한영 모델 독해 8개 응답의 선택과 근거가 일치했습니다. 실제 독자는 참여하지 않았습니다. 빌드·링크·SEO·번역·원본 참조 및 한영 PC·모바일 412건 검사를 통과했습니다.

## 9910067 당시 검토

2026년 12월 20일 · [한영 변경](https://github.com/Munsik/engineering-notes/compare/c3a74f0...9910067) · [운영 01 재심](https://github.com/Munsik/engineering-notes/blob/991006716fe4c8d29bbe6d7f9fd08418ac0ea2ec/planning/reviews/evidence-103/breaker-check-review.md) · [원전·실험](https://github.com/Munsik/engineering-notes/blob/991006716fe4c8d29bbe6d7f9fd08418ac0ea2ec/planning/reviews/evidence-103/breaker-check-sources.tsv) · [검토표](https://github.com/Munsik/engineering-notes/blob/991006716fe4c8d29bbe6d7f9fd08418ac0ea2ec/planning/reviews/evidence-103/matrix.tsv) · [사유](https://github.com/Munsik/engineering-notes/blob/991006716fe4c8d29bbe6d7f9fd08418ac0ea2ec/planning/reviews/evidence-103/decisions.tsv) · [GitHub 검사](https://github.com/Munsik/engineering-notes/actions/runs/50626136168)

**운영 01의 미결 11건을 확인해 53편 613건이 남았습니다.** 보안 36편을 포함해 50편에 미결이 없습니다. 전체 5,562건 중 근거 확인 3,793건, 비해당 1,156건입니다. `--require-complete`는 미결로 실패했습니다.

- 9.6.0 Basic 두 회차 모두 요청 차단기에서 HTTP 429가 발생해도 검색 풀 거부는 0건이었습니다. 기존 샤드 실험은 별도로 검산하고 요청별 원본이 없는 Hosted 실행 주장을 뺐습니다.
- 번역 기준 7e53674. 모델이 차단 횟수 대신 문서 수를 근거로 든 영문을 고쳐 네 문항을 재시험했습니다. [수정 전후 응답](https://github.com/Munsik/engineering-notes/blob/991006716fe4c8d29bbe6d7f9fd08418ac0ea2ec/planning/reviews/evidence-103/section-questions.tsv)을 남겼습니다. 실제 독자는 참여하지 않았습니다.
- 빌드·링크·SEO·번역·원본 참조 검사와 한영 103편의 320·1280px 탐색 및 화면 검사 412건이 통과했습니다.

## c3a74f0 당시 검토

2026년 12월 20일 · [이번 변경](https://github.com/Munsik/engineering-notes/compare/053b7b3...c3a74f0) · [운영 08 재심](https://github.com/Munsik/engineering-notes/blob/c3a74f0cdafb6c8ff0266766e116fa48ff05f916/planning/reviews/evidence-103/restore-gap-review.md) · [원전 23개와 실험 자료 7개](https://github.com/Munsik/engineering-notes/blob/c3a74f0cdafb6c8ff0266766e116fa48ff05f916/planning/reviews/evidence-103/restore-gap-sources.tsv) · [판정표](https://github.com/Munsik/engineering-notes/blob/c3a74f0cdafb6c8ff0266766e116fa48ff05f916/planning/reviews/evidence-103/matrix.tsv) · [결정 사유](https://github.com/Munsik/engineering-notes/blob/c3a74f0cdafb6c8ff0266766e116fa48ff05f916/planning/reviews/evidence-103/decisions.tsv) · [GitHub 검사](https://github.com/Munsik/engineering-notes/actions/runs/50620957139)

**운영 08의 미결 13건을 확인해 54편 624건이 남았습니다.** 보안 36편을 포함한 49편에 미결이 없습니다. 전체 5,562건 중 근거 확인 3,782건, 비해당 1,156건입니다. `python3 -B labs/editorial-103/check_matrix.py --require-complete`는 미결로 실패합니다.

- [한국어](https://github.com/Munsik/engineering-notes/blob/c3a74f0cdafb6c8ff0266766e116fa48ff05f916/src/content/docs/operations/08-recoverability.md) · [English](https://github.com/Munsik/engineering-notes/blob/c3a74f0cdafb6c8ff0266766e116fa48ff05f916/src/content/docs/en/operations/08-recoverability.md) · 번역 기준 0fca444. 복제와 복원의 차이, 투표 과반, SLM 보관과 구독 조건, 재시작 시 설정 복귀 조건을 수정했습니다. 요청별 원본이 없는 Hosted 9.5.5의 실행 검증 주장을 삭제했습니다.
- [9.6.0 Basic 복원 실험](https://github.com/Munsik/engineering-notes/blob/c3a74f0cdafb6c8ff0266766e116fa48ff05f916/labs/operations/restore-gap/README.ko.md)에서 두 회차 모두 현재 주문은 B·C, 복원본은 A·B였습니다. 건수 차이는 0건이어도 전환하면 C가 빠집니다. 과거 재시작 두 회차는 별도로 검산했습니다. 재합류 직후 800건이 조회됐지만 활성 사본은 1/2이었습니다.
- [모델 독해](https://github.com/Munsik/engineering-notes/blob/c3a74f0cdafb6c8ff0266766e116fa48ff05f916/planning/reviews/evidence-103/section-questions.tsv) 한영 각 4문항의 선택과 근거를 대조했습니다. 8건 모두 예상과 일치했고 실제 독자 참여는 없었습니다. 로컬 Chrome에서 양 언어 320·1280px의 표와 핵심 판단 링크를 확인했습니다.
- 최신 GitHub 검사에서 빌드, 링크 251페이지, SEO 250개, 번역과 원본 참조 검증, 한영 103편의 320·1280px 탐색과 화면 412건이 통과했습니다. 미결이 남아 최종 승인은 보류합니다.

## 053b7b3 당시 검토

2026년 12월 20일 · [이번 변경](https://github.com/Munsik/engineering-notes/compare/c243cf7...053b7b3) · [운영 07 재심](https://github.com/Munsik/engineering-notes/blob/053b7b3585a5354641aefa2a1c9ef9e4e6ef25d1/planning/reviews/evidence-103/node-left-review.md) · [원전과 실험 자료](https://github.com/Munsik/engineering-notes/blob/053b7b3585a5354641aefa2a1c9ef9e4e6ef25d1/planning/reviews/evidence-103/node-left-sources.tsv) · [판정표](https://github.com/Munsik/engineering-notes/blob/053b7b3585a5354641aefa2a1c9ef9e4e6ef25d1/planning/reviews/evidence-103/matrix.tsv) · [결정 사유](https://github.com/Munsik/engineering-notes/blob/053b7b3585a5354641aefa2a1c9ef9e4e6ef25d1/planning/reviews/evidence-103/decisions.tsv) · [GitHub 검사](https://github.com/Munsik/engineering-notes/actions/runs/50614459995)

**운영 07의 미결 11건을 확인해 55편 637건이 남았습니다.** 보안 36편을 포함한 48편에 미결이 없습니다. 구독 조건 한 건을 비해당에서 적용 대상으로 재심했습니다. 총 5,562건 중 근거 확인 3,769건, 비해당 1,156건입니다. `python3 -B labs/editorial-103/check_matrix.py --require-complete`는 미결로 실패합니다.

- [한국어](https://github.com/Munsik/engineering-notes/blob/053b7b3585a5354641aefa2a1c9ef9e4e6ef25d1/src/content/docs/operations/07-unstable-cluster.md) · [English](https://github.com/Munsik/engineering-notes/blob/053b7b3585a5354641aefa2a1c9ef9e4e6ef25d1/src/content/docs/en/operations/07-unstable-cluster.md) · 과거 네트워크 분리 실험을 다시 계산했습니다. 매회 단일 사본 조회는 시간 초과 26번과 502·503 각 한 번, 사본이 두 개인 인덱스는 28번 모두 200이었습니다. 상태와 문서 조회는 순차 실행했습니다.
- [9.6.0 Basic 실험](https://github.com/Munsik/engineering-notes/blob/053b7b3585a5354641aefa2a1c9ef9e4e6ef25d1/labs/operations/node-left/README.ko.md) 두 회차에서 일시 정지는 상태 확인 시간 초과 3회, 강제 종료는 연결 단절과 재시작 후 합류로 기록됐습니다. 필드 한도를 초과한 문서가 저장돼도 무시한 필드는 검색되지 않는 사례도 재현했습니다.
- [모델 대리 시험](https://github.com/Munsik/engineering-notes/blob/053b7b3585a5354641aefa2a1c9ef9e4e6ef25d1/planning/reviews/evidence-103/section-questions.tsv)에서 한영 8문항 모두 선택은 일치했지만 한국어 한 응답은 조회 실패 근거가 부족했습니다. 실제 독자 시험은 진행하지 않았습니다.
- 로컬 빌드, 링크, SEO, 번역과 원본 검사가 통과했습니다. 운영 07의 한영 표 4개와 핵심 판단 링크를 Chrome 320px와 1280px에서 확인했습니다. GitHub 검사도 성공했습니다. 103편의 한영 탐색과 화면 폭 412건을 확인했습니다.

## c243cf7 당시 검토

2026년 12월 20일 · [이번 변경](https://github.com/Munsik/engineering-notes/compare/80d4ac5...c243cf7) · [운영 06 재심](https://github.com/Munsik/engineering-notes/blob/c243cf771e4b6b9bdc464c9c49d0549ed35f6d91/planning/reviews/evidence-103/query-guard-review.md) · [원전과 실험 자료](https://github.com/Munsik/engineering-notes/blob/c243cf771e4b6b9bdc464c9c49d0549ed35f6d91/planning/reviews/evidence-103/query-guard-sources.tsv) · [판정표](https://github.com/Munsik/engineering-notes/blob/c243cf771e4b6b9bdc464c9c49d0549ed35f6d91/planning/reviews/evidence-103/matrix.tsv) · [결정 사유](https://github.com/Munsik/engineering-notes/blob/c243cf771e4b6b9bdc464c9c49d0549ed35f6d91/planning/reviews/evidence-103/decisions.tsv) · [GitHub 검사](https://github.com/Munsik/engineering-notes/actions/runs/50609097787)

**운영 06의 미결 11건을 확인해 56편 648건이 남았습니다.** 보안 36편을 포함한 47편에 미결이 없습니다. 총 5,562건 중 근거 확인 3,757건, 비해당 1,157건입니다. 비해당으로 전환한 항목은 없습니다. `python3 -B labs/editorial-103/check_matrix.py --require-complete`는 미결로 실패합니다.

- [한국어](https://github.com/Munsik/engineering-notes/blob/c243cf771e4b6b9bdc464c9c49d0549ed35f6d91/src/content/docs/operations/06-expensive-queries.md) · [English](https://github.com/Munsik/engineering-notes/blob/c243cf771e4b6b9bdc464c9c49d0549ed35f6d91/src/content/docs/en/operations/06-expensive-queries.md) · 필드 매핑에 따라 검색 제한이 달라지는 예외를 설명했습니다. 작업 취소 권한에 대한 공식 안내와 API 참조의 차이를 명시하고 일괄 설정 변경 예제는 뺐습니다.
- [9.6.0 Basic 실험](https://github.com/Munsik/engineering-notes/blob/c243cf771e4b6b9bdc464c9c49d0549ed35f6d91/labs/operations/query-guard/README.ko.md) 두 회차 모두 접미사 검색은 두 서비스를, 정확한 이름 검색은 한 서비스만 찾았습니다. 시각이 같은 문서는 PIT 정렬값을 일부만 넘기면 HTTP 200과 빈 페이지가 왔고, 전체를 넘기면 세 ID가 모두 나왔습니다. 과거 로컬과 Hosted 결과는 따로 재계산했습니다.
- [독해 대리 시험](https://github.com/Munsik/engineering-notes/blob/c243cf771e4b6b9bdc464c9c49d0549ed35f6d91/planning/reviews/evidence-103/section-questions.tsv)에서 한영 8문항 중 사전 판단과 일치한 답은 수정 전 6개, 수정 후 7개였습니다. 한국어 속도 문항은 판단할 수 없다는 설명과 부정 선택지가 어긋나 오답으로 남겼습니다. 별도 전이 문항 두 개는 모두 일치했습니다. 실제 독자 시험은 하지 않았습니다.
- 로컬 빌드, 링크, SEO, 번역과 원본 검증이 통과했습니다. 운영 06 한영 표 세 개의 마지막 열과 핵심 판단 이동을 Chrome 320px와 1280px에서 확인했습니다. GitHub 검사도 성공했습니다. 103편의 한영 탐색과 화면 폭 412건을 확인했습니다.

## 80d4ac5 당시 검토

2026년 12월 20일 · [이번 변경](https://github.com/Munsik/engineering-notes/compare/863c355...80d4ac5) · [운영 04 재심](https://github.com/Munsik/engineering-notes/blob/80d4ac5e2fb149815a4521e57ea5ffb22b7eac63/planning/reviews/evidence-103/flood-review.md) · [원전과 실험 자료](https://github.com/Munsik/engineering-notes/blob/80d4ac5e2fb149815a4521e57ea5ffb22b7eac63/planning/reviews/evidence-103/flood-sources.tsv) · [판정표](https://github.com/Munsik/engineering-notes/blob/80d4ac5e2fb149815a4521e57ea5ffb22b7eac63/planning/reviews/evidence-103/matrix.tsv) · [결정 사유](https://github.com/Munsik/engineering-notes/blob/80d4ac5e2fb149815a4521e57ea5ffb22b7eac63/planning/reviews/evidence-103/decisions.tsv) · [GitHub 검사](https://github.com/Munsik/engineering-notes/actions/runs/50603713994)

**운영 04의 미결 10건을 확인해 57편 659건이 남았습니다.** 보안 36편을 포함한 46편에 미결이 없습니다. 총 5,562건 중 근거 확인 3,746건, 비해당 1,157건입니다. 이번 회차에 비해당으로 돌린 항목은 없습니다. `python3 -B labs/editorial-103/check_matrix.py --require-complete`는 미결로 실패합니다.

- [한국어](https://github.com/Munsik/engineering-notes/blob/80d4ac5e2fb149815a4521e57ea5ffb22b7eac63/src/content/docs/operations/04-disk-full.md) · [English](https://github.com/Munsik/engineering-notes/blob/80d4ac5e2fb149815a4521e57ea5ffb22b7eac63/src/content/docs/en/operations/04-disk-full.md) · 대용량 디스크의 실제 high 기준과 복제본 위치를 확인하도록 고쳤습니다. 임계값을 일괄 초기화하던 예제는 조회용으로 바꿨습니다. ILM과 frozen 티어의 구독 조건도 구분했습니다.
- [9.6.0 Basic 실험](https://github.com/Munsik/engineering-notes/blob/80d4ac5e2fb149815a4521e57ea5ffb22b7eac63/labs/operations/flood-release/README.ko.md)에서 두 번 모두 차단 중 문서 삭제와 공간 확보 직후 쓰기는 429, 자동 해제 후 쓰기는 200이었습니다. 즉시 재시도 완료부터 해제 관측까지 10.058초와 9.503초였습니다. 기존 3노드 Trial 원본과 별개입니다.
- [모델 대리 시험](https://github.com/Munsik/engineering-notes/blob/80d4ac5e2fb149815a4521e57ea5ffb22b7eac63/planning/reviews/evidence-103/section-questions.tsv)에서 즉시 재시도와 문서 삭제 결과는 한영 모두 맞혔습니다. 보장 여부를 물은 두 응답은 사전 기대와 달랐고, 별도 운영 환경에서 걸린 시간을 묻자 두 언어 모두 자료가 부족하다고 답했습니다. 실제 독자 시험은 하지 않았습니다.
- 빌드, 링크, SEO, 번역과 원본 검사를 통과했습니다. 로컬 Chrome 320px와 1280px에서 두 언어 모두 운영 04의 표 4개를 마지막 열까지 읽을 수 있었고 핵심 판단으로 이동했습니다. GitHub 검사도 성공했습니다. 한영 103편의 320px·1280px 탐색과 화면 폭 412건을 확인했습니다.

## 863c355 당시 검토

2026년 12월 20일 · [이번 변경](https://github.com/Munsik/engineering-notes/compare/1d31cc4...863c355) · [운영 09·10 재심](https://github.com/Munsik/engineering-notes/blob/863c355834ded144970d9345f2afeced176b1e84/planning/reviews/evidence-103/incident-review.md) · [판정표](https://github.com/Munsik/engineering-notes/blob/863c355834ded144970d9345f2afeced176b1e84/planning/reviews/evidence-103/matrix.tsv) · [변경 사유](https://github.com/Munsik/engineering-notes/blob/863c355834ded144970d9345f2afeced176b1e84/planning/reviews/evidence-103/decisions.tsv) · [GitHub 검사](https://github.com/Munsik/engineering-notes/actions/runs/50601526464)

**미결 690건 중 21건을 확인했습니다. 58편에 669건이 남았습니다.** 보안 36편을 포함한 45편에 미결이 없습니다. 5,562건 중 근거 확인은 3,736건, 비해당은 1,157건입니다. 운영 10의 파일 기반 인증에 자체 관리형 Basic 구독 조건을 명시해 기존 비해당 한 건도 적용 대상으로 다시 확인했습니다. 미결을 비해당으로 바꾼 항목은 없습니다.

- [운영 09 한국어](https://github.com/Munsik/engineering-notes/blob/863c355834ded144970d9345f2afeced176b1e84/src/content/docs/operations/09-offline-diagnostics.md) · [English](https://github.com/Munsik/engineering-notes/blob/863c355834ded144970d9345f2afeced176b1e84/src/content/docs/en/operations/09-offline-diagnostics.md) · [9.6.0 격리 실험](https://github.com/Munsik/engineering-notes/blob/863c355834ded144970d9345f2afeced176b1e84/labs/operations/incident-evidence/README.ko.md) · 두 회차 모두 녹색일 때 36/37건, 미할당 replica가 생긴 뒤 37/37건이 HTTP 200이었습니다. 할당 설명이 가능해졌기 때문입니다. 이 37건에는 실제 사용자 검색이 포함되지 않습니다.
- [운영 10 한국어](https://github.com/Munsik/engineering-notes/blob/863c355834ded144970d9345f2afeced176b1e84/src/content/docs/operations/10-incident-runbook.md) · [English](https://github.com/Munsik/engineering-notes/blob/863c355834ded144970d9345f2afeced176b1e84/src/content/docs/en/operations/10-incident-runbook.md) · 기존 `size: 0`의 건수와 새 `size: 2` 두 회차의 ID를 구분했습니다. 녹색으로 돌아온 직후에는 ID 1만, 두 번째 문서를 처음 쓴 뒤에는 ID 1과 2가 보였습니다. 인덱스 삭제와 복제본 수 조정은 복구 방법이 다릅니다. 401만으로 인증 저장소 장애를 단정하지 않도록 고쳤습니다.
- [공식 자료 29개와 저장소 자료 7개](https://github.com/Munsik/engineering-notes/blob/863c355834ded144970d9345f2afeced176b1e84/planning/reviews/evidence-103/incident-sources.tsv)를 대조했습니다. Hosted의 과거 실행은 개별 응답이 없어 현재 원고의 검증 근거로 쓰지 않았습니다. [문단 독해 시험](https://github.com/Munsik/engineering-notes/blob/863c355834ded144970d9345f2afeced176b1e84/planning/reviews/evidence-103/section-questions.tsv)은 모델의 첫 응답 11/12, 운영 09를 고친 뒤 같은 여섯 문항 6/6입니다. 별도 핵심 판단 시험은 바뀐 네 입력에서 강제 단답 1/4, 설명 후 선택 4/4였습니다. 실제 독자 참여는 0명입니다.
- [직전 검사](https://github.com/Munsik/engineering-notes/actions/runs/50600510481)에서 영어 검색 06의 핵심 문단이 화면 밖으로 밀렸습니다. 도표가 늦게 표시되는 조건을 재현하고 독자의 이동을 방해하지 않도록 수정했습니다. [수정 전후 기록](https://github.com/Munsik/engineering-notes/blob/863c355834ded144970d9345f2afeced176b1e84/labs/editorial-103/provenance/late-diagrams.jsonl)에서 두 회차 모두 실패가 12건 중 4건에서 0건으로 줄었습니다. 기존 검사에 클릭·직접 진입·다른 곳으로 이동한 경우의 검사를 추가했습니다.
- [최신 GitHub 검사](https://github.com/Munsik/engineering-notes/actions/runs/50601526464)에서 빌드·링크·SEO·번역·원본·독해 기록 및 화면 검사를 통과했습니다. 로컬에서 320px와 1,280px로 한영 103편의 핵심 판단 이동 412건, 두 글의 컬렉션 경유와 직접 진입 16건을 확인했습니다. 별도 `python3 -B labs/editorial-103/check_matrix.py --require-complete`는 미결 669건으로 실패합니다. Draft를 유지합니다.

## 1d31cc4 당시 검토

2026년 12월 20일 · [변경 내역](https://github.com/Munsik/engineering-notes/compare/b9c9e02...1d31cc4) · [운영 02 재심](https://github.com/Munsik/engineering-notes/blob/1d31cc44b6acdf203f6f8477cf037019569a93c4/planning/reviews/evidence-103/yellow-review.md) · [편별 판정](https://github.com/Munsik/engineering-notes/blob/1d31cc44b6acdf203f6f8477cf037019569a93c4/planning/reviews/evidence-103/matrix.tsv) · [GitHub 검사](https://github.com/Munsik/engineering-notes/actions/runs/50598302406)

**미결 698건에서 690건으로 감소했습니다.** 103편 중 43편에 미결이 없고 60편은 추가 검토가 필요합니다. 5,562건 중 근거 확인 3,714건, 비해당 1,158건입니다. 운영 02의 8건만 미결에서 근거 확인으로 바꿨습니다.

- [한국어](https://github.com/Munsik/engineering-notes/blob/1d31cc44b6acdf203f6f8477cf037019569a93c4/src/content/docs/operations/02-red-yellow.md)와 [영어](https://github.com/Munsik/engineering-notes/blob/1d31cc44b6acdf203f6f8477cf037019569a93c4/src/content/docs/en/operations/02-red-yellow.md)를 [공식 문서 21개와 저장소 자료 6개](https://github.com/Munsik/engineering-notes/blob/1d31cc44b6acdf203f6f8477cf037019569a93c4/planning/reviews/evidence-103/yellow-sources.tsv)에 대조했습니다. 기존 9.5.5 Hosted 실행 기록은 요약만 남아 현재 명령의 근거에서 제외했습니다.
- [9.6.0 Basic 새 실험](https://github.com/Munsik/engineering-notes/blob/1d31cc44b6acdf203f6f8477cf037019569a93c4/labs/operations/yellow-write/README.ko.md)에서 두 번 모두 같은 YELLOW 상태의 쓰기가 활성 사본을 모두 요구할 때는 503, 하나만 요구할 때는 201이었습니다. 성공한 쓰기는 전체 2개 중 성공 1개, 실패 0개였습니다. 기존 부분 검색은 문서 목록과 일치 건수, 실패한 샤드 수를 구분해 검산했습니다.
- [독해 대리 시험](https://github.com/Munsik/engineering-notes/blob/1d31cc44b6acdf203f6f8477cf037019569a93c4/planning/reviews/evidence-103/section-questions.tsv)에서 한영 6문항의 선택이 모두 예상과 일치했습니다. 실제 독자 시험은 진행하지 않았습니다.
- GitHub 검사에서 빌드, 링크, SEO, 번역, 원본 대조와 한영 화면별 탐색 412건이 통과했습니다. 별도 완료 검사 `python3 -B labs/editorial-103/check_matrix.py --require-complete`는 미결 690건으로 실패해 Draft를 유지합니다.

## b9c9e02 당시 검토

2026년 12월 20일 · [세 회차의 변경](https://github.com/Munsik/engineering-notes/compare/a84208a...b9c9e02) · [보안 탐지 재심](https://github.com/Munsik/engineering-notes/blob/b9c9e020c448d0d2f423688a79e3bca8bc087d23/planning/reviews/evidence-103/detection-review.md) · [전체 판정](https://github.com/Munsik/engineering-notes/blob/b9c9e020c448d0d2f423688a79e3bca8bc087d23/planning/reviews/evidence-103/matrix.tsv) · [근거와 판정 사유](https://github.com/Munsik/engineering-notes/blob/b9c9e020c448d0d2f423688a79e3bca8bc087d23/planning/reviews/evidence-103/decisions.tsv) · [GitHub 검사](https://github.com/Munsik/engineering-notes/actions/runs/50595656858)

**103편 중 42편에 미결이 없습니다. 61편에서 698건을 더 확인해야 합니다.** 총 5,562건 중 근거 확인 3,706건, 비해당 1,158건입니다. 세 회차에서 미결 770건 중 접근 제어 56건, 수집기 산정 10건, 보안 탐지 6건을 확인했습니다. 비해당으로 바꾼 항목은 없습니다.

- 보안 36편의 미결은 0건입니다. 마지막 남은 보안 탐지 01의 [공개 원전 36개와 저장소 자료 7개](https://github.com/Munsik/engineering-notes/blob/b9c9e020c448d0d2f423688a79e3bca8bc087d23/planning/reviews/evidence-103/detection-sources.tsv)를 열어 한영 본문의 주장과 대조했습니다. 같은 룰의 억제 시간 안에서 차단과 성공을 함께 묶는 경우를 설명하고 자체 구축 Platinum의 기존 고객 조건을 명시했습니다.
- [기존 예약 실행](https://github.com/Munsik/engineering-notes/blob/b9c9e020c448d0d2f423688a79e3bca8bc087d23/labs/replay/results/siem.json)의 네 룰은 심각도 low, 위험 점수 21이었습니다. 운영 설계 예시의 High와 구분했습니다. 15분 조회 범위와 전송 직전 15분 이내의 열람 조건은 다른 판단에 쓰입니다. 두 회차에서 즉시 조사 9건, 추가 확인 2건의 원본 ID는 모두 일치했습니다. [검산](https://github.com/Munsik/engineering-notes/blob/b9c9e020c448d0d2f423688a79e3bca8bc087d23/labs/editorial-103/provenance/verify.py)은 저장된 입력에서 두 대기열을 다시 계산하고 두 언어의 KQL도 확인합니다.
- 가상 사례 20건과 32개 조건 조합을 두 번 실행했습니다. 예약 룰은 기존 원본을 검산했고 새 예약 실행으로 집계하지 않았습니다. [모델 독해 시험](https://github.com/Munsik/engineering-notes/blob/b9c9e020c448d0d2f423688a79e3bca8bc087d23/planning/reviews/evidence-103/section-questions.tsv)에서 예약 실행 문단의 한영 8문항이 모두 예상과 일치했습니다. 실제 초독자의 이해율은 측정하지 않았습니다.
- [GitHub 검사](https://github.com/Munsik/engineering-notes/actions/runs/50595656858)에서 빌드, 링크, SEO, 번역, 실험 자료와 독해 기록 검사 및 한영 103편의 화면 너비별 탐색 검사 412건이 통과했습니다. 별도의 [완료 검사](https://github.com/Munsik/engineering-notes/blob/b9c9e020c448d0d2f423688a79e3bca8bc087d23/labs/editorial-103/check_matrix.py)에 `--require-complete`를 지정하면 미결 698건으로 실패합니다. Draft를 유지합니다.
