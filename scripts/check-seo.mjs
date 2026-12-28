// npm run build 후 실행. URL을 하드코딩하지 않고 공개 HTML과 사이트맵을 양방향으로 비교합니다.
import assert from 'node:assert/strict';
import { readFileSync, readdirSync } from 'node:fs';
import { parse } from 'parse5';
import { XMLParser, XMLValidator } from 'fast-xml-parser';
import { siteUrl, contentLicense, repositoryLicense, author } from '../src/site-seo.mjs';
import { baseIdOf, localeOfId, localizedId } from '../src/lib/i18n.mjs';
import { publicationDay } from '../src/lib/git-dates.mjs';
import { archivePages, isArchive } from '../src/lib/archive-pages.mjs';
import { siteUpdates } from '../src/site-updates.mjs';
import { findCollection } from '../src/site-areas.mjs';

const credit = `${author.name} (@${author.githubLogin})`;
assert.ok(readFileSync('LICENSE', 'utf8').includes(`Copyright (c) 2026 ${credit}`), 'License author');
for (const file of ['README.md', 'README.ko.md']) {
  assert.ok(readFileSync(file, 'utf8').includes(`[${credit}](${author.githubUrl})`), file);
}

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

// 실제 정적 HTML을 순회합니다. script 안의 JSON 문자열은 링크로 세지 않습니다.
function* elements(node) {
  if (node.tagName) yield node;
  for (const child of node.childNodes ?? []) yield* elements(child);
}
const plain = node => node.value ?? (node.childNodes ?? []).map(plain).join('');
const hasClass = (el, name) => el?.attrs?.some(a => a.name === 'class' && a.value.split(/\s+/).includes(name));
// Starlight can fall back to the root locale for frame controls. Check only generated UI,
// leaving code samples, explicit frame titles and bilingual prose alone.
const codeUI = {
  ko: { copy: '클립보드로 복사', copied: '복사 완료!', terminal: '터미널 창' },
  en: { copy: 'Copy to clipboard', copied: 'Copied!', terminal: 'Terminal window' },
};
const frames = { ko: { buttons: 0, terminals: 0 }, en: { buttons: 0, terminals: 0 } };
const pages = new Map();
const articles = new Map();
const directories = new Map();
const related = new Map();
const archiveRows = new Map();
const articleTopics = new Map();
const articleDates = new Map();
const seriesInfo = new Map();
function versionLabel(nodes) {
  const labels = nodes.filter(el => el.attrs.some(a => a.name === 'data-measured-versions'));
  assert.equal(labels.length, 1, 'Expected one version label');
  const text = plain(labels[0]).trim().replace(/\s+/g, ' ');
  assert.match(text, /^(측정 버전|Measured versions?) · (해당 없음|Not applicable|\d+\.\d+\.\d+(, \d+\.\d+\.\d+)*)$/);
  return text;
}
const headlines = new Set();
const takeaways = new Map();
const articleGroups = new Map();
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
  const nodes = [...elements(html)];
  for (const el of nodes) {
    const parent = el.parentNode;
    if (el.tagName === 'button' && hasClass(parent, 'copy') && hasClass(parent.parentNode, 'frame')) {
      const attrs = attributes(el);
      assert.equal(attrs.title, codeUI[locale].copy, `${file} copy button`);
      assert.equal(attrs['data-copied'], codeUI[locale].copied, `${file} copy confirmation`);
      frames[locale].buttons++;
    }
    if (el.tagName === 'span' && parent?.tagName === 'figcaption' && hasClass(el, 'sr-only') &&
        hasClass(parent.parentNode, 'is-terminal')) {
      assert.equal(plain(el), codeUI[locale].terminal, `${file} terminal label`);
      frames[locale].terminals++;
    }
  }
  const marked = (attribute) => nodes.find((el) => el.attrs.some((a) => a.name === attribute));
  const targets = (attribute) => {
    const group = marked(attribute);
    if (!group) return [];
    return [...elements(group)].filter((el) => el.tagName === 'a').map((el) => {
      const { href } = attributes(el);
      assert.ok(href, `링크 주소 누락: ${url}`);
      return new URL(href, url).href;
    });
  };
  if (isArchive(base)) {
    const rows = nodes.filter(el => 'data-entry' in attributes(el)).map(row => {
      const children = [...elements(row)];
      const link = children.find(el => el.tagName === 'a' && hasClass(el, 'headline'));
      const dates = children.filter(el => el.tagName === 'time').map(el => attributes(el).datetime);
      return { href: new URL(attributes(link).href, url).href, dates, versions: versionLabel(children) };
    });
    archiveRows.set(url, rows);
  }
  if (!base) directories.set(locale, targets('data-article-directory'));
  const collection = findCollection(base);
  if (!collection || base === collection.dir) continue;
  const panel = marked('data-series-info');
  assert.ok(panel, file);
  const position = plain(marked('data-series-position')).trim();
  const neighbors = [...elements(panel)].filter(el => el.tagName === 'a').map(el => {
    const { href, rel } = attributes(el);
    return [rel, new URL(href, url).href];
  });
  seriesInfo.set(url, { position, neighbors, versions: versionLabel([...elements(panel)]) });
  const article = schema.find((item) => [item['@type']].flat().includes('Article'));
  assert.equal(article?.mainEntityOfPage, url, file);
  assert.equal(article.inLanguage, locale, file);
  assert.ok(article.author?.['@id'] && article.headline && article.description, file);
  assert.equal(article.dateModified, listed.get(url), file);
  const value = (node) => node?.childNodes.map((n) => n.value ?? '').join('').trim();
  assert.equal(value(tags('title')[0]), article.headline, file);
  assert.equal(value(nodes.find((n) => n.tagName === 'h1')), article.headline, file);
  assert.ok(!headlines.has(article.headline), `중복 글 제목: ${url}`);
  headlines.add(article.headline);
  assert.equal(value(marked('data-article-summary')), article.description, file);
  assert.deepEqual(tags('meta').map(attributes).filter((m) => m.name === 'description').map((m) => m.content),
    [article.description], file);
  const key = locale + '/' + collection.dir;
  const group = articleGroups.get(key) ?? [];
  group.push(url);
  articleGroups.set(key, group);
  articles.set(url, locale);
  related.set(url, targets('data-related'));
  const markdown = read(`${id}.md`);
  // Count actual rendered sections and links. A string in a code example is not a takeaway.
  const withId = (name) => nodes.filter((el) => attributes(el).id === name);
  const sections = withId('key-takeaway');
  const labels = withId('takeaway-label');
  assert.equal(sections.length, 1, file);
  assert.equal(labels.length, 1, file);
  assert.equal(attributes(sections[0])['aria-labelledby'], 'takeaway-label', file);
  assert.equal(value(labels[0]), locale === 'ko' ? '핵심 판단' : 'Key takeaway', file);
  assert.ok(nodes.slice(0, nodes.indexOf(sections[0])).some((el) =>
    el.tagName === 'a' && attributes(el).href === '#key-takeaway'), file);
  // The newest editorial update on the home page also appears beside the original publication date.
  const update = siteUpdates.find((entry) => entry.docs.includes(base))?.date;
  const first = publicationDay(new Date(article.datePublished));
  articleDates.set(url, update && update > first ? [update, first] : [first]);
  const topics = targets('data-article-tags');
  assert.ok(topics.length >= 1 && topics.length <= 3 && new Set(topics).size === topics.length, file);
  articleTopics.set(url, topics);
  const stamp = marked('data-article-update');
  if (update && update > publicationDay(new Date(article.datePublished))) {
    assert.ok(stamp, file);
    const time = stamp.childNodes.find((el) => el.tagName === 'time');
    assert.equal(attributes(time).datetime, update, file);
    assert.equal(plain(time), update, file);
    assert.ok(plain(stamp).includes(locale === 'ko' ? '업데이트' : 'Updated'), file);
  } else {
    assert.ok(!stamp, file);
  }
  const decision = plain(sections[0]).replace(value(labels[0]), '').replace(/\s+/g, ' ').trim();
  assert.ok(decision && !decision.includes('TODO'), file);
  assert.ok(!takeaways.has(decision), `Repeated takeaway: ${file} and ${takeaways.get(decision)}`);
  takeaways.set(decision, file);
  assert.equal(article.license, contentLicense, file);
  assert.equal(article.author.name, author.name, file);
  assert.ok(article.author.sameAs.includes(author.githubUrl), file);
  assert.ok(plain(marked('data-article-rights')).includes(credit), file);
  assert.ok(nodes.some(el => el.tagName === 'a' && attributes(el).rel === 'author'), file);
  const citation = attributes(marked('data-citation'))['data-citation'];
  for (const detail of [url, article.headline, credit, contentLicense, publicationDay(new Date(article.datePublished))]) {
    assert.ok(citation.includes(detail), `Citation missing ${detail} in ${file}`);
  }
  const [published, modified, byline] = locale === 'ko'
    ? ['최초 발행', '마지막 수정', '글쓴이']
    : ['First published', 'Last modified', 'Author'];
  for (const [label, stamp] of [[published, article.datePublished], [modified, article.dateModified]]) {
    assert.ok(markdown.includes(`- ${label}: ${publicationDay(new Date(stamp))}\n`),
      `Incorrect Markdown ${label} in ${file}`);
  }
  assert.ok(markdown.includes(`- ${byline}: ${author.name}`), `Missing Markdown author in ${file}`);
  if (/!\[[^\]]*\]\(https:\/\/raw\.githubusercontent\.com\//.test(markdown)) {
    const notice = locale === 'ko' ? '그림, 제품 화면, 상표' : 'illustrations, product screenshots and trademarks';
    assert.ok(plain(marked('data-article-rights')).includes(notice) && markdown.includes(notice),
      `Missing image attribution notice in ${file}`);
  }
  const rights = targets('data-article-rights');
  for (const href of [url, contentLicense, repositoryLicense, author.githubUrl]) {
    assert.ok(rights.includes(href) && markdown.includes(href), `Missing ${href} in ${file}`);
  }
  assert.ok(markdown.includes(url + '#key-takeaway'), file);
  assert.ok(markdown.startsWith(`# ${article.headline}\n\n> ${article.description}\n`), file);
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
for (const locale of new Set(articles.values())) {
  const urls = [...articles.keys()].filter((url) => articles.get(url) === locale);
  const indexes = archivePages.map(({ id }) => absolute(localizedId(id, locale) + '/'));
  for (const url of urls) {
    for (const topic of articleTopics.get(url)) assert.ok(indexes.slice(1).includes(topic), url);
  }
  for (const index of indexes) {
    assert.ok(read('llms.txt').includes(`](${index})`), index);
    const rows = archiveRows.get(index);
    assert.ok(rows, index);
    const expected = urls.filter(url => index === indexes[0] || articleTopics.get(url).includes(index));
    assert.deepEqual(rows.map(row => row.href).sort(), expected.sort(), index);
    let last;
    for (const { href, dates, versions } of rows) {
      assert.equal(versions, seriesInfo.get(href).versions, href);
      assert.deepEqual(dates, articleDates.get(href), href);
      assert.ok(!last || dates[0] <= last, index);
      last = dates[0];
    }
  }
  const directory = directories.get(locale);
  assert.ok(directory, `홈 글 목록 누락: ${locale}`);
  assert.deepEqual(directory.sort(), [...urls].sort(), `홈 글 목록 오류: ${locale}`);
  const feed = read(locale === 'en' ? 'en/rss.xml' : 'rss.xml');
  assert.equal(XMLValidator.validate(feed), true, `RSS 오류: ${locale}`);
  const items = xml.parse(feed).rss.channel.item;
  assert.deepEqual([items].flat().map((item) => item.link).sort(), urls.sort(), `RSS 글 목록 오류: ${locale}`);
}
for (const group of articleGroups.values()) {
  const en = articles.get(group[0]) === 'en';
  const byPosition = new Map(group.map(url => [seriesInfo.get(url).position, url]));
  const ordered = group.map((_, i) => {
    const key = en ? `${i + 1} of ${group.length}` : `${group.length}편 중 ${i + 1}편`;
    const url = byPosition.get(key);
    assert.ok(url, `${group[0]} is missing ${key}`);
    return url;
  });
  for (const [index, url] of ordered.entries()) {
    const expected = [];
    if (index > 0) expected.push(['prev', ordered[index - 1]]);
    if (index + 1 < ordered.length) expected.push(['next', ordered[index + 1]]);
    assert.deepEqual(seriesInfo.get(url).neighbors, expected, url);
    const targets = related.get(url);
    assert.ok(targets.length >= Math.min(3, group.length - 1) && targets.length <= 3, `추천 개수 오류: ${url}`);
    assert.equal(new Set(targets).size, targets.length, `중복 추천: ${url}`);
    for (const to of targets) {
      assert.ok(to !== url && articles.get(to) === articles.get(url), `잘못된 추천: ${url} -> ${to}`);
    }
  }
}
console.log(`글 ${articles.size}개, 관련 글 링크 ${[...related.values()].flat().length}개, 언어별 홈과 RSS 검사 통과`);
console.log(`SEO 검사 통과: 공개 HTML ${pages.size}개, 사이트맵 URL ${listed.size}개`);

console.log(`핵심 판단, 저자, 인용 정보, 라이선스 검사 통과: ${takeaways.size}개`);

for (const [lang, { buttons, terminals }] of Object.entries(frames)) {
  assert.ok(buttons && terminals, `${lang} 코드 블록 검사 대상이 없습니다`);
  console.log(`${lang} 코드 블록 검사 통과: 복사 버튼과 알림 ${buttons}개, 터미널 이름 ${terminals}개`);
}
