// 홈 "최근 글"에 보이는 업데이트 기록입니다. 이미 공개한 글을 다시 측정하거나 내용을 바로잡았을 때 한 줄을 더합니다.
//
// - git 수정 이력은 오타, 링크 형식, 문체 정리까지 모두 남기 때문에 홈에 그대로 보여 주지 않습니다.
//   독자에게 알릴 만한 업데이트만 여기에 이유와 함께 적습니다. 글 파일(frontmatter)은 고치지 않습니다.
// - date: 업데이트를 공개한 날(한국 시간, YYYY-MM-DD)
// - note: 무엇을 왜 다시 했는지 한 줄. en은 영어 홈에 보입니다.
// - docs: 바뀐 글의 기본 id(한국어 id, src/lib/i18n.mjs). 영어 홈에는 영어 번역이 있는 글만 나옵니다.
// - 새 글은 여기에 적지 않습니다. 새 글은 git에 처음 들어간 날로 홈에 자동으로 나옵니다.
// - 최신 기록이 위로 오게 둡니다.
export const siteUpdates = [
  {
    date: '2026-12-14',
    note: '검토하면서 9.6 기준으로 사실을 바로잡고, 확인 필요로 남긴 내용을 9.6.0 소스로 확인',
    en: 'Corrected facts against 9.6 during review and resolved open questions from the 9.6.0 source',
    docs: [
      'data/03-storage-footprint',
      'data/05-tiers-and-retention',
      'ingest/01-choose-collector',
      'operations/01-daily-checks',
      'operations/06-expensive-queries',
      'ml/anomaly-detection/07-scenarios',
      'ml/anomaly-detection/09-manufacturing-aiops',
      'ml/anomaly-detection/10-operating-loop',
      'detection/01-trustworthy-alerting',
      'search/09-agents-in-production',
      'access/04-api-keys',
    ],
  },
  {
    date: '2026-12-14',
    note: 'Elastic Stack 9.6.0 출시 내용을 반영하고 다시 측정',
    en: 'Updated for the Elastic Stack 9.6.0 release and measured again',
    docs: [
      'data/03-storage-footprint',
      'operations/03-node-failure-triage',
      'change/03-managed-assets',
      'change/04-data-definitions',
      'change/06-dashboards-as-code',
      'change/08-major-upgrade',
      'ml/anomaly-detection/04-reading-results',
      'ml/anomaly-detection/06-operations',
      'ml/anomaly-detection/07-scenarios',
      'ml/anomaly-detection/08-hands-on-lab',
      'ml/anomaly-detection/09-manufacturing-aiops',
      'ml/anomaly-detection/10-operating-loop',
      'detection/01-trustworthy-alerting',
      'search/03-esql',
      'search/06-retrieval-layer',
    ],
  },
  {
    date: '2026-12-04',
    note: 'lab에서 다시 검증해 확인 필요로 남겨 둔 내용을 실측으로 채움',
    en: 'Re-ran the labs and replaced open questions with measured results',
    docs: [
      'data/02-merge-and-force-merge',
      'data/03-storage-footprint',
      'data/05-tiers-and-retention',
      'data/06-mappings-and-fields',
      'ingest/03-no-gap-ingest',
      'ingest/08-fleet-at-scale',
      'operations/06-expensive-queries',
      'change/01-change-map',
      'change/03-managed-assets',
      'change/04-data-definitions',
      'change/06-dashboards-as-code',
      'change/08-major-upgrade',
      'ml/anomaly-detection/01-job-design',
      'ml/anomaly-detection/02-bucket-span-and-data',
      'ml/anomaly-detection/05-noise-and-exceptions',
      'ml/anomaly-detection/06-operations',
      'ml/anomaly-detection/11-many-jobs',
      'search/02-query-dsl',
      'search/03-esql',
      'search/05-synonyms',
      'search/06-retrieval-layer',
      'access/01-roles-and-spaces',
      'access/03-audit-log',
      'access/05-security-review',
    ],
  },
];
