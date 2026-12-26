# 분모와 대상을 바꿔 보는 검산

저장소 루트에서 Python 3.14.2로 `python3 -IB labs/editorial-103/decision-inputs/check.py`를 실행한다. 네트워크를 쓰지 않는다. [첫 출력](run1.txt)과 [둘째 출력](run2.txt)은 021c103의 동일 입력을 두 곳에 별도로 복사한 뒤 실행한 결과다. 바이트 차이는 없다. 출력 첫 열은 과거 자료의 회차다.

- replay/results의 udp 두 속도에서 송신, 최종 수신 대비 ACK, 고유 저장, 전체 저장, 송신 대비 고유 저장 백분율을 비교한다. 500에서는 두 번째 회차 순번 1950~2079가 중복됐다.
- data/storage-footprint의 base에서 보관 기간을 두 배로 늘리는 가정이다. 원래 압축 설정만 분모로 바꿔 현재 primary 대비 비율을 비교한다.
- repeat-96의 성공 구간 1~10에서 빠진 두 ID를 바꾼다. 관측 벡터는 고유 순번, 저장 수, 중복된 순번 수, 누락 수, 초과 사본 수다. ech-ml의 확정 12건은 임계값 이상인 최초·종료 점수 개수를 센다.
- search의 s23에서 저장된 세 번째 순위 목록의 앞 네 절과 정답 ID를 대조한다. 입력 한도 3과 4에서 남는 절 ID를 출력한다. 절 중간에서 잘리는 경우와 실제 생성 결과는 평가하지 않는다.

데이터 설계 06과 검색 03은 이 코드와 별도로 [배열](../clock-and-arrays/), [저장 ID](../keep-matches/), [원문](../source-and-retry/), [행 제한](../esql-limits/), [부분 결과](../partial-results/), [인덱스와 필터](../index-and-filter/)의 저장된 응답 검사를 각각 두 사본에서 수행했다. 각 README의 오프라인 명령만 사용했다. 모든 검산은 기존 관측에 대한 사후 비교다. [편별 판단과 한계](../../../planning/reviews/evidence-103/batch64-review.md)를 함께 본다.
