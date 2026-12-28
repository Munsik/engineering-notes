// Use the same local server and browser as the detection exercises.
const { chromium } = require('playwright-core');
const assert = require('node:assert/strict');
const host = process.argv[2] || 'http://127.0.0.1:4719';
const base = host + '/engineering-notes/';
async function check(browser, lang, width) {
  const root = base + (lang === 'en' ? 'en/' : '');
  const mobile = width < 800;
  const p = await browser.newPage({
    viewport: { width, height: width === 320 ? 640 : 860 },
    hasTouch: mobile,
    isMobile: mobile,
    colorScheme: width === 390 ? 'dark' : 'light',
  });
  p.setDefaultTimeout(8000);
  const errors = [];
  p.on('pageerror', (error) => errors.push(error.message));
  const fit = async (id, content = 'main') => {
    await p.evaluate(() => document.fonts.ready);
    if (process.env.HUB_SHOTS)
      await p.screenshot({ path: process.env.HUB_SHOTS + '/' + lang + width + id + '.png' });
    assert(await p.evaluate(() => document.documentElement.scrollWidth <= innerWidth), id + ' overflow');
    assert.equal(await p.getAttribute('html', 'lang'), lang);
    const links = p.locator('.hub-nav a');
    assert.equal(await links.count(), 6);
    assert(
      await links.evaluateAll((els) =>
        els.every((el) => el.offsetHeight >= 44 && el.offsetTop === els[0].offsetTop),
      ),
      id + ' nav',
    );
    assert(!/undefined|\[object Object\]/.test(await p.innerText(content)), id);
  };
  try {
    await p.goto(root);
    await fit('home');
    const { posts, updates } = JSON.parse(await p.locator('[data-ra-data]').textContent());
    const cards = p.locator('.topics section[data-topic]');
    assert.equal(await p.locator('.finder, #start').count(), 0);
    for (const card of await cards.all()) {
      const dir = await card.getAttribute('data-topic');
      const articles = posts.filter(item => item.area === dir);
      assert.equal(parseInt((await card.locator('header > span').innerText()).match(/\d+/)[0]), articles.length);
      if (!articles.length) continue;
      assert.equal(await card.locator('.story').getAttribute('href'), articles[0].h);
      const href = await card.locator('.story').getAttribute('href');
      const post = posts.find(item => item.h === href);
      const revision = updates.find(u => u.posts.some(item => item.h === href) && u.d > post.d);
      assert.equal(await card.locator('time').getAttribute('datetime'), revision?.d ?? post.d, href);
      if (revision) assert.match(await card.locator('small').innerText(), lang === 'ko' ? /업데이트/ : /Updated/);
    }
    for (const [dir, ids] of [['security', ['rules', 'slack']], ['elastic', ['hybrid-search', 'routing']]]) {
      await p.click(`.topics [data-topic="${dir}"] header a`);
      await p.waitForURL(root + dir + '/');
      assert.equal(await p.locator('#start li').count(), dir === 'security' ? 6 : 3);
      await p.click('.finder > summary');
      await p.click('.paths summary');
      assert.deepEqual(await p.locator('.paths details').evaluateAll(items => items.map(el => el.dataset.path)), ids);
      await fit(dir + '-finder');
      if (dir === 'security') await p.goto(root);
    }
    await p.click('.paths details[open] a[href*="experiments/"]');
    await p.waitForURL(root + 'experiments/#hybrid-search');
    await p.waitForSelector('#hybrid-search:target');
    assert((await p.locator('#hybrid-search').boundingBox()).y >= 50);
    if (mobile) {
      const target = lang === 'ko' ? 'en' : 'ko';
      await p.click('.home-language [hreflang="' + target + '"]');
      await p.waitForURL(base + (target === 'en' ? 'en/' : '') + 'experiments/#hybrid-search');
      await p.click('.home-language [hreflang="' + lang + '"]');
      await p.waitForURL(root + 'experiments/#hybrid-search');
    }
    const experiment = new URL(await p.getAttribute('#hybrid-search .primary', 'href'));
    assert.equal(experiment.searchParams.get('lang'), lang);
    assert.equal(experiment.searchParams.get('id'), '800');
    await p.click('#hybrid-search .note');
    await p.waitForSelector('[data-practice]');
    assert.equal(await p.getAttribute('[data-practice] a', 'href'), experiment.href);
    await fit('article');
    await p.click('a[href="#practice"]');
    await p.waitForSelector('#practice:target');
    await fit('practice');
    const cite = p.locator('button[data-citation]');
    const citation = await cite.getAttribute('data-citation');
    assert(citation.includes('Munsik Kim') && citation.includes('CC BY 4.0'));
    assert(citation.includes(new URL(p.url()).pathname));
    await p.evaluate(() => Object.defineProperty(navigator, 'clipboard', { configurable: true, value: { writeText: async s => { window.citationCopy = s; } } }));
    await cite.click();
    await p.waitForFunction(expected => window.citationCopy === expected, citation);
    await p.evaluate(() => Object.defineProperty(navigator, 'clipboard', { value: undefined }));
    await cite.click();
    const fallback = p.locator('[data-citation-fallback] textarea');
    await fallback.waitFor({state: 'visible'});
    assert.equal(await fallback.inputValue(), citation);
    await p.click('.hub-nav a');
    for (const [kind, count] of [
      ['experiments', 48],
      ['games', 5],
      ['tools', 1],
      ['workshops', 1],
    ]) {
      await p.waitForSelector('[data-type]');
      await p.selectOption('[data-type]', kind);
      await p.waitForSelector('[data-rows] a[href*="/' + kind + '/#"]');
      assert.equal(await p.locator('[data-rows] a:not([href*="/' + kind + '/#"])').count(), 0);
      await p.click('.hub-nav a[href$="/' + kind + '/"]');
      await p.waitForURL(root + kind + '/');
      assert.equal(await p.locator('[data-asset]').count(), count);
      if (kind === 'experiments') {
        const board = 'https://munsik.github.io/engineering-mythbusters/myths/?lang=' + lang;
        assert.equal(await p.getAttribute('.directory aside .secondary', 'href'), board);
        assert.equal(await p.getAttribute('#myths .primary', 'href'), board);
      }
      if (kind === 'games')
        assert.equal(await p.getAttribute('#oncall-disk', 'href'), 'https://munsik.github.io/oncall-3am/?case=2&lang=' + lang);
      if (kind === 'tools' || kind === 'workshops') {
        const id = kind === 'tools' ? 'slack' : 'search-lab';
        const repo = kind === 'tools' ? 'elastic-slack-automation' : 'es-hybrid-search-lab';
        const suffix = lang === 'ko' ? '/blob/main/README.ko.md' : '';
        assert.equal(await p.getAttribute('[data-asset]', 'data-asset'), id);
        assert.equal(await p.getAttribute('[data-asset] .primary', 'href'),
          'https://github.com/Munsik/' + repo + suffix);
      }
      await fit(kind);
      if (mobile) {
        const target = lang === 'ko' ? 'en' : 'ko';
        await p.click('.home-language [hreflang="' + target + '"]');
        await p.waitForURL(base + (target === 'en' ? 'en/' : '') + kind + '/');
        await p.click('.home-language [hreflang="' + lang + '"]');
        await p.waitForURL(root + kind + '/');
      }
      await p.click('.hub-nav a');
    }
    await p.waitForSelector('[data-kind="all"]');
    for (const [article, keys] of [
      ['search/05-synonyms', ['synonym-live', 'synonym-strict']],
      ['ingest/02-where-to-parse', ['failure-store']],
      ['ingest/04-syslog-udp', ['udp-buffer']],
      ['ingest/06-flow-dashboard', ['ack-complete']],
      ['detection/03-silencing', ['mw-scope']],
    ]) {
      await p.goto(root + article + '/');
      await p.click('a.jump-practice');
      await p.waitForSelector('#practice:target');
      const links = p.locator('[data-myths] a');
      assert.deepEqual(await links.evaluateAll(as => as.map(a => a.href)), keys.map(key =>
        'https://munsik.github.io/engineering-mythbusters/myths/?lang=' + lang + '&myth=' + key + '#mythCard'));
      // The articles quote raw output such as [object Object]. Check the rendered card.
      await fit(article.replace('/', '-'), '[data-myths]');
    }
    await p.goto(root);
    await p.click('.ra-archive');
    await p.waitForSelector('[data-filters]:visible');
    const entries = p.locator('[data-entry]:visible');
    assert.equal(await entries.count(), posts.length);
    await fit('archive');
    const first = await entries.first().evaluate(el => ({
      area: el.dataset.area, series: el.dataset.series, tag: el.dataset.tags.split(' ')[0],
    }));
    for (const [name, value] of Object.entries(first)) {
      await p.locator(`[data-filters] [name="${name}"]`).selectOption(value);
      assert.equal(new URL(p.url()).searchParams.get(name), value);
    }
    const selected = await entries.count();
    assert.ok(selected > 0 && selected < posts.length);
    await p.reload();
    await p.waitForSelector('[data-filters]:visible');
    assert.equal(await entries.count(), selected);
    await p.click('[data-filters] [type=reset]');
    assert.equal(await entries.count(), posts.length);
    await entries.first().locator('.headline').click();
    await p.locator('[data-article-tags] a').first().click();
    await p.waitForSelector('[data-filters]:visible');
    assert.equal(p.url(), root + 'tags/' + first.tag + '/');
    assert.ok(await entries.count() >= 2);
    await fit('tag');
    assert.deepEqual(errors, []);
    console.log('PASS', lang, width);
  } finally {
    await p.close();
  }
}
(async () => {
  const browser = await chromium.launch({ channel: 'chrome', headless: true });
  const failures = [];
  try {
    for (const width of [320, 390, 768, 800, 1280]) {
      await Promise.all(
        ['ko', 'en'].map(async (lang) => {
          try {
            await check(browser, lang, width);
          } catch (e) {
            console.error(lang, width, e);
            failures.push([lang, width]);
          }
        }),
      );
    }
    assert.deepEqual(failures, []);
  } finally {
    await browser.close();
  }
})().catch((e) => {
  console.error(e);
  process.exitCode = 1;
});
