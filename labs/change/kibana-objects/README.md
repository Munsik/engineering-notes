# 05. Kibana 객체 export, import

[9.6.0 후속 실험](../../replay/) · Data View 1개를 새 space 두 쌍에서 반복 import했습니다. overwrite를 사용해도 다른 space의 ID 보존을 전제하지 마세요. 개행 없는 NDJSON도 객체 수로 셉니다.

환경 변수 `KIBANA_URL`, `KIBANA_API_KEY`, `SPACE`를 정하고 실행합니다.

| 파일 | 하는 일 |
| --- | --- |
| [`export-saved-objects.sh`](export-saved-objects.sh) | 지정한 타입의 saved objects를 관련 객체까지 NDJSON으로 export |
| [`import-saved-objects.sh`](import-saved-objects.sh) | `overwrite=true`로 import하고, 오류가 있으면 실패로 끝남 |
| [`kibana-objects.console`](kibana-objects.console) | ID를 지정한 data view 생성, space 간 복사에서 기존 대상 덮어쓰기. 응답의 destinationId 확인 |

export 결과의 `coreMigrationVersion`, `typeMigrationVersion`은 지우지 않습니다. 더 오래된 Kibana로는 import할 수 없습니다.
