# 개인별 급증과 UDP 복구의 독해

저장소 루트에서 R="$PWD/labs/editorial-103/reader/retest103"로 두고 비어 있는 별도 작업 폴더에서 `python3 -B "$R/retest.py" revision`을 실행한다. 기존 reader의 로컬 모델과 transfer의 질문을 사용한다. 두 쌍의 자유 응답, 제한 단답, 설명, 제약 없는 단답을 각각 두 번 보존한다. 앞 세 형식의 첫 회차만 기존 집계에 교체했다. 실제 독자 시험은 아니다. [판정 근거](../../../../planning/reviews/evidence-103/batch103-review.md)

first는 57625fe, revision은 89df0a9의 결과다. 각 커밋의 원고와 같은 검사 코드를 사용해 별도 폴더에서 재현하고 첫 판의 출력 폴더를 first로 구분한다. 전체 집계는 revision의 1회차를 쓴다.
