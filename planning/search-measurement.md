# 검색 유입과 AI 인용 확인

## 수집부터 확인

배포 직후에는 GitHub Pages 배포 결과와 [사이트맵 색인](https://munsik.github.io/engineering-notes/sitemap-index.xml)의 주소를 확인한다. 프로젝트의 Search Console 속성은 `https://munsik.github.io/engineering-notes/`다.

1. [사이트맵 보고서](https://search.google.com/search-console/sitemaps?resource_id=https%3A%2F%2Fmunsik.github.io%2Fengineering-notes%2F)에서 마지막 읽은 날짜, 상태, 발견된 페이지 수를 기록한다. XML 색인과 하위 XML, 한·영 RSS는 URL이 겹친다. 합산하지 않는다.
2. '가져올 수 없음'이 계속되면 상세 오류와 실제 URL 테스트의 크롤링 허용 여부, 페이지 가져오기를 확인한다. 실시간 테스트 성공과 사이트맵 처리 성공은 별도로 기록한다. XML 자체에는 페이지 색인을 요청하지 않는다.
3. 12월 15일 재제출한 XML과 16일 제출한 RSS는 2026년 12월 18일에 다시 확인한다. 이후에도 실패하면 호스트 소유자가 루트 속성에서 robots.txt와 크롤링 통계, 호스트 가용성을 확인한다. HTTP 오류나 리디렉션을 수정한 뒤 해당 URL만 다시 제출한다.
4. [페이지 색인](https://search.google.com/search-console/index?resource_id=https%3A%2F%2Fmunsik.github.io%2Fengineering-notes%2F) 집계일을 기록한다. 한·영 홈과 RAG 평가, Agent trace 글을 개별 검사해 발견 여부, 최근 크롤링, Google 선택 canonical을 비교한다. 보고서에 없는 URL은 미확인으로 둔다.

[Google 사이트맵 보고서](https://support.google.com/webmasters/answer/7451001) · [사이트맵 형식과 RSS](https://developers.google.com/search/docs/crawling-indexing/sitemaps/build-sitemap)

## 검색과 AI 노출

배포일을 기록하고 전후 각 28일 중 집계가 끝난 날짜만 비교한다. 신규 문서는 같은 기간에 공개돼 있던 글과 분리한다. 노출이 적은 초기에는 분모와 실제 클릭 건수를 먼저 본다. 주제별 상위 검색어를 보고 제목과 본문이 맞는지 확인한다. 노출이 없는 글은 색인부터 점검한다.

- Search Console 웹 실적과 생성형 AI 보고서를 각각 내보낸다. 날짜, 검색 유형, 필터를 맞추고 각 보고서의 페이지 CSV를 따로 보관한다. 두 보고서 수치는 합치지 않는다.
- 사이트 전체 노출과 클릭은 보고서 상단 수치를 쓴다. 아래 도구는 URL 단위로 집계하므로 속성 단위 수치와 다를 수 있다. 언어는 경로를 기준으로 나눈다. 글이 노출된 검색어의 언어와 다를 수 있다.
- 내보낸 보고서와 실험 기록은 저장소 밖에 둔다. 스크립트는 Python 3 표준 라이브러리만 사용하고 외부로 값을 보내지 않는다.

```bash
python3 scripts/search-report.py ~/reports/web-before.csv ~/reports/web-after.csv
python3 scripts/search-report.py ~/reports/ai-before.csv ~/reports/ai-after.csv
python3 scripts/search-report.py --citations ~/reports/citations.csv
```

[Google 검색 실적 집계](https://support.google.com/webmasters/answer/7576553) · [생성형 AI 검색 가이드](https://developers.google.com/search/docs/fundamentals/ai-optimization-guide)

## AI 답변에 출처가 붙는지 확인

검색을 켠 새 대화에서 아래 질문을 한 번에 하나씩 그대로 입력한다. 사이트 이름이나 URL을 힌트로 주지 않는다. 엔진, 모델, 지역, 검색 설정을 고정해 같은 질문을 비교한다. 아래 질문은 운영자가 정한 평가 표본이며 실제 인기 검색어는 아니다.

| ID | 한국어 | English |
| --- | --- | --- |
| A | 같은 RAG 답변을 다른 LLM으로 채점하면 얼마나 달라지나? | How much can different LLM judges disagree on the same RAG answers? |
| B | Elastic Agent Builder에서 tool 실패 알림은 어떤 오류를 놓치나? | Which failures can tool span alerts miss in Elastic Agent Builder? |
| C | Elasticsearch의 디스크 쓰기 차단은 언제 자동으로 풀리나? | When does Elasticsearch lift a flood-stage write block? |
| D | Elasticsearch ML의 과거 anomaly score가 왜 바뀌나? | Why do historical anomaly scores change in Elasticsearch ML? |
| E | UDP syslog에서 어느 구간이 로그를 잃었는지 어떻게 확인하나? | How do I locate dropped UDP syslog messages in an Elastic ingestion pipeline? |
| F | Elasticsearch에서 force merge 전에 디스크를 얼마나 확보해야 하나? | How much disk space should I reserve for a force merge in Elasticsearch? |
| G | Kibana space로 부서별 데이터 접근을 제한할 수 있나? | Can Kibana spaces restrict access to departmental data? |
| H | Nori 사용자 사전과 동의어 변경 중 언제 재색인이 필요한가? | When do Nori dictionary or synonym updates require reindexing? |

CSV 첫 행은 `date,engine,language,question_id,result,source_url`이다. 날짜는 YYYY-MM-DD, 언어는 ko 또는 en이다. 날짜·엔진·언어·질문마다 한 행만 기록한다. 본문 근거와 직접 연결되는 사이트 링크는 cited와 해당 URL, 그 외 완료된 답변은 miss와 빈 URL을 적는다. 서비스 오류나 실행하지 못한 질문은 skipped로 남겨 분모에서 뺀다. 인용률은 완료된 질문 중 인용된 질문의 비율이다. 이 표본 밖의 전체 인용률로 해석하지 않는다.

## 도메인과 외부 유입

현재 URL과 GitHub Pages를 유지한다. 독립 도메인이 필요할 때는 같은 호스팅에서 사용자 도메인을 연결할 수 있다. 장기 소유할 이름과 DNS 권한, 갱신 비용을 확인한 뒤 별도 변경으로 진행한다. 도메인 변경만으로 수집 문제가 해결된다고 가정하지 않는다.

- 변경 전에 기존 URL 목록을 저장하고 새 경로와 일대일 대응시킨다. Astro site와 base, siteUrl, 절대 경로, RSS, sitemap, canonical, hreflang, OG, Markdown과 검사 스크립트를 함께 점검한다.
- 새 사이트 소유권, HTTPS, 루트 robots.txt와 사이트맵 위치, 기존 URL의 영구 리디렉션을 실제로 검증한다. 이전·신규 속성의 수집 오류와 유입을 함께 비교한다.
- 외부에 공유할 때는 실험 환경과 재현 경로를 본문에 넣고 언어별 해당 글로 바로 연결한다. 외부 공유 유입과 자연 검색 클릭을 구분한다.

[GitHub Pages 사용자 도메인](https://docs.github.com/en/pages/configuring-a-custom-domain-for-your-github-pages-site/managing-a-custom-domain-for-your-github-pages-site) · [Google 사이트 이전](https://developers.google.com/search/docs/crawling-indexing/site-move-with-url-changes)
