// 05. 오래된 데이터: S3 repository에서 partially mounted index의 첫 조회 지연(ECH 보완 실측)
//
// Kibana에 로그인한 브라우저 탭의 개발자 도구 콘솔에 붙여 넣어 실행합니다.
// 요청은 Kibana Dev Tools와 같은 console proxy(/api/console/proxy)로 보냅니다.
// 전제: Elastic Cloud Hosted, frozen tier 노드 1대 이상, 기본 repository found-snapshots(S3).
//
//   await S3LAB.load()         // 100만 건 logsdb data stream 적재(1,000건씩, 동시 4개)
//   await S3LAB.snapAndMount() // rollover, force merge, snapshot, full/partial mount
//   await S3LAB.latency(1)     // regular, fully mounted, partially mounted 조회 지연. took(ms) 기준, 첫 실행과 10번 반복의 median
//   await S3LAB.remount()      // partially mounted index를 지우고 다시 mount해 shared cache를 비움
//   await S3LAB.latency(2)
//   await S3LAB.unavailable('instance-0000000013')  // frozen shard를 쓸 수 없을 때 검색 결과 비교
//   await S3LAB.cleanup()
// 결과: results/latency_ech_s3.jsonl
//
// partially mounted를 다시 mount하면 index UUID가 바뀌어 shared cache 키(CacheKey: snapshot UUID, index 이름, shard id, 파일)가 달라지므로
// 첫 조회가 다시 S3에서 읽는다. 파일 앞부분은 .snapshot-blob-cache index에 남아 있을 수 있다.
//
// 문서 생성기는 labs/_datagen/loggen.py와 같은 필드와 분포를 쓰는 JS 판입니다. 난수 순서가 달라 문서 값은 같지 않습니다.

window.S3LAB = (() => {
  const es = async (method, path, body, raw) => {
    const r = await fetch('/api/console/proxy?path=' + encodeURIComponent(path) + '&method=' + method, {
      method: 'POST',
      headers: { 'kbn-xsrf': 'true', 'x-elastic-internal-origin': 'Kibana', 'Content-Type': raw ? 'application/x-ndjson' : 'application/json' },
      body: raw ? body : body ? JSON.stringify(body) : undefined,
    });
    const t = await r.text();
    let j; try { j = JSON.parse(t); } catch (e) { j = t; }
    return { status: r.status, body: j };
  };
  const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
  const REPO = 'found-snapshots';
  const DS = 'tier-lab-s3';
  const SERVICES = ['checkout', 'cart', 'payment', 'search', 'auth', 'catalog', 'shipping', 'notify'];
  const pick = (rnd, arr) => arr[Math.floor(rnd() * arr.length)];
  const rep = (v, n) => Array(n).fill(v);
  const LEVELS = [...rep('INFO', 80), ...rep('WARN', 12), ...rep('ERROR', 6), ...rep('DEBUG', 2)];
  const METHODS = [...rep('GET', 70), ...rep('POST', 20), ...rep('PUT', 6), ...rep('DELETE', 4)];
  const STATUS = [...rep(200, 85), ...rep(201, 4), ...rep(304, 3), ...rep(400, 2), ...rep(404, 3), ...rep(500, 2), 503];
  const PATHS = ['/api/v1/orders', '/api/v1/cart', '/api/v1/items', '/api/v1/login', '/api/v1/search', '/api/v1/payments', '/api/v1/users', '/health', '/api/v2/recommendations', '/static/app.js'];
  const REGIONS = ['ap-northeast-2a', 'ap-northeast-2b', 'ap-northeast-2c'];
  const AGENTS = ['Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Safari/537.36', 'Mozilla/5.0 (iPhone; CPU iPhone OS 18_1 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Mobile/15E148', 'okhttp/4.12.0', 'curl/8.10.1', 'Go-http-client/2.0'];
  const TEMPLATES = [
    (o) => `${o.method} ${o.path}/${o.id} completed status=${o.status} duration=${o.ms}ms user=${o.user}`,
    (o) => `connection pool exhausted for datasource ${o.svc}-db, active=${o.a} idle=0 waiting=${o.w}`,
    (o) => `cache miss key=${o.svc}:${o.id} ttl=300 fallback=origin latency=${o.ms}ms`,
    (o) => `user ${o.user} authenticated via oauth2 client=${o.svc}-web session=${o.sid}`,
    (o) => `timeout calling ${o.svc}-backend after ${o.ms}ms retry=${o.r}/3 trace=${o.tid.slice(0, 16)}`,
    (o) => `order ${o.id} state changed from PENDING to CONFIRMED by ${o.user}`,
    (o) => `slow query on table ${o.svc}_events took ${o.ms}ms rows=${o.a}`,
    (o) => `published event ${o.svc}.updated partition=${o.r} offset=${o.off}`,
    (o) => `rate limit reached for client 203.0.113.${o.r + 1} bucket=${o.svc} remaining=0`,
    (o) => `gc pause young generation ${o.ms}ms heap_used=${o.a}MB`,
  ];
  const rng = (seed) => { let s = seed >>> 0; return () => { s = (s * 1664525 + 1013904223) >>> 0; return s / 4294967296; }; };
  const hex = (rnd, n) => { let o = ''; for (let i = 0; i < n; i++) o += Math.floor(rnd() * 16).toString(16); return o; };
  const int = (rnd, a, b) => a + Math.floor(rnd() * (b - a + 1));
  const MAPPING = { properties: {
    '@timestamp': { type: 'date' }, host: { properties: { name: { type: 'keyword' }, ip: { type: 'ip' } } },
    service: { properties: { name: { type: 'keyword' }, version: { type: 'keyword' } } },
    log: { properties: { level: { type: 'keyword' }, logger: { type: 'keyword' } } }, message: { type: 'match_only_text' },
    event: { properties: { dataset: { type: 'keyword' }, duration: { type: 'long' } } },
    http: { properties: { request: { properties: { method: { type: 'keyword' } } }, response: { properties: { status_code: { type: 'long' }, bytes: { type: 'long' } } } } },
    url: { properties: { path: { type: 'keyword' } } }, user_agent: { properties: { original: { type: 'keyword' } } },
    client: { properties: { ip: { type: 'ip' } } }, user: { properties: { name: { type: 'keyword' } } }, trace: { properties: { id: { type: 'keyword' } } },
    process: { properties: { pid: { type: 'long' } } }, container: { properties: { id: { type: 'keyword' } } },
    cloud: { properties: { region: { type: 'keyword' } } }, labels: { properties: { env: { type: 'keyword' } } },
  } };
  // 2026-11-01T00:00:00Z부터 10ms 간격. loggen.py 기본값과 같음
  const genBatch = (seed, offset, n, hosts = 50) => {
    const rnd = rng(seed);
    const t0 = Date.UTC(2026, 10, 1) + offset * 10;
    const lines = [];
    for (let i = 0; i < n; i++) {
      const hi = Math.floor(rnd() * hosts); const h = 'host-' + String(hi).padStart(5, '0'); const svc = SERVICES[hi % 8];
      const status = pick(rnd, STATUS); const ms = Math.floor(-Math.log(1 - rnd()) * 80) + 1; const tid = hex(rnd, 32);
      const user = 'user' + String(int(rnd, 0, 1999)).padStart(4, '0');
      const o = { method: pick(rnd, METHODS), path: pick(rnd, PATHS), id: int(rnd, 1, 1e7), status, ms, user, svc, a: int(rnd, 1, 500), w: int(rnd, 1, 50), sid: hex(rnd, 16), r: int(rnd, 0, 11), tid, off: int(rnd, 1, 1e9) };
      const doc = {
        '@timestamp': new Date(t0 + i * 10 + int(rnd, 0, 9)).toISOString(),
        host: { name: h, ip: `10.0.0.${hi}` }, service: { name: svc, version: `1.${hi % 5}.0` },
        log: { level: pick(rnd, LEVELS), logger: `com.example.${svc}.Handler` }, message: pick(rnd, TEMPLATES)(o),
        event: { dataset: `${svc}.app`, duration: ms * 1000000 },
        http: { request: { method: pick(rnd, METHODS) }, response: { status_code: status, bytes: int(rnd, 200, 50000) } },
        url: { path: pick(rnd, PATHS) }, user_agent: { original: pick(rnd, AGENTS) }, client: { ip: `198.51.100.${int(rnd, 1, 254)}` },
        user: { name: pick(rnd, [user, 'user' + String(int(rnd, 0, 1999)).padStart(4, '0')]) }, trace: { id: tid },
        process: { pid: 1000 + hi * 7 }, container: { id: hex(rng(hi + 1), 12) }, cloud: { region: REGIONS[hi % 3] },
        labels: { env: rnd() < 0.9 ? 'prod' : 'stage' },
      };
      lines.push('{"create":{}}', JSON.stringify(doc));
    }
    return lines.join('\n') + '\n';
  };
  const QUERIES = {
    range_terms_agg: { size: 0, query: { range: { '@timestamp': { gte: '2026-11-01T02:00:00Z' } } }, aggs: { h: { terms: { field: 'host.name', size: 10 } } } },
    term_count: { size: 0, track_total_hits: true, query: { term: { 'service.name': 'payment' } } },
    fetch_100: { size: 100, query: { term: { 'log.level': 'ERROR' } }, sort: [{ '@timestamp': 'desc' }] },
  };
  const median = (a) => { const s = [...a].sort((x, y) => x - y); return s.length % 2 ? s[(s.length - 1) / 2] : (s[s.length / 2 - 1] + s[s.length / 2]) / 2; };
  const state = {};
  return {
    state,
    async load({ total = 1000000, batch = 1000, workers = 4 } = {}) {
      await es('PUT', '_index_template/' + DS, { index_patterns: [DS + '*'], data_stream: {}, priority: 500, template: { settings: { number_of_shards: 1, number_of_replicas: 0, 'index.mode': 'logsdb' }, mappings: MAPPING } });
      await es('DELETE', '_data_stream/' + DS);
      let next = 0; state.errors = []; state.loaded = 0;
      const worker = async () => {
        while (next < total) {
          const off = next; next += batch;
          const r = await es('POST', DS + '/_bulk', genBatch(500 + off, off, Math.min(batch, total - off)), true);
          if (r.status !== 200 || r.body.errors) state.errors.push(r.status);
          state.loaded += batch;
        }
      };
      await Promise.all(Array.from({ length: workers }, worker));
      return { loaded: state.loaded, errors: state.errors.length };
    },
    async snapAndMount() {
      await es('POST', DS + '/_rollover');
      const src = (await es('GET', '_data_stream/' + DS)).body.data_streams[0].indices[0].index_name;
      await es('POST', src + '/_forcemerge?max_num_segments=1');
      await es('PUT', src + '/_settings', { 'index.blocks.write': true });
      let t = performance.now();
      const snap = await es('PUT', `_snapshot/${REPO}/tier-lab-s3-snap?wait_for_completion=true`, { indices: src, include_global_state: false });
      const res = { source_index: src, snap_state: snap.body?.snapshot?.state, snapshot_secs: +((performance.now() - t) / 1000).toFixed(1) };
      for (const [name, storage] of [['full-lab-s3', 'full_copy'], ['partial-lab-s3', 'shared_cache']]) {
        await es('DELETE', name + '?ignore_unavailable=true');
        t = performance.now();
        await es('POST', `_snapshot/${REPO}/tier-lab-s3-snap/_mount?wait_for_completion=true&storage=${storage}`, { index: src, renamed_index: name, index_settings: { 'index.number_of_replicas': 0 } });
        await es('GET', `_cluster/health/${name}?wait_for_status=green&timeout=300s`);
        res['mount_' + name + '_secs'] = +((performance.now() - t) / 1000).toFixed(1);
      }
      Object.assign(state, res);
      return res;
    },
    async latency(run) {
      const src = state.source_index;
      const one = async (idx, q) => { const t = performance.now(); const r = await es('POST', idx + '/_search?request_cache=false', q); return { wall: performance.now() - t, took: r.body.took }; };
      const rows = [];
      for (const [label, idx] of [['regular', src], ['fully_mounted', 'full-lab-s3'], ['partially_mounted', 'partial-lab-s3']]) {
        for (const [qn, q] of Object.entries(QUERIES)) {
          const f = await one(idx, q);
          const took = []; const wall = [];
          for (let i = 0; i < 10; i++) { const r = await one(idx, q); took.push(r.took); wall.push(r.wall); }
          rows.push({ run, index: label, query: qn, first_took: f.took, first_wall: Math.round(f.wall), rep_took_p50: median(took), rep_wall_p50: Math.round(median(wall)) });
        }
      }
      const cache = (await es('GET', '_searchable_snapshots/cache/stats')).body;
      return { rows, cache };
    },
    async remount() {
      await es('DELETE', 'partial-lab-s3');
      const t = performance.now();
      await es('POST', `_snapshot/${REPO}/tier-lab-s3-snap/_mount?wait_for_completion=true&storage=shared_cache`, { index: state.source_index, renamed_index: 'partial-lab-s3', index_settings: { 'index.number_of_replicas': 0 } });
      await es('GET', '_cluster/health/partial-lab-s3?wait_for_status=green&timeout=300s');
      await es('POST', state.source_index + ',full-lab-s3/_cache/clear');
      return +((performance.now() - t) / 1000).toFixed(1);
    },
    // frozen node를 실제로 재시작하는 대신, partially mounted shard를 할당되지 않은 상태로 만든다.
    // frozen node가 한 대뿐일 때만 이 방법으로 unassigned가 된다. frozenNode는 _cat/nodes의 이름.
    async unavailable(frozenNode) {
      const pattern = `${state.source_index},full-lab-s3,partial-lab-s3`;
      await es('PUT', 'partial-lab-s3/_settings', { 'index.routing.allocation.exclude._name': frozenNode });
      await es('POST', 'partial-lab-s3/_close');
      await es('POST', 'partial-lab-s3/_open?wait_for_active_shards=0');
      await sleep(6000);
      const qAll = { size: 0, aggs: { by: { terms: { field: '_index' } } } };
      const tierOut = { bool: { must_not: { terms: { _tier: ['data_frozen'] } } } };
      const esql = `FROM ${pattern} METADATA _index | STATS c = COUNT(*) BY _index`;
      const out = {
        shard: (await es('GET', '_cat/shards/partial-lab-s3?format=json&h=state,unassigned.reason')).body,
        dsl_all: (await es('POST', pattern + '/_search', qAll)).body._shards,
        dsl_no_partial: (await es('POST', pattern + '/_search?allow_partial_search_results=false', qAll)).body.error?.type,
        dsl_tier_excluded: (await es('POST', pattern + '/_search', { ...qAll, query: tierOut })).body._shards,
        esql_all_partial: (await es('POST', '_query', { query: esql })).body.is_partial,
        esql_tier_excluded_partial: (await es('POST', '_query', { query: esql, filter: tierOut })).body.is_partial,
      };
      await es('PUT', 'partial-lab-s3/_settings', { 'index.routing.allocation.exclude._name': null });
      await es('GET', '_cluster/health/partial-lab-s3?wait_for_status=green&timeout=60s');
      return out;
    },
    async cleanup() {
      await es('DELETE', 'full-lab-s3,partial-lab-s3?ignore_unavailable=true');
      await es('DELETE', '_data_stream/' + DS);
      await es('DELETE', '_index_template/' + DS);
      await es('DELETE', `_snapshot/${REPO}/tier-lab-s3-snap`);
    },
  };
})();
console.log('loaded: S3LAB.load(), S3LAB.snapAndMount(), S3LAB.latency(run), S3LAB.remount(), S3LAB.unavailable(node), S3LAB.cleanup()');
