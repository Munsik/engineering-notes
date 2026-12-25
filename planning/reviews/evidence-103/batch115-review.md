# 업그레이드 근거와 데이터 티어 단일 측정 범위

2026년 12월 26일 한국 시각 02:14:19 착수. 기준 ba1fdbe21e9fc9c85f6274684ca01436c3ba461c, PR base 8261b4abce6278db30227b168e53723195e7247f, main bc6c19e99787c8f165ff378e2734b13836afa63e. 서브에이전트 두 명이 한 쌍씩 원본·출처·기본값·문장·수치 대조와 초안 수정을 맡았고 조정자가 수정과 근거를 다시 확인했다. 실험·모델·커밋은 조정자만 실행했다. 한국어 143ec381e708e81fe0dca8c2254e879cd4d6d4a0, 영어 a2a4a0690cdd02aea1fb18961a7ec3b70129b5af. [주장별 출처](batch115-sources.tsv) · [기본값·제약 대조](batch115-defaults.tsv) · [문장 전수 대조](batch115-sentences.tsv) · [수치 재집계](batch115-records.tsv) · [독해 재시험](../../../labs/editorial-103/reader/retest115). 표의 줄 번호는 도식 수정 전 기준이며, 변경 08에서 도식 뒤 줄은 한 줄씩 당겨졌다.

## 변경 08 · 메이저 업그레이드

- 확인일을 지원 경로·snapshot 복원(12월 21일)과 알려진 문제(12월 26일)로 나눴다. 알려진 문제 페이지는 12월 21일 출처표의 해시와 달라 다시 받았고 다른 출처 30개는 해시가 같았다.
- saved object 변환과 `kibana` feature state 문장에 기존 [Upgrade Kibana](https://www.elastic.co/docs/deploy-manage/upgrade/deployment-or-cluster/kibana) 링크를 달았다. 구독표 PDF 5쪽의 CCR 행은 인쇄 머리글에 가려 표시를 읽을 수 없어 CCR 근거를 [현재 구독표](https://www.elastic.co/subscriptions)(Platinum·Enterprise)로 옮기고 PDF는 3쪽 근거로만 남겼다.
- cluster state 암호화 문제에 9.5.9·9.6.1 수정을 적었다. `cannot allocate replica shard…` 오류는 문서에서 같은 data tier 안의 예시라 노드 순서 위반과 문장을 나눴다. 출처 없던 "실제 사례가 있었다"는 문장을 알려진 문제 페이지의 9.5.5→9.5.6 `s3` 임시 해결책으로 바꿨다. 영어의 시간 문장은 각 컨테이너 시작부터 잰 값이라고 맞췄다.
- 도식은 APM 다음에 Fleet Server Agent를 두었지만 [plan-upgrade](https://www.elastic.co/docs/deploy-manage/upgrade/plan-upgrade)는 "Fleet Server and Elastic APM (if used)"를 한 단계로 적는다. 조정자가 두 노드를 한 노드로 합쳤다. Upgrade Assistant로 시스템 인덱스를 옮기라는 문장은 링크한 v8 POST 페이지의 "designed for indirect use by the Upgrade Assistant. We strongly recommend you use the Upgrade Assistant"로 확인했다.
- **C21·42·43·44·45 확인.** 외부 링크 51개가 모두 HTTP 200이고 KO·EN·기준 커밋의 링크 집합이 같다. 고정 객체 5개와 main 링크 8개가 있다. 업그레이드 경로·UA 배포별 상태·tech preview·Serverless·ECH/ECE/ECK 예외를 공식 문서와 대조했다.
- **C12·C13은 보류한다.** 8.19.10→9.6.0 업그레이드와 세 재생 실험은 고정 입력 두 회차이고 오프라인 재계산 두 번과 검사 스크립트 여섯 개 두 번이 바이트까지 같았다. 그러나 Hosted 9.5.5·9.6.0 점검은 요약과 콘솔 주석만 있는 단일 회차이고, 예비 실행의 45초 값과 그때 코드는 README에만 있다. 본문은 이 항목을 판단 근거로 쓰지 않지만 원본이 없어 새 실행으로 대체하지 않는다.
- V04 · 정의·의무(지원 경로, downgrade 불가), 구현 동작(실험 네 종), 효과 주장(없음)을 나눠 발행처·절·확인일·버전·배포·기능 단계·구독을 남겼다. V07 · 입력은 합성 주문과 고정 정규식이고 그림은 자체 작성 도식 하나뿐이며 고객·개인 자료가 없다. 구독표 PDF는 링크만 한다. V05는 major.py에 사전 계획이 없고 다른 세 실험의 계획 파일이 결과와 같은 커밋에 있어 보류한다.

## 데이터 05 · 티어와 보존

- 무링크였던 "min_age는 롤오버 시각부터" 문장에 [ILM 단계 문서](https://www.elastic.co/docs/manage-data/lifecycle/index-lifecycle-management/index-lifecycle)(1227번)를 연결했다. 한 번씩 실행한 기록 네 건(저장 크기·마운트 시간, ILM 전환, 로컬 `_tier`·ES|QL 필터, ECH shard 사용 불가 비교)에 한 번이라고 밝혔다.
- "같은 문서의 권고" 아래의 "재할당되는 동안"과 "중복 경보 가능성"은 문서에 없어 Set rule data sources의 문구(shard 누락 시 부분 실패, 업그레이드 중·후, 영향 구간 수동 재실행)로 바꿨다. 표의 출처 칸에 Searchable snapshots를 더했다. 조정자가 space 설정이 문서상 "On Elastic Stack"에만 해당함을 확인해 두 언어에 범위를 더했다.
- **C21·42·43·44 확인.** 외부 링크 32개가 모두 HTTP 200이고 고정 커밋 링크 네 개가 기준 커밋과 같다. 구독표에서 자체 관리형·ECH 모두 Enterprise임을, DLM frozen 전환이 Stack 9.5 이상 GA이고 Serverless 미지원임을 확인했다. 검산 스크립트 다섯 개와 재계산을 두 번씩 돌려 바이트까지 같고 지연 표 72개 값이 맞았다.
- **C12·C13은 보류한다.** 위 네 건이 한 번씩 측정이다. main의 lab README에는 철회된 "두 환경이 비슷했습니다" 문장이 남아 있어 병합 전까지 독자가 볼 수 있다.
- **C26 확인.** 한영 요점의 결정(첫 실행이 기한을 넘기거나 필수 장부가 빠지면 frozen 이전 보류), 사례(첫 조회 1,832ms·1,789ms, 반복 중앙값 64.5ms·53ms), 첫 기록(캐시가 빈 상태의 룰 실행 이력 완료 시각, 감사 목록과 조회 장부 대조), 전환 조건(장부 복구, 늦으면 현재 티어 유지, 기한 안 완료 기록이 있어야 재검토)이 같다. 기대 N인 전이 질문에 31b 단답과 31b 설명형이 한영 N으로 두 회차 같았다. gemma4:latest 자유 단답은 한영 N, 제한 응답은 한국어 Y·영어 N으로 다르다.
- V04 · 정의·구현·관측을 나누고 구독·배포·기능 단계를 출처와 함께 남겼다. V07 · 그림이 없고 입력이 합성 데이터이며 고객 자료가 없다. V09 · C26과 같은 근거이고 320·1280px 한영 일반 진입, 요점 직행, 언어 전환, 표를 확인했다. 모델 대리 독해이며 실제 독자는 미확인이다. V05는 단일 측정을 보강할 사전 계획이 없어 보류한다. 영어 216행의 1인칭 단수와 Deepfreeze의 Elastic 기술지원 여부는 이 회차 기준 밖이라 남긴다.

## 독해

[retest115](../../../labs/editorial-103/reader/retest115) 개정 전후 각 두 회차, 네 형식과 31b 단답 진단. 개정 전 측정은 서브에이전트 수정과 분리된 깨끗한 worktree에서 했다. 요점을 바꾸지 않아 개정 전후 출력이 바이트 단위로 같았다.
