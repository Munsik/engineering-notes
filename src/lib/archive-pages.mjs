import { articleTags, tagKeys } from '../../planning/article-tags.mjs';

// These pages are generated in both languages, outside the docs collection.
export const archivePages = [
  { id: 'articles', title: { ko: '전체 글', en: 'All articles' } },
  ...tagKeys.map(key => ({ id: `tags/${key}`, title: articleTags[key] })),
];
export const isArchive = id => archivePages.some(page => page.id === id);
