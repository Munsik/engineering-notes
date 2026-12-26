# 파이프라인 수와 결과가 알려진 요청 수

[English](README.md) · [1](run1.json) · [2](run2.json) · [계획 / Plan](plan.ko.md) · [Python](compare.py)

이 디렉터리에서 Python 3으로 저장된 요청과 응답을 검증한다.

```sh
python3 -B compare.py
```

다시 실행하려면 labs/editorial-103을 별도 경로에 복사하되 이 폴더의 결과 두 개는 제외한다. Docker와 [trial.py](../field-visibility/trial.py)가 지정한 로컬 Elasticsearch 9.6.0 이미지를 준비하고 여기서 `python3 -B compare.py --capture`를 실행한 뒤 다시 검증한다. Trial 노드를 하나씩 띄웠다. 각 노드는 CPU 1개, 메모리 3400 MiB, 힙 768 MiB를 썼고 외부 네트워크를 차단했다. 각 파일에 이미지 ID, 아키텍처, Python 버전, 순서대로 보낸 HTTP 요청과 응답을 기록했다.

- 설명은 line-a에만 있다. 두 번 모두 line-a와 line-b가 보이다가 응답 필터를 적용하면 line-a만 남고 해제하면 둘 다 돌아왔다. 과거 총수를 복원하거나 업그레이드한 실험은 아니다.
- 2라인 합성 문서 두 개에서 (성공, 실패, 표시 백분율)은 (2,0,0), (0,0,0), (1,1,50), (2,0,0)이었다. 두 건이 모두 미상이면 코드가 0을 반환해도 실패율은 정의되지 않는다. terms 버킷 하나에서 A2 계산식만 시험했다. APM 데이터 피드, ML 작업과 제어기는 실행하지 않았다.

두 회차에서 위 ID와 건수, 백분율의 차이는 없었다. 처리 시간은 비교하지 않았다.
