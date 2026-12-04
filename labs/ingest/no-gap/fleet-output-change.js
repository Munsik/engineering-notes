// 03. 무중단 수집: 출력과 integration을 바꿀 때 Agent가 파일을 다시 읽는지 확인
// 2026-12-04, Elastic Cloud Hosted 9.5.5 + Elastic Agent 9.5.5(Docker, Fleet 등록)에서 실행했습니다.
//
// Kibana에 로그인한 브라우저 탭의 개발자 도구 콘솔에 붙여 넣어 씁니다. 단계마다 30초에서 40초를 기다린 뒤 count()를 봅니다.
//
//   await FOC.setup()                 // filestream package 설치, 두 번째 ES 출력, Agent 정책, integration, enrollment token
//   -> 아래 docker 명령으로 Agent를 띄운다(1,000줄 파일을 만든 뒤 Agent 시작)
//   await FOC.count()                 // 1,000
//   await FOC.setOutput(FOC.ids.out2) // 다른 출력으로: 다시 읽음
//   await FOC.editOutput()            // 같은 출력의 preset 수정: 다시 읽지 않음
//   await FOC.setOutput('fleet-default-output') // 처음 출력으로 되돌림: 다시 읽음
//   await FOC.editIntegration({ tags: ['edited'] })  // integration 설정 수정: 다시 읽지 않음
//   await FOC.recreateIntegration()   // integration 삭제 후 다시 추가: 다시 읽음
//   await FOC.editIntegration({ ignore_older: '5m' }); await FOC.setOutput(FOC.ids.out2)  // 파일이 5분 넘게 그대로면 다시 읽지 않음
//   await FOC.cleanup(agentId)
//
// docker run -d --name lab-agent-ingest03 \
//   -e FLEET_ENROLL=1 -e FLEET_URL=<Fleet Server URL> -e FLEET_ENROLLMENT_TOKEN=<token> \
//   --entrypoint /bin/bash docker.elastic.co/elastic-agent/elastic-agent:9.5.5 \
//   -c 'mkdir -p /tmp/lab && for i in $(seq 1 1000); do echo "$(date -u +%FT%TZ) lab-ingest03 line=$i"; done > /tmp/lab/app.log && exec /usr/bin/tini -- /usr/local/bin/docker-entrypoint'
//
// 결과: results/fleet-output-change.csv

window.FOC = (() => {
  const K = async (method, path, body) => {
    const r = await fetch(path, { method, headers: { 'kbn-xsrf': 'true', 'x-elastic-internal-origin': 'Kibana', 'Content-Type': 'application/json', 'elastic-api-version': '2023-10-31' }, body: body ? JSON.stringify(body) : undefined });
    return { s: r.status, b: await r.json().catch(() => null) };
  };
  const es = async (method, path, body) => {
    const r = await fetch('/api/console/proxy?path=' + encodeURIComponent(path) + '&method=' + method, { method: 'POST', headers: { 'kbn-xsrf': 'true', 'x-elastic-internal-origin': 'Kibana', 'Content-Type': 'application/json' }, body: body ? JSON.stringify(body) : undefined });
    return { status: r.status, body: await r.json().catch(() => null) };
  };
  const PKG = { name: 'filestream', version: '2.5.1' };
  const DS = 'logs-lab.ingest03-default';
  const ids = {};
  const pkgPolicy = (vars = {}) => ({
    policy_ids: [ids.policy], package: PKG, name: 'lab-ingest03-file', namespace: 'default',
    inputs: { 'filestream-filestream': { enabled: true, streams: { 'filestream.filestream': { enabled: true, vars: { paths: ['/tmp/lab/*.log'], 'data_stream.dataset': 'lab.ingest03', ...vars } } } } },
  });
  return {
    ids,
    async setup() {
      await K('POST', `/api/fleet/epm/packages/${PKG.name}/${PKG.version}`, { force: true });
      const def = (await K('GET', '/api/fleet/outputs/fleet-default-output')).b.item;
      ids.out2 = (await K('POST', '/api/fleet/outputs', { name: 'lab-es-2', type: 'elasticsearch', hosts: def.hosts })).b.item.id;
      ids.policy = (await K('POST', '/api/fleet/agent_policies', { name: 'lab-ingest03', namespace: 'default', monitoring_enabled: [] })).b.item.id;
      ids.pp = (await K('POST', '/api/fleet/package_policies', pkgPolicy())).b.item.id;
      const tok = (await K('GET', `/api/fleet/enrollment_api_keys?kuery=${encodeURIComponent(`policy_id:"${ids.policy}"`)}`)).b.items[0];
      const fleet = (await K('GET', '/api/fleet/fleet_server_hosts')).b.items.find((x) => x.is_default);
      return { ...ids, fleet_url: fleet.host_urls[0], enrollment_token: tok.api_key };
    },
    async count() {
      const r = (await es('POST', '_query', { query: `FROM ${DS} | STATS docs = COUNT(*), lines = COUNT_DISTINCT(message, 40000)` })).body;
      return r.values?.[0];
    },
    async setOutput(outputId) {
      const cur = (await K('GET', '/api/fleet/agent_policies/' + ids.policy)).b.item;
      return (await K('PUT', '/api/fleet/agent_policies/' + ids.policy, { name: cur.name, namespace: cur.namespace, data_output_id: outputId })).b.item.revision;
    },
    async editOutput(preset = 'throughput') {
      const o = (await K('GET', '/api/fleet/outputs/' + ids.out2)).b.item;
      return (await K('PUT', '/api/fleet/outputs/' + ids.out2, { name: o.name, type: o.type, hosts: o.hosts, preset })).s;
    },
    async editIntegration(vars) { return (await K('PUT', '/api/fleet/package_policies/' + ids.pp, pkgPolicy(vars))).s; },
    async recreateIntegration() {
      await K('DELETE', '/api/fleet/package_policies/' + ids.pp);
      ids.pp = (await K('POST', '/api/fleet/package_policies', pkgPolicy())).b.item.id;
      return ids.pp;
    },
    async cleanup(agentId) {
      if (agentId) await K('POST', `/api/fleet/agents/${agentId}/unenroll`, { revoke: true });
      for (const t of (await K('GET', `/api/fleet/enrollment_api_keys?kuery=${encodeURIComponent(`policy_id:"${ids.policy}"`)}`)).b.items) await K('DELETE', '/api/fleet/enrollment_api_keys/' + t.id);
      await es('DELETE', '_data_stream/' + DS);
      // 정책과 출력은 Agent가 정책에서 빠진 뒤 지운다
      await K('POST', '/api/fleet/agent_policies/delete', { agentPolicyId: ids.policy });
      await K('DELETE', '/api/fleet/outputs/' + ids.out2);
    },
  };
})();
