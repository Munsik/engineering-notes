# Engineering Notes

**Start with the business problem. Document the engineering decisions that turn technology into a
working production solution.**

Site: https://munsik.github.io/engineering-notes/ (Korean and English)

Official docs explain what a feature does and how to configure it. These notes start from a problem
and follow the decisions in order: where the technology fits, what to decide when designing, how to
apply it, how to check it worked, and what goes wrong in production. Every note is written from
hands-on work and measured in a lab where possible. It reflects my own experience and does not replace
the official documentation.

[Experiments](https://munsik.github.io/engineering-notes/en/experiments/) · [Tools](https://munsik.github.io/engineering-notes/en/tools/) · [Workshops](https://munsik.github.io/engineering-notes/en/workshops/)

## Topics

- [Elastic Stack](https://munsik.github.io/engineering-notes/en/elastic/) covers product design, operations, alert delivery and access control.
- [Security](https://munsik.github.io/engineering-notes/en/security/) covers detection decisions and [control placement](https://munsik.github.io/engineering-notes/en/security/architecture/). [Security detection engineering](https://munsik.github.io/engineering-notes/en/security-detection/) includes two browser exercises.

## Elastic Stack series

| Series | What it covers |
|---|---|
| Data design | Shard internals, storage footprint, shards and bulk, data tiers, mappings and field count, metrics (TSDS) |
| Ingest | Choosing a collector, gap-free architectures, UDP syslog, count reconciliation, sizing and running Fleet at scale |
| Search | Query DSL and ES\|QL, Korean analysis (Nori), synonyms, the retrieval layer for semantic search and RAG, LLM context, Agent Builder and Workflows |
| Operations | Daily checks, red and yellow health, node failures, full disks, slow clusters, air-gapped checks, the first 30 minutes of an incident |
| Change management | Upgrades, configuration, templates and pipelines, Kibana objects as code, what can and cannot be rolled back |
| Alerting and anomaly detection | Alerting you can trust when it is silent, anomaly detection from job design to daily operation |
| Security and access control | Roles and spaces, document and field level security, audit logs, API keys, security review answers |

[Repeated measurements](labs/replay/) link the bilingual articles to per-run results, unsuccessful trials and reproduction steps.

The `labs/` folder holds the requests, scripts and results behind the notes, so you can rerun them.

## License

Text (`src/content/`): [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Code (`labs/`, site config): MIT.

## 한국어

[실험실](https://munsik.github.io/engineering-notes/experiments/) · [도구](https://munsik.github.io/engineering-notes/tools/) · [워크숍](https://munsik.github.io/engineering-notes/workshops/)

비즈니스 문제에서 출발해 기술을 프로덕션에 적용하는 방법과, 설계하고 구현하고 운영하는 과정에서 필요한 판단 기준을 정리하는 사이트입니다.

- [Elastic Stack](https://munsik.github.io/engineering-notes/elastic/)에서 제품 구축과 운영을, [보안](https://munsik.github.io/engineering-notes/security/)에서 탐지 시나리오와 [보안 통제 위치](https://munsik.github.io/engineering-notes/security/architecture/)를 다룹니다.
- 원칙: [이 사이트의 원칙](src/content/docs/about/principles.md)

### 구조

```
src/content/docs/          사이트 본문 (한국어 원본)
  elastic/                 Elastic Stack 영역 개요
  data/ ingest/            데이터 설계, 수집
  operations/ change/      안정성 운영, 변경 관리
  detection/ ml/anomaly-detection/   Alerting 설계, Anomaly Detection
  search/ access/          검색, 보안과 접근 통제
  security/                보안 영역 개요와 architecture/ 보안 아키텍처
  security-detection/      보안 영역의 탐지 설계 시리즈 (기존 공개 주소 유지)
  about/                   소개, 원칙
  en/                      영어판 (같은 경로에 1:1)
src/site-areas.mjs         영역과 컬렉션 목록 (sidebar, 홈 카드, llms.txt, RSS가 여기서 만들어짐)
src/site-upcoming.mjs      예정 주제
labs/                      글에 쓴 실험 코드, 설정, Dev Tools 요청 묶음, 결과
scripts/                   링크·번역·SEO 검사, 검색 실적 CSV 집계
templates/                 새 글 작성용 템플릿
planning/                  작업 계획, TO-DO, 용어와 문체 기준 (사이트에 배포되지 않음)
```

[반복 실측과 원본](labs/replay/)에서 한·영 글별 측정 범위, 실패한 시도와 재현 절차를 확인할 수 있습니다.

### 글 쓰기

1. `templates/use-case.md`를 복사해 해당 컬렉션 폴더에 둡니다. 템플릿의 섹션은 필수 목차가 아니므로, 주제에 필요 없는 섹션은 지웁니다. 글이 무엇을 담는지는 [이 사이트의 원칙](src/content/docs/about/principles.md)을 따릅니다.
2. 작성 중에는 frontmatter에 `draft: true`를 둡니다. draft 글은 배포 빌드에서 빠집니다.
3. 공개할 때 `draft: true`를 지우고 컬렉션 개요(`index.md`)의 상태를 바꿉니다.
4. 다음에 쓸 글과 진행 상태는 [planning/ROADMAP.md](planning/ROADMAP.md)에서 관리합니다. 출처 기준은 [planning/SOURCES.md](planning/SOURCES.md)를 따릅니다.
5. 흐름도는 ` ```mermaid ` 코드 블록으로 씁니다. [astro-mermaid](https://github.com/joesaby/astro-mermaid)가 브라우저에서 다이어그램으로 그리고, 라이트/다크 테마를 따라갑니다.

### 실험·도구·워크숍 등록

[자료 목록](src/site-assets.mjs)에 고유 ID, 한영 제목과 설명, 실행 위치, 함께 읽을 글을 적습니다. 첫 번째 글이 자료에서 돌아갈 기본 경로입니다. 자료 ID는 공유 주소에 쓰이므로 유지하세요. 홈의 문제별 안내는 `paths`, 최근 소식은 `changes`에 등록합니다. 날짜는 해당 변경을 공개한 날을 사용합니다. 다른 저장소의 커밋을 자동으로 발행하지 않습니다.

The [resource catalog](src/site-assets.mjs) drives both languages and article recommendations. Keep IDs stable for shared links. Add a dated entry to `changes` for a published milestone and use `paths` for problem-based navigation. The site reads the catalog at build time. No GitHub API calls are needed in the browser.

### 로컬 실행

Node.js 22.23.4 이상이 필요합니다.

```bash
npm install
npm run dev      # http://localhost:4321/engineering-notes/
npm run build    # dist/ 생성
npm run check:seo            # sitemap, canonical, 언어 연결과 문서 출처 검사
npm run check:links          # 내부 링크와 anchor 검사
npm run check:translations   # 원본보다 오래된 영어 번역 검사
```

PR과 배포 전에 빌드, 내부 링크, SEO 검사를 실행합니다. 각 글의 제목과 요약은 화면, JSON-LD와 Markdown에 함께 표시됩니다. 한국어 원문의 `related`에 같은 언어로 연결할 글의 기본 경로를 최대 세 개 적습니다. 각 경로에서 언어 접두어, 확장자, 앞뒤 슬래시는 뺍니다. 추천이 부족하면 같은 시리즈의 가까운 글을 연결합니다.

검색 노출과 AI 답변 출처를 확인하는 절차는 [검색 측정 가이드](planning/search-measurement.md)에 있습니다.

### License

- 글(`src/content/`): [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)
- 코드(`labs/`, 사이트 설정): MIT
