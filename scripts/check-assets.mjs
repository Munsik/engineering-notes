// Validate published target IDs, bilingual labels and article associations without a network dependency.
import assert from 'node:assert/strict';
import { existsSync, readFileSync } from 'node:fs';
import { catalog, sections } from '../src/site-assets.mjs';

const base = '/engineering-notes';
const ids = new Set();
for (const lang of ['ko', 'en']) {
  const { root, assets, activity, routes } = catalog(lang, base);
  const keys = assets.map((a) => a.id);
  assert.equal(new Set(keys).size, keys.length);
  const pages = new Map(
    Object.keys(sections).map((kind) => [
      kind,
      readFileSync('dist' + root.slice(base.length) + kind + '/index.html', 'utf8'),
    ]),
  );
  for (const a of assets) {
    const page = pages.get(a.kind);
    assert.match(a.id, /^[a-z0-9-]+$/);
    assert(page.includes('id="' + a.id + '"'), a.id);
    assert(a.title && a.mode && a.description && a.articles.length, a.id);
    assert(lang === 'ko' ? /[가-힣]/.test(a.title) : !/[가-힣]/.test(a.title), a.id);
    assert.equal(a.url, root + a.kind + '/#' + a.id);
    for (const note of a.articles)
      assert(existsSync('dist' + root.slice(base.length) + note + '/index.html'), note);
    if (a.link.startsWith('https://munsik.github.io/'))
      assert.equal(new URL(a.link).searchParams.get('lang'), lang);
    if (lang === 'ko') ids.add(a.id);
    else assert(ids.has(a.id));
  }
  for (const path of routes) assert(path.title && path.steps.length);
  for (const item of activity) {
    assert(item.t && item.s && item.h.startsWith(root));
    assert.match(item.d, /^\d{4}-\d\d-\d\d$/);
  }
  console.log(lang, keys.length, 'resources,', routes.length, 'paths,', activity.length, 'updates');
}
