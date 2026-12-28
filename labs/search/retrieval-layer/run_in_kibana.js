// 6-6 검색 계층 실험. Kibana에 로그인한 브라우저의 개발자 도구 콘솔에서 실행합니다.
// Kibana console proxy(/api/console/proxy)로 Elasticsearch에 요청하므로 Dev Tools 권한이 있으면 됩니다.
//
// 사용법
//   1. 이 파일 전체를 콘솔에 붙여 넣습니다.
//   2. RL.CORPUS = <corpus.json 내용>; 으로 문서와 질의를 넣습니다(corpus.py가 만듭니다).
//   3. await RL.expA(); await RL.expC(); await RL.expD(); await RL.expE(); 순서로 실행합니다.
//      EIS reranker 입력 한도는 await RL.expF()로 따로 봅니다(문서 데이터 필요 없음).
//   결과는 RL.results에 쌓입니다. JSON.stringify(RL.results)로 꺼내 results/에 저장했습니다.
//
// 모든 index 이름은 lab-rl-로 시작합니다. 정리는 await RL.cleanup().

window.RL = (() => {
  const es = async (method, path, body, ndjson) => {
    const r = await fetch('/api/console/proxy?path=' + encodeURIComponent(path) + '&method=' + method, {
      method: 'POST',
      headers: { 'kbn-xsrf': 'true', 'x-elastic-internal-origin': 'Kibana', 'Content-Type': ndjson ? 'application/x-ndjson' : 'application/json' },
      body: ndjson ?? (body ? JSON.stringify(body) : undefined),
    });
    return { status: r.status, body: await r.json().catch(() => null) };
  };
  const results = {};
  const median = (ordered) => {
    if (!ordered.length || ordered.some(x => !Number.isFinite(x) || x < 0)) {
      throw new Error('Missing or invalid samples');
    }
    const m = Math.floor(ordered.length / 2);
    return ordered.length % 2 ? ordered[m] : (ordered[m - 1] + ordered[m]) / 2;
  };
  const ANALYSIS = { analyzer: { ko: { type: 'custom', tokenizer: 'nori_tokenizer', filter: ['lowercase', 'nori_part_of_speech', 'nori_readingform'] } } };

  // 문서 단위 index: 문서 하나를 semantic_text 필드 하나에 통째로 넣고 chunking을 Elasticsearch에 맡깁니다.
  const docMapping = (inferenceId, chunking) => ({
    settings: { number_of_shards: 1, number_of_replicas: 0, analysis: ANALYSIS },
    mappings: {
      properties: {
        doc_id: { type: 'keyword' }, title: { type: 'text', analyzer: 'ko' }, category: { type: 'keyword' },
        audience: { type: 'keyword' }, updated: { type: 'date' },
        body: { type: 'text', analyzer: 'ko' },
        content: { type: 'semantic_text', inference_id: inferenceId, ...(chunking ? { chunking_settings: chunking } : {}) },
      },
    },
  });

  // 절 단위 index: 문서를 ## 절로 미리 자르고, 절마다 문서 제목과 절 제목을 앞에 붙여 넣습니다. chunking은 끕니다.
  const secMapping = (inferenceId) => ({
    settings: { number_of_shards: 1, number_of_replicas: 0, analysis: ANALYSIS },
    mappings: {
      properties: {
        doc_id: { type: 'keyword' }, section: { type: 'integer' }, title: { type: 'text', analyzer: 'ko' },
        heading: { type: 'text', analyzer: 'ko' }, category: { type: 'keyword' }, audience: { type: 'keyword' },
        updated: { type: 'date' }, passage: { type: 'text', analyzer: 'ko' },
        content: { type: 'semantic_text', inference_id: inferenceId, chunking_settings: { strategy: 'none' } },
      },
    },
  });

  const bulk = async (index, docs, idOf) => {
    const lines = docs.flatMap((d) => [JSON.stringify({ index: { _id: idOf(d) } }), JSON.stringify(d)]).join('\n') + '\n';
    const t0 = performance.now();
    const r = await es('POST', `${index}/_bulk?refresh=true`, null, lines);
    return { ms: Math.round(performance.now() - t0), errors: r.body?.errors, first: r.body?.items?.find((i) => i.index?.error)?.index?.error };
  };

  const create = async (index, mapping) => {
    await es('DELETE', `${index}?ignore_unavailable=true`);
    const r = await es('PUT', index, mapping);
    if (r.status !== 200) throw new Error(index + ' ' + JSON.stringify(r.body).slice(0, 400));
  };

  const loadDocs = async (index, inferenceId, chunking, withTitle = false) => {
    await create(index, docMapping(inferenceId, chunking));
    const docs = RL.CORPUS.docs.map((d) => ({
      doc_id: d.id, title: d.title, category: d.category, audience: d.audience, updated: d.updated, body: d.body, content: d.body,
    }));
    return bulk(index, docs, (d) => d.doc_id);
  };

  const passageOf = (s, withTitle) => (withTitle ? `${s.title} > ${s.heading}\n${s.text}` : s.text);
  const loadSections = async (index, inferenceId, withTitle = true) => {
    await create(index, secMapping(inferenceId));
    const docs = RL.CORPUS.sections.map((s) => ({ ...s, text: undefined, passage: passageOf(s, withTitle), content: passageOf(s, withTitle) }));
    return bulk(index, docs, (d) => `${d.doc_id}#${d.section}`);
  };

  // chunk 수와 길이, 절을 가로지른 chunk 수. _source에 들어 있는 chunk offset을 읽습니다(exclude_vectors: false, 9.2+).
  // 절을 가로지른 chunk: chunk 안에 절 제목(## )이 두 개 이상 있거나, 시작이 아닌 곳에 있는 경우.
  const chunkStats = async (index) => {
    const r = await es('POST', `${index}/_search`, { size: 100, _source: { exclude_vectors: false, includes: ['_inference_fields', 'content'] } });
    let chunks = 0, spanning = 0; const lens = [];
    for (const h of r.body.hits.hits) {
      const list = Object.values(h._source._inference_fields.content.inference.chunks).flat();
      for (const c of list) {
        chunks += 1;
        const piece = h._source.content.slice(c.start_offset, c.end_offset);
        lens.push(piece.split(/\s+/).filter(Boolean).length);
        const heads = (piece.match(/^## /gm) || []).length;
        if (heads >= 2 || (heads === 1 && !/^\s*(#|## )/.test(piece))) spanning += 1;
      }
    }
    lens.sort((a, b) => a - b);
    return { chunks, word_counts_sorted: lens, words_median: median(lens), words_max: lens[lens.length - 1], chunks_spanning_sections: spanning };
  };

  // 문서 단위 index의 결과를 절 단위로 바꿉니다. semantic highlight의 1등 chunk가 어느 절과 가장 많이 겹치는지로 정합니다.
  const sectionOfFragment = (docId, frag) => {
    const secs = RL.CORPUS.sections.filter((s) => s.doc_id === docId);
    let best = null, bestScore = -1;
    for (const s of secs) {
      const words = new Set(s.text.split(/\s+/));
      const score = frag.split(/\s+/).filter((w) => words.has(w)).length;
      if (score > bestScore) { best = s; bestScore = score; }
    }
    return best ? `${docId}#${best.section}` : `${docId}#?`;
  };

  const score = (ranked, relevant, k) => {
    const first = ranked.findIndex((id) => relevant.includes(id));
    return { hit1: first === 0 ? 1 : 0, hit3: first >= 0 && first < 3 ? 1 : 0, rr: first >= 0 && first < k ? 1 / (first + 1) : 0 };
  };
  const docScore = (ranked, relevant) => score(ranked.map((id) => id.split('#')[0]), relevant.map((id) => id.split('#')[0]), 10);

  // body를 받아 36개 질의를 돌리고 유형별 hit@1, hit@3, MRR@10과 took 중앙값을 돌려줍니다.
  const evaluate = async (index, makeBody, { docLevel = false, label } = {}) => {
    const rows = [];
    for (const q of RL.CORPUS.queries) {
      const body = makeBody(q.q);
      const t0 = performance.now();
      let r = await es('POST', `${index}/_search`, body);
      // console proxy는 Elasticsearch 오류도 200으로 감쌉니다. hits가 없으면 2초 뒤 한 번 더 보냅니다.
      const retried = !r.body?.hits;
      if (retried) { await new Promise((s) => setTimeout(s, 2000)); r = await es('POST', `${index}/_search`, body); }
      const wall = performance.now() - t0;
      if (r.status !== 200 || !r.body?.hits || r.body.timed_out !== false || r.body._shards?.failed !== 0) throw new Error(`${label} ${q.q} ${JSON.stringify(r.body).slice(0, 400)}`);
      const hits = r.body.hits.hits;
      const ranked = hits.map((h) => (h._id.includes('#') ? h._id : sectionOfFragment(h._id, (h.highlight?.content || [''])[0])));
      rows.push({ retried, q: q.q, type: q.type, top3: ranked.slice(0, 3), took: r.body.took, wall: Math.round(wall), sec: score(ranked, q.relevant, 10), doc: docScore(ranked, q.relevant) });
    }
    const agg = (filter) => {
      const xs = rows.filter(filter);
      const m = (f) => +(xs.reduce((a, x) => a + f(x), 0) / xs.length).toFixed(3);
      return { n: xs.length, sec_hit1: m((x) => x.sec.hit1), sec_hit3: m((x) => x.sec.hit3), sec_mrr: m((x) => x.sec.rr), doc_hit1: m((x) => x.doc.hit1), doc_mrr: m((x) => x.doc.rr) };
    };
    const tooks = rows.map((r) => r.took).sort((a, b) => a - b);
    const walls = rows.map((r) => r.wall).sort((a, b) => a - b);
    return {
      label, index, all: agg(() => true), keyword: agg((x) => x.type === 'keyword'), paraphrase: agg((x) => x.type === 'paraphrase'), mixed: agg((x) => x.type === 'mixed'),
      took_median_ms: median(tooks), wall_median_ms: median(walls), rows,
    };
  };

  // 질의 모양
  const SEM = (q) => ({ size: 10, _source: ['doc_id'], query: { semantic: { field: 'content', query: q } }, highlight: { fields: { content: { type: 'semantic', number_of_fragments: 1, order: 'score' } } } });
  const LEX = (q) => ({ size: 10, _source: ['doc_id'], query: { multi_match: { query: q, fields: ['title', 'heading^2', 'passage'] } } });
  const lexRetriever = (q) => ({ standard: { query: { multi_match: { query: q, fields: ['title', 'heading^2', 'passage'] } } } });
  const semRetriever = (q) => ({ standard: { query: { semantic: { field: 'content', query: q } } } });
  const RRF = (q) => ({ size: 10, _source: ['doc_id'], retriever: { rrf: { retrievers: [lexRetriever(q), semRetriever(q)] } } });
  const LINEAR = (wLex, wSem) => (q) => ({
    size: 10, _source: ['doc_id'],
    retriever: { linear: { retrievers: [{ retriever: lexRetriever(q), weight: wLex, normalizer: 'minmax' }, { retriever: semRetriever(q), weight: wSem, normalizer: 'minmax' }] } },
  });
  const RERANK = (inner, inferenceId, rankWindow) => (q) => {
    const base = inner(q);
    return {
      size: 10, _source: ['doc_id'],
      retriever: { text_similarity_reranker: { retriever: base.retriever, field: 'passage', inference_id: inferenceId, inference_text: q, ...(rankWindow ? { rank_window_size: rankWindow } : {}) } },
    };
  };

  return {
    es, results, loadDocs, loadSections, chunkStats, evaluate, SEM, LEX, RRF, LINEAR, RERANK, CORPUS: null,
    // 실험 A: chunking. 같은 모델(v5 text small)로 chunking만 바꿉니다.
    async expA() {
      const M = '.jina-embeddings-v5-text-small';
      const cfg = [
        ['A1 sentence 기본값(250/1)', 'lab-rl-a1', null],
        ['A2 sentence 60/1', 'lab-rl-a2', { strategy: 'sentence', max_chunk_size: 60, sentence_overlap: 1 }],
        ['A3 word 60/20', 'lab-rl-a3', { strategy: 'word', max_chunk_size: 60, overlap: 20 }],
        ['A4 recursive markdown 120', 'lab-rl-a4', { strategy: 'recursive', max_chunk_size: 120, separator_group: 'markdown' }],
        ['A4b recursive markdown 40', 'lab-rl-a4b', { strategy: 'recursive', max_chunk_size: 40, separator_group: 'markdown' }],
      ];
      const out = [];
      for (const [label, index, chunking] of cfg) {
        const load = await loadDocs(index, M, chunking);
        out.push({ label, load, chunks: await chunkStats(index), eval: await evaluate(index, SEM, { label }) });
      }
      for (const [label, index, withTitle] of [['A5 절 단위로 미리 자르고 제목 붙임', 'lab-rl-a5', true], ['A6 절 단위, 제목 없음', 'lab-rl-a6', false]]) {
        const load = await loadSections(index, M, withTitle);
        out.push({ label, load, eval: await evaluate(index, SEM, { label }) });
      }
      results.A = out;
      return out.map((o) => [o.label, o.chunks?.chunks, o.chunks?.words_median, o.chunks?.chunks_spanning_sections, o.eval.all, o.load.ms]);
    },
    // 실험 C: 모델과 차원. 절 단위 + 제목 구성에서 모델만 바꿉니다.
    async expC() {
      await es('PUT', '_inference/text_embedding/lab-jina-v5-small-d256', { service: 'elastic', service_settings: { model_id: 'jina-embeddings-v5-text-small', dimensions: 256 } });
      const cfg = [
        ['C1 v5 text small 1024', 'lab-rl-c1', '.jina-embeddings-v5-text-small'],
        ['C2 v5 text small 256', 'lab-rl-c2', 'lab-jina-v5-small-d256'],
        ['C3 v5 text nano 768', 'lab-rl-c3', '.jina-embeddings-v5-text-nano'],
        ['C4 v3 1024', 'lab-rl-c4', '.jina-embeddings-v3'],
      ];
      const out = [];
      for (const [label, index, ep] of cfg) {
        const load = await loadSections(index, ep, true);
        await es('POST', `${index}/_forcemerge?max_num_segments=1`);
        const du = await es('POST', `${index}/_disk_usage?run_expensive_tasks=true`);
        const f = du.body?.[index]?.fields || {};
        const vecBytes = Object.entries(f).filter(([k]) => k.includes('content')).reduce((a, [, v]) => a + (v.knn_vectors_in_bytes || 0), 0);
        const map = await es('GET', `${index}/_mapping`);
        out.push({ label, load, knn_vectors_bytes: vecBytes, mapping: map.body[index].mappings.properties.content, eval: await evaluate(index, SEM, { label }) });
      }
      results.C = out;
      return out.map((o) => [o.label, o.knn_vectors_bytes, o.load.ms, o.eval.all, o.eval.wall_median_ms]);
    },
    // 실험 D: hybrid. 실험 C의 C1 index를 씁니다.
    async expD() {
      const ix = 'lab-rl-c1';
      const cfg = [
        ['D1 lexical(Nori)', LEX], ['D2 semantic', SEM], ['D3 rrf', RRF],
        ['D4 linear 0.3/0.7', LINEAR(0.3, 0.7)], ['D5 linear 0.5/0.5', LINEAR(0.5, 0.5)], ['D6 linear 0.7/0.3', LINEAR(0.7, 0.3)],
      ];
      const out = [];
      for (const [label, fn] of cfg) out.push(await evaluate(ix, fn, { label }));
      results.D = out;
      return out.map((o) => [o.label, o.all, o.keyword.sec_hit1, o.paraphrase.sec_hit1, o.mixed.sec_hit1, o.took_median_ms]);
    },
    // 실험 E: rerank. rrf 결과 위에 reranker를 겁니다.
    async expE() {
      const ix = 'lab-rl-c1';
      const cfg = [
        ['E0 rrf만', RRF],
        ['E1 rrf + reranker v2 (기본 창 10)', RERANK(RRF, '.jina-reranker-v2-base-multilingual')],
        ['E2 rrf + reranker v3 (기본 창 10)', RERANK(RRF, '.jina-reranker-v3')],
        ['E3 rrf + reranker v3.5 (기본 창 10)', RERANK(RRF, '.jina-reranker-v3.5')],
        // reranker의 rank_window_size는 하위 retriever의 rank_window_size보다 클 수 없습니다. 둘 다 30으로 올립니다.
        ['E4 rrf(창 30) + reranker v3(창 30)', RERANK((q) => { const b = RRF(q); b.retriever.rrf.rank_window_size = 30; return b; }, '.jina-reranker-v3', 30)],
        ['E5 linear 0.3/0.7 + reranker v3', RERANK(LINEAR(0.3, 0.7), '.jina-reranker-v3')],
      ];
      const out = [];
      for (const [label, fn] of cfg) out.push(await evaluate(ix, fn, { label }));
      results.E = out;
      return out.map((o) => [o.label, o.all, o.took_median_ms, o.wall_median_ms]);
    },
    // 실험 F: EIS의 .jina-reranker-v3 입력 한도(2026-12-04). 같은 filler 뒤에 관련 문장과 무관한 문장을 붙여
    // 두 문서 점수가 같아지는 길이를 찾고, 한 요청의 문서 수 한도를 본다.
    async expF() {
      const filler = (n) => Array.from({ length: n }, (_, j) => ['garden', 'river', 'mountain', 'bread', 'music', 'window', 'yellow', 'paper'][j % 8]).join(' ');
      const rel = 'payment gateway timeout error occurred while processing order';
      const irr = 'the cat sat quietly on a warm windowsill in spring';
      const rr = (input, query = 'payment gateway timeout error') => es('POST', '_inference/rerank/.jina-reranker-v3', { query, input });
      const length = [];
      for (const n of [1500, 2000, 2040, 2100, 2500, 8000]) {
        const r = await rr([filler(n) + ' ' + rel, filler(n) + ' ' + irr]);
        const m = {}; for (const x of r.body.rerank) m[x.index] = x.relevance_score;
        length.push({ filler_words: n, relevant: m[0], irrelevant: m[1] });
      }
      const count = [];
      for (const n of [64, 200, 1000, 2000]) {
        const r = await rr(Array.from({ length: n }, (_, i) => `doc ${i} payment order cache latency`), 'payment timeout');
        count.push({ docs: n, returned: r.body?.rerank?.length, error: r.body?.error?.reason?.slice(0, 160) });
      }
      results.F = { length, count };
      return results.F;
    },
    async cleanup() {
      await es('DELETE', 'lab-rl-*?ignore_unavailable=true');
      await es('DELETE', '_inference/text_embedding/lab-jina-v5-small-d256');
    },
  };
})();
