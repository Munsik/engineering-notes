// Run against the built site under its GitHub Pages base path, never the live site.
const { chromium } = require('playwright-core');
const assert = require('node:assert/strict');

async function exercise(browser, lang, width) {
  const page = await browser.newPage({ viewport: { width, height: width === 390 ? 844 : 720 }, colorScheme: width < 500 ? 'dark' : 'light' });
  const errors = [];
  page.on('pageerror', error => errors.push(error.message));
  const prefix = lang === 'ko' ? '' : 'en/';
  const root = 'http://127.0.0.1:4719/engineering-notes/' + prefix;
  const article = root + 'security-detection/01-what-to-detect/';
  const topic = page.locator('section[data-topic=security]');
  const visibleIntro = async (hash) => {
    await page.waitForURL(article + hash);
    await page.waitForFunction(() => document.querySelectorAll('pre.mermaid svg').length === 2);
    await page.evaluate(async () => {
      await document.fonts.ready;
      await new Promise(resolve => requestAnimationFrame(() => requestAnimationFrame(resolve)));
    });
    const y = await page.locator(hash).evaluate(el => Math.round(el.getBoundingClientRect().top));
    console.log(lang, width, hash, 'top after diagrams:', y);
    assert.ok(y >= 55 && y < 260, 'Exercise should start below the header, top=' + y);
  };

  await page.goto(root);
  const latest = topic.locator('.story');
  const intro = await latest.boundingBox();
  console.log(lang, width, 'security headline:', intro);
  assert.ok(intro && intro.y + intro.height <= (width === 390 ? 844 : 720));
  assert.ok((await latest.getAttribute('href')).startsWith(new URL(root).pathname + 'security'));
  assert.ok(await page.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth));
  assert.equal(await page.locator('#area-elastic [data-dir="security-detection"]').count(), 0);
  assert.equal(await page.locator('#area-security [data-dir="security-detection"]').count(), 1);
  const stage = page.locator('#area-elastic [data-dirs~="detection"]');
  await stage.click();
  assert.equal(await page.locator('#area-security li.is-dim').count(), 0);
  assert.equal(await page.locator('#area-elastic li[data-dir="detection"].is-hit').count(), 1);
  await stage.click();
  await page.locator('[data-kind=security]').click();
  const securityRows = page.locator('[data-rows] [role=row]');
  assert.ok(await securityRows.count() > 0);
  assert.equal(await securityRows.locator('.ra-topic').count(), await securityRows.count());
  await page.locator('[data-kind=all]').click();
  assert.ok(await page.locator('[data-rows] [data-topic=elastic]').count() > 0);
  await topic.locator('header a').click();
  await page.waitForURL(root + 'security/');
  await page.locator('main a[href$="/security-detection/"]').first().click();
  await page.waitForURL(root + 'security-detection/');

  // Exercise real cross-page links including a fresh navigation with a fragment.
  await page.locator('main a[href$="#triage-lab"]').first().click();
  await visibleIntro('#triage-lab');
  await page.goto(root);
  await topic.locator('a[href$="#rule-lab"]').click();
  await visibleIntro('#rule-lab');
  await page.goto(root + 'security/');
  await page.locator('main a[href$="#rule-lab"]').first().click();
  await visibleIntro('#rule-lab');
  const trail = await page.locator('script[type="application/ld+json"]').evaluateAll(tags =>
    tags.map(t => JSON.parse(t.textContent)).find(d => d['@type'] === 'BreadcrumbList')?.itemListElement);
  assert.equal(trail[1].name, lang === 'ko' ? '보안' : 'Security');
  assert.ok(trail[1].item.endsWith('/' + prefix + 'security/'));
  assert.ok(trail[2].item.endsWith('/' + prefix + 'security-detection/'));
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
