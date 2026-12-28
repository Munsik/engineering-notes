// Run after npm run build. Use the same Playwright installation as check-hub.cjs.
import assert from 'node:assert/strict';
import { createServer } from 'node:http';
import { createRequire } from 'node:module';
import { readFileSync, existsSync } from 'node:fs';
import { join } from 'node:path';
const { chromium } = createRequire(import.meta.url)('playwright-core');

const [set = 'all', dir = 'dist/pagefind'] = process.argv.slice(2);
assert.ok(['dev', 'check', 'all'].includes(set));
const queries = readFileSync('planning/search-111/queries.tsv', 'utf8').trim().split(/\r?\n/).slice(1)
  .map(line => {
    const [group, ko, en, target] = line.split('\t');
    return { group, ko, en, target };
  }).filter(row => set === 'all' || row.group === set);
assert.equal(queries.length, { dev: 12, check: 8, all: 20 }[set]);
const manifest = JSON.parse(readFileSync(join(dir, 'pagefind-entry.json'), 'utf8'));
// Starlight passes these settings to PagefindUI. The API defaults can
// return a different order. Verify them against the production bundle.
const ranking = { pageLength: 0.1, termFrequency: 0.1, termSaturation: 2, termSimilarity: 9, diacriticSimilarity: 0.8 };
const root = '/engineering-notes/';
const prefix = root + 'pagefind/';
// Serve only the generated index on loopback. Set the document language before
// importing the browser API, just like the localized Starlight search dialog.
const server = createServer((req, res) => {
  const path = new URL(req.url, 'http://localhost').pathname;
  if ([root, root + 'en/'].includes(path)) {
    res.setHeader('Content-Type', 'text/html; charset=utf-8');
    res.end(`<!doctype html><html lang="${path === root ? 'ko' : 'en'}"><title>Search</title></html>`);
    return;
  }
  const name = path.slice(prefix.length);
  if (!path.startsWith(prefix) || !/^(?:(?:index|fragment)\/)?[\w.-]+\.[\w]+$/.test(name)
    || !existsSync(join(dir, name))) {
    res.writeHead(404).end();
    return;
  }
  res.setHeader('Content-Type', name.endsWith('.js') ? 'text/javascript' :
    name.endsWith('.json') ? 'application/json' : 'application/octet-stream');
  res.end(readFileSync(join(dir, name)));
});
await new Promise(resolve => server.listen(0, '127.0.0.1', resolve));
let browser;
try {
  browser = await chromium.launch({ channel: 'chrome' });
  const rows = [];
  for (const lang of ['ko', 'en']) {
    const page = await browser.newPage();
    const localeRoot = root + (lang === 'en' ? 'en/' : '');
    await page.goto(`http://127.0.0.1:${server.address().port}${localeRoot}`);
    const results = await page.evaluate(async ({ terms, root, ranking }) => {
      const pagefind = await import(root + 'pagefind/pagefind.js');
      await pagefind.options({ baseUrl: root, ranking });
      const rows = [];
      for (const term of terms) {
        const { results } = await pagefind.search(term);
        const top = await Promise.all(results.slice(0, 10).map(async hit =>
          new URL((await hit.data()).url, location.origin).pathname));
        rows.push({ total: results.length, top });
      }
      return rows;
    }, { terms: queries.map(q => q[lang]), root, ranking });
    await page.close();
    for (const [i, { top, total }] of results.entries()) {
      const { group, target } = queries[i];
      for (const path of top) {
        assert.ok(path.startsWith(localeRoot) && (lang === 'en' || !path.startsWith(root + 'en/')), path);
      }
      const rank = top.indexOf(localeRoot + target + '/') + 1;
      rows.push({ lang, group, query: queries[i][lang], target, rank: rank || null, total, top });
    }
    assert.ok(results.some(r => r.total > 0), `No results for ${lang}`);
  }
  console.log(JSON.stringify({ manifest, ranking, rows }, null, 2));
} finally {
  await browser?.close();
  server.close();
}
