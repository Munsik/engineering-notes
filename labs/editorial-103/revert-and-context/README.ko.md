# 하루치 결과 복원과 매뉴얼 한 절 추가

[English](README.md) · [비교 전 기준](plan.ko.md)

여기서 Python 3.10 이상으로 `python3 -B restore.py`와 `python3 -B context.py`를 차례로 실행하면 저장한 요청과 원본을 대조한다. 판단은 답과 레코드를 읽고 내린다. 새 실행은 저장소 구조를 유지한 별도 사본에서 해당 번호별 출력 파일이 없는 상태로 --capture를 붙인다.

- restore.py는 ../forecast-and-limits/trial.py의 Docker 실행기와 로컬 Elasticsearch 9.6.0 이미지를 쓴다. 외부망을 끈 새 Trial 노드에서 기본 메모리 한도로 작업을 열 때 HTTP 429가 발생했다. 보관한 두 회차 모두 16 MB로 지정했다. UTC 2026년 1월 1일 0시부터 192시간 중 마지막 24시간에 시작 후 175시간의 급증이 포함되는지 비교했다. 두 번 모두 복원 전과 재처리 후 같은 확정 레코드 4건, 삭제 옵션을 켠 복원 직후와 초기화 후 각각 0건이다. Web logs에서 빠진 관측을 소급해 채울 수 없다.
- context.py는 로컬 Ollama의 gemma4:latest를 사용한다. 회차별 모델 해시를 확인한다. ../../search/retrieval-layer의 합성 문서로 입력을 구성하고 검색은 실행하지 않는다. 기본 시간을 명시해 묻고 2절도 준 조건에서만 두 번 모두 4시간을 답했다. 이 표본으로 성공률이나 Hosted 응답의 원인을 판단할 수 없다.

`python3 -B reading.py`로 첫 문단(609eb94)과 수정본의 질문 해시를 확인한다. 첫 응답은 first1/2.jsonl에 남겼다. 날짜 표기 수정 후의 시험은 dates1·2에 기록했다. 다시 시험할 때는 first와 reading을 유지하고 dates1/2.jsonl이 없는 사본에서 --capture를 붙인다. 두 글의 발췌문을 언어별로 같은 로컬 모델에 두 번씩 질문했다. 첫 시험 뒤 한국어는 고정하고 영어만 수정했다. 실제 독자 시험은 아니다.
