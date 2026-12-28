// Reindex an isolated copy of built HTML. No change to the published index.
import assert from 'node:assert/strict';
import { mkdtempSync, readdirSync, readFileSync, mkdirSync, writeFileSync, rmSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { dirname, join } from 'node:path';
import { execFileSync } from 'node:child_process';
import { fileURLToPath } from 'node:url';
import * as pagefind from 'pagefind';

const [variant, group = 'dev', baseline = 'dist'] = process.argv.slice(2);
assert.ok(['base', 'title', 'tags', 'both', 'summary'].includes(variant));
assert.ok(!readFileSync(join(baseline, 'search/06-retrieval-layer/index.html'), 'utf8')
  .includes('data-article-tags data-pagefind-weight'), 'Use the original main build (see planning/search-111/results.md)');
const tmp = mkdtempSync(join(tmpdir(), 'notes-search-'));
const site = join(tmp, 'site');
const indexDir = join(tmp, 'pagefind');
const source = JSON.parse(readFileSync(join(baseline, 'pagefind/pagefind-entry.json'), 'utf8'));
function requireSuccess(response) {
  assert.deepEqual(response.errors ?? [], []);
  return response;
}
function apply(html) {
  if (!html.includes(' data-article-summary')) return html;
  if (variant === 'title' || variant === 'both') {
    html = html.replace('<h1 id="_top"', '<h1 data-pagefind-weight="10" id="_top"');
    assert.ok(html.includes('<h1 data-pagefind-weight="10"'));
  }
  if (variant === 'tags' || variant === 'both') {
    html = html.replace(/<nav class="article-topics"[^>]*>[\s\S]*?<\/nav>/, nav =>
      // A native nav is excluded even without data-pagefind-ignore.
      nav.replace('<nav ', '<div role="navigation" ').replace('</nav>', '</div>')
        .replace(' data-pagefind-ignore', '')
        .replace(' data-article-tags', ' data-article-tags data-pagefind-weight="2"')
        .replaceAll('</a><a', '</a> <a')
        .replace('</div><a ', '</div><a data-pagefind-ignore '));
    assert.ok(html.includes('data-article-tags data-pagefind-weight="2"'));
  }
  if (variant === 'summary') {
    html = html.replace(' data-article-summary', ' data-article-summary data-pagefind-weight="3"');
  }
  return html;
}
try {
  for (const file of readdirSync(baseline, { recursive: true }).filter(f => f.endsWith('.html'))) {
    const output = join(site, file);
    mkdirSync(dirname(output), { recursive: true });
    writeFileSync(output, apply(readFileSync(join(baseline, file), 'utf8')));
  }
  const { index } = requireSuccess(await pagefind.createIndex());
  requireSuccess(await index.addDirectory({ path: site }));
  requireSuccess(await index.writeFiles({ outputPath: indexDir }));
  const actual = JSON.parse(readFileSync(join(indexDir, 'pagefind-entry.json'), 'utf8'));
  for (const lang of ['ko', 'en']) assert.equal(actual.languages[lang].page_count, source.languages[lang].page_count);
  if (variant !== 'base') assert.notEqual(actual.languages.ko.hash, source.languages.ko.hash,
    'Candidate failed to change the Korean index');
  const script = fileURLToPath(new URL('./measure-search.mjs', import.meta.url));
  process.stdout.write(execFileSync(process.execPath, [script, group, indexDir]));
} finally {
  await pagefind.close();
  rmSync(tmp, { recursive: true, force: true });
}
