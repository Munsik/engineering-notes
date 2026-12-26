// 보안과 접근 통제 02, 04 실험. Kibana에 로그인한 브라우저의 개발자 도구 콘솔에서 실행합니다.
// API key의 Authorization 헤더로 Kibana console proxy를 부르면 그 key의 권한으로 Elasticsearch에 요청합니다.
// key에는 console을 쓸 수 있는 Kibana 권한(feature_dev_tools.all)을 함께 줍니다.
//
//   await ACC.buildIndex(SOURCE_INDEX)  // 200만 건 index(lab-acl)를 reindex로 만듦. task id를 돌려줌
//   await ACC.makeKeys()                // DLS, FLS 조합별 API key(만료 1일)
//   await ACC.perf()                    // 질의 3종의 took
//   await ACC.leaks()                   // DLS, FLS에서 무엇이 보이고 무엇이 가려지는지
//   await ACC.merge()                   // role descriptor 두 개가 합쳐질 때
//   await ACC.keyLifecycle()            // 만료, 무효화, 파생 key
//   await ACC.discoverPrivilege()       // 01: Discover 권한의 옛 이름(feature_discover)과 새 이름(feature_discover_v2) 확인
//   await ACC.cleanup()

window.ACC = (() => {
  const es = async (method, path, body) => {
    const r = await fetch('/api/console/proxy?path=' + encodeURIComponent(path) + '&method=' + method, { method: 'POST', headers: { 'kbn-xsrf': 'true', 'x-elastic-internal-origin': 'Kibana', 'Content-Type': 'application/json' }, body: body ? JSON.stringify(body) : undefined });
    return { status: r.status, body: await r.json().catch(() => null) };
  };
  const asKey = (encoded) => async (method, path, body) => {
    const r = await fetch('/api/console/proxy?path=' + encodeURIComponent(path) + '&method=' + method, { method: 'POST', credentials: 'omit', headers: { 'kbn-xsrf': 'true', 'x-elastic-internal-origin': 'Kibana', 'Content-Type': 'application/json', Authorization: 'ApiKey ' + encoded }, body: body ? JSON.stringify(body) : undefined });
    return { status: r.status, body: await r.json().catch(() => null) };
  };
  const APP = [{ application: 'kibana-.kibana', privileges: ['feature_dev_tools.all'], resources: ['*'] }];
  const mk = async (name, descriptors, expiration = '1d') => (await es('POST', '_security/api_key', { name, expiration, metadata: { purpose: 'engineering-notes lab' }, role_descriptors: descriptors })).body;
  const idx = (extra) => ({ r: { indices: [{ names: ['lab-acl'], privileges: ['read', 'view_index_metadata'], ...extra }], applications: APP } });
  const keys = {};
  return {
    keys,
    async buildIndex(source) {
      await es('PUT', 'lab-acl', { settings: { number_of_shards: 1, number_of_replicas: 0, refresh_interval: '-1' }, mappings: { dynamic: false, properties: { '@timestamp': { type: 'date' }, message: { type: 'text' }, dept: { type: 'keyword' }, grade: { type: 'keyword' }, owner: { type: 'keyword' }, salary: { type: 'long' }, ssn_masked: { type: 'keyword' } } } });
      const script = "int h = ctx._id.hashCode() & 0x7fffffff; ctx._source.dept = 'd' + (h % 20); ctx._source.grade = (h % 100) < 5 ? 'secret' : 'normal'; ctx._source.owner = 'u' + (h % 500); ctx._source.salary = 3000 + (h % 7000); ctx._source.ssn_masked = '******-' + (h % 9000 + 1000);";
      return (await es('POST', '_reindex?wait_for_completion=false&slices=auto', { max_docs: 2000000, source: { index: source, _source: ['@timestamp', 'message'] }, dest: { index: 'lab-acl' }, script: { lang: 'painless', source: script } })).body.task;
    },
    async makeKeys() {
      await es('PUT', 'lab-acl/_settings', { index: { refresh_interval: '1s' } });
      await es('POST', 'lab-acl/_forcemerge?max_num_segments=1');
      keys.none = await mk('lab-acl-none', idx({}));
      keys.d5 = await mk('lab-acl-dls-5pct', idx({ query: { term: { dept: 'd3' } } }));
      keys.d50 = await mk('lab-acl-dls-50pct', idx({ query: { terms: { dept: ['d0', 'd1', 'd2', 'd3', 'd4', 'd5', 'd6', 'd7', 'd8', 'd9'] } } }));
      keys.bool = await mk('lab-acl-dls-bool', idx({ query: { bool: { filter: [{ terms: { dept: ['d3', 'd4', 'd5'] } }], must_not: [{ term: { grade: 'secret' } }] } } }));
      keys.fls = await mk('lab-acl-fls', idx({ field_security: { grant: ['*'], except: ['salary', 'ssn_masked'] } }));
      return Object.keys(keys);
    },
    async perf() {
      const Q = {
        search: { size: 10, query: { match: { message: 'payload' } }, sort: [{ '@timestamp': 'desc' }] },
        agg: { size: 0, aggs: { o: { terms: { field: 'owner', size: 10 }, aggs: { s: { avg: { field: 'salary' } } } } } },
        count: { size: 0, track_total_hits: true, query: { match_all: {} } },
      };
      const out = {};
      for (const k of ['none', 'd5', 'd50', 'bool', 'fls']) {
        const call = asKey(keys[k].encoded); out[k] = {};
        for (const [name, body] of Object.entries(Q)) {
          const reset = await es('POST', 'lab-acl/_cache/clear?query=true&request=true');
          if (reset.status !== 200 || reset.body?._shards?.failed !== 0) throw new Error('Cache reset failed');
          const samples = [];
          for (let i = 0; i < 13; i++) {
            const result = await call('POST', 'lab-acl/_search?request_cache=false', body);
            const { took, timed_out, _shards } = result.body ?? {};
            if (result.status !== 200 || timed_out !== false || _shards?.failed !== 0 ||
                !Number.isSafeInteger(took) || took < 0) {
              throw new Error(`Incomplete measurement: ${k}/${name}/${i}`);
            }
            samples.push(took);
          }
          const [first, ...repeats] = samples;
          const ordered = [...repeats].sort((a, b) => a - b);
          out[k][name] = {
            first, repeats, median: (ordered[5] + ordered[6]) / 2,
            upperMiddle: ordered[6], p90: ordered[10],
          };
        }
      }
      return out;
    },
    async leaks() {
      const F = asKey(keys.fls.encoded), D = asKey(keys.d5.encoded);
      return {
        fls_source: Object.keys((await F('POST', 'lab-acl/_search', { size: 1 })).body.hits.hits[0]._source),
        fls_avg_salary: (await F('POST', 'lab-acl/_search', { size: 0, aggs: { s: { avg: { field: 'salary' } } } })).body.aggregations.s,
        fls_range_count: (await F('POST', 'lab-acl/_count', { query: { range: { salary: { gte: 9000 } } } })).body.count,
        fls_field_caps: Object.keys((await F('GET', 'lab-acl/_field_caps?fields=*')).body.fields),
        dls_terms: (await D('POST', 'lab-acl/_search', { size: 0, aggs: { d: { terms: { field: 'dept', size: 30 } } } })).body.aggregations.d.buckets,
        dls_field_caps: Object.keys((await D('GET', 'lab-acl/_field_caps?fields=*')).body.fields),
        dls_significant_terms: (await D('POST', 'lab-acl/_search', { size: 0, query: { term: { dept: 'd3' } }, aggs: { st: { significant_terms: { field: 'owner', size: 3 } } } })).body.aggregations.st,
        dls_terms_enum: (await D('POST', 'lab-acl/_terms_enum', { field: 'dept' })).body,
        dls_profile: (await D('POST', 'lab-acl/_search', { profile: true, size: 0 })).body.error?.reason,
      };
    },
    async merge() {
      const a = await mk('lab-acl-merge', { dept_d3: { indices: [{ names: ['lab-acl'], privileges: ['read'], query: { term: { dept: 'd3' } }, field_security: { grant: ['*'], except: ['salary', 'ssn_masked'] } }], applications: APP }, ops_all: { indices: [{ names: ['lab-*'], privileges: ['read'] }] } });
      const b = await mk('lab-acl-merge2', { dept_d3: { indices: [{ names: ['lab-acl'], privileges: ['read'], query: { term: { dept: 'd3' } } }], applications: APP }, dept_d4: { indices: [{ names: ['lab-acl'], privileges: ['read'], query: { term: { dept: 'd4' } }, field_security: { grant: ['*'], except: ['salary'] } }] } });
      keys.merge = a; keys.merge2 = b;
      return {
        dls_fls_plus_unrestricted: (await asKey(a.encoded)('POST', 'lab-acl/_count', {})).body.count,
        d3_plus_d4_fls: (await asKey(b.encoded)('POST', 'lab-acl/_search', { size: 0, aggs: { d: { terms: { field: 'dept' }, aggs: { s: { avg: { field: 'salary' } } } } } })).body.aggregations.d.buckets,
      };
    },
    async keyLifecycle() {
      const short = await mk('lab-ak-short', { r: { cluster: ['monitor'], applications: APP } }, '1m');
      const before = (await asKey(short.encoded)('GET', '_security/_authenticate')).status;
      const inv = await mk('lab-ak-invalidate', { r: { cluster: ['monitor'], applications: APP } });
      await es('DELETE', '_security/api_key', { ids: [inv.id] });
      const afterInvalidate = (await asKey(inv.encoded)('GET', '_security/_authenticate')).status;
      const parent = await mk('lab-ak-parent', { r: { cluster: ['manage_own_api_key'], applications: APP } });
      const derived = (await asKey(parent.encoded)('POST', '_security/api_key', { name: 'lab-ak-child', role_descriptors: { r: { indices: [{ names: ['lab-acl'], privileges: ['read'] }] } } })).body;
      await new Promise((r) => setTimeout(r, 65000));
      const afterExpiry = (await asKey(short.encoded)('GET', '_security/_authenticate')).status;
      Object.assign(keys, { short, parent });
      return { before, afterInvalidate, derivedError: derived.error?.reason, afterExpiry };
    },
    async discoverPrivilege() {
      // Kibana role API(화면과 같은 경로)로 만든 role이 어떤 이름으로 저장되는지 보고,
      // 새 이름과 옛 이름을 가진 key로 _has_privileges를 각각 부른다.
      const H = { 'kbn-xsrf': 'true', 'x-elastic-internal-origin': 'Kibana', 'Content-Type': 'application/json' };
      await fetch('/api/security/role/lab_discover_reader', { method: 'PUT', headers: H, body: JSON.stringify({ elasticsearch: { indices: [] }, kibana: [{ base: [], feature: { discover_v2: ['read'] }, spaces: ['default'] }] }) });
      const stored = (await es('GET', '_security/role/lab_discover_reader')).body.lab_discover_reader.applications;
      const check = { application: [{ application: 'kibana-.kibana', resources: ['space:default'], privileges: ['feature_discover_v2.read', 'feature_discover.read'] }] };
      const out = { stored };
      for (const priv of ['feature_discover_v2.read', 'feature_discover.read']) {
        const k = await mk('lab-discover-' + priv, { r: { applications: [{ application: 'kibana-.kibana', resources: ['space:default'], privileges: [priv, 'feature_dev_tools.all'] }] } }, '1h');
        keys['discover_' + priv] = k;
        out[priv] = (await asKey(k.encoded)('POST', '_security/user/_has_privileges', check)).body.application['kibana-.kibana']['space:default'];
      }
      await es('DELETE', '_security/role/lab_discover_reader');
      return out;
    },
    async cleanup() {
      const ids = Object.values(keys).map((k) => k.id).filter(Boolean);
      if (ids.length) await es('DELETE', '_security/api_key', { ids });
      await es('DELETE', 'lab-acl?ignore_unavailable=true');
    },
  };
})();
