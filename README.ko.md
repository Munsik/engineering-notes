[English](README.md) · **한국어**

# Engineering Notes

김문식 · [Munsik Kim (@Munsik)](https://github.com/Munsik)

[글 읽기](https://munsik.github.io/engineering-notes/) · [실험실](https://munsik.github.io/engineering-notes/experiments/) · [도구](https://munsik.github.io/engineering-notes/tools/) · [워크숍](https://munsik.github.io/engineering-notes/workshops/)

검색 결과는 맞는데 답변에서 중요한 사실이 빠졌다면 어디부터 확인해야 할까요? 현장에서 만난 이런 질문들을 출발점으로 삼아 설계 과정에서 어떤 선택을 했고 실험실이나 운영 환경에서 무엇을 확인했는지 정리했습니다. 개인의 경험을 담은 글입니다. 제품의 정확한 동작은 공식 문서에서 확인하세요.

[Elastic Stack](https://munsik.github.io/engineering-notes/elastic/)에서는 설계와 운영을 다룹니다. [검색 지표와 컨텍스트 품질 평가](https://munsik.github.io/engineering-notes/search/12-context-metrics/)에서 검색 결과와 답변에 쓰인 근거를 비교해 보세요.

## 보안 실습

[보안](https://munsik.github.io/engineering-notes/security/)에는 탐지 설계, 아키텍처, 계정과 권한, 내부 정보 유출, 통제 효과 검증, AI 에이전트 보안에 관한 [36편의 글](planning/SECURITY.md)이 있습니다. [탐지 설계](https://munsik.github.io/engineering-notes/security-detection/)와 [통제 위치](https://munsik.github.io/engineering-notes/security/architecture/01-control-placement/#placement-lab)부터 시작하거나 [백업 복원](https://munsik.github.io/engineering-notes/security/architecture/06-restore-test/#decision-35)에서 원장을 열 수 있는데도 업무를 재개할 수 없는 이유를 확인해 보세요.

브라우저에서 가상 사례와 기준을 골라 판단을 비교합니다. [재현 자료](labs/security/decisions/)에는 판정 조건과 두 차례 실행한 원본을 담았습니다. 실습 결과로 특정 제품의 탐지율을 추정할 수는 없습니다.

## Elastic Stack 시리즈

| 시리즈 | 주요 내용 |
|---|---|
| 데이터 설계 | 샤드 내부 구조, 저장 용량, 벌크 요청, 데이터 티어, 매핑과 필드 수, 시계열 지표(TSDS) |
| 수집 | 수집기 선택, 누락 방지, UDP syslog, 건수 대조, 용량 산정과 대규모 Fleet 운영 |
| 검색 | Query DSL과 ES\|QL, 한국어 분석(Nori), 동의어, 시맨틱 검색과 RAG, LLM 컨텍스트, Agent Builder, Workflows, RAG 평가, 에이전트 트레이스와 컨텍스트 품질 |
| 운영 | 일일 점검, 클러스터 상태, 노드 장애, 디스크 부족, 성능 저하, 폐쇄망 점검, 장애 발생 후 첫 30분 |
| 변경 관리 | 업그레이드, 설정, 템플릿과 파이프라인, Kibana 객체의 코드 관리, 롤백 범위 |
| 알림과 이상 탐지 | 알림이 없을 때의 점검 방법, 이상 탐지 작업 설계와 일상 운영 |
| 보안과 접근 통제 | 역할과 스페이스, 문서·필드 접근 제어, 감사 로그, API 키, 보안 검토 대응 |

[실험 자료](labs/)에 요청문, 스크립트와 결과를 모았습니다. [반복 실측 기록](labs/replay/)에서 한·영 글별 측정 범위, 회차별 결과, 실패한 시도와 재현 절차를 확인하세요.

## 로컬에서 변경 내용 확인하기

CI와 같은 Node.js 24를 사용합니다. 저장소 최상위에서 처음 두 명령을 실행하고 <http://localhost:4321/engineering-notes/>를 엽니다. Ctrl+C로 서버를 종료한 뒤 나머지 명령을 실행합니다.

```sh
npm ci
npm run dev
npm run build
npm run check:links
npm run check:seo
npm run check:translations
```

빌드 결과는 `dist/`에 생성됩니다. 내부 링크, 문단 위치, 자료 목록, 사이트맵, 대표 URL, 언어별 연결과 원문보다 오래된 번역을 검사합니다. 검색 유입과 인용 확인 방법은 [검색 측정 가이드](planning/search-measurement.md)에 있습니다.

## 글 작성과 발행

1. [작성 원칙](src/content/docs/about/principles.md)과 [출처 기준](planning/SOURCES.md)을 확인합니다. [템플릿](templates/use-case.md)을 `src/content/docs/` 아래 해당 컬렉션으로 복사하고 필요한 절만 남깁니다. 영어판은 `en/` 아래 같은 경로에 둡니다.
2. 작성 중에는 `draft: true`로 배포에서 제외합니다. 흐름도는 Mermaid 코드 블록으로 작성합니다. 제목과 요약은 JSON-LD와 Markdown에도 표시됩니다.
3. 한국어 원문의 `related`에 언어 접두어, 확장자, 앞뒤 슬래시를 뺀 경로를 최대 세 개 적습니다. 같은 언어의 글로 연결하며 부족한 항목은 같은 시리즈에서 채웁니다. 발행할 때 초안 표시를 지우고 컬렉션 목차와 [로드맵](planning/ROADMAP.md)을 갱신한 뒤 검사를 실행합니다.

## 실험·도구·워크숍 등록

[영역 목록](src/site-areas.mjs)에서 탐색 메뉴, 홈 카드, RSS와 `llms.txt`를 만듭니다. 예정 주제는 `src/site-upcoming.mjs`에서 관리하며 `planning/`은 사이트에 배포하지 않습니다.

[자료 목록](src/site-assets.mjs)에 고정 ID, 한·영 제목과 설명, 실행 위치를 적고 돌아갈 기본 글을 맨 앞에 둡니다. 문제별 안내는 `paths`, 공개일과 변경 내용은 `changes`에 적습니다. 빌드할 때 목록을 읽습니다. 다른 저장소의 커밋은 자동 발행되지 않으며 브라우저에서 GitHub API를 호출할 필요도 없습니다.

## 라이선스

`src/content/`의 글에는 [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/), 실험 코드와 사이트 설정에는 [MIT](LICENSE)를 적용합니다.

직접 촬영한 화면에도 다른 권리자가 있는 제품 인터페이스와 로고가 포함될 수 있습니다. 그림을 재사용할 때는 해당 요소의 이용 조건을 따로 확인하세요. 제품명과 상표는 [Elastic 상표 지침](https://www.elastic.co/legal/trademarks)을 참고하세요.
