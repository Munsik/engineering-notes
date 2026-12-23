# 누락 기록과 복원한 규칙 대조

[English](README.md)

기준은 cdaecbf다. [검산 계획](plan.ko.md)은 저장 원본의 일부를 읽은 뒤 정했다. Linux와 Python 3.12.16에서 독립된 사본 두 곳의 루트에서 각각 실행한다. 입력 생성 함수만 추출해 기존 응답에 대조한다. Elasticsearch를 새로 띄우지 않는다.

```sh
python3 -IB labs/editorial-103/scope-and-rules/reconcile.py . > result.json
(
  set -e
  cd labs/editorial-103
  for f in synonym-cache/trial.py keep-matches/check.py rule-check/check.py restore-and-scope/compare.py tier-and-synonym/check.py
  do
    echo "$f"
    python3 -B "$f"
  done
) > replay.txt
```

[1차](run1/result.json)와 [2차](run2/result.json)의 입력 해시 및 모든 출력과 다섯 개 검사의 [첫 기록](run1/replay.txt)과 [다음 기록](run2/replay.txt)은 각각 바이트 단위로 일치했다. 실행한 Python 버전도 결과에 들어간다.

두 저장 회차별로 세 조건과 작업 14개씩에서 492번 구간과 다른 23시간을 나눴다. 기록이 없으면 최댓값은 null이다. 별도 재생 16개 작업에서는 탐지기 번호를 확인한다. 동의어는 규칙 ID와 본문을 대조하고 다섯 상태의 필수 상품 ID를 구분한다. 새 합성 사례는 메모리에서 r10의 본문만 바꿨다가 되돌린 것이다. 통지 도착, 효과, 처리량, 복구 시간은 검증하지 않았다.
