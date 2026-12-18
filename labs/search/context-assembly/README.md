# LLM context 조립 실험

[9.6.0 후속 실험](../../replay/) · 로컬 Gemma 4로 8개 질문 × 4개 문맥 × 2회를 새로 생성했습니다. 문구 일치와 정답 판정은 다릅니다.

[07. LLM context 조립](https://munsik.github.io/engineering-notes/search/07-context-assembly/)에 쓴 실험입니다. LLM에 넘기는 단위(1등, 상위 3, 상위 10, 문서 전체)를 바꿔 답을 비교하고, DLS를 건 API key 두 개로 같은 질문을 했을 때와 Agent Builder index search tool을 관리자와 DLS key로 호출했을 때 결과를 비교합니다.

## 파일

- `run_in_kibana.js`: 실험 실행과 정리
- `results/ech-9.5.5.json`: 실측 결과와 환경

## 환경

Elastic Cloud Hosted 9.5.5, EIS. `../retrieval-layer/`의 문서 묶음을 씁니다.

## 실행

Kibana에 로그인한 브라우저의 개발자 도구 콘솔에 `run_in_kibana.js`를 붙여 넣어 실행합니다. 만료 1일 API key를 만들고 `cleanup()`에서 지웁니다.
