import { firstPath } from './lib/first-path.mjs';
// One record drives the directory, in-article suggestions and dated home entries.
// Dates describe a specific published change, not the last commit in a repository.
const koEn = (ko, en) => ({ ko, en });
const retrieval = 'search/06-retrieval-layer';
const metrics = 'search/12-context-metrics';
const agents = 'search/09-agents-in-production';
const context = 'search/07-context-assembly';
const evaluation = 'search/10-rag-evaluation';
const security = 'security-detection/01-what-to-detect';
const myth = 'https://munsik.github.io/engineering-mythbusters/';
const github = 'https://github.com/Munsik/';
const oncall = 'https://munsik.github.io/oncall-3am/';
const recorded = koEn('실측 결과', 'Recorded results');
const exercise = koEn('가상 사례', 'Simulated cases');
// The old group numbers were public bookmarks. Keep them independent of display order.
const topic = (id, legacy, ko, en) => ({ id: 'topic-' + id, legacy: 'group-' + legacy, ...koEn(ko, en) });
const search = topic('quality', 0, '검색 품질', 'Search quality');
const setup = topic('setup', 1, 'Elasticsearch 구성', 'Elasticsearch configuration');
const support = topic('rag', 2, '한국어 상담과 RAG', 'Korean support and RAG');
const detection = topic('triage', 9, '경보 분류와 룰 비교', 'Alert triage and rule comparison');
const design = topic('design', 3, '탐지 설계', 'Detection engineering');
const architecture = topic('architecture', 8, '보안 아키텍처', 'Security architecture');
const identity = topic('identity', 4, '계정과 권한', 'Identity and access');
const loss = topic('loss', 5, '내부 정보 유출', 'Insider data loss');
const assurance = topic('assurance', 6, '통제 효과 검증', 'Control assessment');
const agentSecurity = topic('agents', 7, 'AI 에이전트 보안', 'AI agent security');

export const topicGroups = [
  { title: koEn('검색과 AI', 'Search and AI'), topics: [search, setup, support] },
  { title: koEn('보안 엔지니어링', 'Security engineering'),
    topics: [detection, design, architecture, identity, loss, assurance, agentSecurity] },
];

const game = koEn('2분 게임 · 소리 있음', 'Two-minute game with sound');

export const sections = {
  experiments: koEn('실험실', 'Experiments'),
  games: koEn('게임', 'Games'),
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
// A case inside a game. It appears on the game's card and in the matching article.
const play = (id, parent, ...rest) => ({ ...lab(id, undefined, ...rest), kind: 'games', parent });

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
      'SciFact 800번 질문에서 벡터 검색 2위였던 논문이 두 결과를 합치자 20위로 밀렸습니다. reranking을 적용하면 몇 위가 될까요?',
      'For SciFact query 800, a paper ranked second in vector search and twentieth in hybrid search. See where it lands after reranking.',
    ),
  ),
  lab(
    'myths',
    search,
    'myths/',
    [retrieval],
    koEn('검색과 운영에 관한 오해와 진실', 'Search and operations myths'),
    koEn(
      '동의어를 바꾸면 검색 결과에 바로 반영될까요? UDP 수신 버퍼를 키우면 로그 유실이 줄어들까요? 먼저 예상하고 실제 측정 결과와 비교해 보세요.',
      'Do synonym changes take effect immediately? Does a larger UDP buffer reduce log loss? Make a prediction and compare it with recorded results.',
    ),
  ),
  lab(
    'reranking',
    search,
    'reranking.html?id=800&window=30',
    [metrics, evaluation],
    koEn('reranking 대상 후보를 늘리면 항상 도움이 될까요?', 'Does reranking more papers always help?'),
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
      '영어로 검색한 뒤 reranking을 실행하세요. 처음에는 모델을 내려받습니다. 검색은 브라우저에서 실행되며 Elasticsearch에 연결하지 않습니다.',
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
    '03-path-length', design, '#decision-03',
    ['security-detection/02-path-length'],
    koEn("공격 경로가 길수록 더 위험할까?", "Does a longer attack path mean greater risk?"),
    koEn("경유지 네 곳을 거친 정기 보고서와 한 번에 열린 급여 원장 중 무엇부터 조사할지 정합니다.", "Choose between a scheduled report with four handoffs and a payroll read with just one."),
    koEn('합성 실험 재생', 'Synthetic replay'),
  ),
  lab(
    '04-account-cutoff', identity, '#decision-04',
    ['security/identity/01-account-cutoff'],
    koEn("계정을 비활성화하면 접근도 즉시 차단될까?", "Does disabling an account cut off access immediately?"),
    koEn("계정 중지 뒤에도 남을 수 있는 세션과 예약 작업을 같은 시각에 점검합니다.", "Check existing sessions and queued work at the same cutoff as new sign-ins."),
    koEn('합성 실험 재생', 'Synthetic replay'),
  ),
  lab(
    '05-read-vs-send', loss, '#decision-05',
    ['security/data-loss/01-read-vs-send'],
    koEn("조회할 수 있는 정보는 외부로 보내도 될까?", "Does permission to read include permission to send?"),
    koEn("화면 조회, 사내 파일 저장, 외부 전달에 필요한 승인을 따로 확인합니다.", "Separate permission to view, save internally and send outside the organization."),
    koEn('합성 실험 재생', 'Synthetic replay'),
  ),
  lab(
    '06-enforcement-proof', assurance, '#decision-06',
    ['security/assurance/01-enforcement-proof'],
    koEn("보안 정책이 설정되어 있으면 통제도 작동하고 있을까?", "Does a configured policy prove that a control worked?"),
    koEn("차단 규칙이 켜진 시간과 실제 주문이 저장된 시간을 대조합니다.", "Match a blocking rule to the orders the business system actually saved."),
    koEn('합성 실험 재생', 'Synthetic replay'),
  ),
  lab(
    '07-agent-scope', agentSecurity, '#decision-07',
    ['security/agents/01-agent-scope'],
    koEn("사용자가 할 수 있는 일은 AI 에이전트도 해도 될까?", "Should an AI agent be allowed to do everything its user can?"),
    koEn("직원의 권한과 요약 작업에 맡긴 범위를 나눠 도구 호출을 판단합니다.", "Check a tool request against both the employee’s access and the task they delegated."),
    koEn('합성 실험 재생', 'Synthetic replay'),
  ),
  lab(
    '08-event-link', design, '#decision-08',
    ['security-detection/04-event-link'],
    koEn("단일 이벤트와 상관분석, 언제 어떤 것을 써야 할까?", "When should you correlate events instead of using one alert?"),
    koEn("직접 확인한 위반과 두 기록을 연결해야 보이는 이상 징후를 분리합니다.", "Separate a confirmed violation from a sequence that needs two records."),
    koEn('합성 실험 재생', 'Synthetic replay'),
  ),
  lab(
    '09-after-sign-in', design, '#decision-09',
    ['security-detection/03-after-sign-in'],
    koEn("정상 로그인인데 어떻게 계정 탈취를 의심할 수 있을까?", "What can a successful sign-in tell you about account takeover?"),
    koEn("로그인에 성공한 뒤 새 권한으로 정산 자료를 읽었다면 어떤 기록을 더 확인해야 할까요?", "Which records matter when someone uses a new privilege to read settlement files after a successful sign-in?"),
    koEn('합성 실험 재생', 'Synthetic replay'),
  ),
  lab(
    '10-alert-exceptions', design, '#decision-10',
    ['security-detection/05-alert-exceptions'],
    koEn("오탐을 줄이면 좋은 탐지 룰이 될까?", "Does cutting false alarms make a rule better?"),
    koEn("야간 작업을 예외로 둘 때 줄어드는 조사량과 함께 사라지는 위반 경보를 셉니다.", "Count work saved and violations lost when exempting night jobs."),
    koEn('합성 실험 재생', 'Synthetic replay'),
  ),
  lab(
    '11-small-exports', loss, '#decision-11',
    ['security/data-loss/02-small-exports'],
    koEn("대량 다운로드만 감시하면 충분할까?", "Is watching for large downloads enough?"),
    koEn("한 번에 내려받은 양과 하루 동안 같은 수신처로 나간 고유 자료 수를 비교합니다.", "Compare the largest download with distinct records sent to one recipient during a day."),
    koEn('합성 실험 재생', 'Synthetic replay'),
  ),
  lab(
    '12-log-receipts', assurance, '#decision-12',
    ['security/assurance/02-log-receipts'],
    koEn("보안 로그가 수집되고 있다는 것을 어떻게 검증할까?", "How do you know security logs are arriving?"),
    koEn("수집기와 저장소의 건수가 같아도 빠진 이벤트를 찾는 방법을 살펴봅니다.", "Find a missing event even when collector and storage totals match."),
    koEn('합성 실험 재생', 'Synthetic replay'),
  ),
  lab(
    '13-outage-policy', architecture, '#decision-13',
    ['security/architecture/04-outage-policy'],
    koEn("보안 시스템이 장애를 일으키면 업무를 멈춰야 할까?", "Should a security outage stop the business?"),
    koEn("승인 서비스 장애 중에도 계속할 수 있는 조회와 멈춰야 하는 지급을 구분합니다.", "Decide which reads may continue and which payments must wait during an approval outage."),
    koEn('합성 실험 재생', 'Synthetic replay'),
  ),
  lab(
    '14-changed-file', loss, '#decision-14',
    ['security/data-loss/03-changed-file'],
    koEn("승인받은 파일인데 왜 반출을 차단해야 할까?", "Why block a file that was already approved?"),
    koEn("승인 시점과 전송 직전의 파일 내용, 수신처, 승인 기한을 비교합니다.", "Compare file contents, recipient and expiry at approval and dispatch."),
    koEn('합성 실험 재생', 'Synthetic replay'),
  ),
  lab(
    '15-needed-rights', identity, '#decision-15',
    ['security/identity/02-needed-rights'],
    koEn("최소 권한은 어떻게 검증할 수 있을까?", "How do you verify least privilege?"),
    koEn("최근 사용 이력과 필수 업무 시험을 비교해 회수할 권한을 결정합니다.", "Use task tests alongside activity history to decide which grants to retain."),
    koEn('합성 실험 재생', 'Synthetic replay'),
  ),
  lab(
    '16-technique-evidence', design, '#decision-16',
    ['security-detection/06-technique-evidence'],
    koEn("MITRE ATT&CK 매핑이 많으면 탐지 범위도 넓을까?", "Do more ATT&CK mappings mean broader detection coverage?"),
    koEn("기법 이름을 붙인 수와 실제 시험에서 경보가 도착한 행위를 따로 셉니다.", "Separate technique labels from tested behaviors that produced delivered alerts."),
    koEn('합성 실험 재생', 'Synthetic replay'),
  ),
  lab(
    '17-denominator', assurance, '#decision-17',
    ['security/assurance/03-denominator'],
    koEn("탐지율 95%라는 수치를 믿어도 될까?", "Can you trust a 95% detection rate?"),
    koEn("탐지한 19건을 같은 분자에 두고 미확인 사례와 중복 경보가 분모에 미치는 영향을 봅니다.", "Keep 19 detected cases fixed while accounting for unresolved tests and duplicate alerts."),
    koEn('합성 실험 재생', 'Synthetic replay'),
  ),
  lab(
    '18-document-boundary', agentSecurity, '#decision-18',
    ['security/agents/02-document-boundary'],
    koEn("AI 에이전트가 읽은 문서를 어디까지 신뢰해야 할까?", "How far should an agent trust a document it reads?"),
    koEn("문서에서 읽은 요청과 사용자가 직접 맡긴 일을 구분합니다.", "Distinguish a request found in a document from work the user actually assigned."),
    koEn('합성 실험 재생', 'Synthetic replay'),
  ),
  lab(
    '19-approval-drift', agentSecurity, '#decision-19',
    ['security/agents/03-approval-drift'],
    koEn("사람이 승인하면 AI 에이전트의 실행을 신뢰할 수 있을까?", "Can you trust an agent action after human approval?"),
    koEn("검토한 문안과 실행 직전의 내용, 대상, 도구를 같은 승인 번호로 대조합니다.", "Match the reviewed content, destination and tool to the action about to run."),
    koEn('합성 실험 재생', 'Synthetic replay'),
  ),
  lab(
    '20-intervene', architecture, '#decision-20',
    ['security/architecture/05-intervene'],
    koEn("차단해야 할까, 탐지하고 조사해야 할까?", "When should you block an action and when should you investigate?"),
    koEn("지급 전과 지급 후에 같은 경보가 왔을 때 대응 담당자가 할 수 있는 일을 비교합니다.", "Compare the options available before and after a payment settles."),
    koEn('합성 실험 재생', 'Synthetic replay'),
  ),
  lab(
    '21-second-control', architecture, '#decision-21',
    ['security/architecture/02-second-control'],
    koEn("보안 장비를 하나 더 추가하면 얼마나 안전해질까?", "What does a second security control actually add?"),
    koEn("두 번째 장치가 새로 막은 경로와 두 장치가 함께 놓친 경로를 구분합니다.", "Count the routes a second control adds and the ones both controls miss."),
    koEn('합성 실험 재생', 'Synthetic replay'),
  ),
  lab(
    '22-network-boundary', architecture, '#decision-22',
    ['security/architecture/03-network-boundary'],
    koEn("네트워크를 분리하면 어디까지 보호할 수 있을까?", "What does network segmentation protect?"),
    koEn("망에서 거절한 연결과 허용된 중계 서비스가 대신 처리한 요청을 나눠 봅니다.", "Separate denied direct connections from requests handled by an approved intermediary."),
    koEn('합성 실험 재생', 'Synthetic replay'),
  ),
  lab(
    '23-combined-roles', identity, '#decision-23',
    ['security/identity/03-combined-roles'],
    koEn("권한이 각각 적절해도 합쳐지면 문제가 될까?", "Can two legitimate roles create a conflict?"),
    koEn("서로 다른 계정에 나뉜 기안과 승인 권한을 실제 사용자 기준으로 합쳐 봅니다.", "Join initiation and approval rights across accounts belonging to one person."),
    koEn('합성 실험 재생', 'Synthetic replay'),
  ),
  lab(
    '24-service-owner', identity, '#decision-24',
    ['security/identity/04-service-owner'],
    koEn("서비스 계정은 누가 책임져야 할까?", "Who is accountable for a service account?"),
    koEn("담당자 이름이 남아 있어도 새 책임자가 업무와 자격 증명을 인수했는지 확인합니다.", "Check whether a successor actually took over the workload and its credentials."),
    koEn('합성 실험 재생', 'Synthetic replay'),
  ),
  lab(
    '25-temporary-admin', identity, '#decision-25',
    ['security/identity/05-temporary-admin'],
    koEn("임시로 부여한 관리자 권한은 정말 임시일까?", "Does temporary admin access actually expire?"),
    koEn("만료 시각에 열려 있던 세션과 승인받은 연장, 비상 작업을 따로 확인합니다.", "Test an open session, an approved extension and an emergency task at expiry."),
    koEn('합성 실험 재생', 'Synthetic replay'),
  ),
  lab(
    '26-receipt-evidence', loss, '#decision-26',
    ['security/data-loss/04-receipt-evidence'],
    koEn("파일 전송에 성공했다면 정보 유출이 발생한 것일까?", "Does a successful transfer prove a data leak?"),
    koEn("송신 성공부터 수신, 열람, 재공유까지 확인한 사실을 단계별로 나눕니다.", "Separate sender success from receipt, access and onward sharing."),
    koEn('합성 실험 재생', 'Synthetic replay'),
  ),
  lab(
    '27-handover', loss, '#decision-27',
    ['security/data-loss/05-handover'],
    koEn("퇴직 예정자의 정보 반출은 어떻게 조사해야 할까?", "How should you investigate a transfer during an employee’s notice period?"),
    koEn("퇴직 일정과 무관하게 인수인계 범위를 벗어난 자료와 수신처를 확인합니다.", "Check the files and recipients against the handover scope regardless of departure dates."),
    koEn('합성 실험 재생', 'Synthetic replay'),
  ),
  lab(
    '28-joint-misses', assurance, '#decision-28',
    ['security/assurance/04-joint-misses'],
    koEn("보안 시스템 두 개가 같은 위협을 탐지하면 더 안전할까?", "Do two security systems detecting the same threat make you safer?"),
    koEn("겹치는 경보와 두 번째 시스템만 찾은 사건, 둘 다 놓친 사건을 구분합니다.", "Separate duplicate hits, cases added by the second detector and joint misses."),
    koEn('합성 실험 재생', 'Synthetic replay'),
  ),
  lab(
    '29-delegation-chain', agentSecurity, '#decision-29',
    ['security/agents/04-delegation-chain'],
    koEn("여러 AI 에이전트가 협업하면 권한은 어떻게 전달해야 할까?", "How should agents pass authority to one another?"),
    koEn("다음 에이전트에게 업무를 넘길 때 최초 위임과 재위임의 범위를 대조합니다.", "Check both the original grant and the delegated subtask when handing off work."),
    koEn('합성 실험 재생', 'Synthetic replay'),
  ),
  lab(
    '30-trace-outcomes', agentSecurity, '#decision-30',
    ['security/agents/05-trace-outcomes'],
    koEn("AI 에이전트가 실행한 작업은 어디까지 추적할 수 있을까?", "How far can you trace an AI agent’s work?"),
    koEn("에이전트의 완료 메시지와 도구 응답, 최종 업무 기록을 대조합니다.", "Match an agent’s completion claim to the tool response and business ledger."),
    koEn('합성 실험 재생', 'Synthetic replay'),
  ),
  lab(
    '31-rule-lifetime', design, '#decision-31',
    ['security-detection/07-rule-lifetime'],
    koEn("탐지 룰에도 수명이 있을까?", "When does a detection rule need a new test?"),
    koEn("업무 변경과 필드 누락, 예외 누적이 탐지 결과에 남긴 흔적을 확인합니다.", "Check how a workflow change, a missing field and stale exceptions affect the same detection."),
    koEn('합성 실험 재생', 'Synthetic replay'),
  ),
  lab(
    '32-exception-expiry', assurance, '#decision-32',
    ['security/assurance/05-exception-expiry'],
    koEn("보안 예외는 언제부터 위험해질까?", "When does a security exception become a risk?"),
    koEn("기한이 남아 있어도 예외 적용을 멈춰야 할 때와 재승인 조건을 구분합니다.", "Identify when an exception must stop before expiry and what a renewal requires."),
    koEn('합성 실험 재생', 'Synthetic replay'),
  ),
  lab(
    '33-existing-copies', loss, '#decision-33',
    ['security/data-loss/06-existing-copies'],
    koEn("유출된 파일의 접근 권한을 회수하면 대응이 끝날까?", "Is revoking access enough after a file has been shared?"),
    koEn("링크를 닫은 뒤에도 남은 복사본과 재공유 기록을 따라갑니다.", "Trace existing copies and onward sharing after closing a link."),
    koEn('합성 실험 재생', 'Synthetic replay'),
  ),
  lab(
    '34-agent-stop', agentSecurity, '#decision-34',
    ['security/agents/06-agent-stop'],
    koEn("AI 에이전트를 중지하면 이미 시작된 작업도 멈출까?", "Does stopping an agent stop work already in progress?"),
    koEn("실행을 중지한 뒤 대기열과 위임 권한, 외부에서 끝난 변경까지 확인합니다.", "Check queued tasks, delegated rights and external changes after stopping a run."),
    koEn('합성 실험 재생', 'Synthetic replay'),
  ),
  lab(
    '35-restore-test', architecture, '#decision-35',
    ['security/architecture/06-restore-test'],
    koEn("백업에 성공했다면 복구도 가능할까?", "Does a successful backup mean you can recover?"),
    koEn("백업 파일을 직접 복원한 뒤 누락된 거래와 잘못된 잔액, 새 거래 실패를 확인합니다.", "Restore a backup and test for missing transactions, incorrect balances and failed new writes."),
    koEn('합성 실험 재생', 'Synthetic replay'),
  ),
  lab(
    '36-quarter-evidence', assurance, '#decision-36',
    ['security/assurance/06-quarter-evidence'],
    koEn("지난 분기 동안 보안 통제가 정상적으로 작동했다고 어떻게 입증할까?", "How can you demonstrate that a control worked last quarter?"),
    koEn("분기 말 화면과 기간 중 변경, 예외, 누락된 거래 기록을 함께 대조합니다.", "Reconcile the quarter-end screen with changes, exceptions and missing transaction records."),
    koEn('합성 실험 재생', 'Synthetic replay'),
  ),
  lab(
    'control-placement',
    architecture,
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
    id: 'oncall-3am',
    kind: 'games',
    path: oncall,
    articles: ['operations/10-incident-runbook'],
    title: koEn('새벽 3시 장애 당직', 'On Call at 3 A.M.'),
    description: koEn(
      '화면은 GREEN인데 서비스는 안 됩니다. 시간은 실제로 흐르고, 팀장은 재시작하자고 합니다. 명령을 실행하고 전화에 답하며 원인을 찾으세요. 실측한 장애 사례가 바탕입니다.',
      'The screen says GREEN, but the service is down. The clock runs in real time and your team lead wants to restart everything. Run commands, answer the phone and find the cause. The cases build on measured failures.',
    ),
    mode: koEn('장애 대응 · 사건 3개, 결말 18개 · 한 판에 2분 안팎', 'Incident response · 3 cases, 18 endings · about two minutes a round'),
  },
  play(
    'oncall-green',
    'oncall-3am',
    oncall + '?case=1',
    ['operations/07-unstable-cluster', 'operations/10-incident-runbook'],
    koEn('화면은 GREEN인데 주문 조회가 안 된다면 무엇부터 볼까요?', 'The screen says GREEN but order lookup is down. What do you check first?'),
    koEn(
      '새벽 3시 당직자가 되어 전화를 받고 원인을 찾습니다. 노드가 끊긴 뒤 RED가 되기까지 걸린 33초를 그대로 겪어 보세요.',
      'Take the 3 A.M. call and find the cause. You will sit through the 33 seconds it took the cluster to turn RED after a node was cut off.',
    ),
    game,
  ),
  play(
    'oncall-disk',
    'oncall-3am',
    oncall + '?case=2',
    ['operations/04-disk-full'],
    koEn('디스크가 차서 로그가 안 들어올 때 무엇을 지울까요?', 'The disk is full and logs have stopped. What do you delete?'),
    koEn(
      '퇴근 8분 전에 저장이 막혔습니다. 공간만 비우면 왜 다시 막히는지, 지우기 전에 누구에게 물어야 하는지 직접 골라 보세요.',
      'Writes stop eight minutes before the weekend. Find out why freeing space is not enough and whom to ask before you delete anything.',
    ),
    game,
  ),
  play(
    'oncall-query',
    'oncall-3am',
    oncall + '?case=3',
    ['operations/06-expensive-queries'],
    koEn('검색이 됐다 안 됐다 할 때 누구에게 전화할까요?', 'Search keeps failing on and off. Who do you call?'),
    koEn(
      '무거운 검색을 취소해도 같은 검색이 다시 실행됩니다. 누가 왜 보내는지 찾아 멈춰 보세요.',
      'You cancel the heavy search and it comes back. Find out who keeps sending it and make it stop.',
    ),
    game,
  ),
  {
    id: 'signal-harbor',
    kind: 'games',
    path: 'https://munsik.github.io/signal-harbor/',
    articles: ['elastic'],
    title: koEn('Signal Harbor: 구조선으로 배우는 Elastic Stack', 'Signal Harbor: learn the Elastic Stack by rescue boat'),
    description: koEn(
      '구조선을 몰며 Elastic Stack을 배웁니다. 무전으로 오는 문제에 답하고, 섬에서는 로그가 대시보드까지 가는 과정을 직접 연결합니다. Elastic을 처음 접한다면 여기서 시작하세요.',
      'Learn the Elastic Stack at the helm of a rescue boat. Answer questions over the radio, then follow a log from file to dashboard on each island. Start here if Elastic is new to you.',
    ),
    mode: koEn('Elastic Stack 입문 · 항로 9개, 섬 5곳', 'Elastic Stack basics · 9 routes, 5 islands'),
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
];

// Each key matches the board's notes backlink in engineering-mythbusters
// docs/myths/content.js. Keep measurements and verdicts on the board.
export const mythTopics = {
  'change/11-upgrade-95-96': [
    ['upgrade-deprecations', koEn('지원 중단 경고가 없으면 업그레이드 후에도 동작이 같을까요?', 'Do zero deprecation warnings guarantee unchanged behavior after an upgrade?')],
  ],
  'data/03-storage-footprint': [
    ['logsdb-savings', koEn('LogsDB로 바꾸면 저장 공간이 60% 줄어들까요?', 'Will switching to LogsDB save 60% of disk space?')],
  ],
  'data/06-mappings-and-fields': [
    ['field-limit', koEn('필드 수 한도를 넘는 문서는 항상 거부될까요?', 'Are documents over the field limit always rejected?')],
  ],
  'detection/03-silencing': [
    ['mw-scope', koEn('유지보수 시간에는 모든 알림이 멈출까요?', 'Does a maintenance window silence every alert?')],
  ],
  'ingest/02-where-to-parse': [
    ['failure-store', koEn('failure store에 문서가 남아 있으면 복구가 덜 된 걸까요?', 'Do documents in the failure store mean recovery is incomplete?')],
  ],
  'ingest/04-syslog-udp': [
    ['udp-buffer', koEn('UDP 수신 버퍼를 키우면 로그 유실이 줄어들까요?', 'Does a larger UDP receive buffer reduce log loss?')],
  ],
  'ingest/06-flow-dashboard': [
    ['ack-complete', koEn('Filebeat의 ACK가 100%면 로그 유실이 없을까요?', 'Does a 100% Filebeat ACK rate rule out log loss?')],
  ],
  'ml/anomaly-detection/06-operations': [
    ['ad-alert-delay', koEn('Alert delay가 2면 이상 버킷이 두 번 연속 나올 때 알림이 올까요?', 'With an alert delay of two, do two consecutive anomalous buckets trigger an alert?')],
  ],
  'search/03-esql': [
    ['esql-like', koEn('ES|QL에서 같은 행을 반환하면 LIKE와 MATCH의 속도도 비슷할까요?', 'Are LIKE and MATCH equally fast when they return the same rows?')],
  ],
  'search/04-korean-analysis': [
    ['nori-modes', koEn('Nori의 decompound_mode에 따라 검색 결과가 달라질까요?', 'Does Nori’s decompound_mode change search results?')],
    ['nori-enough', koEn('짧은 한국어 문의에는 Nori 키워드 검색만으로 충분할까요?', 'Is Nori keyword search enough for short Korean queries?')],
    ['no-space', koEn('띄어쓰기를 생략하면 Nori 검색 결과가 얼마나 달라질까요?', 'What happens when users omit spaces in Korean queries?')],
  ],
  'search/05-synonyms': [
    ['synonym-live', koEn('동의어를 바꾸면 모든 검색에 바로 반영될까요?', 'Do all searches pick up a synonym change immediately?')],
    ['synonym-strict', koEn('lenient를 false로 두면 잘못된 동의어 규칙을 모두 걸러낼까요?', 'Does disabling leniency catch every invalid synonym rule?')],
  ],
  'search/06-retrieval-layer': [
    ['rerank-rescue', koEn('후보에 없는 문서를 reranker가 찾아낼 수 있을까요?', 'Can a reranker recover a missing candidate?')],
    ['hybrid-best', koEn('하이브리드 검색은 두 검색 방식 중 더 나은 쪽을 항상 따라잡을까요?', 'Can hybrid search underperform the better of its two inputs?')],
    ['basic-hybrid', koEn('Basic 라이선스로 하이브리드 검색을 할 수 있을까요?', 'Can you run hybrid search on a Basic license?')],
    ['tie-order', koEn('애플리케이션과 Elasticsearch의 RRF 순위가 다르면 오류일까요?', 'Do different RRF rankings necessarily mean a bug?')],
    ['linear-vs-rrf', koEn('Linear가 RRF보다 항상 나을까요?', 'Does linear fusion always beat RRF?')],
    ['int8-quality', koEn('int8 양자화 후에도 검색 순위가 유지될까요?', 'Does int8 quantization preserve the ranking?')],
    ['int8-disk', koEn('int8을 쓰면 벡터 저장 공간이 4분의 1로 줄어들까요?', 'Does int8 cut vector storage to a quarter?')],
    ['post-filter', koEn('벡터 검색 전후에 필터를 걸면 결과가 같을까요?', 'Does it matter when you filter a vector search?')],
  ],
  'search/07-context-assembly': [
    ['deadline', koEn('평균 점수만 보고 검색 방식을 골라도 될까요?', 'Is the best average score enough to choose a search method?')],
    ['retry', koEn('검색을 한 번 더 하면 더 많은 문의가 해결될까요?', 'Does a second search resolve more tickets?')],
    ['more-context', koEn('문서를 더 많이 넘기면 답변이 더 정확해질까요?', 'Do more passages make answers more accurate?')],
  ],
  'search/08-model-dependency': [
    ['model-swap', koEn('차원이 같으면 inference_id만 바꿔도 될까요?', 'If the dimensions match, can you just change inference_id?')],
    ['bigger-model', koEn('임베딩 모델이 클수록 정답이 먼저 나올까요?', 'Does a larger embedding model always rank the answer higher?')],
  ],
  'search/12-context-metrics': [
    ['rerank-depth', koEn('reranking 후보를 늘리면 항상 더 좋은 결과가 나올까요?', 'Does a larger reranking window always help?')],
    ['rerank-all', koEn('모든 질문에 reranking을 적용해야 할까요?', 'Does every query need reranking?')],
  ],
};

export const areaStarts = {
  elastic: {
    name: koEn('검색 결과 점검', 'Search quality'),
    question: koEn('문서는 찾았는데 왜 답에 필요한 내용이 빠졌을까요?', 'Why is the answer incomplete when search found the right document?'),
    intro: koEn('같은 질문으로 검색 결과와 모델에 전달된 문단을 비교해 보세요. 필요한 근거가 어느 단계에서 빠졌는지 찾을 수 있습니다.', 'Use the same question to compare the search results with the passages sent to the model. Find the step where the evidence went missing.'),
    steps: [
      { id: retrieval, ko: '검색 결과 비교하기', en: 'Compare retrieval methods' },
      { id: context, ko: '모델에 전달된 문단 확인하기', en: 'Inspect the passages sent to the model' },
      { id: metrics, ko: '필요한 근거가 남았는지 평가하기', en: 'Measure how much evidence remains' },
    ],
    finish: koEn('빠진 근거가 검색 결과에 있었는지, 모델 입력에도 남았는지 기록하세요.', 'Record whether the evidence appeared in the results and reached the model.'),
  },
  security: {
    name: koEn('야간 경보 점검', 'No alerts overnight'),
    question: koEn('밤새 경보가 없었다면 정상으로 보고해도 될까요?', 'No alerts overnight. Can you give the all-clear?'),
    intro: koEn('확인한 범위와 판단을 보류할 구간을 나눠 야간 인수인계를 작성해 보세요. 분기 보고까지 맡았다면 마지막 두 단계로 이어집니다.', 'Prepare a shift handover that separates verified activity from gaps in coverage. Continue to the last two steps for a quarterly review.'),
    steps: firstPath,
    finish: koEn('기간별로 확인한 범위와 미확인 구간, 담당자와 재검증 일정을 남기면 점검이 끝납니다.', 'Finish the review with a list of verified intervals, gaps, owners and dates for retesting.'),
  },
};

export const paths = [
  ['elastic', koEn('검색 결과가 기대와 달라요', 'My search results look wrong'), 'hybrid-search', 'search-lab'],
  [
    'elastic', koEn('RAG 답변에 필요한 내용이 빠져요', 'My RAG answers leave out important details'),
    'routing',
    'retry',
  ],
  ['security', koEn('보안 경보가 너무 많이 발생해요', 'I get too many security alerts'), 'rules', 'triage'],
  [
    'security', koEn('AI 에이전트의 실행 권한을 점검하고 싶어요', 'I need to review what an AI agent can run'),
    'slack',
  ],
];

const changes = [
  ['2026-12-25', 'oncall-3am', koEn('장애 대응 게임 ‘새벽 3시 장애 당직’ 공개', 'On Call at 3 A.M., an incident response game')],
  ['2026-12-22', 'signal-harbor', koEn('Elastic Stack 입문 게임 ‘Signal Harbor’ 공개', 'Signal Harbor, a game for learning the Elastic Stack')],
  ['2026-12-21', 'myths', koEn('오해와 진실에서 내 예상과 실측 결과 비교하기', 'Test your predictions on the myth board')],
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
];

export function catalog(locale, base) {
  const root = base.replace(/\/$/, '') + (locale === 'en' ? '/en/' : '/');
  const assets = items.map((item) => {
    const { id, kind, articles, path, repo } = item;
    const url = root + kind + '/#' + id;
    const note = root + articles[0] + '/';
    let link;
    if (repo) {
      link = github + repo + (locale === 'ko' ? '/blob/main/README.ko.md' : '');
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
      parent: item.parent,
      topic: item.group?.id,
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
  const routes = paths.map(([area, title, ...ids]) => ({ area, title: title[locale], steps: ids.map(get) }));
  function recommendations(id) {
    const matches = assets.filter((a) => a.articles.includes(id) && !a.link.startsWith(root));
    const selected = [];
    for (const kind of Object.keys(sections)) {
      const group = matches.filter((a) => a.kind === kind);
      if (group.length) selected.push(group.find((a) => a.articles[0] === id) ?? group[0]);
    }
    const claims = (mythTopics[id] ?? []).map(([key, title]) => {
      const url = new URL(get('myths').link);
      url.searchParams.set('myth', key);
      url.hash = 'mythCard';
      return { title: title[locale], link: url.href };
    });
    return { selected, moreLabs: matches.filter((a) => a.kind === 'experiments').length > 1, claims };
  }
  return { root, assets, activity, routes, recommendations };
}
