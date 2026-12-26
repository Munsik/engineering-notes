# Elasticsearch 9.6.0 · 요청 조건별 결과 / Request boundaries

[입력과 판정식 / Cases](cases.py) · [1회 / Run 1](run1.ndjson) · [2회 / Run 2](run2.ndjson) · [환경과 명령 / Reproduction](../README.md#repeat)

두 회차 모두 같은 결과를 얻었습니다. 각 비교에서는 앞 단계에서 만든 데이터만 사용했습니다. 아래 번호는 두 파일의 행 번호입니다. All comparisons produced the same listed outcomes in both runs.

| 행 / Lines | 바꾼 조건 | Observed in each run |
|---|---|---|
| 4–13 | 요청 pipeline 생략, 직접 지정, 비활성화 | Unset → base + last. Explicit → override + last. `_none` → last only. |
| 14–20 | 문서 수, 값 수, 필드가 있는 문서 수 | 3 rows, 4 values, 2 documents with at least one value. The scalar inequality query on line 20 returned zero. |
| 21–28 | 동일 ID 1개가 있을 때 create와 기본 쓰기 | Two new IDs each. With create, one conflict preserved 99. With default overwrite, one update restored 1. Both totals were 3. |
| 29–36 | 길이 제한 3, 초과·누락·null | Only abc matched exists. Only abcd contributed an ignored field name. The original abcd survived in source. |
| 37–46 | 첫 페이지 뒤 2번 문서 추가 | Both cursors started at 1. A PIT kept the next ID at 3. A live search returned 2. |
| 47–49 | bucket 상한 2에서 2개와 3개 요청 | Two buckets succeeded. Three returned 400 due to the bucket limit. |

첫 요청에서 열어 둔 PIT가 반영하는 범위와 조회 시점이 다른 결과를 구분합니다. 값의 길이는 ASCII로만 비교했습니다. No Unicode boundary, production sizing, sustained load or delivery guarantees were tested.
