// Run against the built site under its GitHub Pages base path, never the live site.
const { chromium } = require('playwright-core');
const assert = require('node:assert/strict');

async function exercise(browser, lang, width) {
  const page = await browser.newPage({ viewport: { width, height: 900 }, colorScheme: width < 500 ? 'dark' : 'light' });
  const errors = [];
  page.on('pageerror', error => errors.push(error.message));
  const prefix = lang === 'ko' ? '' : 'en/';
  const url = 'http://127.0.0.1:4719/engineering-notes/' + prefix + 'security-detection/01-what-to-detect/';
  await page.goto(url, { waitUntil: 'domcontentloaded' });
  await page.waitForFunction(() => document.querySelectorAll('pre.mermaid svg').length === 2);
  assert.equal(await page.locator('html').getAttribute('lang'), lang);
  const lab = page.locator('#triage-lab');
  const status = lab.locator('.outcome');
  const check = (root, value) => root.locator('input[value="' + value + '"]').check();
  assert.equal(await status.getAttribute('data-status'), 'high');
  await check(lab, 'blocked');
  assert.equal(await status.getAttribute('data-status'), 'blocked');
  assert.equal(await lab.locator('[name=ban]').first().isVisible(), false);
  await check(lab, 'delivered');
  await check(lab, 'no');
  await lab.locator('[name=scope][value=unknown]').check();
  assert.equal(await status.getAttribute('data-status'), 'review');
  await check(lab, 'match');
  assert.equal(await status.getAttribute('data-status'), 'no_hit');
  await check(lab, 'grant');
  await check(lab, 'agent');
  assert.match(await lab.locator('.subject').textContent(), lang === 'ko' ? /에이전트/ : /Agent/);
  await lab.locator('button').click();
  await page.waitForFunction(() => document.querySelector('.sd-lab .outcome').dataset.status === 'high');
  const rule = page.locator('#rule-lab');
  const counts = async () => (await rule.locator('.scores strong').allTextContents()).map(Number);
  assert.deepEqual(await counts(), [7,1,3,9]);
  await check(rule, 'read');
  assert.deepEqual(await counts(), [3,1,7,9]);
  assert.match(await rule.locator('.delta').textContent(), /E1, I1, A4, A5/);
  await rule.locator('button').click();
  await page.waitForFunction(() => document.querySelector('.scores strong').textContent === '7');
  await check(rule, 'personal');
  assert.deepEqual(await counts(), [8,1,2,9]);
  await rule.locator('summary').click();
  assert.equal(await rule.locator('li').count(), 20);
  for (const box of [rule,lab]) {
    assert.ok(await box.evaluate(el => el.scrollWidth <= el.clientWidth + 1));
  }
  assert.deepEqual(errors, []);
  console.log(lang, width, 'px: two trees, triage, filter changes, reset, 20 cases and layout passed');
  await page.close();
}

(async () => {
  const browser = await chromium.launch({ channel: 'chrome', headless: true });
  try {
    for (const lang of ['ko', 'en']) for (const width of [1280, 390]) await exercise(browser, lang, width);
  } finally {
    await browser.close();
  }
})().catch(error => { console.error(error); process.exitCode = 1; });
