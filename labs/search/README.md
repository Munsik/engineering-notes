# 검색 Labs

[검색](https://munsik.github.io/engineering-notes/search/) 컬렉션의 실험 자료입니다.

| 경로 | 내용 | 설명 페이지 |
| --- | --- | --- |
| [`query-languages/`](query-languages/) | 같은 조건을 Query DSL(`bool`, `kql`, `query_string`), ES\|QL(`WHERE`, `KQL()`, `QSTR()`), SQL로 쓰고 건수 비교, SQL translate, EQL sequence | [01. Query language 고르기](https://munsik.github.io/engineering-notes/search/01-query-languages/) |
| [`query-dsl/`](query-dsl/) | `must` 대 `filter`와 query cache, `now` 대 `now/m`, request cache, `track_total_hits`, `minimum_should_match`, 숫자 ID `long` 대 `keyword`, dynamic 기본 대 명시 매핑 대 logs data stream | [02. Query DSL](https://munsik.github.io/engineering-notes/search/02-query-dsl/) |
| [`esql/`](esql/) | `LIKE` 대 `MATCH` 대 `MATCH_PHRASE`, pushdown과 profile operator, `KEEP`, `CASE` 대 집계별 `WHERE`, DSL 대 ES\|QL 집계, text 필드 차이, `DISSECT` 대 `GROK`, 9.5 runtime search(preview) 동작 | [03. ES\|QL](https://munsik.github.io/engineering-notes/search/03-esql/) |
| [`korean-analysis/`](korean-analysis/) | standard와 Nori 분석 비교, 기본 stoptags와 `XPN`, `decompound_mode`별 크기와 검색 결과, 색인과 검색 mode 조합, 사용자 사전 변경과 `_update_by_query`, `nori_number`, 복합명사 검색을 좁히는 `operator` | [04. 한국어 분석기](https://munsik.github.io/engineering-notes/search/04-korean-analysis/) |
| [`console/`](console/) | 01에서 05 본문의 Dev Tools 요청을 글 순서대로 모은 `.console` 파일. Kibana Dev Tools에 붙여 넣어 위에서부터 실행합니다. 각 파일 끝에 정리용 `DELETE`가 있습니다 | 01에서 05 |
| [`synonyms/`](synonyms/) | `decompound_mode`별 synonym 적용, 재색인 없는 반영, `lenient: false`의 RED, `lenient: true`의 조용한 누락, 검증 index 절차, 여러 set과 `refresh=false`, index-time 거부, rule 추가 직후 request cache와 explain | [05. Synonyms API](https://munsik.github.io/engineering-notes/search/05-synonyms/) |

## 환경

- 로컬 Elasticsearch 9.5.7 단일 노드(vCPU 1, heap 1GB), basic 라이선스, 보안 끔, `analysis-nori` 플러그인 설치. `ES` 환경변수로 주소를 바꿉니다.
- Python 3와 `requests`. 공통 도우미는 [`common.py`](common.py), 한국어 상품 카탈로그 생성기는 [`catalog.py`](catalog.py)(브랜드는 모두 지어낸 이름), 로그 생성기는 [`../_datagen/loggen.py`](../_datagen/loggen.py)입니다.
- 시험 디스크가 크고 남은 공간이 적어 merge가 멈췄기 때문에 `indices.merge.disk.watermark.high`를 `99%`로 올리고 실행했습니다(운영 권장 아님). 기본 `max_headroom`이 100GB라 큰 디스크에서 남은 공간이 100GB보다 적으면 force merge가 시작되지 않습니다.

## console 파일

- `01`, `02`, `03`은 `lab-logs`(명시 매핑, `message`는 `match_only_text`)와 `lab-map-dynamic`(매핑 없이 적재)이 있어야 합니다. `query-dsl/run.py --load`로 만들거나, 같은 필드 구조의 로그를 최근 3시간 시각으로 넣습니다. 시간 범위가 `NOW()` 기준인 요청은 데이터가 그 안에 있어야 결과가 나옵니다.
- `04`, `05`는 `analysis-nori` 플러그인만 있으면 필요한 index를 직접 만듭니다.
- 2026-11-29에 ECH 9.5.5(`analysis-nori` 설치)에서 Kibana console proxy로 다섯 파일의 요청을 모두 실행해 200을 확인했습니다. 이때 `lab-logs`는 3만 건, `lab-map-dynamic`은 5천 건으로 넣었습니다.

## 실행 순서

```bash
cd query-dsl && python3 run.py --load        # lab-logs 100만 건(최근 약 3시간 시각)
python3 run.py --exp A   # ... H까지. F가 lab-map-dynamic 등을 만듦
cd ../esql && python3 run.py --exp A          # ... H. query-dsl의 index를 씀
cd ../query-languages && python3 run.py
cd ../korean-analysis && python3 run.py --exp A   # ... H. G는 C의 index를 씀
cd ../synonyms && python3 run.py --exp A          # ... H
```

- 결과는 각 폴더의 `results/*.json`입니다. `esql`, `korean-analysis`, `synonyms`의 `exp_h`(2026-11-29 보완)는 같은 절차를 ECH 9.5.5에서 Kibana console proxy로 실행한 결과이고, 파일 안 `_env`에 환경을 적었습니다. 시간 측정은 실험마다 두 번 반복했고(`_round1`, `_round2`), 글에는 두 번의 중앙값을 적었습니다.
- `query-dsl` 실험 B는 시각이 실행 시점 기준이라 `--load` 후 3시간 안에 돌려야 범위 안에 문서가 있습니다.
