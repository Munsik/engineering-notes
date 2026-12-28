// Stable keys are shared by both languages. Changing a label must not break a link.
export const articleTags = {
  ingest: { ko: '수집·전송', en: 'Data ingestion and delivery' },
  modeling: { ko: '데이터 모델링', en: 'Data modeling' },
  performance: { ko: '성능·사이징', en: 'Performance and sizing' },
  storage: { ko: '저장·보존', en: 'Storage and retention' },
  changes: { ko: '변경·업그레이드', en: 'Changes and upgrades' },
  incidents: { ko: '장애 대응', en: 'Incident response' },
  search: { ko: '검색 품질', en: 'Search quality' },
  korean: { ko: '한국어 검색', en: 'Korean search' },
  rag: { ko: 'RAG', en: 'RAG' },
  agents: { ko: 'AI 에이전트', en: 'AI agents' },
  anomalies: { ko: '이상 탐지', en: 'Anomaly detection' },
  alerts: { ko: '탐지·알림', en: 'Detection and alerting' },
  access: { ko: '접근 제어', en: 'Access control' },
  protection: { ko: '데이터 보호', en: 'Data protection' },
  audit: { ko: '감사·검증', en: 'Audit and verification' },
  automation: { ko: '운영 자동화', en: 'Operations automation' },
};

export const tagKeys = Object.keys(articleTags);
