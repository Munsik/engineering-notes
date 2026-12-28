# 오래된 데이터 실측

[05. 오래된 데이터는 어디에 보관하고 어떻게 조회할 것인가](https://munsik.github.io/engineering-notes/data/05-tiers-and-retention/)의 수치를 만든 실험 자료입니다.

| 단계 | 실행 | 결과 파일 |
| --- | --- | --- |
| repository 등록, 100만 건 적재, snapshot, fully/partially mount | `python3 run.py setup` | `results/setup.jsonl` |
| regular, fully mounted, partially mounted 조회 지연 | `python3 run.py latency 1`, 노드 재시작 뒤 `latency 2` | `results/latency.jsonl`, `cache_stats.jsonl` |
| `_tier`로 frozen 제외(Query DSL, ES\|QL `filter`) | `python3 run.py tier` | `results/tier.jsonl` |
| partially mounted 데이터를 regular index로 복원 | `python3 run.py restore` | `results/restore.jsonl` |
| ILM을 초 단위로 줄여 hot에서 frozen 전환 | `python3 run.py ilm` | `results/ilm.jsonl` |
| 보완 실측: S3 repository(ECH 9.5.5)에서 같은 조회 지연, frozen shard를 쓸 수 없을 때의 검색 | Kibana 콘솔에서 `ech_s3.js` | `results/latency_ech_s3.jsonl` |

## 실행 환경

| 항목 | 값 |
| --- | --- |
| Elasticsearch | 9.5.5 tarball, 단일 노드(모든 역할), JVM heap 1GB, trial 라이선스 |
| `elasticsearch.yml` | `path.repo: ["/home/claude/repo"]`, `xpack.searchable.snapshot.shared_cache.size: 1gb` |
| repository | `fs` 타입, 같은 디스크 |
| 실행일 | 2026-11-26 |

## 주의

- 로컬 `fs`의 `first_ms`와 `repeat_p50_ms`는 Python 클라이언트 왕복 시간입니다. 2026-12-04 서울 ECH 9.5.5의 S3 기록에서 `first_took`과 `rep_took_p50`은 서버 처리 시간이고, `first_wall`과 `rep_wall_p50`은 Kibana 콘솔 경유 시간입니다. 서로 다른 경로의 숫자를 빼서 저장소 지연으로 해석할 수 없습니다.
- 캐시 `writes`는 쓰기 횟수입니다. ECH 두 번째 회차의 증가분을 구하려면 첫 회차 종료 값을 빼야 합니다. 1회차 시작 값은 저장돼 있지 않습니다. [두 언어 표와 원본 대조](../../editorial-103/timings.py)는 저장소 루트에서 `python3 -B labs/editorial-103/timings.py`로 실행합니다.
- dedicated frozen node가 아니면 shared cache 기본값이 0이라 `xpack.searchable.snapshot.shared_cache.size`를 직접 잡아야 partially mounted index가 할당됩니다.
- frozen shard를 쓸 수 없을 때의 검색 결과 비교는 `ech_s3.js`의 `unavailable()`로 ECH에서 했습니다(frozen node 재시작 대신 shard를 할당되지 않은 상태로 만듦).
