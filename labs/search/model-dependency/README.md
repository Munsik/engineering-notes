# 모델 의존성과 교체 실험

[9.6.0 후속 실험](../../replay/) · 두 로컬 모델 사이에서 65개 절의 재색인, alias 교체·복귀와 순위 검사를 반복했습니다.

[08. 모델 의존성과 교체](https://munsik.github.io/engineering-notes/search/08-model-dependency/)에 쓴 실험입니다. `dot_product`의 unit length 허용 범위, 기본 endpoint, 같은 차원과 다른 차원으로 `inference_id`를 바꿀 때, reindex와 alias 전환, 모델이 다른 두 index를 함께 검색할 때를 확인합니다.

## 파일

- `run_in_kibana.js`: 실험 실행과 정리
- `results/ech-9.5.5.json`: 실측 결과와 환경

## 환경

Elastic Cloud Hosted 9.5.5, EIS.

## 실행

Kibana에 로그인한 브라우저의 개발자 도구 콘솔에 `run_in_kibana.js`를 붙여 넣어 실행합니다.
