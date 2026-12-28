# 배포 대상과 구간 경계 대조

[English](README.md)

[Plan](plan.ko.md) · [1](run1.json) · [2](run2.json) · [Runner](../field-visibility/trial.py) · [Offset](https://www.elastic.co/docs/reference/aggregations/search-aggregations-bucket-datehistogram-aggregation)

이 폴더에서 `python3 -B check.py`로 두 원본을 확인한다. 새 실행에는 결과 파일이 없는 별도 사본, Docker와 로컬 9.6.0 이미지, 작업 폴더의 analysis-nori-9.6.0.zip이 필요하다. Python 3.10 이상에서 `python3 -B check.py --capture`를 실행한다. 실행기가 플러그인 해시를 검사하며 두 시험에서 Nori는 사용하지 않는다. 각 오프라인 노드는 Basic, CPU 1개, 메모리 3400 MiB와 힙 768 MiB를 쓴다. `python3 -B historical.py`는 기존 정책 변경, 교체와 ML 결과만 따로 재계산한다.

새 두 회차의 상태 코드와 결과값 차이는 없었다. 두 건씩 조회한 세 합성 집합 중 두 번째에서만 b가 빠졌다. 15분 집계 경계를 10분 옮기자 가장 높은 평균이 70ms에서 100ms로 바뀌고 복원하면 70ms가 됐다. 두 시험 모두 Fleet이나 ML 작업을 실행하지 않았다.
