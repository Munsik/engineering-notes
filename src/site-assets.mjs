// One record drives the directory, in-article suggestions and dated home entries.
// Dates describe a specific published change, not the last commit in a repository.
const koEn = (ko, en) => ({ ko, en });
const retrieval = 'search/06-retrieval-layer';
const metrics = 'search/12-context-metrics';
const agents = 'search/09-agents-in-production';
const context = 'search/07-context-assembly';
const evaluation = 'search/10-rag-evaluation';
const security = 'security-detection/01-what-to-detect';
const slow = 'operations/05-slow-cluster';
const offline = 'operations/09-offline-diagnostics';
const myth = 'https://munsik.github.io/engineering-mythbusters/';
const github = 'https://github.com/Munsik/';
const recorded = koEn('실측 결과', 'Recorded results');
const exercise = koEn('가상 사례', 'Simulated cases');
const search = koEn('검색 품질', 'Search quality');
const support = koEn('한국어 상담과 RAG', 'Korean support and RAG');
const detection = koEn('보안 탐지', 'Security detection');
const setup = koEn('Elasticsearch 구성', 'Elasticsearch configuration');

export const sections = {
  experiments: koEn('실험실', 'Experiments'),
  tools: koEn('도구', 'Tools'),
  workshops: koEn('워크숍', 'Workshops'),
};
const lab = (id, group, path, articles, title, description, mode = recorded) => ({
  id,
  group,
  path,
  articles,
  title,
  description,
  mode,
  kind: 'experiments',
});

const items = [
  lab(
    'hybrid-search',
    search,
    'retrieval/?id=800',
    [retrieval, metrics],
    koEn(
      '키워드 검색이 놓친 논문을 찾을 수 있을까요?',
      'Can vector search find a paper that keyword search missed?',
    ),
    koEn(
      'SciFact 800번 질문에서 벡터 검색 2위였던 논문이 두 결과를 합치자 20위로 밀렸습니다. 재정렬하면 몇 위가 될까요?',
      'For SciFact query 800, a paper ranked second in vector search and twentieth in hybrid search. See where it lands after reranking.',
    ),
  ),
  lab(
    'reranking',
    search,
    'reranking.html?id=800&window=30',
    [metrics, evaluation],
    koEn('재정렬할 후보를 늘리면 항상 도움이 될까요?', 'Does reranking more papers always help?'),
    koEn(
      'SciFact 질문 300개에서 상위 30편과 50편을 비교합니다. BM25가 놓친 36건은 검색 지표 글의 업무용 질문 36개와 다른 표본입니다.',
      'Compare 30 and 50 candidates across 300 SciFact queries. The 36 BM25 misses are unrelated to the 36 workplace questions in the metrics article.',
    ),
  ),
  lab(
    'fusion',
    search,
    'retrieval/?view=fusion&id=800&rrf=5&top=5',
    [retrieval],
    koEn('상위 문서에 더 큰 비중을 주면 어떻게 될까요?', 'How much should the first few results count?'),
    koEn(
      'RRF의 순위 상수를 바꿔 상위 5편에 관련 논문이 들어오는지 확인합니다. 두 목록은 Python에서 합쳤습니다.',
      'Change the RRF rank constant and check the top five. Python combined the two lists in the original run.',
    ),
  ),
  lab(
    'live',
    search,
    'retrieval/?mode=live',
    [retrieval],
    koEn('내 검색어로 네 가지 결과 비교하기', 'Compare four rankings for your own query'),
    koEn(
      '영어로 검색한 뒤 재정렬을 실행하세요. 처음에는 모델을 내려받습니다. 검색은 브라우저에서 실행되며 Elasticsearch에 연결하지 않습니다.',
      'Enter a query in English and run the reranker. The first search downloads models. Inference runs in your browser without an Elasticsearch connection.',
    ),
    koEn('브라우저에서 실행', 'Live in your browser'),
  ),
  lab(
    'basic',
    setup,
    'hybrid/',
    [retrieval],
    koEn('Basic에서는 어떤 하이브리드 검색이 가능할까요?', 'Which hybrid searches ran on Basic?'),
    koEn(
      'Elasticsearch 9.6.0에서 받은 HTTP 응답을 확인하세요. 앱과 Elasticsearch의 전송량은 같은 Trial 환경에서 비교했습니다.',
      'Inspect the HTTP responses from Elasticsearch 9.6.0. The transfer comparison used the same Trial node for both approaches.',
    ),
  ),
  lab(
    'vectors',
    setup,
    'native/?lab=005&id=198',
    ['search/08-model-dependency'],
    koEn('벡터를 압축해도 같은 논문을 찾을까요?', 'Which papers survive vector compression?'),
    koEn(
      '정확 검색과 int8 검색의 상위 10편을 비교합니다. 두 목록의 일치율과 질문에 대한 관련성을 구분해 보세요.',
      'Compare the top ten results from exact and int8 search. Overlap tells you how similar the lists are, not how relevant the papers are.',
    ),
  ),
  lab(
    'korean',
    support,
    'native/?lab=003&id=4',
    ['search/04-korean-analysis'],
    koEn('주문 수량 문의에 맞는 안내문은 몇 위일까요?', 'Where does the order quantity article rank?'),
    koEn(
      '가상 상담 문의 30건에서 Nori를 쓴 키워드 검색과 벡터 검색을 비교합니다.',
      'Compare keyword search using Nori with vector search on 30 fictional support tickets.',
    ),
  ),
  lab(
    'models',
    support,
    'native/?lab=007&id=4',
    ['search/08-model-dependency'],
    koEn('임베딩 모델을 바꾸면 무엇이 달라질까요?', 'What changes when you switch embedding models?'),
    koEn(
      '같은 한국어 문의로 두 모델을 비교합니다. 상위 3개만 읽는다면 필요한 안내문이 남을까요?',
      'Try two models on the same Korean request. Would the right article reach a reader who only sees the first three results?',
    ),
  ),
  lab(
    'routing',
    support,
    'native/?lab=008&id=4',
    [context, evaluation],
    koEn(
      '안내문을 찾았는데 왜 엉뚱한 부서로 보낼까요?',
      'Why did the model route the ticket incorrectly?',
    ),
    koEn(
      '모델이 읽은 안내문과 선택한 접수 코드를 대조합니다. 가상의 상담 사례를 사용합니다.',
      'Compare the articles shown to the model with the code it selected for each fictional ticket.',
    ),
  ),
  lab(
    'retry',
    support,
    'native/?lab=009&id=16',
    [evaluation, 'search/11-agent-traces'],
    koEn('모델이 답을 보류할 때만 다시 검색해도 될까요?', 'When does a second search help?'),
    koEn(
      '4번과 16번의 첫 답을 비교하고 재검색이 실행되지 않는 경우를 찾습니다.',
      'Compare the first answers for tickets 4 and 16. Look for an error that never triggers a retry.',
    ),
  ),
  lab(
    'control-placement',
    koEn('보안 아키텍처', 'Security architecture'),
    '#placement-lab',
    ['security/architecture/01-control-placement'],
    koEn('반출 승인을 어디서 다시 확인할까요?', 'Where should you recheck export approval?'),
    koEn(
      '같은 9건을 여섯 가지 설정으로 전송한 기록을 비교하고 응답이 사라진 작업을 추적합니다.',
      'Replay nine jobs under six configurations and trace a retry after a lost response.',
    ),
    koEn('합성 실험 재생', 'Synthetic replay'),
  ),
  lab(
    'triage',
    detection,
    '#triage-lab',
    [security],
    koEn('어떤 반출 경보부터 조사할까요?', 'Which data transfer alert would you investigate first?'),
    koEn(
      '반출 승인 여부와 실제 전송 결과를 바꾸며 조사 우선순위를 정합니다.',
      'Change the approval status and the transfer outcome to decide which case needs attention.',
    ),
    exercise,
  ),
  lab(
    'rules',
    detection,
    '#rule-lab',
    [security],
    koEn('조건을 추가하면 어떤 사건을 놓칠까요?', 'Which incidents would a stricter rule miss?'),
    koEn(
      '같은 이벤트에 두 탐지 룰을 적용해 오탐과 미탐을 비교합니다.',
      'Apply two rules to the same events and compare false alarms and missed incidents.',
    ),
    exercise,
  ),
  {
    id: 'esdoctor',
    kind: 'tools',
    repo: 'airgapped-es-diag-analyzer',
    articles: [offline],
    title: koEn('ES Doctor · 폐쇄망 진단', 'ES Doctor · Offline diagnostics'),
    description: koEn(
      '진단 파일을 외부로 보내기 어려울 때 사용합니다. 이미 수집한 파일을 로컬에서 분석하고 진단 결과를 노드별로 확인합니다.',
      'Analyze an existing Elasticsearch diagnostic bundle locally and review findings by node without sending files off-site.',
    ),
    mode: koEn('로컬 분석 · Python', 'Local analysis · Python'),
  },
  {
    id: 'disk',
    kind: 'tools',
    repo: 'es-disk-probe',
    articles: [slow],
    title: koEn('ES Disk Probe · 디스크 지연 분석', 'ES Disk Probe · Disk latency'),
    description: koEn(
      '먼저 기존 모니터링 자료를 사용하세요. 노드에 새 프로그램을 실행하지 않고 저장해 둔 자료로 I/O 지연을 살펴볼 수 있습니다.',
      'Start with existing monitoring exports. The offline workflow lets you investigate I/O delays without running anything new on production nodes.',
    ),
    mode: koEn('오프라인 분석 가능', 'Offline option'),
  },
  {
    id: 'slack',
    kind: 'tools',
    repo: 'elastic-slack-automation',
    articles: [agents],
    title: koEn('Slack에서 Elastic 워크플로 실행하기', 'Run Elastic workflows from Slack'),
    description: koEn(
      'Slack 대화에서 에이전트에 질문하고 워크플로를 실행합니다. 연결 전에 실행 권한과 확인 절차를 살펴보세요.',
      'Ask an agent a question and run workflows in a Slack thread. Review the permissions and confirmation steps before connecting a workspace.',
    ),
    mode: koEn('Slack과 Elastic 계정 필요', 'Requires Slack and Elastic accounts'),
  },
  {
    id: 'search-lab',
    kind: 'workshops',
    repo: 'es-hybrid-search-lab',
    articles: [retrieval, metrics, 'search/11-agent-traces'],
    title: koEn('Elasticsearch로 하이브리드 검색 구현하기', 'Build hybrid search in Elasticsearch'),
    description: koEn(
      'Jupyter에서 검색 방식을 비교하거나 예제 앱으로 요청 한 건을 브라우저부터 Elasticsearch까지 추적합니다. 별도의 실습 환경을 준비하세요.',
      'Compare retrieval methods in Jupyter or trace a request through the demo app to Elasticsearch. Use a separate lab environment.',
    ),
    mode: koEn('실습 환경 필요', 'Setup required'),
  },
  {
    id: 'aiops',
    kind: 'workshops',
    repo: 'aiops_with_elastic',
    articles: [agents, 'search/11-agent-traces'],
    title: koEn('Agentic AIOps 워크숍 복습', 'Review the Agentic AIOps workshop'),
    description: koEn(
      'Workflows와 Agent Builder로 장애 대응 과정을 따라갑니다. 한국어 발표 자료는 참가자의 개인 학습용입니다. 이용 조건을 먼저 확인하세요.',
      'Review an incident response workflow with Agent Builder. The Korean slides are for participants’ personal study. Read the usage terms before opening the deck.',
    ),
    mode: koEn('참가자 전용 · 한국어', 'Participants only · Korean slides'),
  },
];

export const paths = [
  [koEn('검색 결과가 기대와 달라요', 'My search results look wrong'), 'hybrid-search', 'search-lab'],
  [
    koEn('RAG 답변에 필요한 내용이 빠져요', 'My RAG answers leave out important details'),
    'routing',
    'retry',
  ],
  [koEn('클러스터가 느려졌어요', 'My cluster is slow'), 'disk'],
  [koEn('진단 파일을 외부로 보낼 수 없어요', 'I need to keep diagnostics on site'), 'esdoctor'],
  [koEn('보안 경보가 너무 많이 발생해요', 'I get too many security alerts'), 'rules', 'triage'],
  [
    koEn('AI 에이전트를 운영에 도입하려고 해요', 'I want to put an agent into production'),
    'slack',
    'aiops',
  ],
];

const changes = [
  ['2026-12-19', 'control-placement', koEn('반출 승인 재검사 위치 비교', 'Compare approval checks across export routes')],
  [
    '2026-12-18',
    'hybrid-search',
    koEn(
      'SciFact 질문 하나로 네 가지 검색 순위 비교하기',
      'Compare four rankings for one SciFact query',
    ),
  ],
  [
    '2026-12-16',
    'esdoctor',
    koEn('노드와 심각도별로 진단 결과 보기', 'Review diagnostics by node and severity'),
  ],
  [
    '2026-12-16',
    'disk',
    koEn('기존 자료로 디스크 지연 분석하기', 'Investigate disk latency with existing exports'),
  ],
  [
    '2026-12-16',
    'slack',
    koEn(
      'Slack 워크플로 실행 전 권한과 확인 절차',
      'Check permissions before running a workflow in Slack',
    ),
  ],
  [
    '2026-12-16',
    'search-lab',
    koEn('하이브리드 검색 데모와 순위 평가 실습', 'Run the hybrid search demo and evaluate rankings'),
  ],
  [
    '2026-12-11',
    'aiops',
    koEn('Agentic AIOps 참가자 복습 자료', 'Agentic AIOps workshop materials for participants'),
  ],
];

export function catalog(locale, base) {
  const root = base.replace(/\/$/, '') + (locale === 'en' ? '/en/' : '/');
  const assets = items.map((item) => {
    const { id, kind, articles, path, repo } = item;
    const url = root + kind + '/#' + id;
    const note = root + articles[0] + '/';
    let link;
    if (repo) {
      link = github + repo + (locale === 'ko' && id !== 'aiops' ? '/blob/main/README.ko.md' : '');
    } else if (path.startsWith('#')) link = note + path;
    else {
      const target = new URL(path, myth);
      target.searchParams.set('lang', locale);
      link = target.href;
    }
    return {
      id,
      kind,
      articles,
      url,
      link,
      note,
      group: item.group?.[locale],
      title: item.title[locale],
      description: item.description[locale],
      mode: item.mode[locale],
    };
  });
  const get = (id) => {
    const item = assets.find((a) => a.id === id);
    if (!item) throw new Error('Unknown resource ' + id);
    return item;
  };
  const activity = changes.map(([d, id, title]) => {
    const item = get(id);
    return { d, t: title[locale], h: item.url, s: sections[item.kind][locale], type: item.kind };
  });
  const routes = paths.map(([title, ...ids]) => ({ title: title[locale], steps: ids.map(get) }));
  function recommendations(id) {
    const matches = assets.filter((a) => a.articles.includes(id) && !a.link.startsWith(root));
    const selected = [];
    for (const kind of Object.keys(sections)) {
      const group = matches.filter((a) => a.kind === kind);
      if (group.length) selected.push(group.find((a) => a.articles[0] === id) ?? group[0]);
    }
    return { selected, moreLabs: matches.filter((a) => a.kind === 'experiments').length > 1 };
  }
  return { root, assets, activity, routes, recommendations };
}
