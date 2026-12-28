---
title: "Elasticsearch Nori 한국어 분석기와 사용자 사전 설정"
description: "복합명사와 접두사가 실제로 어떤 토큰이 되는지 _analyze로 확인합니다. 색인할 때 쓰는 사전을 바꿨다면 기존 문서의 토큰을 바꾸기 위해 재색인이 필요합니다."
related:
  - search/05-synonyms
  - search/02-query-dsl
  - change/04-data-definitions
sidebar:
  label: 04. 한국어 분석기
  order: 4
tags: [korean, search]
measuredVersions: ["9.5.5", "9.5.7", "9.6.0"]
lastReviewed: '2026-12-28'
---

상품명은 그대로 두고 검색어를 나누는 방식만 바꿨습니다. ‘폰’으로 찾은 상품 수는 같은데 ‘휴대폰케이스’ 구문 검색은 한 건도 나오지 않습니다. 한국어 분석기 Nori가 상품명과 검색어를 각각 어떤 단어로 나누고 어디에 배치했는지 확인하세요. 상품명까지 다시 색인한다면 검색 별칭을 옮기기 전에 새 index에서 구문별로 기대한 상품이 나오는지 대조하세요.

:::note[기준]
- 기본 실험은 Elasticsearch 9.5.x와 analysis-nori 기준입니다. 2026년 12월 25일에 분석기와 사전 배포 조건을 다시 확인했습니다. 자체 관리형에서는 Elasticsearch 버전에 맞는 [플러그인](https://www.elastic.co/docs/reference/elasticsearch/plugins/analysis-nori)을 모든 노드에 설치하고 각 노드를 재시작합니다.
- [기존 실험](https://github.com/Munsik/engineering-notes/tree/c72b7f9803163bc287b6af320b95e1d55fcae6bf/labs/search/korean-analysis) A–G는 로컬 Elasticsearch 9.5.7 단일 노드(vCPU 1개, JVM heap 1GB, 보안 끔, Basic)에서, H는 Elastic Cloud Hosted(ECH) 9.5.5에서 각각 한 번 실행했습니다. 상품 카탈로그는 가상의 브랜드로 만든 합성 상품 10만 건입니다.
- [Dev Tools 예시](https://github.com/Munsik/engineering-notes/tree/c72b7f9803163bc287b6af320b95e1d55fcae6bf/labs/search/console)의 `04-korean-analysis.console`에는 실습용 index를 만들고 삭제하는 요청도 있습니다. 격리된 환경에서 이름을 확인하고 `lab-catalog-v2`를 만든 뒤 멈추세요. 전환 전 [적용 절차](#적용-절차)를 따르세요.
- 형태소 분석 결과는 Nori가 쓰는 mecab-ko-dic 사전에 따라 정해집니다. 아래 token은 이 버전의 결과이고, 버전이 바뀌면 일부 단어의 분석이 달라질 수 있습니다.
- 로컬 9.6.0에서 두 번 반복한 범위는 A·B·C·H입니다. D–G의 결과는 9.5.7의 관찰로만 읽으세요. 전환 여부는 새 index의 구문별 ID를 대조한 9.6.0 Basic 실험과 별칭 대상을 확인한 9.6.0 Trial 실험으로 판단합니다.
:::

[핵심 판단](#key-takeaway)

## analyzer의 구조

analyzer는 세 단계로 텍스트를 token으로 바꿉니다([Anatomy of an analyzer](https://www.elastic.co/docs/manage-data/data-store/text-analysis/anatomy-of-an-analyzer)).

```mermaid
flowchart LR
  A["원문"] --> B["char filter<br/>(문자 치환, HTML 제거)"]
  B --> C["tokenizer<br/>(nori_tokenizer)"]
  C --> D["token filter<br/>(품사 필터, 한자 변환, 소문자, synonym)"]
  D --> E["token<br/>(inverted index에 저장하거나 검색에 사용)"]
```

- 같은 analyzer가 색인할 때(문서)와 검색할 때(검색어) 모두 쓰입니다. 검색 쪽만 다르게 하려면 `search_analyzer`를 따로 지정합니다([Index and search analysis](https://www.elastic.co/docs/manage-data/data-store/text-analysis/index-search-analysis)).
- 기본 [`match`](https://www.elastic.co/docs/reference/query-languages/query-dsl/query-dsl-match-query)에서는 검색어에서 나온 토큰 중 하나만 일치해도 문서가 검색될 수 있습니다. `match_phrase`에서는 토큰의 위치도 확인하세요.
- `keyword` 필드에는 analyzer 대신 `normalizer`(소문자 변환 등)를 씁니다.
- 결과는 `_analyze` API로 확인합니다. `"explain": true`와 `"attributes": ["posType", "leftPOS", "morphemes"]`를 주면 Nori가 붙인 품사까지 볼 수 있습니다([nori_tokenizer](https://www.elastic.co/docs/reference/elasticsearch/plugins/analysis-nori-tokenizer)).

[자체 관리형 9.6.0 Trial에서](https://github.com/Munsik/engineering-notes/tree/5e814413bea8e9a95dfbc5060e506b846d96b1c6/labs/editorial-103/page-and-position) 기본 Nori로 ‘도시 교통’과 ‘도시 버스 교통’을 색인했습니다. ‘도시’는 두 문서 모두 위치 0에, ‘교통’은 각각 1과 2에 있었습니다. ‘도시 교통’을 [구문 검색](https://www.elastic.co/docs/reference/query-languages/query-dsl/query-dsl-match-query-phrase)할 때 허용할 위치 차이인 `slop`을 0에서 1로 늘리자 두 번째 문서도 나왔습니다. 0으로 되돌리니 첫 문서만 남았습니다. 새 노드에서도 같았습니다. 두 단어가 붙어 있어야 하는 검색이라면 중간에 다른 단어가 낀 문서도 시험하세요.

```console
GET _analyze
{
  "tokenizer": "nori_tokenizer",
  "text": "로봇청소기와 공기청정기를 같이 샀어요",
  "attributes": ["posType", "leftPOS"],
  "explain": true
}
```

위 요청을 실행하면 `detail.tokenizer.tokens`에서 각 단어의 `leftPOS`(품사)와 `posType`(형태소 유형)을 확인할 수 있습니다. [실험 A](https://github.com/Munsik/engineering-notes/blob/c72b7f9803163bc287b6af320b95e1d55fcae6bf/labs/search/korean-analysis/results/exp_a.json)에는 같은 문장의 토큰 목록이 남아 있습니다. `discard`로 나누기만 하면 ‘와’와 ‘를’이 남고, 기본 `nori`로 분석하면 둘 다 빠집니다. 이 기록에는 토큰별 품사 정보가 없습니다.

## 같은 문장을 다섯 가지로 나눠 보기

`nori` analyzer는 `nori_tokenizer`, 품사 필터(`nori_part_of_speech`), 한자 변환(`nori_readingform`), 소문자 변환을 묶은 analyzer입니다([nori analyzer](https://www.elastic.co/docs/reference/elasticsearch/plugins/analysis-nori-analyzer)). 아래 표의 `nori_tokenizer` 세 열은 tokenizer만 쓴 결과라 조사와 어미가 남아 있습니다.

| 문장 | standard | `nori` analyzer | tokenizer `discard`(기본) | tokenizer `mixed` | tokenizer `none` |
| --- | --- | --- | --- | --- | --- |
| 엘라스틱서치를 도입한 은행 | 엘라스틱서치를, 도입한, 은행 | 엘라스틱, 서치, 도입, 은행 | 엘라스틱, 서치, 를, 도입, 하, ᆫ, 은행 | 엘라스틱, 서치, 를, 도입, 한, 하, ᆫ, 은행 | 엘라스틱, 서치, 를, 도입, 한, 은행 |
| 삼성전자 갤럭시 휴대폰케이스 | 삼성전자, 갤럭시, 휴대폰케이스 | 삼성, 전자, 갤럭시, 휴대, 폰, 케이스 | 삼성, 전자, 갤럭시, 휴대, 폰, 케이스 | 삼성전자, 삼성, 전자, 갤럭시, 휴대폰, 휴대, 폰, 케이스 | 삼성전자, 갤럭시, 휴대폰, 케이스 |
| 로봇청소기와 공기청정기를 같이 샀어요 | 로봇청소기와, 공기청정기를, 같이, 샀어요 | 로봇, 청소, 기, 공기, 청정기, 사 | 로봇, 청소, 기, 와, 공기, 청정기, 를, 같이, 사, 았, 어요 | 로봇, 청소기, 청소, 기, 와, 공기, 청정기, 를, 같이, 샀어요, 사, 았, 어요 | 로봇, 청소기, 와, 공기, 청정기, 를, 같이, 샀어요 |
| 가곡역 근처 맛집 | 가곡역, 근처, 맛집 | 가곡, 역, 근처, 맛, 집 | 가곡, 역, 근처, 맛, 집 | 가곡역, 가곡, 역, 근처, 맛집, 맛, 집 | 가곡역, 근처, 맛집 |

- [standard](https://www.elastic.co/docs/reference/text-analysis/analysis-standard-analyzer)는 유니코드 단어 경계를 따릅니다. 이 예에서 ‘엘라스틱서치를’ 전체가 한 토큰입니다. 조사까지 붙어 있어 ‘엘라스틱서치’와 일치하지 않습니다.
- `discard`는 사전에 복합명사로 등록된 단어(삼성전자, 휴대폰, 가곡역)를 나누고 원형을 버립니다. `none`은 나누지 않고, `mixed`는 원형과 나눈 것을 모두 냅니다.
- 품사 필터 없이 tokenizer만 쓰면 "를", "와", "았" 같은 조사와 어미가 token으로 남습니다. 품사 필터를 적용하기 전에 접두사가 뜻을 바꾸는 예를 확인하세요.

공개 가능한 합성 문장으로 세 모드를 비교하세요. 아래 요청은 index를 만들지 않고 `_analyze`로 토큰을 확인합니다.

```console
POST _analyze
{ "analyzer": "nori", "text": "엘라스틱서치를 도입한 은행" }

POST _analyze
{ "tokenizer": { "type": "nori_tokenizer", "decompound_mode": "discard" }, "text": "삼성전자 갤럭시 휴대폰케이스" }

POST _analyze
{ "tokenizer": { "type": "nori_tokenizer", "decompound_mode": "mixed" }, "text": "삼성전자 갤럭시 휴대폰케이스" }

POST _analyze
{ "tokenizer": { "type": "nori_tokenizer", "decompound_mode": "none" }, "text": "삼성전자 갤럭시 휴대폰케이스" }
```

[로컬 9.6.0 Basic에서 두 번](https://github.com/Munsik/engineering-notes/tree/8a613d0c803ce6225110dd9a980a1715031deb5e/labs/editorial-103/field-visibility) 제목 세 개를 색인하고 `도시`로 `match` 검색을 했습니다. `standard`는 ‘도시’와 ‘도시,교통’을 찾았지만 ‘도시를’은 찾지 못했습니다. 쉼표에서는 단어가 나뉘고 조사는 붙어 있었기 때문입니다. `nori`는 ‘도시를’에서도 ‘도시’를 남겨 세 건을 모두 찾았습니다. 실제 서비스에서도 조사를 떼야 하는지는 찾으려는 문서 ID를 먼저 정하고 비교하세요.

새 문서만 검색된다면 [핵심 판단](#key-takeaway)에서 재색인이 필요한 조건을 확인하세요.

## decompound_mode가 검색을 바꾸는 방식

[실험 C](https://github.com/Munsik/engineering-notes/blob/c72b7f9803163bc287b6af320b95e1d55fcae6bf/labs/search/korean-analysis/results/exp_c.json)에서는 합성 상품 10만 건을 Nori 세 모드와 standard로 색인했습니다. 표의 기대 건수는 카테고리로 정했습니다. ‘폰’을 찾는 사람에게 스마트폰 7,173건과 휴대폰케이스 7,131건을 보여 주기로 했습니다. 이름에 ‘폰’이 들어간 카테고리를 전부 세면 무선이어폰 7,204건까지 들어옵니다. 검색 건수가 정답 수와 같아도 같은 상품이 나왔는지는 별도로 확인해야 합니다.

‘폰’ 행은 [실험 G](https://github.com/Munsik/engineering-notes/blob/c72b7f9803163bc287b6af320b95e1d55fcae6bf/labs/search/korean-analysis/results/exp_g.json)에서 색인과 검색에 같은 모드를 쓴 세 조건입니다. 이 검색어의 standard 결과는 기록에 없습니다.

| 검색어 | 기대 건수 | standard | `discard` | `mixed` | `none` |
| --- | --- | --- | --- | --- | --- |
| 이어폰 | 7,204 | 0 | 7,204 | 7,204 | 7,204 |
| 무선 이어폰 | 7,204 | 0 | 7,204 | 7,204 | 7,204 |
| 청소기 | 7,015 | 0 | 7,015 | 7,015 | 7,015 |
| 휴대폰(`match`) | 7,131 | 0 | **14,304** | 7,131 | 7,131 |
| 휴대폰(`match_phrase`) | 7,131 | 0 | 7,131 | 7,131 | 7,131 |
| 폰 | 14,304 | 기록 없음 | 14,304 | 14,304 | **0** |

| index 크기(inverted index) | standard | `discard` | `mixed` | `none` |
| --- | --- | --- | --- | --- |
| `title` | 0.50MB | 0.96MB | 1.08MB | 0.82MB |
| `description` | 1.64MB | 2.12MB | 2.64MB | 1.80MB |

- `discard`는 ‘휴대폰’을 `휴대`와 `폰`으로 나눕니다. 기본 OR 조건에서는 ‘스마트폰’도 `폰`으로 일치할 수 있습니다. 10만 건 중 `match`는 14,304건, `match_phrase`는 7,131건이었습니다. [실험 H](https://github.com/Munsik/engineering-notes/blob/c72b7f9803163bc287b6af320b95e1d55fcae6bf/labs/search/korean-analysis/results/exp_h.json)에서는 휴대폰케이스와 스마트폰을 50건씩 넣었습니다. ECH 9.5.5에서 기본 `match`는 100건이었고, 두 토큰을 모두 요구하는 `operator: "and"`와 `minimum_should_match: "100%"`, 구문 검색은 각각 50건이었습니다.
- `none`에서 ‘휴대폰’은 7,131건이 나왔지만 ‘폰’으로 줄이면 0건이었습니다.
- `mixed`에서는 두 건수가 모두 예상과 같았습니다. 다만 `description` 역색인은 2,635,837바이트로 `discard`의 2,118,536바이트보다 약 24% 컸습니다(1 MB = 1,000,000바이트). 검색 분석기에 `mixed`를 쓰고 `lenient: true`로 두면 복합어가 든 동의어 규칙이 빠질 수 있습니다. [05편의 실험](../05-synonyms/#nori와-같이-쓸-때-rule이-빠지는-조건)에서 확인할 수 있습니다.

### 색인과 검색의 mode를 다르게 두면

[실험 G](https://github.com/Munsik/engineering-notes/blob/c72b7f9803163bc287b6af320b95e1d55fcae6bf/labs/search/korean-analysis/results/exp_g.json)에서 색인 분석기는 `mixed`로 고정하고 검색 분석기를 `discard`와 `none`으로 바꿨습니다. 아래는 9.5.7 한 회차의 건수입니다. 어떤 상품 ID가 빠졌는지는 기록에 없습니다.

| 검색어 | 색인 `mixed` / 검색 `discard` | 색인 `mixed` / 검색 `none` |
| --- | --- | --- |
| 휴대폰(`match`) | 14,304 | 7,131 |
| 폰 | 14,304 | 14,304 |
| 휴대폰케이스(`match_phrase`) | 7,131 | **0** |

색인은 `mixed`로 두고 검색을 `discard`에서 `none`으로 바꿨습니다. ‘폰’은 여전히 14,304건인데 ‘휴대폰케이스’ 구문 검색은 7,131건에서 0건으로 줄었습니다. 토크나이저가 복합어 원형을 여러 위치에 걸친 토큰으로 내더라도 [색인할 때는 positionLength를 무시합니다](https://www.elastic.co/docs/manage-data/data-store/text-analysis/token-graphs). 두 분석기에서 ‘휴대폰’과 ‘케이스’의 위치가 어떻게 다른지 확인하세요. 양쪽을 모두 `mixed`로 두면 같은 구문이 7,131건 나왔습니다. 검색 분석기를 바꾸기 전에 부분어와 구문을 함께 시험하는 이유입니다.

[ECH 9.6.0에서 토큰을 다시 확인했습니다](https://github.com/Munsik/engineering-notes/tree/13c63002f80f364fa4bc7b86290696b5eff3948b/labs/editorial-103/nori). 상품군 14개와 검색어 2개를 두 번 분석했습니다. 분석기 순서를 뒤집어도 네 가지 토큰 배열은 같았습니다. ‘휴대폰케이스’를 따로 분석하자 ‘케이스’가 `mixed`에서는 위치 2, `none`에서는 위치 1에 나왔습니다. standard는 ‘스마트폰’과 ‘휴대폰케이스’를 각각 한 토큰으로 남겼습니다. 여기서는 토큰만 확인했으므로 9.5.7에서 standard로 ‘폰’을 검색한 건수는 여전히 미확인입니다.

## 품사 필터와 기본 stoptags

`nori_part_of_speech`는 지정한 품사의 token을 지웁니다. 기본값에 접두사(`XPN`)가 들어 있어서 "비급여"가 "급여"로 분석된다고 공식 문서가 경고합니다([nori_part_of_speech](https://www.elastic.co/docs/reference/elasticsearch/plugins/analysis-nori-speech)).

같은 문제가 뜻을 반대로 바꾸는 경우도 있습니다.

| 문장 | `nori` 기본 | 사용자 사전에 단어 추가 | stoptags에서 `XPN` 제외 |
| --- | --- | --- | --- |
| 비급여 항목 안내 | 급여, 항목, 안내 | 비급여, 항목, 안내 | 비, 급여, 항목, 안내 |
| 비정상 종료와 재시작 | 정상, 종료, 시작 | 비정상, 종료, 시작 | 비, 정상, 종료, 재, 시작 |

[실험 B](https://github.com/Munsik/engineering-notes/blob/c72b7f9803163bc287b6af320b95e1d55fcae6bf/labs/search/korean-analysis/results/exp_b.json)에서 ‘비정상 종료와 재시작’은 기본 `nori`를 거치면 ‘정상’, ‘종료’, ‘시작’만 남았습니다. [실험 H](https://github.com/Munsik/engineering-notes/blob/c72b7f9803163bc287b6af320b95e1d55fcae6bf/labs/search/korean-analysis/results/exp_h.json)에서는 사전에 ‘비정상’을 넣어 그 단어는 살렸지만 ‘재시작’의 ‘재’는 여전히 빠졌습니다. 두 단어를 모두 구분해야 한다면 ‘재시작’도 별도 검색어로 시험하세요.

‘정상 종료’를 찾을 때 ‘비정상 종료’까지 나오면 두 설정을 구분하세요.

- 위 예에서 `user_dictionary_rules`에 ‘비정상’을 한 단어로 등록하자 ‘비정상’이 한 토큰으로 남았습니다.
- `stoptags`에서 접두사를 뜻하는 품사 태그 `XPN`을 빼면 ‘비’가 남아도 그 뒤에 ‘정상’과 ‘종료’가 이어집니다. 접두사를 보존해도 ‘정상 종료’ 구문은 여전히 일치할 수 있습니다.

상태명이 정확히 ‘정상’인 항목만 골라야 한다면 원문 전체를 비교하세요. [상태명 두 개를 색인한 시험](https://github.com/Munsik/engineering-notes/tree/d673d29a720619e2f18c82f976c717a6f15f03cb/labs/editorial-103/identity-check)에서 기본 Nori는 ‘정상’과 ‘비정상’을 모두 ‘정상’으로 분석했습니다. ‘정상’을 `match`로 찾으면 두 문서가, 같은 값으로 `keyword` 하위 필드에 `term`을 쓰면 ‘정상’ 한 건만 나왔습니다. 자체 구축 Elasticsearch 9.6.0 Basic에서 두 번 모두 같았습니다. 긴 문장에서 ‘정상’을 찾는 작업에는 전체 값 비교가 맞지 않습니다.

### 공식 문서의 기본 목록을 복사하면 안 된다

`stoptags`를 바꾸려면 기본 목록을 복사해 일부만 빼게 됩니다. 그런데 공식 문서에 적힌 기본 목록(`IC`, `MAG`, `MAJ`, `MM`, `SP`, `SSC`, `SSO`, `SC`, `SE`, `XPN`, `XSA`, `XSN`, `XSV`, `UNA`, `NA`, `VSV`)에는 어미(`EP`, `EF`, `EC`, `ETN`, `ETM`)와 조사(`JKS`, `JKC`, `JKG`, `JKO`, `JKB`, `JKV`, `JKQ`, `JX`, `JC`)가 빠져 있습니다.
[실험 B의 설정](https://github.com/Munsik/engineering-notes/blob/c72b7f9803163bc287b6af320b95e1d55fcae6bf/labs/search/korean-analysis/run.py#L53-L73)은 Lucene의 `KoreanPartOfSpeechStopFilter.DEFAULT_STOP_TAGS`를 기준으로 만든 목록과 위 문서 목록에서 각각 `XPN`을 빼고 비교합니다. 실험의 Lucene 목록에는 어미와 조사가 들어 있습니다.

| stoptags | "비정상 종료와 재시작" |
| --- | --- |
| 지정하지 않음(Lucene 기본) | 정상, 종료, 시작 |
| 문서 목록에서 `XPN`만 뺌 | 비, 정상, 종료, **와**, 재, 시작 |
| Lucene 목록에서 `XPN`만 뺌 | 비, 정상, 종료, 재, 시작 |

문서 목록을 그대로 쓰면 조사 "와"가 token으로 남았습니다. `stoptags`를 직접 쓸 때는 Lucene 목록을 기준으로 합니다.

```json
"stoptags": ["EP", "EF", "EC", "ETN", "ETM", "IC", "JKS", "JKC", "JKG", "JKO", "JKB", "JKV", "JKQ", "JX", "JC",
             "MAG", "MAJ", "MM", "SP", "SSC", "SSO", "SC", "SE", "XSA", "XSN", "XSV", "UNA", "NA", "VSV"]
```

위 목록은 Lucene 기본값에서 `XPN`만 뺐습니다.

### 숫자와 한자

- `nori_number`는 "삼천이백"과 "３.２천"을 모두 `3200`으로 바꿉니다. 공식 문서대로 `discard_punctuation: false`와 함께 써야 소수점이 유지됩니다([nori_number](https://www.elastic.co/docs/reference/elasticsearch/plugins/analysis-nori-number)).
- [`nori_readingform`](https://www.elastic.co/docs/reference/elasticsearch/plugins/analysis-nori-readingform)은 한자를 한글 독음으로 바꿉니다. "鄕歌"가 `향가`가 됐습니다.

## 사용자 사전

mecab-ko-dic에 없는 신조어, 브랜드, 제품명, 사내 용어는 사용자 사전으로 넣습니다. 한 줄에 명사 하나를 쓰고, 복합명사는 뒤에 나눌 형태를 적습니다([nori_tokenizer](https://www.elastic.co/docs/reference/elasticsearch/plugins/analysis-nori-tokenizer)).

```text
오픈서치
세종시 세종 시
```

| 방식 | 설정 | 장점 | 주의 |
| --- | --- | --- | --- |
| 파일 | `user_dictionary: "userdict_ko.txt"`(config 디렉터리 기준) | 사전이 커도 index 설정이 가벼움 | 모든 노드에 같은 파일. ECH는 bundle로 올림 |
| inline | `user_dictionary_rules: ["오픈서치", "세종시 세종 시"]` | index template에 같이 버전 관리. 파일 배포가 없음 | index 설정과 cluster state에 들어감 |

사전에 넣기 전에 `_analyze`에 inline 규칙과 품사 필터를 같이 주면 결과를 미리 봅니다. 기존 index와 cluster 설정은 바뀌지 않습니다.

```console
POST _analyze
{
  "tokenizer": { "type": "nori_tokenizer", "decompound_mode": "discard", "user_dictionary_rules": ["오픈서치", "비정상"] },
  "filter": ["nori_part_of_speech", "lowercase"],
  "text": "오픈서치에서 비정상 종료와 재시작"
}
```

이 요청의 응답은 보관하지 않았습니다. 따로 기록한 결과에서는 사전에 넣은 ‘오픈서치’(아래 실험 D)와 ‘비정상’(실험 H)이 각각 한 token으로 남았고, 사전에 없는 "재"는 기본 품사 필터가 지웠습니다. 직접 실행해 `오픈서치`, `비정상`, `종료`, `시작`이 나오는지 확인하세요.

사전에 같은 단어가 두 번 있으면 기본 설정에서는 오류가 납니다. `lenient: true`는 중복을 무시합니다. 사전 파일이 필요한 경우 다음 [배포 형태별 제약](https://www.elastic.co/docs/deploy-manage/plugins-and-custom-configuration-files)을 확인하세요.

- 자체 관리형에서는 모든 노드의 config 디렉터리에 같은 파일을 둡니다. 파일을 바꾸면 노드마다 맞춰야 합니다.
- ECH에서는 사전 파일을 bundle extension으로 올립니다. mapping이 참조하는 bundle을 업그레이드 때 빼면, 쓰지 않는 빈 index가 참조하고 있어도 새 노드가 cluster state를 복구하지 못한다고 공식 문서가 경고합니다([Upload custom plugins and bundles](https://www.elastic.co/docs/deploy-manage/plugins-and-custom-configuration-files/elastic-cloud/upload-custom-plugins-bundles)).
- Elastic Cloud Enterprise(ECE)에서는 번들로 올리고, Elastic Cloud on Kubernetes(ECK)에서는 ConfigMap이나 Secret을 마운트합니다.
- Serverless에는 [핵심 분석 플러그인](https://www.elastic.co/docs/reference/elasticsearch/plugins/analysis-plugins)인 Nori가 포함됩니다. 사용자 플러그인과 번들, 사전 파일은 올릴 수 없습니다. [index 생성 API](https://www.elastic.co/docs/api/elasticsearch-serverless/operation/operation-indices-create)의 `nori_tokenizer`에서 `user_dictionary_rules`로 필요한 단어를 직접 지정하고, 별도 index에서 토큰과 구문별 결과를 확인하세요. 이 글에서는 Serverless로 시험하지 않았습니다.

자체 관리형 9.6.0 Basic에서는 제목 세 개를 비교할 때 Nori를 설치해 사용했습니다. Hosted에서는 해당 버전의 플러그인 목록에 Nori가 있으면 거기서 활성화하세요. [Gold·Platinum·Enterprise 조건](https://www.elastic.co/docs/deploy-manage/plugins-and-custom-configuration-files/elastic-cloud/add-plugins-extensions)은 직접 플러그인을 업로드할 때 적용됩니다. 사전 번들은 Standard를 포함한 모든 등급에서 올릴 수 있습니다. 위 업로드 안내에 따르면 압축 파일 한도는 Platinum과 Enterprise가 8 GB, 그 외 등급은 20 MB입니다. 한도 안에서도 200 MB를 넘으면 API로 올려야 합니다.

## 사용자 사전을 바꾸면 생기는 일

analyzer는 index를 열 때 사전을 읽고, 그 뒤에는 다시 읽지 않습니다. 사전을 바꾸면 이미 색인한 문서의 token은 그대로입니다([Dictionary update behavior for CJK analyzers](https://www.elastic.co/blog/dictionary-update-behavior-for-elasticsearch-cjk-language-analyzers)).

[실험 D](https://github.com/Munsik/engineering-notes/blob/c72b7f9803163bc287b6af320b95e1d55fcae6bf/labs/search/korean-analysis/results/exp_d.json)는 ‘오픈서치에서 이관한 사례’ 한 건을 색인했습니다. 토큰은 ‘오픈서치에서’로 확인하고 구문 검색은 ‘오픈서치’로 했습니다. 이 사례는 9.5.7에서 한 번 확인했습니다. 실제 전환 판단에는 아래 ‘도시교통’ 실험처럼 문서 ID까지 확인하세요.

| 단계 | ‘오픈서치에서’ 분석 결과 | `match_phrase` 결과 |
| --- | --- | --- |
| 1. 사전 없음 | 오픈, 서치, 에서 | 1건 |
| 2. 열린 index에 사전 변경 시도 | | 400 오류(열린 index에서 바꿀 수 없는 설정) |
| 3. close, 사전에 "오픈서치" 추가, open | 오픈서치, 에서 | **0건** |
| 4. `_update_by_query` 후 | 미측정 | 1건 |

index를 다시 연 뒤 분석 결과는 바뀌었지만 기존 문서는 같은 구문으로 찾을 수 없었습니다. 실험 D에 남은 기록은 분석 결과와 검색 건수입니다. 갱신 뒤의 토큰이나 검색된 문서 ID까지 기록하지는 않았습니다.

지금 [`_analyze`](https://www.elastic.co/docs/api/elasticsearch/operation/operation-indices-analyze)를 실행하면 현재 설정을 적용합니다. 과거 색인 상태를 보려면 당시 [저장한 단어 벡터](https://www.elastic.co/docs/reference/elasticsearch/mapping-reference/term-vector)가 있는지 먼저 확인하세요. 저장하지 않았다면 [`_termvectors`](https://www.elastic.co/docs/api/elasticsearch/operation/operation-termvectors)가 요청 시점에 값을 다시 계산할 수 있습니다. 이때는 원문에 당시 사전과 분석 설정을 적용해 보고, 그 자료도 없다면 누락 원인 판단을 보류하세요.

[‘도시교통’ 실험](https://github.com/Munsik/engineering-notes/tree/b03f8da93f5791b30bde6c10e269db77bb8d0471/labs/editorial-103/stored-terms)에서는 자체 관리형 Elasticsearch 9.6.0 Basic의 새 노드마다 합성 제목 한 건을 ID `a`로 넣었습니다. [실행 전 계획](https://github.com/Munsik/engineering-notes/blob/c72b7f9803163bc287b6af320b95e1d55fcae6bf/labs/editorial-103/stored-terms/plan.ko.md)에서 기존 index와 새 index에 대해 각각 두 query의 기대 ID를 정했습니다. [1회차](https://github.com/Munsik/engineering-notes/blob/c72b7f9803163bc287b6af320b95e1d55fcae6bf/labs/editorial-103/stored-terms/run1.json)와 [2회차](https://github.com/Munsik/engineering-notes/blob/c72b7f9803163bc287b6af320b95e1d55fcae6bf/labs/editorial-103/stored-terms/run2.json) 모두 재색인 응답의 `created`는 1, `version_conflicts`는 0이고 `failures`는 비어 있었습니다.

각 index에서 ‘도시교통’을 `splitko`로 분석하면 위치 0과 1에 각각 ‘도시’와 ‘교통’이 나왔습니다. `wholeko`로 분석하면 위치 0에 ‘도시교통’만 나왔습니다. 아래는 같은 구문을 각 index에서 따로 검색한 결과입니다.

| ‘도시교통’의 [`match_phrase` 분석기](https://www.elastic.co/docs/reference/query-languages/query-dsl/query-dsl-match-query-phrase) | 기존 `before`에 ‘도시’, ‘교통’ 저장 | 새 `after`에 ‘도시교통’ 저장 |
| --- | --- | --- |
| `splitko`로 ‘도시’, ‘교통’ 검색 | `a` | 없음 |
| `wholeko`로 ‘도시교통’ 검색 | 없음 | `a` |

구문별 결과도 두 회차가 같았습니다. `term_vector: yes`로 저장한 단어에는 위치 정보가 없어 구문 검색을 따로 실행했습니다. 기존 index와 새 index의 결과에서 ID만 모으면 두 query 모두 `a`를 찾은 것처럼 보입니다. 서비스가 `splitko`를 계속 지정한다면 새 index에서는 이 문서를 놓칩니다. 이때는 [전환을 보류하세요](#key-takeaway). 이 실험은 새 index에 복사한 한 문서를 비교했습니다. 기존 index의 사전을 직접 교체하거나 복사 중 원문을 수정하지 않았습니다.

### 적용 절차

검색을 중단할 수 없다면 기존 index와 새 index를 함께 둘 공간을 확보하세요. [기존 index를 닫으면](https://www.elastic.co/docs/api/elasticsearch/operation/operation-indices-close) 다시 열 때까지 검색과 색인이 중단됩니다. 작은 index를 직접 바꿀 때도 기존 문서를 모두 다시 쓰기 전에는 서로 다른 사전으로 분석한 문서가 섞일 수 있습니다.

```mermaid
flowchart TD
  A["새 사전으로 재색인"] --> B{"복사 중 생긴 변경을 모두 반영했나?"}
  B -->|"예"| C{"새 index에서 필수 구문별로<br/>예상한 ID만 나왔나?"}
  B -->|"아니요 또는 미확인"| D["기존 별칭 유지"]
  C -->|"아니요 또는 미확인"| D
  C -->|"예"| E["별칭 전환"]
  E --> F["별칭 대상과 구문별 ID 재확인"]
```

data stream은 [index template을 바꿔 rollover하면](https://www.elastic.co/docs/manage-data/data-store/text-analysis/specify-an-analyzer) 새 backing index부터 새 사전을 씁니다. 이전 문서까지 바꾸려면 해당 문서도 다시 색인하세요. 같은 분석기로 [동의어 규칙](../05-synonyms/#안전한-변경-절차)을 처리한다면 규칙도 다시 확인하세요.

#### 네 상품으로 전환 조건 확인하기

[Dev Tools 파일](https://github.com/Munsik/engineering-notes/blob/c72b7f9803163bc287b6af320b95e1d55fcae6bf/labs/search/console/04-korean-analysis.console)에서 `PUT lab-catalog-v2` 요청까지만 실행하세요. `v1`에 상품 네 건을 넣고 별칭 `lab-catalog`를 연결한 뒤 사전에 ‘누리폰’을 추가한 빈 `v2`를 만드는 단계입니다. [재색인](https://www.elastic.co/docs/api/elasticsearch/operation/operation-reindex)에는 원본의 `_source`가 필요합니다. 대상의 설정과 mapping은 미리 준비하세요.

이후에는 파일의 `match` 검색과 별칭 전환 요청을 건너뛰고 아래 요청을 한 단계씩 실행하세요. 이 실습에서는 ‘누리폰’ 구문으로 ID `4`인 ‘누리폰 전용 투명 케이스’만 찾고 `1`, `2`, `3`은 제외하기로 합니다. 이 조건의 실제 검색 결과는 미확인입니다.

```console
GET _alias/lab-catalog

POST _reindex?wait_for_completion=true&refresh=true
{ "source": { "index": "lab-catalog-v1" }, "dest": { "index": "lab-catalog-v2" } }
```

별칭이 `v1`만 가리키고 다른 옵션이 없는지 먼저 확인하세요. 복사 중 쓰기가 없는 이 예에서 `created`는 4, `version_conflicts`는 0, `timed_out`은 `false`, `failures`는 빈 배열이어야 합니다. 운영 중에는 복사 시작부터 전환까지 추가·수정·삭제를 잠시 멈추거나 변경 내역을 새 index에 반영하세요. 삭제한 상품이 남아 있는 등 대조가 끝나지 않았다면 기존 별칭을 유지하세요.

```console
GET lab-catalog-v1/_search?allow_partial_search_results=false
{ "size": 4, "query": { "match_phrase": { "title": "누리폰" } } }

GET lab-catalog-v2/_search?allow_partial_search_results=false
{ "size": 4, "query": { "match_phrase": { "title": "누리폰" } } }
```

상품이 네 건이고 ID도 모두 같으면 복사가 끝난 걸까요? 예를 들어 복사 중에 4번 상품의 제목에서 ‘누리폰’을 지웠다면 기존 제목을 가진 대상 문서가 구문 검색에 계속 나올 수 있습니다. 전환 직전 기준으로 원본과 대상의 제목을 대조하고, 상품이 바뀌었다면 예상 결과도 다시 정하세요.

[검색 응답](https://www.elastic.co/docs/api/elasticsearch/operation/operation-search)마다 `timed_out`이 `false`이고 `_shards.failed`가 0인지 확인한 뒤 `_index`와 `_id`를 함께 기록하세요. `v1`의 결과는 비교용입니다. `v2`에서 `4`만 나와야 합니다. 기존에 지원하던 다른 필수 구문도 각각 확인하세요. 결과가 [한 페이지](https://www.elastic.co/docs/reference/elasticsearch/rest-apis/paginate-search-results)를 넘으면 나머지 ID도 확인해야 합니다.

조건을 모두 충족하면 아래 요청으로 전환하세요. 파일의 `remove`에는 [`must_exist`](https://www.elastic.co/docs/manage-data/data-store/aliases)가 빠져 있습니다. 아래처럼 지정하면 `v1`에 별칭이 없을 때 전체 변경이 실패합니다.

```console
POST _aliases
{
  "actions": [
    { "remove": { "must_exist": true, "index": "lab-catalog-v1", "alias": "lab-catalog" } },
    { "add":    { "index": "lab-catalog-v2", "alias": "lab-catalog" } }
  ]
}

GET _alias/lab-catalog

GET lab-catalog/_search?allow_partial_search_results=false
{ "size": 4, "query": { "match_phrase": { "title": "누리폰" } } }
```

처음 확인한 뒤 다른 작업이 같은 별칭을 `v3`에도 붙였다고 가정해 보세요. `v1`에는 여전히 별칭이 있어 제거 조건을 충족합니다. 위 요청이 성공하면 별칭은 `v2`와 `v3`를 함께 가리킵니다. [격리한 Elasticsearch 9.6.0 Trial에서](https://github.com/Munsik/engineering-notes/tree/9b143d4fa6f758202bb335376adcbd8c023dbebe/labs/editorial-103/alias-and-version) 이 순서대로 요청을 보냈더니 두 번 모두 두 대상이 남았습니다. 같은 별칭을 바꾸는 작업은 한 번에 하나씩 진행하세요.

[변경 응답](https://www.elastic.co/docs/api/elasticsearch/operation/operation-indices-update-aliases)이 HTTP 200이어도 `errors`가 `true`이면 `action_results`에서 실패한 작업을 확인하세요. 별칭이 `v2`만 가리키고 별칭으로 실행한 구문 검색도 같은 ID를 반환하는지 확인하세요. 다르면 기존 index를 보존하고 전환 뒤 바뀐 문서를 확인한 다음 복귀 여부를 결정하세요.

#### 작은 index를 직접 바꾸는 경우

별칭 전환 실습과 별개로 원래의 `lab-catalog-v1`에서 시작하세요. `title`과 `title.whole` 양쪽에 ‘누리폰’을 적용하려면 두 tokenizer의 사전을 모두 바꿔야 합니다.

```console
POST lab-catalog-v1/_close

PUT lab-catalog-v1/_settings
{
  "analysis": {
    "tokenizer": {
      "ko_tok": { "type": "nori_tokenizer", "decompound_mode": "discard", "discard_punctuation": true,
                  "user_dictionary_rules": ["오픈서치", "비급여", "비정상", "누리폰"] },
      "ko_tok_whole": { "type": "nori_tokenizer", "decompound_mode": "none", "discard_punctuation": true,
                        "user_dictionary_rules": ["오픈서치", "비급여", "비정상", "누리폰"] }
    }
  }
}

POST lab-catalog-v1/_open

# 갱신 전후에 같은 query로 검색된 ID 비교
GET lab-catalog-v1/_search
{ "query": { "match_phrase": { "title": "누리폰" } } }

POST lab-catalog-v1/_update_by_query?conflicts=proceed&wait_for_completion=false

# 응답의 task id로 진행 확인
GET _tasks/<task_id>
```

[`conflicts=proceed`](https://www.elastic.co/docs/api/elasticsearch/operation/operation-update-by-query)는 버전 충돌을 세고 작업을 계속합니다. 작업이 끝나도 충돌한 문서의 갱신 여부는 따로 확인해야 합니다. 응답의 `version_conflicts`와 `failures`를 확인하고 index를 새로 고친 뒤 같은 구문으로 기존 문서를 다시 찾으세요. Dev Tools 파일의 ‘누리폰’ 0건은 주석에 적힌 예상입니다. 실험 D의 ‘오픈서치’ 결과로는 확인할 수 없습니다.

사전에 넣을지 synonym으로 풀지는 [05](../05-synonyms/#사전과-synonym의-역할)에서 나눕니다. 형태소가 잘못 잘리는 문제는 사전으로, 표기만 다른 같은 말은 synonym으로 다룹니다.

## ES|QL에서 Nori 필드

ES|QL은 검색 함수를 쓸 때만 필드의 analyzer를 씁니다([03](../03-esql/#text-필드에서-생기는-차이)). 9.5.7의 `discard` 카탈로그에서 확인했고, 9.6.0에서는 다시 실행하지 않았습니다. [검색 함수](https://www.elastic.co/docs/reference/query-languages/esql/functions-operators/search-functions) 문서 기준으로 `MATCH`와 `MATCH_PHRASE`는 Stack 9.1부터, Serverless에서도 GA입니다.

| 조건 | 결과 |
| --- | --- |
| `title == "로봇청소기"` | 0건 |
| `MATCH(title, "로봇청소기")` | 7,015건 |
| `MATCH_PHRASE(title, "로봇청소기")` | 7,015건 |
| `title : "청소기"` | 7,015건 |

## 권장 구성

한국어 상품명과 문서로 시험해 볼 구성입니다. 동의어는 [05](../05-synonyms/)에서 검색 분석기에만 추가합니다.

```console
PUT catalog-v1
{
  "settings": {
    "analysis": {
      "tokenizer": {
        "ko_tok": {
          "type": "nori_tokenizer",
          "decompound_mode": "discard",
          "discard_punctuation": true,
          "user_dictionary_rules": ["오픈서치", "비급여", "비정상"]
        }
      },
      "filter": {
        "ko_pos": { "type": "nori_part_of_speech" }
      },
      "analyzer": {
        "ko_index":  { "tokenizer": "ko_tok", "filter": ["ko_pos", "nori_readingform", "lowercase"] },
        "ko_search": { "tokenizer": "ko_tok", "filter": ["ko_pos", "nori_readingform", "lowercase"] }
      }
    }
  },
  "mappings": {
    "properties": {
      "title": { "type": "text", "analyzer": "ko_index", "search_analyzer": "ko_search" },
      "brand": { "type": "keyword" },
      "category": { "type": "keyword" }
    }
  }
}
```

- `discard`를 색인과 검색 양쪽에 같게 둡니다. 동의어 규칙과 구문 검색을 함께 시험하세요.
- `discard`가 복합명사 검색에서 넓게 찾는 문제는 검색 query에서 `operator: "and"`나 `minimum_should_match`로 좁힙니다. 복합명사 원형 일치를 순위에 반영하고 싶으면 `none`으로 분석한 하위 필드를 두고 `should`로 점수를 더합니다. 실제 순위 개선 여부는 별도로 평가하세요. 위 `catalog-v1` 설정에 tokenizer와 analyzer를 하나씩 더하고, `title`에 하위 필드를 둡니다. 아래는 더한 부분만 적었습니다.

  ```json
  "tokenizer": {
    "ko_tok_whole": { "type": "nori_tokenizer", "decompound_mode": "none", "discard_punctuation": true,
                      "user_dictionary_rules": ["오픈서치", "비급여", "비정상"] }
  },
  "analyzer": {
    "ko_whole": { "tokenizer": "ko_tok_whole", "filter": ["ko_pos", "nori_readingform", "lowercase"] }
  },
  "title": {
    "type": "text", "analyzer": "ko_index", "search_analyzer": "ko_search",
    "fields": { "whole": { "type": "text", "analyzer": "ko_whole" } }
  }
  ```

  ```console
  GET catalog-v1/_search
  {
    "query": {
      "bool": {
        "must":   [ { "match": { "title": { "query": "휴대폰", "operator": "and" } } } ],
        "should": [ { "match": { "title.whole": "휴대폰" } } ]
      }
    }
  }
  ```

  Dev Tools 예시의 상품 네 건으로 기본 `match`와 위 query를 비교하세요. ‘투명 휴대폰케이스’와 ‘휴대폰 거치대’를 찾고 ‘5G 스마트폰 128GB’와 ‘누리폰 전용 투명 케이스’를 제외하는 것이 목표입니다. `should`만 뺀 결과와 비교하면 어떤 문서가 `must`를 통과하고 점수가 달라지는지도 확인할 수 있습니다.
- `ko_index`와 `ko_search`는 지금은 같지만 처음부터 나눠 둡니다. 나중에 search analyzer에만 synonym을 붙일 때 mapping을 바꾸지 않아도 됩니다.
- index 이름에 버전을 붙이고 alias로 검색합니다(`catalog` → `catalog-v1`). 사전을 바꿀 때 새 index로 옮기기 쉽습니다.

<span id="같은-검색-결과에도-색인-크기는-달랐습니다"></span>

## 같은 검색 결과에도 index 크기는 달랐습니다

9.6.0과 analysis-nori에서 seed 42로 상품 10만 건을 두 번 새로 색인했습니다. 분석 예시와 사용자 사전 규칙(‘비급여’, ‘비정상’)의 토큰, 검색 건수는 회차 간 동일했습니다. 실험 D~G는 이 재실행에 포함하지 않았습니다. `이어폰` match는 Nori 세 모드 모두 7,204건, standard는 0건입니다. 별도 100건에서 `휴대폰`은 OR 100건, AND 50건이었습니다. 이 비교의 사전 합격 기준은 기록에서 확인할 수 없습니다. 아래 크기는 이 표본의 관측값이며 운영 저장 공간을 산정할 때는 실제 상품으로 다시 확인하세요.

[`_disk_usage`](https://www.elastic.co/docs/api/elasticsearch/operation/operation-indices-disk-usage)에서 `title` 역색인 크기는 `discard` 961,063 / 960,742바이트, `mixed` 1,080,039 / 1,079,628바이트, `none` 816,149 / 816,648바이트였습니다. 이 API는 7.15부터 실험 단계입니다. 위 수치는 index 전체 저장량을 나타내지 않습니다. 작은 index에서는 일부를 분석하지 못해 값이 부정확할 수 있습니다. 공간이 빠듯하다면 복합어와 부분어가 모두 필요한 검색에서 `mixed`로 기대한 상품을 더 찾는지 ID로 비교하세요.

[환경과 재현 방법](https://github.com/Munsik/engineering-notes/tree/c72b7f9803163bc287b6af320b95e1d55fcae6bf/labs/replay) · [공통 실험 안내](https://github.com/Munsik/engineering-notes/tree/main/labs/replay) · [nori1.json](https://github.com/Munsik/engineering-notes/blob/c72b7f9803163bc287b6af320b95e1d55fcae6bf/labs/replay/results/nori1.json) · [nori2.json](https://github.com/Munsik/engineering-notes/blob/c72b7f9803163bc287b6af320b95e1d55fcae6bf/labs/replay/results/nori2.json)

## 판단 기준

Nori 토크나이저만으로 ‘가곡역’을 분석하면 `none`은 ‘가곡역’, `discard`는 ‘가곡’과 ‘역’, `mixed`는 세 토큰을 모두 냈습니다. 품사 필터를 거친 최종 검색 결과와 구분해야 합니다. [로컬 9.6.0에서 두 번 확인한 결과](https://github.com/Munsik/engineering-notes/tree/13c63002f80f364fa4bc7b86290696b5eff3948b/labs/editorial-103)

<aside id="key-takeaway" aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">핵심 판단</p>

**새 index만 검색해 필수 구문마다 예상한 ID가 나올 때까지 기존 별칭을 유지하세요.**

‘도시교통’ 실험에서 재색인은 성공했지만 검색어를 둘로 나눈 query는 기존 index에서만 ID `a`를 찾았습니다. 같은 복합명사를 색인 분석기와 실제 검색 분석기로 각각 분석해 단어와 위치를 대조하세요. 기존 문서에는 어떤 단어가 저장됐는지도 확인하세요. 당시 기록도 재현할 자료도 없으면 원인 판단을 보류하세요. 검색 설정만 바뀌었다면 이전 분석기로 먼저 시험합니다. 기존 문서에 저장된 단어까지 바꿔야 한다면 재색인하세요. 구문별 `_index`와 `_id`를 기록하고 복사 중 변경분까지 대조한 뒤 전환하세요. 전환 뒤에는 별칭으로 같은 검사를 반복하세요.

</aside>

| 상황 | 권장 |
| --- | --- |
| 한국어 `text` 필드 | Nori와 standard의 누락을 비교하고 접두사 보존 여부 점검 |
| `decompound_mode` | 색인과 검색 모두 `discard`로 시험을 시작하고 부분어와 필수 구문의 누락·오탐을 다른 모드와 비교 |
| `mixed` 검토 | 동의어 규칙이 누락될 수 있어 검색 분석기에 동의어가 없을 때 검토. 복합어와 부분어의 검색 결과와 역색인 크기를 함께 비교 |
| 색인과 검색의 mode가 다름 | 전환 전 두 모드로 필수 구문을 각각 시험 |
| 접두사가 뜻을 바꾸는 단어 | `user_dictionary_rules`에 한 단어로 등록한 뒤 원치 않는 구문도 검색되는지 확인 |
| `stoptags`를 직접 씀 | Lucene 기본 목록을 기준으로. 공식 문서 목록에는 조사, 어미가 빠져 있음 |
| 사전 배포 | 설정을 함께 관리하면 inline, 파일로 두려면 배포 크기와 노드별 일치 여부 점검 |
| ECH에서 사전 파일 | bundle을 업그레이드 때 빼지 않음 |
| 사전 변경 | 색인한 단어를 바꿀 때 재색인. 새 index의 구문별 ID와 변경분 확인 후 별칭 전환 |
| ES\|QL로 분석한 단어나 구문 검색 | `MATCH`, `MATCH_PHRASE` 사용. `==`는 전체 값 비교에 사용 |

## 참고 문서

- [Korean (nori) analysis plugin](https://www.elastic.co/docs/reference/elasticsearch/plugins/analysis-nori)
- [nori_tokenizer](https://www.elastic.co/docs/reference/elasticsearch/plugins/analysis-nori-tokenizer)
- [nori_part_of_speech](https://www.elastic.co/docs/reference/elasticsearch/plugins/analysis-nori-speech)
- [nori_number](https://www.elastic.co/docs/reference/elasticsearch/plugins/analysis-nori-number)
- [Anatomy of an analyzer](https://www.elastic.co/docs/manage-data/data-store/text-analysis/anatomy-of-an-analyzer)
- [Index and search analysis](https://www.elastic.co/docs/manage-data/data-store/text-analysis/index-search-analysis)
- [Dictionary update behavior for CJK language analyzers](https://www.elastic.co/blog/dictionary-update-behavior-for-elasticsearch-cjk-language-analyzers)
- [Upload custom plugins and bundles (ECH)](https://www.elastic.co/docs/deploy-manage/plugins-and-custom-configuration-files/elastic-cloud/upload-custom-plugins-bundles)
