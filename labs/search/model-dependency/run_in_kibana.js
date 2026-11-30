// 6-8 모델 의존성 실험. 06의 run_in_kibana.js를 먼저 실행하고 RL.expC()까지 돌려 lab-rl-c3, lab-rl-c4가 있어야 합니다.
// Kibana에 로그인한 브라우저의 개발자 도구 콘솔에서 실행합니다. 주의: dimsSwap()은 lab-rl-c4의 mapping을 바꿉니다.

window.MD = (() => {
  const es = RL.es;
  return {
    // dot_product는 unit length vector만 받습니다. 길이를 조금씩 늘려 어디서 거부되는지 봅니다.
    async dotProduct() {
      await es('DELETE', 'lab-md-dot?ignore_unavailable=true');
      await es('PUT', 'lab-md-dot', { mappings: { properties: { v: { type: 'dense_vector', dims: 4, similarity: 'dot_product', index: true } } } });
      const out = [];
      for (const scale of [1, 1.0001, 1.001, 1.01, 1.05]) {
        const v = [0.5, 0.5, 0.5, 0.5].map((x) => x * scale);
        const r = await es('POST', 'lab-md-dot/_doc', { v });
        out.push({ magnitude: Math.sqrt(v.reduce((a, x) => a + x * x, 0)), error: r.body?.error?.reason ?? null });
      }
      return out;
    },
    // inference_id 없이 만든 semantic_text가 어느 endpoint를 쓰는지
    async defaultEndpoint() {
      await es('DELETE', 'lab-md-default?ignore_unavailable=true');
      await es('PUT', 'lab-md-default', { mappings: { properties: { c: { type: 'semantic_text' } } } });
      await es('POST', 'lab-md-default/_doc?refresh=true', { c: '기본 endpoint 확인' });
      return (await es('GET', 'lab-md-default/_mapping')).body['lab-md-default'].mappings.properties.c;
    },
    // 이미 색인한 index의 inference_id를 다른 모델로 바꿉니다. 차원이 같으면 받아들이고, 다르면 거부합니다.
    async dimsSwap() {
      const same = await es('PUT', 'lab-rl-c4/_mapping', { properties: { content: { type: 'semantic_text', inference_id: '.jina-embeddings-v5-text-small', chunking_settings: { strategy: 'none' } } } });
      const after = same.body?.error ? null : (await RL.evaluate('lab-rl-c4', RL.SEM, { label: 'v3 vectors, v5 query' })).all;
      const diff = await es('PUT', 'lab-rl-c3/_mapping', { properties: { content: { type: 'semantic_text', inference_id: '.jina-embeddings-v5-text-small', chunking_settings: { strategy: 'none' } } } });
      return { same_dims: { error: same.body?.error?.reason ?? null, after }, diff_dims: { error: diff.body?.error?.reason ?? null } };
    },
    // 새 모델 index를 만들고 reindex한 뒤 alias를 한 번에 옮깁니다.
    async aliasSwitch() {
      const OLD = 'lab-md-v3-2026-11', NEW = 'lab-md-v5s-2026-11', ALIAS = 'lab-md-search';
      await RL.loadSections(OLD, '.jina-embeddings-v3', true);
      await es('POST', '_aliases', { actions: [{ add: { index: OLD, alias: ALIAS, is_write_index: true } }] });
      const m = (await es('GET', `${OLD}/_mapping`)).body[OLD].mappings.properties;
      m.content = { type: 'semantic_text', inference_id: '.jina-embeddings-v5-text-small', chunking_settings: { strategy: 'none' } };
      const analysis = (await es('GET', `${OLD}/_settings`)).body[OLD].settings.index.analysis;
      await es('DELETE', `${NEW}?ignore_unavailable=true`);
      await es('PUT', NEW, { settings: { number_of_shards: 1, number_of_replicas: 0, analysis }, mappings: { properties: m } });
      const reindex = (await es('POST', '_reindex?wait_for_completion=true&refresh=true', { source: { index: OLD }, dest: { index: NEW } })).body;
      const before = (await RL.evaluate(ALIAS, RL.SEM, { label: 'alias -> old' })).all;
      const candidate = (await RL.evaluate(NEW, RL.SEM, { label: 'new direct' })).all;
      await es('POST', '_aliases', { actions: [{ remove: { index: OLD, alias: ALIAS } }, { add: { index: NEW, alias: ALIAS, is_write_index: true } }] });
      const after = (await RL.evaluate(ALIAS, RL.SEM, { label: 'alias -> new' })).all;
      return { reindex: { created: reindex.created, failures: reindex.failures?.length }, before, candidate, after };
    },
    async cleanup() { await es('DELETE', 'lab-md-*?ignore_unavailable=true'); },
  };
})();
