// Serve dist at /engineering-notes/ on port 4719, as for decisions/browser.cjs.
const { chromium } = require('playwright-core');
const assert = require('node:assert/strict');
const root = 'http://127.0.0.1:4719/engineering-notes/';
const hash = '#key-takeaway';

async function check(browser, slugs, lang, width) {
  const en = lang === 'en';
  const mobile = width < 800;
  const page = await browser.newPage({
    viewport: { width, height: mobile ? 730 : 900 },
    isMobile: mobile, hasTouch: mobile, colorScheme: width === 390 ? 'dark' : 'light',
  });
  page.setDefaultTimeout(20000);
  const errors = [];
  page.on('pageerror', e => errors.push(e.message));
  const card = page.locator(hash);
  const jump = async link => {
    await link.click();
    await page.waitForFunction(() => location.hash === '#key-takeaway' &&
      document.activeElement === document.getElementById('key-takeaway'));
    const { x, y, width: w } = await card.boundingBox();
    assert(x >= 0 && x + w <= width + 1 && y >= 50 && y < 320, page.url() + ' layout ' + y);
    assert(await card.evaluate(el => el.scrollWidth <= el.clientWidth + 1));
  };
  try {
    for (const slug of slugs) {
      const url = root + (en ? 'en/' : '') + slug + '/';
      await page.goto(url);
      await page.waitForSelector('pre.mermaid svg');
      await page.evaluate(() => document.fonts.ready);
      const intro = page.locator('main a[href="#key-takeaway"]:not(.sd-takeaway-link)');
      assert.equal(await intro.innerText(), en ? 'Key takeaway' : '핵심 판단');
      assert.equal(await card.locator('#takeaway-label').innerText(), await intro.innerText());
      assert.equal(await card.locator('strong').count(), 1);
      assert.doesNotMatch(await card.innerText(), /\*\*|undefined|\[object Object\]/);
      await jump(intro);
      const labs = page.locator('#triage-lab,#rule-lab,#placement-lab,[data-decisions],[data-recheck]');
      assert(await labs.count());
      for (const lab of await labs.all()) {
        const id = await lab.getAttribute('id');
        await page.locator('main a[href="#' + id + '"]').first().click();
        const link = lab.locator('.sd-takeaway-link');
        if (id.startsWith('decision-')) {
          assert.equal(await link.count(), 0);
          await lab.locator('.sd-buttons button').first().click();
          await lab.locator('.sd-show').click();
        } else if (id.startsWith('recheck-')) {
          assert.equal(await link.count(), 0);
          await lab.locator('.rc-choices button').first().click();
        } else if (id === 'placement-lab') {
          assert.equal(await link.count(), 0);
          await lab.locator('[data-guess]').first().click();
          await lab.locator('[data-show]').click();
        } else {
          assert.equal(await link.count(), 0);
          await lab.locator('.sd-reveal').click();
        }
        await jump(link);
      }
      assert.deepEqual(errors, []);
      console.log(lang, width, slug, await labs.count(), 'OK');
    }
  } finally {
    await page.close();
  }
}

(async () => {
  const { securityReadingOrder } = await import('../../src/security-reading-order.mjs');
  const browser = await chromium.launch(process.env.CHROME_PATH ?
    { executablePath: process.env.CHROME_PATH } : { channel: 'chrome' });
  try {
    const runs = await Promise.allSettled([320, 390, 1280].flatMap(width =>
      ['ko', 'en'].map(lang => check(browser, securityReadingOrder, lang, width))));
    for (const run of runs) if (run.status === 'rejected') {
      console.error(run.reason);
      process.exitCode = 1;
    }
  } finally {
    await browser.close();
  }
})();
