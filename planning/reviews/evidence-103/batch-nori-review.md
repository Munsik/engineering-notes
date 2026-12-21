# 검색 04 · 사전 변경 전후에 어느 문서가 빠졌을까

2026-12-21 · 012bf2b · [한국어](../../../src/content/docs/search/04-korean-analysis.md) · [영어](../../../src/content/docs/en/search/04-korean-analysis.md)

- V02 search/04-korean-analysis.md 검색 운영자는 어느 복합명사에서 토큰이 갈리는지, 필터가 접두사를 없애는지, 기존 문서를 다시 색인할지 묻는다. 개정 전에 범위를 정했다. [03](../../../src/content/docs/search/03-esql.md)의 필드 비교를 거쳐 이 글에서는 색인과 검색에 쓴 단어가 달라지는 경우를 살핀다. 동의어 배포와 처리량 추정은 제외했다.
- V03 search/04-korean-analysis.md [기획](../../collections/06-search.md), [독자의 질문](../reader-decisions-103.md), [한국어 목차](../../../src/content/docs/search/index.md)와 [영어 목차](../../../src/content/docs/en/search/index.md)에서 04와 05의 역할을 확인했다. 같은 대상을 계속 찾는지 질문하고 대표 질의, 기대 문서, 누락, 비용과 철회 조건을 기록한다. 토큰은 같고 이름만 다르면 [05](../../../src/content/docs/search/05-synonyms.md)에서 동의어를 점검한다.
- V06 search/04-korean-analysis.md 바뀐 사전으로도 기존 문서 한 건을 찾아야 한다. 실험 D에서 문서 수가 같아도 구문 검색은 1건에서 0건이 됐다. 한 건을 갱신하자 1건으로 돌아왔다. 동시 쓰기를 대조하지 못하면 별칭 전환을 미룬다. 두 색인을 유지하는 동안 공간과 재색인 비용이 들며 쓰기 누락은 검색 회귀로 이어질 수 있다.
- V10 search/04-korean-analysis.md 운영 책임자가 무중단과 두 배 공간을 보장할 수 있는지, 시니어가 작업 종료만 보고 전체 복구를 인정할 수 있는지 따졌다. 동시 변경 대조를 빼면 누락이 없다는 보장이 없다. 충돌을 무시하고 계속하면 작업이 끝나도 빠진 문서가 있을 수 있다. 단정적 수치를 지우고 별칭 연결 대상과 충돌·실패, 기대 ID 확인을 추가했다. 실서비스 전환과 정확도 향상은 미확인이다.

## 원본과 범위

[실험 코드](../../../labs/search/korean-analysis/run.py)의 exp_d에서 분석 입력은 오픈서치에서, 구문 검색은 오픈서치다. [D 원본](../../../labs/search/korean-analysis/results/exp_d.json)에 따라 조사까지 복원하고 갱신 뒤 토큰은 미측정으로 남겼다. [Console](../../../labs/search/console/04-korean-analysis.console)의 누리폰은 따로 구분했다. [G](../../../labs/search/korean-analysis/results/exp_g.json)의 폰 14,304건과 0건은 모드 차이다. [첫 회](../../../labs/replay/results/nori1.json)와 [두 번째](../../../labs/replay/results/nori2.json)의 A·B·H, C의 match와 match_phrase가 일치했다. title 역색인의 둘째 회차와 첫 회차 차이는 discard −321, mixed −411, none +499바이트다. 과거 9.6.0 저장본을 다시 계산했다.

## 공식 문서와 수정 이유

[Standard analyzer](https://www.elastic.co/docs/reference/text-analysis/analysis-standard-analyzer) 첫 단락은 유니코드 단어 경계를 쓴다. 공백만으로 분리한다는 문장과 기록에 없는 검색 건수를 삭제했다. [Nori 설치](https://www.elastic.co/docs/reference/elasticsearch/plugins/analysis-nori)의 Installation과 [토크나이저](https://www.elastic.co/docs/reference/elasticsearch/plugins/analysis-nori-tokenizer)의 decompound_mode, [품사 필터](https://www.elastic.co/docs/reference/elasticsearch/plugins/analysis-nori-speech)의 XPN 예시를 대조했다. [Hosted 업로드](https://www.elastic.co/docs/deploy-manage/plugins-and-custom-configuration-files/elastic-cloud/upload-custom-plugins-bundles) 파일 한도는 Platinum과 Enterprise 8 GB, 나머지 20 MB다. 이 한도로 플러그인 자체의 구독 조건을 판정할 수 없다.

[별칭](https://www.elastic.co/docs/manage-data/data-store/aliases)의 must_exist, [갱신 API](https://www.elastic.co/docs/api/elasticsearch/operation/operation-update-by-query)의 conflicts, [재색인](https://www.elastic.co/docs/api/elasticsearch/operation/operation-reindex)의 대상 설정을 대조했다. 예시의 remove에 must_exist를 더했다. 해당 변경 요청의 실제 실행은 별도 검증 대상이다. 배포별 기능 상태, 과거 Console 개별 응답과 전체 인용 검토는 남았다.

## 통합 재심 · 2026-12-21

[출처와 해시](batch-nori-sources.tsv) · [독립 시험](../../../labs/editorial-103/field-visibility/README.ko.md) [8a613d0](https://github.com/Munsik/engineering-notes/commit/8a613d0c803ce6225110dd9a980a1715031deb5e) · 한국어 [216afbd](https://github.com/Munsik/engineering-notes/commit/216afbde3bc37351d1432b83e1af8e04d63a650b) · 영어 [b604419](https://github.com/Munsik/engineering-notes/commit/b6044199cee8361969132139edaaa336d88b739c) · 재심 [ec3af3e](https://github.com/Munsik/engineering-notes/commit/ec3af3eb98f9574c0689f41ef5b6bbb62841d64a) / [2d7a4e5](https://github.com/Munsik/engineering-notes/commit/2d7a4e5921e953306294a4eb4bd0d288f72e7940)

새 합성 제목 세 개 중 standard 검색 결과는 a·c, nori는 a·b·c였다. 두 회차 ID와 토큰 차이는 없었다. 쉼표와 조사가 다른 결과를 낸 점을 본문과 양쪽 색인 FAQ에 반영했다. 사전 변경 전후 시험과 섞지 않았다. 세 건으로 일반적인 검색 정확도를 추정하지 않는다.

[Hosted 확장](https://www.elastic.co/docs/deploy-manage/plugins-and-custom-configuration-files/elastic-cloud/add-plugins-extensions)에서 버전별 제공 목록을 먼저 보도록 했다. 직접 올리는 플러그인은 Gold·Platinum·Enterprise, 사전 번들은 Standard 포함 전체다. [구독표](https://www.elastic.co/subscriptions/cloud)의 Custom plugins 행도 확인했다. 자체 관리형 Basic 9.6.0에서 두 번 사용한 플러그인 버전은 각 기록의 세 번째 응답에 있다. 모든 Hosted 버전에서 미리 설치된다고 가정하지 않는다.

첫 자유 응답은 영어에서 질의 조건 확인부터 권했다. 누락 ID와 과거 토큰을 먼저 비교하도록 문장을 고쳤다. 재심에서 한영 자유 응답은 이 절차를 따랐다. 영어 단답은 N, 설명은 Y여서 C26을 다시 열었다.

[첫 응답](batch-nori-first.jsonl), [재심 자유 응답](../../../labs/editorial-103/reader/after.jsonl), [단답](../../../labs/editorial-103/reader/transfer/responses.jsonl), [설명](../../../labs/editorial-103/reader/transfer/explain.jsonl)은 모델 대리 시험이다. [별도 발췌](section-questions.tsv)의 [결과](batch-nori-reader.jsonl)는 6문항의 기호가 일치했다. 해시가 같은 문항은 재사용했다. 수집 02 영문에서 비율 옆에 한글과 동일하게 분자와 분모를 명시한 뒤 [d338bf4](https://github.com/Munsik/engineering-notes/commit/d338bf4fb7f09910507eff2360689010088aac01) 변경된 영어 세 문항만 다시 실행했다. 실제 초독자 시험은 미확인이다.

첫 빌드에서 수집 02 한국어 320px의 결과 링크 검사에 실패했다. 두 편 네 원고를 확인해 결과 링크를 추가했다. 이어서 한영 숫자 대조에서 영문의 270/300 표기가 빠진 것을 발견해 고쳤다. 재빌드 후 320px와 1280px에서 한영 진입, 표 마지막 열, 두 판단 링크와 언어 전환을 확인했다. 자체 대화형 실습은 없다. Console 예시와 외부 인용의 전수 확인, 공개 시점의 권리와 실사이트는 미확인이다. V02·03·06·10의 개정 근거만 확인하고 최종 승인은 보류한다.
