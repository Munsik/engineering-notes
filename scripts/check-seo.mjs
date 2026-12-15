// npm run build 후 실행. URL을 하드코딩하지 않고 공개 HTML과 사이트맵을 양방향으로 비교합니다.
import assert from 'node:assert/strict';
import { readFileSync, readdirSync } from 'node:fs';
import { parse } from 'parse5';
import { XMLParser, XMLValidator } from 'fast-xml-parser';
import { siteUrl } from '../src/site-seo.mjs';
import { baseIdOf, localeOfId, localizedId } from '../src/lib/i18n.mjs';
import { findCollection } from '../src/site-areas.mjs';

const read = (name) => readFileSync(`dist/${name}`, 'utf8');
const absolute = (path) => new URL(path, siteUrl).href;
const xml = new XMLParser({ ignoreAttributes: false, isArray: (tag) => ['url', 'sitemap'].includes(tag) });
function entries(file, root, tag) {
  const raw = read(file);
  assert.equal(XMLValidator.validate(raw), true, `XML 오류: ${file}`);
  const doc = xml.parse(raw)[root];
  assert.equal(doc?.['@_xmlns'], 'http://www.sitemaps.org/schemas/sitemap/0.9', file);
  assert.ok(doc[tag]?.length, `빈 사이트맵: ${file}`);
  return doc[tag];
}

const listed = new Map();
for (const { loc } of entries('sitemap-index.xml', 'sitemapindex', 'sitemap')) {
  const name = loc.slice(siteUrl.length);
  assert.ok(loc.startsWith(siteUrl) && /^sitemap-\d+\.xml$/.test(name), `하위 사이트맵 주소 오류: ${loc}`);
  for (const { loc: url, lastmod } of entries(name, 'urlset', 'url')) {
    assert.ok(url.startsWith(siteUrl) && url.endsWith('/'), url);
    assert.ok(!listed.has(url), `중복 URL: ${url}`);
    if (lastmod) assert.ok(Number.isFinite(Date.parse(lastmod)), `날짜 오류: ${url}`);
    listed.set(url, lastmod);
  }
}

const pages = new Map();
for (const file of readdirSync('dist', { recursive: true }).filter((f) => /(^|\/)index\.html$/.test(f))) {
  const path = file.slice(0, -'index.html'.length).replaceAll('\\', '/');
  const url = absolute(path);
  const html = parse(read(file)).childNodes.find((el) => el.tagName === 'html');
  const head = html.childNodes.find((el) => el.tagName === 'head');
  const attributes = (el) => Object.fromEntries(el.attrs.map(({ name, value }) => [name, value]));
  const tags = (tag) => head.childNodes.filter((el) => el.tagName === tag);
  const links = tags('link').map(attributes);
  const noindex = tags('meta').map(attributes).some(({ name, content }) =>
    /^(robots|googlebot)$/i.test(name) && /\b(noindex|none)\b/i.test(content));
  if (noindex) {
    assert.ok(!listed.has(url), `noindex URL이 포함됨: ${url}`);
    continue;
  }
  assert.ok(listed.has(url), `사이트맵에서 누락: ${url}`);
  const id = path.replace(/\/$/, '');
  const locale = localeOfId(id);
  assert.equal(attributes(html).lang, locale, file);
  assert.deepEqual(links.filter((l) => l.rel === 'canonical').map((l) => l.href), [url], file);
  assert.deepEqual(links.filter((l) => l.type === 'application/rss+xml').map((l) => l.href),
    [absolute(locale === 'en' ? 'en/rss.xml' : 'rss.xml')], file);
  const alternates = links.filter((l) => l.hreflang && l.rel === 'alternate');
  pages.set(url, alternates);
  const schema = tags('script').filter((el) => attributes(el).type === 'application/ld+json')
    .map((el) => JSON.parse(el.childNodes[0].value));
  assert.ok(schema.length, `JSON-LD 누락: ${url}`);
  const base = baseIdOf(id);
  const collection = findCollection(base);
  if (!collection || base === collection.dir) continue;
  const article = schema.find((item) => [item['@type']].flat().includes('Article'));
  assert.equal(article?.mainEntityOfPage, url, file);
  assert.equal(article.inLanguage, locale, file);
  assert.ok(article.author?.['@id'] && article.headline && article.description, file);
  assert.equal(article.dateModified, listed.get(url), file);
  const markdown = read(`${id}.md`);
  assert.ok(markdown.includes(`- URL: ${url}\n`), file);
  if (locale === 'en') {
    const source = absolute(`${base}/`);
    assert.equal(article.translationOfWork?.['@id'], `${source}#article`, file);
    assert.ok(markdown.includes(`- Korean original: ${source}\n`), file);
  }
}
for (const url of listed.keys()) {
  assert.ok(pages.has(url), `공개 HTML 없음: ${url}`);
  const base = baseIdOf(url.slice(siteUrl.length).replace(/\/$/, ''));
  const ko = absolute(base ? `${base}/` : '');
  const en = absolute(`${localizedId(base, 'en')}/`);
  const expected = pages.has(en) ? { ko, en, 'x-default': ko } : {};
  const links = pages.get(url);
  assert.equal(links.length, Object.keys(expected).length, url);
  assert.deepEqual(Object.fromEntries(links.map((l) => [l.hreflang, l.href])), expected, url);
}
console.log(`SEO 검사 통과: 공개 HTML ${pages.size}개, 사이트맵 URL ${listed.size}개`);
