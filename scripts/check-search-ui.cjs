// Compare the built Starlight dialog with the JSON from measure-search.mjs all.
const assert = require('node:assert/strict');
const { readFileSync } = require('node:fs');
const { chromium } = require('playwright-core');

const [host, file] = process.argv.slice(2);
assert.ok(host && file, 'Usage: node scripts/check-search-ui.cjs http://127.0.0.1:4719 results.json');
const { rows } = JSON.parse(readFileSync(file, 'utf8'));

async function check(browser, width, lang) {
  const root = new URL('/engineering-notes/' + (lang === 'en' ? 'en/' : ''), host).href;
  const page = await browser.newPage({
    viewport: { width, height: width === 320 ? 640 : 850 },
    isMobile: width < 800, hasTouch: width < 800, reducedMotion: 'reduce',
    colorScheme: width === 390 ? 'dark' : 'light',
  });
  page.setDefaultTimeout(10000);
  const errors = [];
  page.on('pageerror', error => errors.push(error.message));
  try {
    await page.goto(root);
    await page.click('site-search button[data-open-modal]');
    const input = page.locator('site-search input[type=search], site-search input[type=text]');
    const items = page.locator('site-search .pagefind-ui__results > .pagefind-ui__result');
    const cases = rows.filter(r => r.lang === lang);
    assert.equal(cases.length, 20);
    for (const { query, total, top } of cases) {
      await input.fill('');
      await page.waitForFunction(() => !document.querySelector('site-search .pagefind-ui__result'));
      await input.fill(query);
      if (total) {
        // Pagefind can display placeholders before the result links arrive.
        await page.waitForFunction(({ query, count }) => {
          const message = document.querySelector('site-search .pagefind-ui__message')?.textContent || '';
          const cards = [...document.querySelectorAll('site-search .pagefind-ui__results > .pagefind-ui__result')];
          return message.includes(query) && cards.length >= count &&
            cards.slice(0, count).every(card => card.querySelector('a[href]'));
        }, { query, count: Math.min(3, total) });
      } else {
        await page.waitForFunction(term => {
          const message = document.querySelector('site-search .pagefind-ui__message')?.textContent || '';
          return message.includes(term) && /결과가 없습니다|[Nn]o results/.test(message);
        }, query);
      }
      const paths = await items.evaluateAll(els => els.slice(0, 3).map(el => el.querySelector('a').pathname));
      assert.deepEqual(paths, top.slice(0, 3), lang + ' ' + width + ' ' + query);
      const excerpts = await items.locator('.pagefind-ui__result-excerpt').allTextContents();
      assert.doesNotMatch(excerpts.join(' '), /Kim(?:Published|첫 발행)|\d{4}-\d{2}-\d{2}(?:Updated|업데이트)/);
      assert.ok(await page.evaluate(() => {
        const dialog = document.querySelector('site-search dialog');
        return document.documentElement.scrollWidth <= innerWidth && dialog.scrollWidth <= dialog.clientWidth + 1;
      }), query);
    }
    await input.fill('RAG');
    await page.waitForFunction(() => document.querySelector('site-search .pagefind-ui__message')?.textContent.includes('RAG'));
    await items.first().locator('a').first().click();
    await page.waitForURL(url => url.href !== root);
    assert.ok(page.url().startsWith(root));
    assert.equal(await page.getAttribute('html', 'lang'), lang);
    assert.deepEqual(errors, []);
    console.log('PASS', lang, width, cases.length, 'queries and result click');
  } finally {
    await page.close();
  }
}

(async () => {
  const browser = await chromium.launch({ channel: 'chrome' });
  try {
    for (const width of [1360, 390, 320]) {
      await Promise.all(['ko', 'en'].map(lang => check(browser, width, lang)));
    }
  } finally {
    await browser.close();
  }
})().catch(error => {
  console.error(error);
  process.exitCode = 1;
});
