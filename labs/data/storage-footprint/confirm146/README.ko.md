# 로그 저장 방식 재확인

[English](README.md) · [시험 계획과 철회 기준](PLAN.md) · [기존 실험](../README.md) · [기존 결과](../results/)

기존 측정은 사양이 다른 두 머신에서 tarball로 진행했습니다. 이번 확인은 Elasticsearch 9.5.5와 9.6.0의 로컬 HTTP 응답, 개별 지연, 요청 본문의 해시와 실행 환경을 기록합니다. 이 폴더에는 절차와 코드가 있습니다. 결과를 판단하려면 각 시험에서 두 회차를 모두 수집하고 오프라인으로 대조해야 합니다.

## 실행 전 준비

신뢰하는 저장소 사본에서 `labs/data/storage-footprint/` 바로 아래에 이 파일들을 담은 새 폴더를 둡니다. 기존 [run.py](../run.py), [fidelity.py](../fidelity.py), [콘솔 기록](../columnar-96.console)과 [생성기](../../../_datagen/loggen.py)는 그대로 둡니다. 실행기가 원본 해시를 확인합니다. 첫 측정 전에 계획과 수집 코드를 고정합니다. 두 회차에 같은 Python과 requests를 사용합니다. Python 3.11 이상을 권합니다.

로컬 Docker CLI와 Unix 소켓을 사용합니다. 공식 이미지 `docker.elastic.co/elasticsearch/elasticsearch:9.5.5`와 `docker.elastic.co/elasticsearch/elasticsearch:9.6.0`가 로컬에 있어야 합니다. 실행기는 이미지를 내려받지 않습니다. 매번 CPU 1개, 컨테이너 메모리 3 GiB, JVM heap 1 GiB인 일회용 노드를 만듭니다. 이 노드의 HTTP 인증을 끄므로 사용자 한 사람만 쓰는 신뢰할 수 있는 머신에서 실행하세요. 루프백 주소의 임시 포트만 공개합니다. 다른 장비로 포트를 전달하지 마세요. 외부 접속 정보나 호스트 쓰기 볼륨을 넣지 않습니다. 다른 부하 시험을 함께 돌리지 마세요.

기존 클러스터의 주소를 받는 옵션은 없습니다. 크기 비교 과정에서 실행기가 만든 스트림과 템플릿만 지우고 종료 시 자신이 만든 컨테이너와 익명 볼륨을 정리합니다. 강제로 종료했다면 남은 컨테이너의 ID부터 확인하세요.

## 새로 측정하기

이 폴더에서 아래 명령을 순서대로 실행합니다. 기존 결과와 분리된 임시 폴더를 만듭니다.

```sh
set -eu
out="$(mktemp -d)"
printf '%s\n' "$out"
for phase in checks matrix
do
  for version in 9.5.5 9.6.0
  do
    prefix="$out/$phase-$version"
    python3 -B capture.py "$phase" "$version" 1 "$prefix-1"
    python3 -B capture.py "$phase" "$version" 2 "$prefix-2"
    python3 -B verify.py "$prefix-1" "$prefix-2" > "$prefix-summary.json"
  done
done
```

동작만 먼저 확인할 때는 첫 반복문에 `checks`만 남깁니다. 용량과 지연은 `matrix`로 나누어 실행할 수 있습니다. 각 단계와 버전마다 완료한 두 회차가 필요합니다. 출력 위치가 이미 있으면 실행하지 않습니다. 화면에 나온 경로를 기록하고 확인한 원본을 보존할 곳으로 옮깁니다. 요약은 각 회차 폴더 밖에 둡니다. 실패한 회차도 지우지 말고 계획 수정 사유와 함께 남깁니다. 새 실행에는 다른 경로를 씁니다. 중간에 실패한 기록을 정상 회차에 섞지 않습니다.

## 확인할 근거

- `checks`는 Basic과 Trial이 각각 활성화된 뒤 일반 인덱스와 템플릿의 실제 설정, 매핑 추가 여부, 정렬과 원문을 비교합니다. Trial에서는 기존 원문 비교의 네 가지 설정을 확인합니다. 9.6.0 Trial에서는 기존 콘솔 요청을 로컬 환경에 맞춰 재현하고 `index`와 `ignore_above`를 따로 바꿔 3개 길이에서 검사합니다. 긴 값에 관한 [Columnar 문서](https://www.elastic.co/docs/reference/elasticsearch/columnar)와 예전 콘솔 주석에 차이가 있어 허용·거절 응답과 저장된 건수를 함께 확인합니다. ES|QL은 JSON 행을 받고 인덱스를 개별 조회하며 replica는 0개입니다. 기존 두 요청과 새 경계 시험 18건을 분리합니다. [LogsDB 설정](https://www.elastic.co/docs/manage-data/data-store/data-streams/logs-data-stream-configure)과 [인덱스 설정 조회](https://www.elastic.co/docs/api/elasticsearch/operation/operation-indices-get-settings)를 함께 봅니다.
- `matrix`는 회차마다 20개 스트림에 합성 로그 총 400만 건을 적재합니다. seed 42로 만들고 5,000건씩 보냅니다. 2회차에는 입력과 설정의 순서를 모두 뒤집습니다. 조회 80개 조합마다 3회 예열과 15회 측정을 진행해 회차당 예열 240건과 측정 1,200건을 기록합니다. 클라이언트 1개가 순차 요청하며 적재 시간에는 수집 작업도 들어갑니다. 서버가 응답한 시간과 클라이언트 경과 시간을 분리합니다. fields200과 longmsg에는 00:30 UTC 이후 자료가 없어 해당 범위 집계는 빈 결과만 검증합니다.
- `start.json`은 입력과 실행기의 해시를 남깁니다. 환경 파일과 노드 기록에는 이미지 ID, 클러스터 UUID, 빌드, 라이선스, JVM, 자원, 클라이언트 버전이 있습니다. 압축한 JSON Lines 각 행에는 요청의 이름, 본문 해시·길이, 메서드, 경로, UTC 시각, 클라이언트 경과 시간(ns), HTTP 상태, Warning 헤더와 JSON 응답이 있습니다. 대량 요청 본문은 생성기로 복원하며 응답에는 항목별 상태, 처리 결과, 대상, 실패한 샤드 수와 오류를 남깁니다. 두 문장 검색 입력은 [수집 코드](capture.py)에 있습니다. 합성 값과 로컬 클러스터 식별자가 들어가므로 공개 전 범위를 검토하세요.
- `python3 -B verify.py FIRST SECOND`는 외부 연결 없이 Python 표준 라이브러리로 파일 목록, 해시, 버전, 두 클러스터의 독립성, 입력과 결과를 대조합니다. `matrix.review`에는 주장을 철회할 항목, `drift`에는 편차, `baseline_comparison`에는 기준별 보관량 비율, `order_check`에는 동률과 순위 변화가 있습니다. 검증기가 정상 종료돼도 요약의 검토 항목은 남을 수 있습니다. 해시 변경, 응답 누락 또는 필수 조건 불일치에서는 중단합니다. 새 원본과 판정은 기존 요약과 따로 보존합니다.

## 예상 시간과 공간

다른 작업이 없는 머신에서 동작 확인용 노드 8개에 약 3~12분, 용량 비교 4회에 약 60~120분을 예상합니다. 기존 1회차의 적재 시간 합계는 9.5.5에서 254.9초, 9.6.0에서 184.3초였습니다. 통계 갱신 대기만 한 회차에 12초씩 두 번 × 20개 조합으로 480초입니다. 입력 생성, 병합, 조회, 압축과 재검산은 별도입니다. 이 값은 작업 계획용 추정치입니다. 클라우드 자원은 생성하지 않습니다.

시스템 임시 공간 2 GiB, 결과 보존 1 GiB, Docker 이미지 외에 디스크 5 GiB 이상을 여유로 두고 엔진의 디스크 사용 제한도 확인하세요. 기존 두 버전 1회차에서 병합 전 최대 크기는 약 194 MB였습니다. [강제 병합](https://www.elastic.co/docs/api/elasticsearch/operation/operation-indices-forcemerge) 중 샤드 크기의 세 배에 이르는 여유 공간이 필요할 수 있습니다. 쓰기를 끝낸 뒤 현재 backing index 하나만 병합하고 수집이 끝나면 해당 스트림을 삭제합니다. [필드별 디스크 사용량](https://www.elastic.co/docs/api/elasticsearch/operation/operation-indices-disk-usage)은 비용이 큰 추정 작업입니다. 저장량 비교에는 검증된 primary의 바이트 수와 문서 수를 사용합니다.

로컬 반복으로 과거 Hosted 9.5.5의 개별 서버 지연이나 Hosted 9.6.0의 원본 응답을 복원할 수 없습니다. 기존 한계를 두 언어에서 유지하고, Hosted 재시험은 별도 계획으로 다룹니다.
