// 홈의 "다음에 쓸 글" 목록입니다. 아직 발행하지 않은 주제를 쓰려는 순서대로 둡니다.
//
// - 순서와 제목은 planning/ROADMAP.md의 진행 단계와 TO-DO를 따릅니다. ROADMAP을 바꾸면 여기도 같이 바꿉니다.
// - 글을 발행하면 그 주제를 이 목록에서 뺍니다. 그룹의 주제가 모두 빠지면 그룹도 지웁니다.
// - area는 주제가 속할 영역의 dir(src/site-areas.mjs)입니다. 공개 영역이 둘 이상일 때만 화면에 영역 이름이 함께 나옵니다.
// - axis는 홈 컬렉션 카드와 같은 문제 축 이름입니다.
// - collection은 이미 공개한 컬렉션에 글을 더할 때만 그 폴더(src/site-areas.mjs의 컬렉션 dir)를 씁니다.
//   새 컬렉션이면 비워 두고 name에 컬렉션 이름을 씁니다.
// - en: 영어 홈에 보이는 axis, name, topics. 주제를 바꾸면 en도 같이 바꿉니다.
// - 날짜나 완료 시점은 적지 않습니다. 보류한 주제(ROADMAP의 `보류`)도 넣지 않습니다.
export const upcomingTopics = [
  {
    area: 'elastic',
    axis: '탐지와 알림',
    collection: 'ml/anomaly-detection',
    topics: ['켜 놓은 anomaly detection을 운영 루프에 정착시키기', 'job이 수백 개를 넘을 때의 운영'],
    en: {
      axis: 'Detection and alerting',
      name: 'Anomaly Detection in Production',
      topics: ['Keeping anomaly detection useful after go-live', 'Running hundreds of jobs'],
    },
  },
  {
    area: 'elastic',
    axis: '탐지와 알림',
    name: 'Alerting 설계',
    topics: ['alert가 오지 않으면 정상이라고 믿을 수 있게 만드는 alerting 설계'],
    en: { axis: 'Detection and alerting', name: 'Alerting design', topics: ['Alerting you can trust: no alert really means nothing is wrong'] },
  },
  {
    area: 'elastic',
    axis: '검색',
    collection: 'search',
    topics: [
      'semantic search와 RAG 검색 계층 구성: chunking, embedding, hybrid',
      '검색 결과를 LLM context로 조립하기',
      'embedding, LLM 제공자가 바뀌어도 버티는 검색 설계',
      'Agent Builder와 Workflows를 프로덕션에 올릴 때',
    ],
    en: {
      axis: 'Search',
      name: 'Measuring and improving search quality',
      topics: [
        'Building the retrieval layer for semantic search and RAG: chunking, embeddings, hybrid',
        'Assembling search results into LLM context',
        'Search design that holds up when you switch embedding or LLM providers',
        'Running Agent Builder and Workflows in production',
      ],
    },
  },
  {
    area: 'elastic',
    axis: '보안과 접근 통제',
    name: '보안과 접근 통제',
    topics: ['역할과 space 설계', 'DLS와 FLS로 문서와 필드 가리기', 'audit log 설계와 보관', '보안성 심의 질문에 답하는 방법'],
    en: {
      axis: 'Security and access control',
      name: 'Security and access control',
      topics: ['Designing roles and spaces', 'Hiding documents and fields with DLS and FLS', 'Designing and retaining audit logs', 'Answering security review questions'],
    },
  },
];
