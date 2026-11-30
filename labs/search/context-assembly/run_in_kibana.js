// 6-7 context 조립 실험. 06의 run_in_kibana.js를 먼저 실행해 RL과 lab-rl-c1 index가 있어야 합니다.
// Kibana에 로그인한 브라우저의 개발자 도구 콘솔에서 실행합니다.
//
//   await CA.unit()          // 넘기는 단위(top1, top3, top10, 문서 전체)별 LLM 답 비교
//   await CA.dls()           // DLS가 걸린 API key 두 개로 같은 질문
//   await CA.agent()         // Agent Builder index search tool을 관리자와 DLS API key로 호출
//   await CA.cleanup()
//
// API key는 만료 1일로 만들고 cleanup에서 지웁니다.

window.CA = (() => {
  const es = RL.es;
  const kb = async (method, path, body, apiKey) => {
    const r = await fetch(path, {
      method, credentials: apiKey ? 'omit' : 'same-origin',
      headers: { 'kbn-xsrf': 'true', 'elastic-api-version': '2023-10-31', 'x-elastic-internal-origin': 'Kibana', 'Content-Type': 'application/json', ...(apiKey ? { Authorization: 'ApiKey ' + apiKey } : {}) },
      body: body ? JSON.stringify(body) : undefined,
    });
    return { status: r.status, body: await r.json().catch(() => null) };
  };
  // API key로 Kibana console proxy를 부르면 그 key의 권한으로 Elasticsearch에 요청합니다.
  const esAs = (apiKey) => async (method, path, body) => {
    const r = await fetch('/api/console/proxy?path=' + encodeURIComponent(path) + '&method=' + method, {
      method: 'POST', credentials: 'omit',
      headers: { 'kbn-xsrf': 'true', 'x-elastic-internal-origin': 'Kibana', 'Content-Type': 'application/json', Authorization: 'ApiKey ' + apiKey },
      body: body ? JSON.stringify(body) : undefined,
    });
    return { status: r.status, body: await r.json().catch(() => null) };
  };
  const LLM = '.anthropic-claude-4.5-haiku-completion';
  const QS = [
    { q: 'SecureLink 동시에 몇 대까지 접속 가능', expect: 'vpn-win#3', fact: '두 대' },
    { q: '운영 DB에서 데이터 좀 조회해야 합니다', expect: 'db-access#2', fact: '4시간' },
    { q: 'Orbit에서 잘못 배포한 버전 되돌리기', expect: 'deploy-pipeline#4', fact: '롤백' },
    { q: 'CorpSync 용량 다 차면 어떻게 되나', expect: 'backup#4', fact: '100GB' },
    { q: '새벽에 호출 왔는데 못 받으면 어떻게 되나요', expect: 'oncall#2', fact: '부 당직' },
    { q: 'SEV2 장애 사후 검토는 언제까지', expect: 'incident-sev#4', fact: '5영업일' },
    { q: '회의실 예약이 저절로 취소됐어요', expect: 'meeting-room#1', fact: '10분' },
    { q: '사내 식당 이번 주 메뉴 알려줘', expect: null, fact: null },
  ];
  const search = async (q, call = es) => {
    const b = RL.RERANK(RL.LINEAR(0.3, 0.7), '.jina-reranker-v3')(q);
    b._source = ['doc_id', 'section', 'title', 'heading', 'passage', 'updated', 'audience'];
    const r = await call('POST', 'lab-rl-c1/_search', b);
    if (!r.body?.hits) throw new Error(JSON.stringify(r.body).slice(0, 400));
    return r.body.hits.hits;
  };
  // context에 넣는 형식: [ID] 문서 제목 > 절 제목 (갱신 날짜) + 본문
  const fmt = (h) => `[${h._id}] ${h._source.title} > ${h._source.heading} (갱신 ${h._source.updated})\n${h._source.passage.split('\n').slice(1).join(' ')}`;
  const prompt = (q, ctx) => `아래 사내 문서만 근거로 질문에 한국어로 짧게 답하세요. 답 끝에 근거 문서 ID를 [문서ID] 형식으로 적으세요. 문서에 답이 없으면 "문서에서 찾지 못했습니다"라고만 답하세요.\n\n# 문서\n${ctx}\n\n# 질문\n${q}`;
  const ask = async (q, ctx) => {
    const t0 = performance.now();
    const r = await es('POST', `_inference/completion/${LLM}`, { input: prompt(q, ctx) });
    return { ms: Math.round(performance.now() - t0), answer: r.body?.completion?.[0]?.result ?? JSON.stringify(r.body).slice(0, 200) };
  };
  const mkKey = async (name, indices, applications) => (await es('POST', '_security/api_key', {
    name, expiration: '1d', metadata: { purpose: 'engineering-notes lab' },
    role_descriptors: { r: { cluster: ['monitor_inference'], indices, applications } },
  })).body;
  const keys = {};
  return {
    keys,
    async unit() {
      const out = [];
      for (const x of QS) {
        const hits = await search(x.q);
        const top = hits[0];
        const doc = RL.CORPUS.docs.find((d) => d.id === top._source.doc_id);
        const variants = {
          top1: fmt(top),
          top3: hits.slice(0, 3).map(fmt).join('\n\n'),
          top10: hits.slice(0, 10).map(fmt).join('\n\n'),
          whole_doc: `[${doc.id}] ${doc.title} (갱신 ${doc.updated})\n${doc.body}`,
        };
        const row = { q: x.q, top_hits: hits.slice(0, 3).map((h) => h._id) };
        for (const [k, ctx] of Object.entries(variants)) {
          const a = await ask(x.q, ctx);
          row[k] = { chars: ctx.length, ms: a.ms, answer: a.answer, cites_expect: x.expect ? a.answer.includes(x.expect.split('#')[0]) : null, has_fact: x.fact ? a.answer.includes(x.fact) : a.answer.includes('찾지 못') };
        }
        out.push(row);
      }
      return out;
    },
    async dls() {
      const dev = [{ application: 'kibana-.kibana', privileges: ['feature_dev_tools.all'], resources: ['*'] }];
      keys.all = await mkKey('lab-rl-dls-all', [{ names: ['lab-rl-c1'], privileges: ['read'], query: { term: { audience: 'all' } } }], dev);
      keys.dev = await mkKey('lab-rl-dls-dev', [{ names: ['lab-rl-c1'], privileges: ['read'], query: { terms: { audience: ['all', 'dev'] } } }], dev);
      const out = {};
      for (const who of ['all', 'dev']) {
        const call = esAs(keys[who].encoded);
        const count = (await call('POST', 'lab-rl-c1/_count', {})).body.count;
        const rows = [];
        for (const q of ['운영 DB에서 데이터 좀 조회해야 합니다', '새벽에 호출 왔는데 못 받으면 어떻게 되나요']) {
          const hits = await search(q, call);
          const a = await ask(q, hits.slice(0, 3).map(fmt).join('\n\n'));
          rows.push({ q, top3: hits.slice(0, 3).map((h) => h._id), answer: a.answer });
        }
        out[who] = { visible_sections: count, rows };
      }
      return out;
    },
    async agent() {
      await kb('POST', '/api/agent_builder/tools', {
        id: 'lab.it_manual_search', type: 'index_search', tags: ['lab'], configuration: { pattern: 'lab-rl-c1' },
        description: '사내 IT 운영 매뉴얼(VPN, 계정, 배포, DB 접근, 백업, 장애, 당직, 장비)을 절 단위로 검색합니다. 사내 IT 절차를 묻는 질문에 씁니다.',
      });
      await kb('POST', '/api/agent_builder/agents', {
        id: 'lab-it-helpdesk', name: 'Lab IT helpdesk', description: '사내 IT 운영 매뉴얼로 답하는 lab agent', labels: ['lab'],
        configuration: {
          instructions: '사내 IT 운영 매뉴얼 검색 결과만 근거로 한국어로 짧게 답하세요. 답 끝에 근거 문서의 doc_id와 section을 적으세요. 검색 결과에 답이 없으면 찾지 못했다고 답하세요.',
          tools: [{ tool_ids: ['lab.it_manual_search'] }],
        },
      });
      keys.ab = await mkKey('lab-ab-dls-all',
        [{ names: ['lab-rl-c1'], privileges: ['read', 'view_index_metadata'], query: { term: { audience: 'all' } } }],
        [{ application: 'kibana-.kibana', privileges: ['feature_agentBuilder.read', 'feature_actions.read'], resources: ['*'] }]);
      const input = '운영 DB에서 데이터 좀 조회해야 합니다. 신청하면 몇 시간 동안 쓸 수 있나요?';
      const run = async (apiKey) => {
        const t0 = performance.now();
        const r = await kb('POST', '/api/agent_builder/converse', { agent_id: 'lab-it-helpdesk', input }, apiKey);
        return { ms: Math.round(performance.now() - t0), answer: r.body?.response?.message, tool_calls: (r.body?.steps || []).filter((s) => s.type === 'tool_call').map((s) => s.params) };
      };
      return { admin: await run(), api_key_audience_all: await run(keys.ab.encoded) };
    },
    async cleanup() {
      const ids = Object.values(keys).map((k) => k.id);
      if (ids.length) await es('DELETE', '_security/api_key', { ids });
      await kb('DELETE', '/api/agent_builder/agents/lab-it-helpdesk');
      await kb('DELETE', '/api/agent_builder/tools/lab.it_manual_search');
    },
  };
})();
