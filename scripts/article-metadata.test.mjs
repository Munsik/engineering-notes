import test from 'node:test';
import assert from 'node:assert/strict';
import { validateArticleMetadata } from '../src/lib/article-metadata.mjs';
import { tagKeys } from '../planning/article-tags.mjs';

function sample() {
  return tagKeys.flatMap(tag => ['a', 'b'].flatMap(id => ['', 'en/'].map(prefix => ({
    id: `${prefix}search/${tag}-${id}`,
    data: { tags: [tag], lastReviewed: '2026-12-28', measuredVersions: [] },
  }))));
}

test('non-product articles may have no product measurement and indexes need no metadata', () => {
  validateArticleMetadata([...sample(), { id: 'search', data: {} }]);
});
test('article evidence is mandatory', () => {
  for (const key of ['tags', 'lastReviewed', 'measuredVersions']) {
    const docs = sample();
    delete docs[0].data[key];
    assert.throws(() => validateArticleMetadata(docs), /expected/);
  }
});
test('the two languages must agree on all three fields', () => {
  for (const patch of [{ tags: [tagKeys[1]] }, { lastReviewed: '2026-12-27' }, { measuredVersions: ['9.6.0'] }]) {
    const docs = sample();
    Object.assign(docs[1].data, patch);
    assert.throws(() => validateArticleMetadata(docs), /differ/);
  }
});
test('a draft and the other language cannot fill a tag quota', () => {
  const docs = sample();
  docs[1].data.draft = true;
  assert.throws(() => validateArticleMetadata(docs), /fewer than two/);
});
