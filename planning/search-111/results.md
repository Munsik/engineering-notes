# 태그가 검색 결과에 미친 영향

2026-12-28에 [#129 병합 직후의 main](https://github.com/Munsik/engineering-notes/commit/5b33837acc60a80dc649358e177119326ee4fb02)과 비교했다. [검색어와 목표 글](queries.tsv), [평가 방법과 선택 기준](protocol.md)을 먼저 정했다. 언어별로 143개 페이지가 색인됐다.

## 선택한 변경

글 하단에 이미 표시하던 태그 이름을 가중치 2로 색인했다. 한국어 ‘RAG 검색 품질 평가’와 ‘접근 제어 DLS’의 목표 글이 상위 10개 밖에서 1위로 올라왔다. 태그와 제목을 함께 조정해도 12개 선정용 검색어에서 추가 이득이 없어 제목 설정은 유지했다. 따로 둔 8개 검증용 검색어에서 한국어 결과는 같았고 영어 ‘stop AI agent’는 4위로 올라왔다.

태그는 원래 검색에서 제외돼 있었다. 따라서 비교 결과에는 **태그를 색인에 넣은 효과와 가중치의 효과가 함께** 들어 있다. 2가 최적 가중치인지 따로 검증하지 않았다. 표본은 편집자가 고른 검색 의도 20개다. 실제 방문자의 검색 성공률을 추정할 수 없으며 한 검색어의 다른 유용한 글도 채점하지 않았다.

- [Pagefind의 기본 제외 요소](https://pagefind.app/docs/indexing/)에 `nav`가 있어 무시 속성만 지운 예비 실험에서는 색인에 변화가 없었다. 태그 영역은 `role="navigation"`과 언어별 이름을 유지하고 ‘전체 글’ 링크는 색인에서 뺐다. [가중치](https://pagefind.app/docs/weighting/)는 점수의 단순 배수가 아니다.
- 브라우저 API 기본값으로는 ‘이상 탐지 오탐’과 ‘offline upgrade’의 3위 결과가 실제 검색 창과 달랐다. 이 결과는 버리고 Starlight의 설정(`pageLength=0.1`, `termFrequency=0.1`, `termSaturation=2`, `termSimilarity=9`, `diacriticSimilarity=0.8`)으로 전부 다시 측정했다.
- 각 비교를 두 번 실행했다. 반복 간 결과가 같았고 최종 사이트 빌드의 40개 검색 결과 수와 상위 10개 URL 순서가 선택한 후보와 일치했다. 변경 전후 각각 한국어·영어 검색 창에서 Chrome 1360px, 터치 에뮬레이션 390px와 320px로 상위 3개 URL, 결과 없음 안내, 가로 넘침, 결과 링크 이동도 검사했다.

### 검색 미리보기의 날짜 구분

태그 후보를 선택한 뒤, 기존 한영 미리보기에서 작성자·발행일·업데이트일이 붙어 보이는 경우를 확인했다. 화면에서는 CSS 간격으로 분리되지만 검색용 텍스트에는 공백이 없어 글 머리의 요소 사이에 공백을 명시했다. 원자료의 `tags`는 이 표시 수정을 하기 전의 후보 색인이다. 최종 빌드의 색인 식별자는 달라지지만, 40개 검색어의 결과 수와 상위 10개 URL 순서는 같다. 이 표본 밖의 검색 결과까지 같다는 의미는 아니다.

## 검색어별 결과

[원자료](rankings.tsv)는 비교별 색인 식별자, 결과 수, 목표 순위와 상위 10개 URL을 담는다. `-`는 해당 순위에 결과가 없거나 목표 글이 상위 10개에 없다는 뜻이다. 아래 ‘없음’은 결과 0건, ‘미적중’은 결과는 있으나 목표 글이 상위 10개에 없는 경우다. 두 경우 모두 MRR@10에 0점으로 반영했다.

| 표본 | 설정 | 한국어 1위 | 상위 3 | MRR@10 | 영어 1위 | 상위 3 | MRR@10 |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| dev 12 | 기존 | 9 | 10 | 0.7917 | 5 | 7 | 0.4861 |
| dev 12 | 제목 10 | 9 | 10 | 0.7917 | 5 | 7 | 0.4861 |
| dev 12 | 태그 2 | 11 | 12 | 0.9583 | 8 | 10 | 0.7569 |
| dev 12 | 제목 10 + 태그 2 | 11 | 12 | 0.9583 | 8 | 10 | 0.7569 |
| dev 12 | 요약 3 | 9 | 10 | 0.7917 | 5 | 7 | 0.4861 |
| check 8 | 기존 | 7 | 7 | 0.8750 | 4 | 5 | 0.5625 |
| check 8 | 태그 2 | 7 | 7 | 0.8750 | 4 | 5 | 0.5938 |
| all 20 | 기존 | 16 | 17 | 0.8250 | 9 | 12 | 0.5167 |
| all 20 | 태그 2 | 18 | 19 | 0.9250 | 12 | 15 | 0.6917 |

| 구분 | 한국어 검색어 | 기존 → 적용 | 영어 검색어 | 기존 → 적용 |
| --- | --- | --- | --- | --- |
| dev | 폐쇄망 업그레이드 | 1 → 1 | offline upgrade | 미적중 → 미적중 |
| dev | frozen 검색 속도 | 1 → 1 | frozen search latency | 1 → 1 |
| dev | hybrid 검색 가중치 | 1 → 1 | hybrid search weights | 1 → 1 |
| dev | 한국어 검색 사용자 사전 | 1 → 1 | Korean search user dictionary | 1 → 1 |
| dev | RAG 검색 품질 평가 | 미적중 → 1 | RAG retrieval quality metrics | 미적중 → 1 |
| dev | 이상 탐지 오탐 | 1 → 1 | anomaly detection false positives | 2 → 2 |
| dev | 로그 수집 중복 | 1 → 1 | duplicate log ingestion | 1 → 1 |
| dev | 디스크 부족 읽기 전용 | 1 → 1 | disk full read only | 3 → 3 |
| dev | 접근 제어 DLS | 미적중 → 1 | access control DLS | 미적중 → 1 |
| dev | AI 에이전트 권한 위임 | 1 → 1 | AI agent delegation | 미적중 → 4 |
| dev | 서비스 계정 관리 | 1 → 1 | service account ownership | 1 → 1 |
| dev | 보안 로그 수집 검증 | 2 → 2 | security log verification | 미적중 → 1 |
| check | 동의어 재색인 | 1 → 1 | synonyms reindex | 1 → 1 |
| check | 로그 저장 용량 | 1 → 1 | log storage footprint | 1 → 1 |
| check | UDP 유실 | 1 → 1 | UDP packet loss | 1 → 1 |
| check | 장애 대응 순서 | 1 → 1 | incident response steps | 미적중 → 미적중 |
| check | 알림 중지 | 1 → 1 | silence alerts | 2 → 2 |
| check | 임시 관리자 권한 | 1 → 1 | temporary admin rights | 미적중 → 미적중 |
| check | 백업 복구 테스트 | 없음 → 없음 | backup restore test | 1 → 1 |
| check | AI 에이전트 중지 | 1 → 1 | stop AI agent | 미적중 → 4 |

‘백업 복구 테스트’는 여전히 결과가 없다. 영어 ‘offline upgrade’, ‘incident response steps’, ‘temporary admin rights’에서도 목표 글이 상위 10개 안에 들지 못했다. 검증용 검색어에 맞춰 동의어나 원고를 추가하지 않았다.

## 재현 방법

이 PR 기준으로 저장소 루트에서 실행한다. Node.js 25.8.1, 잠금 파일의 Pagefind 1.6.0, Chrome과 playwright-core 1.66.1을 사용했다. 색인 비교는 임시 폴더에서 실행하며 원본 빌드는 바꾸지 않는다.

```bash
git worktree add --detach ../notes-baseline 5b33837acc60a80dc649358e177119326ee4fb02
(cd ../notes-baseline && npm ci && npm run build)
npm ci && npm run build
out=$(mktemp -d)
npm install --prefix "$out" --no-save --ignore-scripts playwright-core@1.66.1
export NODE_PATH="$out/node_modules"
base=../notes-baseline/dist
for run in 1 2; do
  node scripts/measure-search.mjs dev "$base/pagefind" > "$out/dev-base-$run.json"
  for variant in title tags both summary; do
    node scripts/search-variant.mjs "$variant" dev "$base" > "$out/dev-$variant-$run.json"
  done
done
# 선정한 태그 후보만 별도 검증한다.
for run in 1 2; do
  node scripts/measure-search.mjs check "$base/pagefind" > "$out/check-base-$run.json"
  node scripts/search-variant.mjs tags check "$base" > "$out/check-tags-$run.json"
  node scripts/measure-search.mjs all > "$out/after-$run.json"
done
for file in "$out"/*-1.json; do cmp "$file" "${file%-1.json}-2.json" || exit 1; done
node scripts/measure-search.mjs all "$base/pagefind" > "$out/before.json"
```

각 JSON의 `rows`에서 언어와 집합을 골라 `rank`가 1인 건수와 1~3인 건수를 센다. MRR@10은 각 순위 역수의 평균이고 `null`은 0점이다. 이후 원고가 바뀌면 이 표의 절대 순위가 달라질 수 있다. 사이트의 순위 설정을 바꾸면 측정 스크립트와 검색 창도 다시 대조한다.

```bash
mkdir "$out/before" "$out/after"
ln -s "$PWD/$base" "$out/before/engineering-notes"
ln -s "$PWD/dist" "$out/after/engineering-notes"
for version in before after; do
  python3 -m http.server 4719 --bind 127.0.0.1 --directory "$out/$version" > "$out/$version.log" 2>&1 &
  pid=$!
  sleep 1
  results="$out/before.json"
  if [ "$version" = after ]; then results="$out/after-1.json"; fi
  node scripts/check-search-ui.cjs http://127.0.0.1:4719 "$results"
  kill "$pid"
  wait "$pid" || true
done
```
