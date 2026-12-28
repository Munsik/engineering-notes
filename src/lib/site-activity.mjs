import { validateArticleMetadata } from './article-metadata.mjs';
import { securityReadingOrder } from '../security-reading-order.mjs';
// 홈 "최근 글"이 쓰는 데이터를 만듭니다. src/components/RecentActivity.astro가 읽습니다.
//
// - 새 글: 공개된 시리즈(site-areas.mjs)의 글입니다. 날짜는 git에 처음 들어간 날(한국 시간)이고, RSS와 같습니다.
//   영어 홈은 영어 번역만 쓰고, 날짜는 번역을 공개한 날입니다.
// - 업데이트: src/site-updates.mjs에 이유와 함께 적은 기록만 씁니다. git 수정 이력은 쓰지 않습니다.
// - 확인한 버전은 글에 기록한 실측 버전 중 가장 높은 값입니다. 문서의 최소 지원 버전은 포함하지 않습니다.
import { getCollection } from 'astro:content';
import { siteAreas, siteCollections } from '../site-areas.mjs';
import { siteUpdates } from '../site-updates.mjs';
import { gitDates, publicationDay as ymd } from './git-dates.mjs';
import { localizedId } from './i18n.mjs';

const indexId = (id) => id.replace(/(^|\/)index$/, '');
const parse = (v) => v.split('.').map(Number);
const cmp = (a, b) => {
  const [x, y] = [parse(a), parse(b)];
  for (let i = 0; i < Math.max(x.length, y.length); i += 1) if ((x[i] ?? 0) !== (y[i] ?? 0)) return (x[i] ?? 0) - (y[i] ?? 0);
  return 0;
};

export async function siteActivity(locale, { includeTopics = false } = {}) {
  const docs = await getCollection('docs', ({ data }) => !(import.meta.env.PROD && data.draft));
  validateArticleMetadata(docs);
  const base = import.meta.env.BASE_URL.replace(/\/$/, '');
  const loc = (dir) => localizedId(dir, locale);
  const findIndex = (dir) => docs.find((d) => indexId(d.id) === loc(dir));
  const collections = siteCollections
    .map((c) => ({ ...c, index: findIndex(c.dir) }))
    .filter((c) => c.index);
  const collectionOf = (id) =>
    collections.filter(({ dir }) => id.startsWith(`${loc(dir)}/`)).sort((a, b) => b.dir.length - a.dir.length)[0];

  // Posts in a batch share a date. Use the series order in both languages.
  const order = new Map(securityReadingOrder.map((id, i) => [loc(id), i + 1]));
  const posts = docs
    .map((doc) => {
      const id = indexId(doc.id);
      const collection = collectionOf(id);
      if (!collection || id === loc(collection.dir)) return undefined;
      const { published } = gitDates(doc.filePath);
      if (!published) return undefined;
      return {
        id,
        d: ymd(published),
        t: doc.data.title,
        h: `${base}/${id}/`,
        s: collection.index.data.title,
        area: collection.area,
        ...(includeTopics ? {
          tags: doc.data.tags ?? [], collection: collection.dir, measuredVersions: doc.data.measuredVersions ?? [],
        } : {}),
        v: [...(doc.data.measuredVersions ?? [])].sort(cmp).pop() ?? '',
      };
    })
    .filter(Boolean)
    .sort((a, b) => (a.d === b.d ? (order.get(b.id) ?? 0) - (order.get(a.id) ?? 0) || a.t.localeCompare(b.t) : a.d < b.d ? 1 : -1));

  const byId = new Map(posts.map((p) => [p.id, p]));
  const updates = siteUpdates
    .map((u) => ({
      d: u.date,
      note: locale === 'en' ? (u.en ?? u.note) : u.note,
      posts: u.docs
        .map((dir) => byId.get(loc(dir)))
        .filter(Boolean)
        .map(({ t, h, s, area }) => ({ t, h, s, area })),
    }))
    .filter((u) => u.posts.length);

  // 버전 띠: 가장 최근 minor 두 개는 따로, 그보다 오래된 minor는 하나로 묶고, 마지막에 공식 문서 기준을 둡니다.
  // 한 묶음의 글이 모두 같은 버전이면 9.6.0처럼 끝까지, 섞여 있으면 9.5처럼 minor까지 씁니다.
  const minorOf = (v) => v.split('.').slice(0, 2).join('.');
  const minors = [...new Set(posts.filter((p) => p.v).map((p) => minorOf(p.v)))].sort(cmp).reverse();
  const bucketOf = (v) => (!v ? 'docs' : minors.indexOf(minorOf(v)) < 2 ? minorOf(v) : 'older');
  // Only areas with product versions belong on the version chart.
  const versioned = new Set(siteAreas.filter(a => a.versioned).map(a => a.dir));
  posts.forEach((p) => (p.k = versioned.has(p.area) ? bucketOf(p.v) : ''));
  const label = (key) => {
    const vs = [...new Set(posts.filter((p) => p.k === key).map((p) => p.v))];
    return vs.length === 1 ? vs[0] : key;
  };
  const versions = [
    ...minors.slice(0, 2).map((m) => ({ k: m, v: label(m) })),
    ...(minors.length > 2 ? [{ k: 'older', v: minors[2] }] : []),
    { k: 'docs', v: '' },
  ].map((x) => ({ ...x, n: posts.filter((p) => p.k === x.k).length }));

  return {
    areaNames: Object.fromEntries(siteAreas.flatMap(({ dir }) => {
      const index = findIndex(dir);
      return index && posts.some(p => p.area === dir) ? [[dir, index.data.title]] : [];
    })),
    posts: posts.map(({ id, ...rest }) => rest),
    updates,
    versions: versions.filter((x) => x.n),
  };
}
