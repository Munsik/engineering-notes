// detection 01: alert가 오지 않는 상태를 믿을 수 있게 만드는 실험.
// Kibana에 로그인한 브라우저의 개발자 도구 콘솔에서 실행합니다. 40분 동안 데이터를 만들고 rule 반응을 기록합니다.
//
//   await LAB.setup()       // index 2개, connector 2개(index, 일부러 깨진 webhook), rule 6개, 감시 rule 2개
//   LAB.startGenerator()    // 15초마다 host-a, host-b, host-c의 latency_ms를 씀. 40분 뒤 멈춤
//   await LAB.notifications()  // index connector가 남긴 알림 기록
//   await LAB.eventLog()       // rule 실행, action 실행 결과(event log)
//   await LAB.cleanup()
//
// 시간표(시작 후 분): 0-6 정상(50~60ms), 6-7 host-a 400ms, 9-15 host-b 데이터 없음,
// 12-18 host-c 데이터가 4분 늦게 들어옴(12-16분 값은 400ms), 20-32 host-a가 1분마다 400과 정상을 오감,
// 34-40 host-a 400ms 유지, 40 이후 모든 host 데이터 없음(수집기 중단).

window.LAB = (() => {
  const es = async (method, path, body, ndjson) => {
    const r = await fetch('/api/console/proxy?path=' + encodeURIComponent(path) + '&method=' + method, {
      method: 'POST',
      headers: { 'kbn-xsrf': 'true', 'x-elastic-internal-origin': 'Kibana', 'Content-Type': ndjson ? 'application/x-ndjson' : 'application/json' },
      body: ndjson ?? (body ? JSON.stringify(body) : undefined),
    });
    return { status: r.status, body: await r.json().catch(() => null) };
  };
  const kb = async (method, path, body) => {
    const r = await fetch(path, { method, headers: { 'kbn-xsrf': 'true', 'elastic-api-version': '2023-10-31', 'x-elastic-internal-origin': 'Kibana', 'Content-Type': 'application/json' }, body: body ? JSON.stringify(body) : undefined });
    return { status: r.status, body: await r.json().catch(() => null) };
  };
  const ids = {};
  const freq = { summary: false, notify_when: 'onActionGroupChange', throttle: null };
  const doc = (status, reasonVar = 'context.reason') => ({ documents: [{ '@timestamp': '{{date}}', rule: '{{rule.name}}', group: '{{alert.id}}', action_group: '{{alert.actionGroup}}', status, reason: `{{${reasonVar}}}` }] });

  // custom threshold rule: 1분 평균 latency_ms > 200, host.name별
  const ct = (name, noDataBehavior, extra = {}) => ({
    name, rule_type_id: 'observability.rules.custom_threshold', consumer: 'logs', schedule: { interval: '1m' }, tags: ['lab-5-2'],
    params: {
      criteria: [{ comparator: '>', metrics: [{ name: 'A', aggType: 'avg', field: 'latency_ms' }], threshold: [200], timeSize: 1, timeUnit: 'm' }],
      groupBy: ['host.name'], noDataBehavior,
      alertOnNoData: noDataBehavior === 'alertOnNoData', alertOnGroupDisappear: noDataBehavior === 'alertOnNoData',
      searchConfiguration: { index: { title: 'lab-alerting-metrics', timeFieldName: '@timestamp' }, query: { language: 'kuery', query: '' } },
    },
    actions: [
      { id: ids.index, group: 'custom_threshold.fired', params: doc('active'), frequency: freq },
      { id: ids.index, group: 'recovered', params: doc('recovered'), frequency: freq },
      ...(noDataBehavior === 'alertOnNoData' ? [{ id: ids.index, group: 'custom_threshold.nodata', params: doc('nodata'), frequency: freq }] : []),
    ],
    ...extra,
  });

  // event log를 보는 감시 rule. 5분마다 지난 15분의 실패를 찾습니다.
  const watch = (name, esql) => ({
    name, rule_type_id: '.es-query', consumer: 'stackAlerts', schedule: { interval: '5m' }, tags: ['lab-5-2', 'watch'],
    params: { searchType: 'esqlQuery', esqlQuery: { esql }, timeField: '@timestamp', size: 100, timeWindowSize: 15, timeWindowUnit: 'm', threshold: [0], thresholdComparator: '>', groupBy: 'row' },
    actions: [{ id: ids.index, group: 'query matched', params: doc('active', 'context.message'), frequency: freq }, { id: ids.index, group: 'recovered', params: doc('recovered', 'context.message'), frequency: freq }],
  });

  let T0 = null, timer = null, late = [];
  const lat = (h, m) => {
    const base = 50 + Math.random() * 10;
    if (h === 'host-a' && m >= 6 && m < 8) return 400;
    if (h === 'host-c' && m >= 12 && m < 16) return 400;
    if (h === 'host-a' && m >= 20 && m < 32) return Math.floor(m) % 2 === 0 ? 400 : base;
    if (h === 'host-a' && m >= 34 && m < 40) return 400;
    return base;
  };
  const tick = async () => {
    const now = Date.now(), m = (now - T0) / 60000;
    if (m > 40) { clearInterval(timer); return; }
    const lines = [];
    for (const h of ['host-a', 'host-b', 'host-c']) {
      if (h === 'host-b' && m >= 9 && m < 15) continue;
      if (h === 'host-c' && m >= 12 && m < 18) { late.push({ ts: now, v: lat(h, m) }); continue; }
      lines.push('{"index":{}}', JSON.stringify({ '@timestamp': now, 'host.name': h, latency_ms: lat(h, m) }));
    }
    late = late.filter((d) => {
      if (now - d.ts < 4 * 60000) return true;
      lines.push('{"index":{}}', JSON.stringify({ '@timestamp': d.ts, 'host.name': 'host-c', latency_ms: d.v, late: true }));
      return false;
    });
    if (lines.length) await es('POST', 'lab-alerting-metrics/_bulk', null, lines.join('\n') + '\n');
  };

  return {
    ids,
    async setup() {
      await es('PUT', 'lab-alerting-metrics', { mappings: { properties: { '@timestamp': { type: 'date' }, host: { properties: { name: { type: 'keyword' } } }, latency_ms: { type: 'float' }, late: { type: 'boolean' } } } });
      await es('PUT', 'lab-alert-notifications', { mappings: { properties: { '@timestamp': { type: 'date' }, rule: { type: 'keyword' }, group: { type: 'keyword' }, action_group: { type: 'keyword' }, status: { type: 'keyword' }, reason: { type: 'text' } } } });
      ids.index = (await kb('POST', '/api/actions/connector', { name: 'lab-alert-notifications (index)', connector_type_id: '.index', config: { index: 'lab-alert-notifications', executionTimeField: '@timestamp', refresh: true } })).body.id;
      ids.hook = (await kb('POST', '/api/actions/connector', { name: 'lab-broken-webhook', connector_type_id: '.webhook', config: { url: 'https://lab-unreachable.invalid/hook', method: 'post', hasAuth: false } })).body.id;
      const rules = [
        ct('lab-ct-recover', 'recover'),
        ct('lab-ct-nodata', 'alertOnNoData'),
        ct('lab-ct-delay3', 'recover', { alert_delay: { active: 3 } }),
        ct('lab-ct-flapping', 'recover', { flapping: { look_back_window: 10, status_change_threshold: 3 } }),
        {
          name: 'lab-es-gap-host-b', rule_type_id: '.es-query', consumer: 'stackAlerts', schedule: { interval: '1m' }, tags: ['lab-5-2'],
          params: { searchType: 'esQuery', index: ['lab-alerting-metrics'], timeField: '@timestamp', esQuery: JSON.stringify({ query: { term: { 'host.name': 'host-b' } } }), size: 0, timeWindowSize: 2, timeWindowUnit: 'm', threshold: [1], thresholdComparator: '<', aggType: 'count', groupBy: 'all', excludeHitsFromPreviousRun: false },
          actions: [
            { id: ids.index, group: 'query matched', params: doc('active', 'context.message'), frequency: freq },
            { id: ids.index, group: 'recovered', params: doc('recovered', 'context.message'), frequency: freq },
            { id: ids.hook, group: 'query matched', params: { body: '{"rule":"{{rule.name}}"}' }, frequency: freq },
          ],
        },
        {
          name: 'lab-esql-missing-index', rule_type_id: '.es-query', consumer: 'stackAlerts', schedule: { interval: '1m' }, tags: ['lab-5-2'],
          params: { searchType: 'esqlQuery', esqlQuery: { esql: 'FROM lab-missing-index | LIMIT 10' }, timeField: '@timestamp', size: 0, timeWindowSize: 2, timeWindowUnit: 'm', threshold: [0], thresholdComparator: '>' },
          actions: [{ id: ids.index, group: 'query matched', params: doc('active', 'context.message'), frequency: freq }],
        },
        watch('lab-watch-rule-failures', 'FROM .kibana-event-log-* | WHERE event.provider == "alerting" AND event.action == "execute" AND event.outcome == "failure" | STATS failures = COUNT(*) BY rule.name | KEEP rule.name, failures'),
        watch('lab-watch-action-failures', 'FROM .kibana-event-log-* | WHERE event.provider == "actions" AND event.action == "execute" AND event.outcome == "failure" | STATS failures = COUNT(*) BY kibana.action.name | KEEP kibana.action.name, failures'),
      ];
      ids.rules = [];
      for (const r of rules) ids.rules.push((await kb('POST', '/api/alerting/rule', r)).body.id);
      return ids;
    },
    startGenerator() { T0 = Date.now(); timer = setInterval(tick, 15000); tick(); return new Date(T0).toISOString(); },
    async notifications() {
      const r = await es('POST', 'lab-alert-notifications/_search', { size: 500, sort: [{ '@timestamp': 'asc' }] });
      return r.body.hits.hits.map((h) => [h._source['@timestamp'], h._source.rule, h._source.group, h._source.status]);
    },
    async eventLog(since) {
      const q = `FROM .kibana-event-log-* | WHERE @timestamp >= "${since}" AND (rule.name LIKE "lab-*" OR kibana.action.name LIKE "lab-*") | STATS n = COUNT(*) BY event.provider, event.action, event.outcome, rule.name, kibana.action.name`;
      return (await es('POST', '_query', { query: q })).body;
    },
    async cleanup() {
      for (const id of ids.rules || []) await kb('DELETE', `/api/alerting/rule/${id}`);
      for (const id of [ids.index, ids.hook]) if (id) await kb('DELETE', `/api/actions/connector/${id}`);
      await es('DELETE', 'lab-alerting-metrics,lab-alert-notifications?ignore_unavailable=true');
    },
  };
})();
