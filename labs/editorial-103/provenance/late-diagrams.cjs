// Hold Mermaid until after fragment navigation. The measured position must
// still make sense after both diagrams have replaced their placeholders.
const assert = require('node:assert/strict');
const { chromium } = require('playwright-core');

async function lateDiagrams(browser, origin, lang, width, mode) {
  const page = await browser.newPage({ viewport: {width, height: width === 320 ? 640 : 860},
    reducedMotion: 'reduce', isMobile: width === 320, hasTouch: width === 320 });
  page.setDefaultTimeout(15000);
  // Keep the flowchart renderer in flight without relying on a fixed delay.
  let release;
  const pending = new Promise(resolve => { release = resolve; });
  const url = origin + '/engineering-notes/' + (lang === 'en' ? 'en/' : '') + 'search/06-retrieval-layer/';
  const hash = '#key-takeaway';
  try {
    await page.route('**/*', async route => {
      const resource = new URL(route.request().url());
      if (resource.origin !== origin) return route.abort();
      if (resource.pathname.includes('/flowDiagram-')) await pending;
      return route.continue();
    });
    await page.goto(url + (mode === 'direct' ? hash : ''), { waitUntil: 'domcontentloaded' });
    await page.evaluate(() => document.fonts.ready);
    if (mode !== 'direct') await page.locator('main a[href$="#key-takeaway"]').first().click();
    await page.waitForFunction(() => location.hash === '#key-takeaway' && document.querySelector('#key-takeaway').getBoundingClientRect().top < innerHeight);
    assert.equal(await page.locator('main pre.mermaid:not([data-processed])').count(), 2);
    const position = () => page.locator(hash).evaluate(e => Math.round(e.getBoundingClientRect().top));
    const before = await position();
    if (mode === 'leave') {
      await page.keyboard.press('Home');
      await page.waitForFunction(() => window.scrollY === 0);
    }
    release();
    await page.waitForFunction(() => document.querySelectorAll('main pre.mermaid[data-processed] svg').length === 2);
    await page.evaluate(async () => {
      await document.fonts.ready;
      await new Promise(done => requestAnimationFrame(() => requestAnimationFrame(() => requestAnimationFrame(done))));
    });
    const after = await position();
    const visible = await page.locator(hash).evaluate(e => {
      const r = e.getBoundingClientRect();
      return r.top < innerHeight && r.bottom > 0;
    });
    const stayed = await page.evaluate(() => window.scrollY === 0);
    console.log(JSON.stringify({lang,width,mode,before,after,visible,stayed}));
    return mode === 'leave' ? stayed : visible;
  } finally {
    release();
    await page.close();
  }
}

module.exports = lateDiagrams;
if (require.main === module) {
  (async () => {
    const browser = await chromium.launch({channel:'chrome',headless:true});
    try {
      const results = [];
      for (const width of [1280, 320]) for (const lang of ['en', 'ko']) for (const mode of ['click', 'direct', 'leave']) {
        results.push(await lateDiagrams(browser, process.argv[2] || 'http://127.0.0.1:4719', lang, width, mode));
      }
      assert.ok(results.every(Boolean), 'Late diagrams displaced the reader');
    } finally { await browser.close(); }
  })().catch(e=>{ console.error(e);process.exitCode=1; });
}
