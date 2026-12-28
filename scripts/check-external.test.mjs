import assert from 'node:assert/strict';
import test from 'node:test';
import { collect, checker, summary } from './check-external.mjs';

const fake = request => checker({ request, pause: async () => {} });
const doc = 'https://www.elastic.co/docs/example';

test('collects Markdown, reference, image, HTML and MDX links with source lines, skipping examples', () => {
  const links = new Map();
  collect(['---', 'title: note', '---', '[text](https://a.example/x)', '![image](https://a.example/img)',
    '`https://example.com/in-code`', '~~~', '[bad](https://example.com/no)', '~~~',
    '[ref][r]', '', '[r]: https://a.example/ref', '', '<a href="https://a.example/y">Y</a>'].join('\n'), 'ko.md', links);
  collect('<a href="https://a.example/x">X</a>', 'en.mdx', links);
  collect('---\ndraft: true\n---\nhttps://a.example/draft', 'skip.md', links);
  collect('[home](https://munsik.github.io/engineering-notes/)', 'self.md', links);
  assert.equal(links.size, 4);
  assert.deepEqual([...links.get('https://a.example/x')], ['ko.md:4', 'en.mdx:1']);
  assert.deepEqual([...links.get('https://a.example/ref')], ['ko.md:12']);
  assert.deepEqual([...links.get('https://a.example/y')], ['ko.md:14']);
});

test('requests each redirect hop once and checks each inherited fragment', async () => {
  const calls = [];
  const check = fake(async url => {
    calls.push(url);
    if (url === doc) return new Response(null, { status:301, headers:{ location:'/docs/current' } });
    return new Response('<h2 id="한글">Heading</h2><a name="legacy"></a>', {headers:{'Content-Type':'text/html'}});
  });
  const rows = await Promise.all(['한글','missing','legacy'].map(id => check(doc + '#' + id)));
  assert.deepEqual(rows.map(r => r.state), ['moved','anchor','moved']);
  assert.equal(rows[0].final, 'https://www.elastic.co/docs/current#' + encodeURIComponent('한글'));
  assert.equal(calls.length, 2);
});

test('only persistent 404 or 410 is broken', async () => {
  for (const status of [403, 404, 410, 429, 500, 503]) {
    const check = fake(async () => new Response(null, { status }));
    assert.equal((await check(doc)).state, [404,410].includes(status) ? 'broken' : 'unknown');
  }
  const timeout = fake(async () => { throw new DOMException('slow', 'TimeoutError'); });
  assert.equal((await timeout(doc)).state, 'unknown');
  let attempts = 0;
  const flaky = fake(async () => new Response(null, {status: ++attempts === 1 ? 404 : 200}));
  assert.equal((await flaky(doc)).state, 'ok');
  assert.equal(attempts, 2);
});

test('redirect loops and non-public targets are not followed', async () => {
  let count = 0;
  const check = fake(async () => {
    count++;
    return new Response(null, {status:302, headers:{location:doc}});
  });
  for (const url of [doc,'http://localhost/', 'http://127.0.0.1/', 'file:///test']) {
    assert.equal((await check(url)).state, 'unknown');
  }
  assert.equal(count, 1);
});

test('summaries include both source lines and final address', () => {
  const report = summary([{state:'moved', status:200, url:doc, final:doc + '/next', sources:['ko.md:3','en.md:4']}]);
  assert.match(report, /example\/next/);
  assert.match(report, /ko\.md:3<br>en\.md:4/);
});
