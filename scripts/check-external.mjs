// Verify published references without making an ordinary pull request depend on other sites.
import { execFileSync } from 'node:child_process';
import { isIP } from 'node:net';
import { readdirSync, readFileSync, writeFileSync, appendFileSync } from 'node:fs';
import { pathToFileURL } from 'node:url';
import { setTimeout as delay } from 'node:timers/promises';
import { fromMarkdown } from 'mdast-util-from-markdown';
import { gfmFromMarkdown } from 'mdast-util-gfm';
import { gfm } from 'micromark-extension-gfm';
import { mdxFromMarkdown } from 'mdast-util-mdx';
import { mdxjs } from 'micromark-extension-mdxjs';
import { parseFragment, parse } from 'parse5';

function* walk(node, children = 'children') {
  yield node;
  for (const child of node[children] ?? []) yield* walk(child, children);
}

export function collect(source, file, links) {
  const jsx = file.endsWith('.mdx');
  const frontmatter = source.match(/^---\r?\n[\s\S]*?\n---(?:\r?\n|$)/)?.[0] ?? '';
  if (/^draft:\s*true\s*$/m.test(frontmatter)) return;
  const body = frontmatter.replace(/[^\r\n]/g, ' ') + source.slice(frontmatter.length);
  const ast = fromMarkdown(body, {
    extensions: jsx ? [gfm(), mdxjs()] : [gfm()],
    mdastExtensions: jsx ? [gfmFromMarkdown(), mdxFromMarkdown()] : [gfmFromMarkdown()],
  });
  function record(raw, line) {
    if (!/^https?:\/\//i.test(raw)) return;
    const url = new URL(raw);
    if (url.origin === 'https://munsik.github.io' && url.pathname.startsWith('/engineering-notes/')) return;
    const refs = links.get(url.href) ?? new Set();
    refs.add(`${file}:${line}`);
    links.set(url.href, refs);
  }
  const nodes = [...walk(ast)];
  const used = new Set(nodes.filter(n => n.type.endsWith('Reference')).map(n => n.identifier));
  for (const n of nodes) {
    const line = n.position?.start.line;
    if (n.type === 'link' || n.type === 'image' || (n.type === 'definition' && used.has(n.identifier))) record(n.url, line);
    if (n.type === 'html') {
      for (const el of walk(parseFragment(n.value, { sourceCodeLocationInfo: true }), 'childNodes')) {
        for (const a of el.attrs ?? []) {
          if (['href', 'src'].includes(a.name)) record(a.value, line + el.sourceCodeLocation.attrs[a.name].startLine - 1);
        }
      }
    }
    if (n.type.startsWith('mdxJsx')) {
      for (const a of n.attributes) {
        if (['href', 'src'].includes(a.name) && typeof a.value === 'string') record(a.value, a.position.start.line);
      }
    }
  }
}

export function inventory(root = 'src/content/docs') {
  const links = new Map();
  for (const file of readdirSync(root, { recursive: true }).filter(p => /\.mdx?$/.test(p)).sort()) {
    const path = root + '/' + file;
    collect(readFileSync(path, 'utf8'), path, links);
  }
  return links;
}



const withoutHash = url => url.split('#')[0];
const isDoc = url => /^https:\/\/(?:www\.)?elastic\.co\/docs(?:\/|$)/.test(url);

function repositoryFiles(links) {
  // Reading the exact objects avoids hundreds of duplicate requests to our own repository.
  // If the ref isn't available locally, use the same HTTP check as any other URL.
  const refs = new Map();
  for (const url of links.keys()) {
    const m = url.match(/^https:\/\/github\.com\/Munsik\/engineering-notes\/(blob|tree)\/(main|[0-9a-f]{40})\/([^?#]+)(?:#.*)?$/);
    if (m && !m[3].includes('%')) refs.set(url, [m[1], (m[2] === 'main' ? 'HEAD' : m[2]) + ':' + m[3]]);
  }
  if (!refs.size) return new Set();
  const objects = [...refs.values()].map(([,spec]) => spec).join('\n') + '\n';
  const types = execFileSync('git', ['cat-file', '--batch-check=%(objecttype)'], {input: objects, encoding:'utf8'}).split('\n');
  return new Set([...refs].filter(([, [kind]], i) => types[i] === kind).map(([url]) => url));
}

function anchorIds(html) {
  const ids = new Set();
  for (const el of walk(parse(html), 'childNodes')) {
    for (const a of el.attrs ?? []) if (a.name === 'id' || (el.tagName === 'a' && a.name === 'name')) ids.add(a.value);
  }
  return ids;
}

export function checker({ request = fetch, pause = delay, interval = 500 } = {}) {
  const cache = new Map();
  const queues = new Map();
  const limited = new Set();
  async function get(address) {
    const { hostname, protocol, port, username, password } = new URL(address);
    if (!['http:', 'https:'].includes(protocol) || port || username || password ||
        isIP(hostname) || hostname.startsWith('[') || !hostname.includes('.') || /\.(local|localhost|internal|invalid)$/.test(hostname)) {
      return { error: 'unsupported address' };
    }
    for (let attempt = 0; attempt < 3; attempt++) {
      const previous = queues.get(hostname) ?? Promise.resolve();
      const ready = previous.then(() => pause(interval));
      queues.set(hostname, ready);
      await ready;
      if (limited.has(hostname)) return { status: 429, error: 'host rate limited' };
      try {
        const response = await request(address, {
          redirect: 'manual', signal: AbortSignal.timeout(18000),
          headers: { 'User-Agent': 'EngineeringNotes-LinkCheck/1.0 (+https://github.com/Munsik/engineering-notes)' },
        });
        const { status } = response;
        const location = response.headers.get('location');
        if (response.ok && isDoc(address) && response.headers.get('content-type')?.includes('text/html')) {
          return { status, ids: anchorIds(await response.text()) };
        }
        await response.body?.cancel();
        if (attempt < 2 && [404, 410, 408, 429, 500, 502, 503, 504].includes(status)) {
          const retry = response.headers.get('retry-after');
          const seconds = !retry ? 0 : Number(retry) || (Date.parse(retry) - Date.now()) / 1000;
          if (status === 429) limited.add(hostname);
          if (seconds > 90) return { status };
          await pause(Math.max(2000 * (attempt + 1), 1000 * (seconds || 0)));
          if (status === 429) limited.delete(hostname);
          continue;
        }
        if (status === 429) limited.add(hostname);
        return { status, location };
      } catch (error) {
        if (attempt === 2) return { error: error.cause?.code ?? error.name };
        await pause(2000 * (attempt + 1));
      }
    }
  }
  return async url => {
    let current = new URL(url);
    const seen = new Set();
    while (seen.size < 10) {
      const address = withoutHash(current.href);
      if (seen.has(address)) break;
      seen.add(address);
      if (!cache.has(address)) cache.set(address, get(address));
      const { status, location, error, ids } = await cache.get(address);
      const result = { final: current.href, status, error };
      if (status >= 300 && status < 400 && location) {
        const previous = current;
        try { current = new URL(location, previous); }
        catch { return { ...result, state:'unknown', error:'invalid redirect' }; }
        if (!location.includes('#')) current.hash = previous.hash;
        continue;
      }
      if ([404,410].includes(status)) return { ...result, state:'broken' };
      if (!status || status < 200 || status >= 300) return { ...result, state:'unknown' };
      if (isDoc(address) && current.hash) {
        if (!ids) return { ...result, state:'unknown', error:'no HTML' };
        let fragment;
        try { fragment = decodeURIComponent(current.hash.slice(1)); }
        catch { return { ...result, state:'anchor' }; }
        if (!ids.has(fragment)) return { ...result, state:'anchor' };
      }
      return { ...result, state:current.href === url ? 'ok' : 'moved' };
    }
    return { state:'unknown', final:current.href, error:'redirect loop or limit' };
  };
}

export async function audit(links, onResult) {
  const git = repositoryFiles(links);
  const check = checker();
  const queues = Object.values(Object.groupBy([...links.keys()], url => new URL(url).hostname));
  const jobs = [];
  // Rotate hosts, so that one slow provider cannot hold up the rest.
  while (queues.some(q => q.length)) for (const queue of queues) if (queue.length) jobs.push(queue.shift());
  const rows = [];
  async function worker() {
    while (jobs.length) {
      const url = jobs.shift();
      const result = git.has(url) ? { state:'git', final:url } : await check(url);
      const row = { url, ...result, sources:[...links.get(url)] };
      rows.push(row);
      onResult?.(row, rows.length);
    }
  }
  await Promise.all(Array.from({ length: 5 }, worker));
  return rows.sort((a,b) => a.url.localeCompare(b.url));
}


const labels = { broken:'깨짐', anchor:'앵커 없음', unknown:'확인 못 함', moved:'이동', ok:'정상', git:'Git 객체 확인' };
const cell = value => String(value).replaceAll('&', '&amp;').replaceAll('<', '&lt;').replaceAll('>', '&gt;')
  .replaceAll('|', '&#124;').replaceAll('`', '&#96;').replace(/[\r\n]/g, ' ');

export function summary(rows) {
  const byState = Object.groupBy(rows, row => row.state);
  const lines = [
    '## 외부 링크 점검',
    '',
    `중복 제외 ${rows.length}개 · ${Object.entries(labels).map(([k,v]) => v + ' ' + (byState[k]?.length ?? 0)).join(' · ')}`,
    '',
    '404·410만 깨짐으로 분류합니다. Git은 이 저장소의 해당 커밋에서 경로와 객체 유형을 확인한 결과입니다.',
    '이동한 주소는 내용까지 같다는 뜻이 아닙니다. 원고 수정 전 최종 주소의 내용을 확인하세요.',
    '',
    '| 판정 | 응답 | 원래 주소 | 최종 주소 | 원고와 줄 번호 |',
    '| --- | --- | --- | --- | --- |',
  ];
  let bytes = Buffer.byteLength(lines.join('\n'));
  for (const key of ['broken', 'anchor', 'unknown', 'moved']) {
    for (const r of byState[key] ?? []) {
      const sources = r.sources.map(s => cell(s.replace(/^src\/content\/docs\//, ''))).join('<br>');
      const moved = r.final === r.url ? '—' : cell(r.final);
      const line = `| ${labels[key]} | ${cell([r.status, r.error].filter(Boolean).join(' '))} | ${cell(r.url)} | ${moved} | ${sources} |`;
      bytes += Buffer.byteLength(line) + 1;
      if (bytes > 950000) return lines.concat('', '나머지 결과는 JSON 파일을 확인하세요.').join('\n');
      lines.push(line);
    }
  }
  return lines.join('\n') + '\n';
}

if (process.argv[1] && import.meta.url === pathToFileURL(process.argv[1]).href) {
  const links = inventory();
  const rows = await audit(links, (_, n) => {
    if (n % 100 === 0) console.log(`${n}/${links.size}`);
  });
  const report = summary(rows);
  console.log(report);
  if (process.env.GITHUB_STEP_SUMMARY) appendFileSync(process.env.GITHUB_STEP_SUMMARY, report);
  if (process.argv[2]) writeFileSync(process.argv[2], JSON.stringify(rows, null, 2) + '\n');
  if (rows.some(r => ['broken', 'anchor'].includes(r.state))) process.exitCode = 1;
}
