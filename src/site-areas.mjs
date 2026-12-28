// 사이트의 공개 구조입니다. sidebar, 홈, 글 위의 위치 표시, <title>, JSON-LD, llms.txt가 모두 이 목록을 따릅니다.
//
// 구조는 세 단계로 고정합니다: 영역 > 컬렉션 > 글.
// - 영역은 제품이나 실무 주제로 구분합니다. 예: Elastic Stack, 보안.
//   영역마다 개요 페이지(<dir>/index.md)가 있고, 그 title과 description이 sidebar와 홈에 그대로 쓰입니다.
// - 컬렉션은 그 영역 안에서 업무 문제 하나를 여러 글로 나눠 다룹니다. 이름과 설명은 컬렉션 index.md에서 읽습니다.
// - 컬렉션 안에 하위 그룹을 만들지 않습니다.
//
// 바꿀 때
// - 새 컬렉션: 컬렉션 index.md를 발행하고 해당 영역의 collections에 한 줄을 넣습니다.
//   순서는 planning/ROADMAP.md의 문제 축 순서이고, sidebar와 홈 카드가 같은 순서로 나옵니다.
// - 새 영역: 아래 맨 끝의 예시처럼 블록 하나를 추가하고 <dir>/index.md를 씁니다.
//   새 영역의 컬렉션은 URL이 섞이지 않게 영역 폴더 아래(<dir>/<collection>/)에 둡니다.
//   기존 Elastic Stack 컬렉션과 security-detection은 공개한 주소를 유지합니다.
// - 다른 파일(astro.config.mjs, 홈 index.mdx, 컴포넌트)은 고치지 않습니다.
// - 영역이나 컬렉션의 index.md가 draft면 production build에서 sidebar와 홈에서 자동으로 빠집니다.
//   영역을 draft로 둘 때는 그 영역의 컬렉션 index.md와 글도 draft로 둡니다. 그래야 RSS와 검색에도 나오지 않습니다.
//
// 필드
// - blurb: 홈 타일 소개(없으면 영역 설명), shortcuts: 타일 아래 선택 링크
// - axis: 홈 카드 위에 붙는 문제 축 이름(ROADMAP의 괄호 안 이름)
// - topic: JSON-LD, Markdown, RSS 등에서 제품과 주제를 연결하는 컬렉션 이름입니다.
// - en: 영어 페이지에 쓰는 axis와 topic(src/lib/i18n.mjs). 이름과 설명은 영어 index.md에서 읽습니다.
//
// id 규칙: 아래 find* 함수는 언어를 뺀 기본 id(한국어 id)를 받습니다. 영어 페이지 id는 baseIdOf()로 먼저 바꿉니다.
export const siteAreas = [
  {
    dir: 'elastic',
    blurb: { ko: '데이터 수집부터 검색과 운영까지', en: 'Data ingestion, search and operations' },
    shortcuts: [
      { path: 'elastic/#area-elastic', ko: '기술 지도', en: 'Series map' },
      { path: 'experiments/#hybrid-search', ko: '검색 비교 실습', en: 'Search lab' },
    ],
    // 홈 "확인한 버전" 띠가 글의 기준 블록에서 읽는 제품 버전 모양입니다(src/lib/site-activity.mjs).
    // Lucene 같은 다른 제품의 버전과 섞이지 않게 Elastic Stack 버전(9.x.y)만 읽습니다. 10.x가 나오면 여기를 넓힙니다.
    version: { pattern: /(?<![\d.])9\.\d+\.\d+(?![\d])/ },
    // 영역 개요의 기술 지도입니다. 데이터가 흐르는 순서대로 단계를 놓고, 단계마다 다루는 시리즈 dir를 적습니다.
    // - hint: 지도 위에 보이는 한 줄 안내(hintEn은 영어판)
    // - source: 맨 앞의 점선 상자(누를 수 없음)
    // - flow: 화살표로 잇는 단계. 배열 하나가 한 칸이고, 한 칸에 단계가 여럿이면 위아래로 쌓습니다.
    // - across: 지도 아래 가로로 넓게 놓는 단계(여러 단계에 걸치는 일)
    // 지도가 없는 영역은 이 필드를 빼면 됩니다. 그러면 시리즈 카드만 나옵니다.
    map: {
      hint: '데이터가 흐르는 순서대로 시리즈를 놓았습니다. 단계를 누르면 그 단계를 다루는 시리즈만 밝게 보입니다.',
      hintEn: 'Series are laid out in the order data flows. Select a stage to highlight the series that cover it.',
      source: { label: '데이터 소스', note: '서버, 장비, 애플리케이션', en: { label: 'Data sources', note: 'Servers, devices, applications' } },
      flow: [
        [{ label: '수집', collections: ['ingest'], en: { label: 'Ingest' } }],
        [{ label: '저장과 설계', collections: ['data'], en: { label: 'Storage and design' } }],
        [
          { label: '검색', collections: ['search'], en: { label: 'Search' } },
          { label: '탐지와 알림', collections: ['ml/anomaly-detection', 'detection'], en: { label: 'Detection and alerting' } },
        ],
      ],
      across: [
        [{ label: '운영', note: '클러스터를 안정적으로 유지하는 일', collections: ['operations'], en: { label: 'Operations', note: 'Keeping the cluster healthy' } }],
        [
          { label: '변경 관리', note: '모든 단계', collections: ['change'], en: { label: 'Change management', note: 'Every stage' } },
          { label: '보안과 접근 통제', note: '모든 단계', collections: ['access'], en: { label: 'Security and access control', note: 'Every stage' } },
        ],
      ],
    },
    collections: [
      { dir: 'data', axis: '설계', topic: 'Elasticsearch 데이터 설계', en: { axis: 'Design', topic: 'Elasticsearch data design' } },
      { dir: 'ingest', axis: '수집', topic: 'Elastic 데이터 수집', en: { axis: 'Ingest', topic: 'Elastic data ingestion' } },
      { dir: 'operations', axis: '운영', topic: 'Elasticsearch 안정성 운영', en: { axis: 'Operations', topic: 'Elasticsearch operations' } },
      { dir: 'change', axis: '변경 관리', topic: 'Elastic 변경 관리', en: { axis: 'Change management', topic: 'Elastic change management' } },
      {
        dir: 'ml/anomaly-detection',
        axis: '탐지와 알림',
        topic: 'Elasticsearch ML anomaly detection',
        en: { axis: 'Detection and alerting', topic: 'Elasticsearch ML anomaly detection' },
      },
      {
        dir: 'detection',
        axis: '탐지와 알림',
        topic: 'Kibana alerting 설계',
        en: { axis: 'Detection and alerting', topic: 'Kibana alerting design' },
      },
      { dir: 'search', axis: '검색', topic: 'Elasticsearch 검색', en: { axis: 'Search', topic: 'Elasticsearch search' } },
      {
        dir: 'access',
        axis: '보안과 접근 통제',
        topic: 'Elastic 보안과 접근 통제',
        en: { axis: 'Security and access control', topic: 'Elastic security and access control' },
      },
    ],
  },
  {
    dir: 'security',
    blurb: { ko: '보안 통제 설계와 탐지 결과 검증', en: 'Security controls and detection testing' },
    shortcuts: [
      { path: 'security/architecture/01-control-placement/#placement-lab', ko: '통제 위치 실습', en: 'Check placement' },
      { path: 'security-detection/01-what-to-detect/#rule-lab', ko: '룰 비교 실습', en: 'Compare rules' },
    ],
    collections: [
      {
        dir: 'security-detection',
        axis: 'SIEM · 보안 관제',
        topic: '보안 탐지 설계',
        en: { axis: 'SIEM · Security operations', topic: 'Security detection engineering' },
      },
      {
        dir: 'security/architecture',
        axis: '통제 위치와 업무 연속성',
        topic: '보안 아키텍처',
        en: { axis: 'Controls and continuity', topic: 'Security architecture' },
      },
      {
        dir: 'security/identity',
        axis: '권한 부여와 회수',
        topic: '계정과 권한',
        en: { axis: 'Granting and revoking access', topic: 'Identity and access' },
      },
      {
        dir: 'security/data-loss',
        axis: '자료 반출과 회수',
        topic: '내부 정보 유출',
        en: { axis: 'Transfers and copies', topic: 'Data loss from inside the organization' },
      },
      {
        dir: 'security/assurance',
        axis: '운영 증거와 감사',
        topic: '보안 통제 효과 검증',
        en: { axis: 'Evidence and audit', topic: 'Control assessment' },
      },
      {
        dir: 'security/agents',
        axis: '위임과 실행 책임',
        topic: 'AI 에이전트 보안',
        en: { axis: 'Delegation and accountability', topic: 'AI agent security' },
      },
    ],
  },
  // 다음 영역 자리입니다. 주제가 정해지면 주석을 풀고 <dir>/index.md를 draft로 먼저 만듭니다.
  // {
  //   dir: 'next-area',
  //   collections: [{ dir: 'next-area/first-collection', axis: '문제 축', topic: '제품 + 주제' }],
  // },
];

// 영역 밖에 있는 공통 페이지입니다. sidebar 맨 위 목록에서 영역 다음에 나옵니다.
export const siteExtras = [{ dir: 'about', label: 'About' }];

// 모든 컬렉션을 한 줄로 편 목록입니다. 각 항목에 소속 영역의 dir(area)이 붙습니다.
export const siteCollections = siteAreas.flatMap((area) =>
  area.collections.map((collection) => ({ ...collection, area: area.dir })),
);

/** 컬렉션의 axis와 topic을 언어에 맞게 돌려줍니다. */
export const collectionText = (collection, locale) =>
  locale === 'en' && collection.en ? { axis: collection.en.axis, topic: collection.en.topic } : { axis: collection.axis, topic: collection.topic };

// 페이지 id(예: 'ingest/03-no-gap-ingest', 'elastic')가 속한 영역과 컬렉션을 찾습니다.
const inDir = (id, dir) => id === dir || id.startsWith(`${dir}/`);
export const findCollection = (id) =>
  siteCollections
    .filter(({ dir }) => inDir(id, dir))
    .sort((a, b) => b.dir.length - a.dir.length)[0];
export const findArea = (id) => {
  const collection = findCollection(id);
  if (collection) return siteAreas.find(({ dir }) => dir === collection.area);
  return siteAreas.find(({ dir }) => inDir(id, dir));
};
export const findExtra = (id) => siteExtras.find(({ dir }) => inDir(id, dir));
