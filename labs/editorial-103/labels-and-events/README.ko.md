# 입력 건수와 정답 기준 검산

[English](README.md) · [계획](plan.ko.md) · [1회차](run1.json) · [2회차](run2.json)

기준 3df1c51b41d0d59a5f91da48c311d9e0e07dd0e0에 이 폴더를 더한 저장소 루트에서 실행한다. macOS arm64, Python 3.15.0, Node.js 25.8.1을 썼다. assert를 켜 둔다. 입력은 임시 폴더에 만들고 생성한 Console 명령은 전송하지 않는다.

```sh
for i in 1 2; do
  python3 -B labs/editorial-103/labels-and-events/check.py > "check-$i.json" || exit 1
done
cmp check-1.json check-2.json
```

두 결과의 JSON은 코드와 입력 해시까지 같았다. 시각을 고정한 합성 생성기는 642건을 만들었다. 9.6.0 Hosted 보관 요약은 643건이다. 당시 개별 문서가 없어 차이가 난 원인은 알 수 없다.

기존 로컬 시험에서 fire 동작과 이벤트를 룰·그룹·밀리초로 연결하고 경보 ID와 상태까지 수신 내역과 대조했다. 수신 12건에 대해 그룹과 상태의 조합은 8개, 룰을 더하면 이 표본에서는 12개였다. 수신을 한 건씩 번갈아 가리면 매번 한 건이 미확인이었다. 담당자의 대응은 알 수 없다.

저장된 s23의 RRF 순위에서 두 정답은 3·4위다. k=3에 기준 2를 적용하면 이진 평점에서 양성이 없어 실패한다. 기준 1에서 Recall은 0.5, nDCG는 0.306574였다. 기존 순위에 채점기를 두 번 실행했다. 새 검색, 경보, 통지, 모델 답변 생성은 하지 않았다.
