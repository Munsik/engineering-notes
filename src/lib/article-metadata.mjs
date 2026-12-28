import { tagKeys } from '../../planning/article-tags.mjs';
import { findCollection } from '../site-areas.mjs';
import { baseIdOf } from './i18n.mjs';

// Starlight shares a schema between articles and landing pages. Only articles
// require evidence fields. Count each language separately so two translations
// of a single note can never meet the two-article minimum.
export function validateArticleMetadata(docs) {
  const counts = new Map(tagKeys.map(key => [key, { ko: 0, en: 0 }]));
  const pairs = new Map();
  for (const doc of docs) {
    if (doc.data.draft) continue;
    const slug = baseIdOf(doc.id).replace(/\/index$/, '');
    const collection = findCollection(slug);
    if (!collection || collection.dir === slug) continue;
    const { tags, measuredVersions, lastReviewed } = doc.data;
    if (!tags?.length || !Array.isArray(measuredVersions) || !lastReviewed) {
      throw new Error(`${doc.id}: expected tags, measuredVersions and lastReviewed`);
    }
    const lang = doc.id.startsWith('en/') ? 'en' : 'ko';
    for (const tag of tags) {
      const count = counts.get(tag);
      if (!count) throw new Error(`${doc.id}: unknown tag ${tag}`);
      count[lang]++;
    }
    const value = JSON.stringify([tags, measuredVersions, lastReviewed]);
    if (pairs.has(slug) && pairs.get(slug) !== value) {
      throw new Error(`${slug}: Korean and English article metadata differ`);
    }
    pairs.set(slug, value);
  }
  for (const [tag, count] of counts) {
    if (count.ko < 2 || count.en < 2) throw new Error(`${tag}: fewer than two published articles in either language`);
  }
}
