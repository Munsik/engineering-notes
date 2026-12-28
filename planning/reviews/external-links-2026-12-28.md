# 외부 링크 첫 점검 · 2026-12-28

기준 커밋은 [0b7283d8](https://github.com/Munsik/engineering-notes/commit/0b7283d83cc3dd1809393b78cafe083d2113dd56)입니다. 한영 Markdown과 MDX에서 추출한 링크 7101곳을 대조했습니다. www.elastic.co 주소는 806개이며 이 중 문서의 특정 위치를 지정한 링크는 31개입니다. 아래 파일 위치는 이 커밋의 src/content/docs 기준입니다.

매월 1일 오전 10시 23분(한국 시각)에 점검합니다. 수동 실행은 Actions에서 Check external references를 선택하거나 저장소 루트에서 다음 명령으로 실행합니다. Node 24와 전체 Git 이력을 사용합니다.

    npm ci
    node --test scripts/check-external.test.mjs
    node scripts/check-external.mjs /tmp/engineering-notes-links.json

HTTP 404·410이나 Elastic 문서에서 찾지 못한 앵커가 있으면 점검 작업이 실패합니다. 일시적인 접속 제한은 따로 기록합니다. 이 작업은 일반 PR 검사나 사이트 배포를 차단하지 않습니다. 이동·오류 항목은 실행 요약에서 보고, 전체 결과는 해당 실행의 external-links 아티팩트에서 확인합니다.

## 외부 링크 점검

중복 제외 1800개 · 깨짐 0 · 앵커 없음 0 · 확인 못 함 4 · 이동 28 · 정상 906 · Git 객체 확인 862

404·410만 깨짐으로 분류합니다. Git은 이 저장소의 해당 커밋에서 경로와 객체 유형을 확인한 결과입니다.
이동한 주소는 내용까지 같다는 뜻이 아닙니다. 원고 수정 전 최종 주소의 내용을 확인하세요.

| 판정 | 응답 | 원래 주소 | 최종 주소 | 원고와 줄 번호 |
| --- | --- | --- | --- | --- |
| 확인 못 함 | 403 | https://insiderthreat.mitre.org/wp-content/uploads/2024/06/MITREInTResearchSolutions-CyberUAM2023Analyses-24-1647_2024-05-24.pdf | — | en/security-detection/01-what-to-detect.md:281<br>security-detection/01-what-to-detect.md:280 |
| 확인 못 함 | TimeoutError | https://www.cyber.gov.au/publication/priority-logs-for-siem-ingestion-practitioner-guidance | — | en/security-detection/01-what-to-detect.md:279<br>security-detection/01-what-to-detect.md:278 |
| 확인 못 함 | 999 | https://www.linkedin.com/in/munsik-kim-69a9ab144 | — | about/index.md:31<br>en/about/index.md:32<br>en/index.mdx:25<br>index.mdx:24 |
| 확인 못 함 | 403 | https://www.sciencedirect.com/science/article/abs/pii/S0167404826003561 | — | en/security-detection/01-what-to-detect.md:281<br>security-detection/01-what-to-detect.md:280 |
| 이동 | 200 | https://ai.google.dev/gemma/docs/embeddinggemma/model_card_2 | https://gemma.ai/models/embeddinggemma/model-card-v2/ | en/search/08-model-dependency.md:157<br>search/08-model-dependency.md:160 |
| 이동 | 200 | https://discuss.elastic.co/c/announcements/security-announcements.rss | https://discuss.elastic.co/c/announcements/security-announcements/31.rss | change/09-security-advisory.md:24<br>en/change/09-security-advisory.md:21 |
| 이동 | 200 | https://docs.nginx.com/nginx/admin-guide/load-balancer/tcp-udp-load-balancer/ | https://docs.f5.com/nginx/admin-guide/load-balancer/tcp-udp-load-balancer/ | en/ingest/04-syslog-udp.md:175<br>en/ingest/04-syslog-udp.md:297<br>ingest/04-syslog-udp.md:178<br>ingest/04-syslog-udp.md:300 |
| 이동 | 200 | https://docs.nginx.com/nginx/admin-guide/load-balancer/udp-health-check/ | https://docs.f5.com/nginx/admin-guide/load-balancer/udp-health-check/ | en/ingest/04-syslog-udp.md:191<br>ingest/04-syslog-udp.md:194 |
| 이동 | 200 | https://www.elastic.co/docs/api/doc/elasticsearch/operation/operation-cat-allocation | https://www.elastic.co/docs/api/elasticsearch/operation/operation-cat-allocation | en/operations/08-recoverability.md:171<br>operations/08-recoverability.md:178 |
| 이동 | 200 | https://www.elastic.co/docs/api/doc/elasticsearch/operation/operation-cluster-get-component-template | https://www.elastic.co/docs/api/elasticsearch/operation/operation-cluster-get-component-template | change/03-managed-assets.md:112<br>en/change/03-managed-assets.md:105 |
| 이동 | 200 | https://www.elastic.co/docs/api/doc/elasticsearch/operation/operation-cluster-health | https://www.elastic.co/docs/api/elasticsearch/operation/operation-cluster-health | en/operations/08-recoverability.md:53<br>operations/08-recoverability.md:58 |
| 이동 | 200 | https://www.elastic.co/docs/api/doc/elasticsearch/operation/operation-cluster-put-component-template | https://www.elastic.co/docs/api/elasticsearch/operation/operation-cluster-put-component-template | change/03-managed-assets.md:16<br>change/03-managed-assets.md:37<br>change/03-managed-assets.md:112<br>en/change/03-managed-assets.md:13<br>en/change/03-managed-assets.md:32<br>en/change/03-managed-assets.md:105 |
| 이동 | 200 | https://www.elastic.co/docs/api/doc/elasticsearch/operation/operation-cluster-put-settings | https://www.elastic.co/docs/api/elasticsearch/operation/operation-cluster-put-settings | en/operations/08-recoverability.md:123<br>operations/08-recoverability.md:128 |
| 이동 | 200 | https://www.elastic.co/docs/api/doc/elasticsearch/operation/operation-indices-rollover | https://www.elastic.co/docs/api/elasticsearch/operation/operation-indices-rollover | change/03-managed-assets.md:69<br>en/change/03-managed-assets.md:62 |
| 이동 | 200 | https://www.elastic.co/docs/api/doc/elasticsearch/operation/operation-indices-simulate-index-template | https://www.elastic.co/docs/api/elasticsearch/operation/operation-indices-simulate-index-template | change/03-managed-assets.md:37<br>change/03-managed-assets.md:59<br>en/change/03-managed-assets.md:32<br>en/change/03-managed-assets.md:52 |
| 이동 | 200 | https://www.elastic.co/docs/api/doc/elasticsearch/operation/operation-ingest-put-pipeline | https://www.elastic.co/docs/api/elasticsearch/operation/operation-ingest-put-pipeline | change/03-managed-assets.md:37<br>en/change/03-managed-assets.md:32 |
| 이동 | 200 | https://www.elastic.co/docs/api/doc/elasticsearch/operation/operation-ingest-simulate | https://www.elastic.co/docs/api/elasticsearch/operation/operation-ingest-simulate | change/03-managed-assets.md:16<br>change/03-managed-assets.md:37<br>change/03-managed-assets.md:43<br>en/change/03-managed-assets.md:13<br>en/change/03-managed-assets.md:32<br>en/change/03-managed-assets.md:38 |
| 이동 | 200 | https://www.elastic.co/docs/api/doc/elasticsearch/operation/operation-ml-get-job-stats | https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-get-job-stats | en/ml/anomaly-detection/10-operating-loop.md:311<br>ml/anomaly-detection/10-operating-loop.md:318 |
| 이동 | 200 | https://www.elastic.co/docs/api/doc/elasticsearch/operation/operation-ml-get-records | https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-get-records | en/ml/anomaly-detection/09-manufacturing-aiops.md:1975<br>ml/anomaly-detection/09-manufacturing-aiops.md:1979 |
| 이동 | 200 | https://www.elastic.co/docs/api/doc/elasticsearch/operation/operation-search | https://www.elastic.co/docs/api/elasticsearch/operation/operation-search | change/06-dashboards-as-code.md:78<br>en/change/06-dashboards-as-code.md:75 |
| 이동 | 200 | https://www.elastic.co/docs/api/doc/elasticsearch/operation/operation-security-invalidate-api-key | https://www.elastic.co/docs/api/elasticsearch/operation/operation-security-invalidate-api-key | access/04-api-keys.md:53<br>access/05-security-review.md:95<br>en/access/04-api-keys.md:50<br>en/access/05-security-review.md:94 |
| 이동 | 200 | https://www.elastic.co/docs/api/doc/elasticsearch/operation/operation-slm-execute-lifecycle | https://www.elastic.co/docs/api/elasticsearch/operation/operation-slm-execute-lifecycle | en/operations/08-recoverability.md:103<br>operations/08-recoverability.md:108 |
| 이동 | 200 | https://www.elastic.co/docs/api/doc/elasticsearch/operation/operation-slm-put-lifecycle | https://www.elastic.co/docs/api/elasticsearch/operation/operation-slm-put-lifecycle | en/operations/08-recoverability.md:77<br>operations/08-recoverability.md:82 |
| 이동 | 200 | https://www.elastic.co/docs/api/doc/elasticsearch/operation/operation-snapshot-get | https://www.elastic.co/docs/api/elasticsearch/operation/operation-snapshot-get | en/operations/08-recoverability.md:81<br>operations/08-recoverability.md:86 |
| 이동 | 200 | https://www.elastic.co/docs/api/doc/elasticsearch/operation/operation-snapshot-restore | https://www.elastic.co/docs/api/elasticsearch/operation/operation-snapshot-restore | en/operations/08-recoverability.md:97<br>operations/08-recoverability.md:102 |
| 이동 | 200 | https://www.elastic.co/docs/api/doc/elasticsearch/operation/operation-snapshot-verify-repository | https://www.elastic.co/docs/api/elasticsearch/operation/operation-snapshot-verify-repository | en/operations/08-recoverability.md:81<br>operations/08-recoverability.md:86 |
| 이동 | 200 | https://www.elastic.co/docs/deploy-manage/security/logging-configuration/enabling-audit-logs | https://www.elastic.co/docs/deploy-manage/monitor/stack-audit-logging/enabling-audit-logs | access/03-audit-log.md:28<br>change/01-change-map.md:107<br>en/access/03-audit-log.md:25<br>en/change/01-change-map.md:102 |
| 이동 | 200 | https://www.elastic.co/docs/explore-analyze/alerts-cases/alerts/alerting-setup | https://www.elastic.co/docs/explore-analyze/alerting/alerts/alerting-setup | change/05-kibana-objects.md:81<br>en/change/05-kibana-objects.md:74 |
| 이동 | 200 | https://www.elastic.co/docs/explore-analyze/alerts-cases/alerts/create-manage-rules | https://www.elastic.co/docs/explore-analyze/alerting/alerts/create-manage-rules | change/05-kibana-objects.md:107<br>en/change/05-kibana-objects.md:100 |
| 이동 | 200 | https://www.elastic.co/docs/reference/elasticsearch/plugins/listing-removing-updating | https://www.elastic.co/docs/reference/elasticsearch/command-line-tools/elasticsearch-plugin | change/07-cluster-config.md:103<br>en/change/07-cluster-config.md:98 |
| 이동 | 200 | https://www.elastic.co/docs/reference/enrich-processor/pipeline-processor | https://www.elastic.co/docs/reference/ingest-processor/pipeline-processor | change/03-managed-assets.md:41<br>en/change/03-managed-assets.md:36 |
| 이동 | 200 | https://www.elastic.co/docs/reference/enrich-processor/set-processor | https://www.elastic.co/docs/reference/ingest-processor/set-processor | change/03-managed-assets.md:41<br>change/04-data-definitions.md:58<br>en/change/03-managed-assets.md:36<br>en/change/04-data-definitions.md:52 |
