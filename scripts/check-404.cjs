// Load the generated error document at a nested missing URL, as GitHub Pages does.
const { chromium } = require('playwright-core');
const assert = require('node:assert/strict');
const { readFileSync } = require('node:fs');
const base = (process.argv[2] || 'http://127.0.0.1:4719') + '/engineering-notes/';
const html = readFileSync('dist/404.html', 'utf8');
async function check(browser, lang, width, js) {
  const page = await browser.newPage({
    viewport: { width, height: width === 320 ? 640 : 850 }, javaScriptEnabled: js,
    isMobile: width < 800, hasTouch: width < 800, colorScheme: width === 390 ? 'dark' : 'light',
  });
  const errors = [];
  page.setDefaultTimeout(9000);
  page.on('pageerror', e => errors.push(e.message));
  try {
    const root = base + (lang === 'en' ? 'en/' : '');
    const missing = root + 'not-a-note/nested/?from=share#missing';
    if (!process.env.PAGES_FALLBACK) {
      await page.route('**/not-a-note/nested/**', r => r.fulfill({ status: 404, contentType: 'text/html; charset=utf-8', body: html }));
    }
    const response = await page.goto(missing);
    assert.equal(response.status(), 404);
    assert.equal(page.url(), missing);
    assert.match(await page.getAttribute('meta[name=robots]', 'content'), /noindex/);
    assert.equal(await page.locator('section:visible').count(), 2);
    assert(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth));
    const section = page.locator(`section[lang="${lang}"]`);
    const expected = ['', 'articles/', 'elastic/', 'security/', 'experiments/'].map(dir => root + dir);
    assert.deepEqual(await section.locator('a:not([data-search])').evaluateAll(links => links.map(a => a.href)), expected);
    assert.equal(await section.locator('[data-search]').isVisible(), js);
    if (process.env.SHOTS) await page.screenshot({ path: `${process.env.SHOTS}/${lang}${width}-${js}.png` });
    if (!js) return;
    assert.equal(await page.locator('section').first().getAttribute('lang'), lang);
    assert.equal(await page.getAttribute('html', 'lang'), lang);
    assert.equal(await page.locator('a').first().evaluate(el => el.href), root);
    await section.locator('[data-search]').click();
    await page.waitForSelector('site-search dialog[open]');
    const input = page.locator('site-search input[type=search], site-search input[type=text]');
    await input.fill('RAG');
    const hit = page.locator('site-search .pagefind-ui__result-link').first();
    await hit.waitFor();
    const href = await hit.evaluate(el => el.href);
    assert.ok(href.startsWith(root) && (lang === 'en' || !href.startsWith(base + 'en/')), href);
    assert.equal(page.url(), root);
    assert.deepEqual(errors, []);
  } finally {
    await page.close();
  }
}
(async () => {
  const browser = await chromium.launch({ channel: 'chrome' });
  try {
    for (const width of [1360, 390, 320]) for (const lang of ['ko', 'en']) {
      for (const js of [false, true]) await check(browser, lang, width, js);
      console.log('PASS 404', lang, width, 'with and without scripts');
    }
  } finally { await browser.close(); }
})().catch(e => { console.error(e); process.exitCode = 1; });
