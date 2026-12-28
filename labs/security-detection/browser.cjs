// Run against the built site under its GitHub Pages base path, never the live site.
const { chromium } = require('playwright-core');
const assert = require('node:assert/strict');

async function mobileHome(page, root, lang, width) {
  const picker = page.locator('header .home-language');
  const menu = page.locator('header starlight-lang-select');
  assert.equal(await picker.isVisible(), width < 800);
  assert.equal(await menu.isVisible(), width >= 800);
  if (width >= 800) return;
  const other = lang === 'ko' ? 'en' : 'ko';
  const title = page.locator('header .site-title span');
  const target = picker.locator('[hreflang="' + other + '"]');
  const current = picker.locator('[aria-current=page]');
  const search = page.locator('header [data-open-modal]');
  assert.equal(await current.getAttribute('hreflang'), lang);
  const boxes = await Promise.all([title, picker, search].map(el => el.boundingBox()));
  console.log(lang, width, 'header x/width:', boxes.map(b => [b.x, b.width]));
  assert.ok(boxes.every(b => b && b.x >= 0 && b.x + b.width <= width + 1));
  assert.ok(boxes.slice(1).every((b, i) => boxes[i].x + boxes[i].width <= b.x + 1));
  assert.ok(await title.evaluate(el => el.scrollWidth <= el.clientWidth + 1), 'Site name clipped');
  for (const el of [current, target, search]) {
    const box = await el.boundingBox();
    assert.ok(box.width >= 44 && box.height >= 44, JSON.stringify(box));
  }
  const goTo = async (code, url) => {
    const link = picker.locator('[hreflang="' + code + '"]');
    if (width === 390) await link.tap();
    else await link.click();
    await page.waitForURL(url);
    assert.equal(await page.locator('html').getAttribute('lang'), code);
    assert.equal(await current.getAttribute('hreflang'), code);
  };
  await goTo(other, new URL(lang === 'ko' ? 'en/' : '../', root).href);
  await goTo(lang, root);
  await search.click();
  await page.locator('site-search dialog[open]').waitFor();
  await page.keyboard.press('Escape');
  await page.locator('site-search dialog').waitFor({ state: 'hidden' });

  const titles = page.locator('[data-rows] .ra-title > :is(a,button)');
  const trimmed = () => titles.evaluateAll(items => items.filter(el =>
    el.scrollWidth > el.clientWidth + 1 || el.scrollHeight > el.clientHeight + 1 || el.clientHeight < 44
  ).map(el => el.textContent));
  const first = await titles.first().innerText();
  assert.deepEqual(await trimmed(), []);
  assert.ok(await page.locator('.ra-chips [data-kind]').evaluateAll(items => items.every(el =>
    el.clientHeight + 2 >= 44 && el.getBoundingClientRect().top === items[0].getBoundingClientRect().top
  )), 'Filter buttons should fit one row');
  await page.locator('[data-next]').click();
  assert.notEqual(await titles.first().innerText(), first);
  assert.deepEqual(await trimmed(), []);
  const pos = await titles.first().boundingBox();
  assert.ok(pos.y > 50 && pos.y < 220, 'First row of the next page should be visible');
  await page.locator('[data-prev]').click();
  assert.equal(await titles.first().innerText(), first);
  console.log(lang, width, 'mobile language round trip, header, search and recent articles passed');
}

async function mobileArticle(page, lang, width) {
  assert.equal(await page.locator('.home-language').count(), 0);
  if (width >= 800) return;
  await page.locator('.sl-menu-button').click();
  assert.ok(await page.locator('#starlight__sidebar starlight-lang-select select').isVisible());
  await page.locator('.sl-menu-button').click();
  const tables = await page.locator('main table').evaluateAll(tables => tables.map(t => t.scrollWidth - t.clientWidth));
  console.log(lang, width, 'table overflow:', JSON.stringify(tables));
  assert.ok(tables.every(x => x <= 1));
  const controls = page.locator('main button.sd-enlarge');
  assert.equal(await controls.count(), 2);
  for (let i = 0; i < 2; i++) {
    await controls.nth(i).click();
    const modal = page.locator('dialog.sd-viewer[open]');
    await modal.waitFor();
    const svg = await modal.locator('svg').first().boundingBox();
    assert.ok(svg.width >= 650, 'Diagram did not enlarge');
    assert.ok(await modal.locator('.sd-pan').evaluate(el => el.clientWidth < el.scrollWidth));
    if (i) await page.keyboard.press('Escape');
    else await modal.locator('button').click();
    await page.locator('dialog.sd-viewer').waitFor({ state: 'detached' });
    assert.equal(await page.locator('main pre.mermaid svg').count(), 2);
    assert.ok(await controls.nth(i).evaluate(el => document.activeElement === el));
  }
  assert.ok(await page.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth));
  console.log(lang, width, 'mobile menu, table fit and both diagram viewers passed');
}

async function exercise(browser, lang, width) {
  const height = width === 390 ? 844 : width === 320 ? 640 : 720;
  const page = await browser.newPage({
    viewport: { width, height }, hasTouch: width < 800, isMobile: width < 800,
    colorScheme: width === 390 ? 'dark' : 'light',
  });
  page.setDefaultTimeout(10000);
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
  await page.evaluate(() => document.fonts.ready.then(() => true));
  const entry = page.locator('.topics section header a');
  const linksByArea = await entry.evaluateAll(items => items.map(a => a.href));
  assert(linksByArea.includes(root + 'elastic/') && linksByArea.includes(root + 'security/'));
  assert(await entry.evaluateAll(items => items.slice(0, 2).every(a =>
    a.getBoundingClientRect().top >= 55 && a.getBoundingClientRect().bottom <= innerHeight)));
  await topic.locator('header a').click();
  await page.waitForURL(root + 'security/');
  assert.equal(await page.locator('#start li a').count(), 6);
  assert.equal(await page.locator('#start .begin').getAttribute('href'), new URL(article).pathname);
  await page.goto(root);
  // Keep the headline and both lab links visible together when reading updates.
  await topic.evaluate(el => el.scrollIntoView({block: 'center', behavior: 'instant'}));
  const latest = topic.locator('.story');
  const intro = await latest.boundingBox();
  console.log(lang, width, 'security headline:', intro);
  assert.ok(intro && intro.y >= 55 && intro.y + intro.height <= height);
  const links = await topic.locator('footer a').evaluateAll(anchors => anchors.map(el => el.getBoundingClientRect().bottom));
  console.log(lang, width, 'home exercise links bottom:', links, 'viewport:', height);
  assert.ok(links.length === 2 && links.every(y => y > 55 && y <= height));
  await page.goto(root);
  await mobileHome(page, root, lang, width);
  assert.ok((await latest.getAttribute('href')).startsWith(new URL(root).pathname + 'security'));
  assert.ok(await page.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth));
  await page.locator('.topics [data-topic=elastic] header a').click();
  await page.waitForURL(root + 'elastic/');
  assert.equal(await page.locator('#area-elastic [data-dir="security-detection"]').count(), 0);
  assert.equal(await page.locator('#area-security').count(), 0);
  const stage = page.locator('#area-elastic [data-dirs~="detection"]');
  await stage.click();
  assert.ok(await page.locator('#area-elastic li.is-dim').count() > 0);
  assert.equal(await page.locator('#area-elastic li[data-dir="detection"].is-hit').count(), 1);
  await stage.click();
  await page.goto(root);
  await page.locator('[data-kind=elastic]').click();
  assert.ok(await page.locator('[data-rows] [data-topic=elastic]').count() > 0);
  assert.equal(await page.locator('[data-rows] [data-topic=security]').count(), 0);
  await page.locator('[data-kind=security]').click();
  const securityRows = page.locator('[data-rows] [role=row]');
  assert.ok(await securityRows.count() > 0);
  assert.equal(await securityRows.locator('.ra-topic').count(), await securityRows.count());
  await page.locator('[data-kind=all]').click();
  // A complete batch of security articles can fill the first several pages.
  const elastic = page.locator('[data-rows] [data-topic=elastic]');
  const next = page.locator('[data-next]');
  const seen = new Set();
  while (!(await elastic.count()) && await next.getAttribute('aria-disabled') === 'false') {
    const range = await page.locator('[data-page]').innerText();
    assert(!seen.has(range), 'Pagination should advance');
    seen.add(range);
    await next.click();
  }
  assert.ok(await elastic.count() > 0, 'All topics must include Elastic articles');
  await topic.locator('header a').click();
  await page.waitForURL(root + 'security/');
  assert.equal(await page.locator('#area-security [data-dir="security-detection"]').count(), 1);
  assert.equal(await page.locator('#area-security li.is-dim').count(), 0);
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
  await mobileArticle(page, lang, width);
  const lab = page.locator('#triage-lab');
  const status = lab.locator('.outcome');
  const check = (root, value) => root.locator('input[value="' + value + '"]').check();
  assert(await status.isHidden());
  await lab.locator('.sd-reveal').click();
  assert(await status.isVisible());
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
  await lab.locator('button[type=reset]').click();
  await status.waitFor({state:'hidden'});
  await page.waitForFunction(() => document.querySelector('.sd-lab .outcome').dataset.status === 'high');
  const rule = page.locator('#rule-lab');
  assert(await rule.locator('.scores').isHidden());
  await rule.locator('.inputs summary').click();
  assert.equal(await rule.locator('.inputs li').count(),20);
  await rule.locator('.inputs summary').click();
  await rule.locator('.sd-reveal').click();
  const counts = async () => (await rule.locator('.scores strong').allTextContents()).map(Number);
  assert.deepEqual(await counts(), [7,1,3,9]);
  await check(rule, 'read');
  assert.deepEqual(await counts(), [3,1,7,9]);
  assert.match(await rule.locator('.delta').textContent(), /E1, I1, A4, A5/);
  await rule.locator('button[type=reset]').click();
  await rule.locator('.sd-reveal').click();
  await page.waitForFunction(() => document.querySelector('.scores strong').textContent === '7');
  await check(rule, 'personal');
  assert.deepEqual(await counts(), [8,1,2,9]);
  await rule.locator('details:not(.inputs) summary').click();
  assert.equal(await rule.locator('ol li').count(), 20);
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
    const failures = [];
    for (const width of [320, 390, 768, 800, 1280]) {
      await Promise.all(['ko', 'en'].map(async lang => {
        try {
          await exercise(browser, lang, width);
        } catch (error) {
          console.error(lang, width, error);
          failures.push([lang, width]);
        }
      }));
    }
    assert.deepEqual(failures, []);
  } finally {
    await browser.close();
  }
})().catch(error => { console.error(error); process.exitCode = 1; });
