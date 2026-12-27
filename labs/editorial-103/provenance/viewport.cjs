// Exercise the built notes in Chrome. Check access to the decision, not reader comprehension.
const lateDiagrams = require('./late-diagrams.cjs');
const { chromium } = require('playwright-core');
const { readFileSync } = require('node:fs');
const path = require('node:path');
const assert = require('node:assert/strict');

const repo = path.resolve(__dirname, '../../..');
const origin = process.argv[2] || 'http://127.0.0.1:4719';
const data = readFileSync(path.join(repo, 'planning/reviews/evidence-103/matrix.tsv'), 'utf8');
const paths = data.trimEnd().split('\n').slice(1).map(line => line.split('\t')[0].replace(/\.md$/, '/'));
assert.equal(new Set(paths).size, 103);
assert.equal(paths.length, 103);

async function read(browser, lang, width) {
  const small = width === 320;
  const page = await browser.newPage({
    viewport: {width, height: small ? 640 : 860},
    reducedMotion: 'reduce', isMobile: small, hasTouch: small,
  });
  page.setDefaultTimeout(15000);
  try {
    await page.route('**/*', route => {
      const url = new URL(route.request().url());
      return url.origin === origin ? route.continue() : route.abort();
    });
    for (const slug of paths) {
      const url = origin + '/engineering-notes/' + (lang === 'en' ? 'en/' : '') + slug;
      const res = await page.goto(url, { waitUntil: 'load' });
      assert.equal(res.status(), 200, url);
      const link = page.locator('a[href$="#key-takeaway"]').first();
      await link.waitFor({state:'visible'});
      await page.evaluate(() => document.fonts.ready);
      // Let the browser commit the initial scroll position before following a fragment.
      await page.evaluate(() => new Promise(resolve => requestAnimationFrame(() => requestAnimationFrame(resolve))));
      const result = await page.evaluate(() => {
        const root = document.documentElement;
        const box = document.querySelector('#key-takeaway');
        const rect = box && box.getBoundingClientRect();
        return {
          lang: root.lang.split('-')[0],
          count: document.querySelectorAll('#key-takeaway').length,
          extra: root.scrollWidth - root.clientWidth,
          measured: root.clientWidth,
          visible: !!(rect && rect.height && rect.width && box.innerText.trim().length),
        };
      });
      const diag = url + ' ' + JSON.stringify(result);
      assert.equal(result.lang, lang, diag);
      assert.equal(result.count, 1, diag);
      assert.equal(result.measured, width, diag);
      assert.ok(result.visible && result.extra <= 1, diag);
      await link.evaluate(el => el.scrollIntoView({block:'center'}));
      await link.click();
      await page.waitForFunction(() => {
        const rect = document.getElementById('key-takeaway').getBoundingClientRect();
        return location.hash === '#key-takeaway' && rect.top < innerHeight && rect.bottom > 0;
      });
    }
    console.log('Article navigation and viewport OK', lang, width, paths.length);
  } catch (e) {
    const bounds = await page.locator('#key-takeaway').first().boundingBox({ timeout: 2000 }).catch(() => null);
    console.error('Article check failed', width, page.url(), bounds);
    throw e;
  } finally {
    await page.close();
  }
}
(async () => {
  const browser = await chromium.launch({channel:'chrome', headless:true});
  try {
    for (const width of [320,1280]) {
      const results = await Promise.allSettled(['ko','en'].map(lang => read(browser,lang,width)));
      for (const r of results) if (r.status === 'rejected') throw r.reason;
    }
    // A visible anchor can still move off screen after the ordinary check returns.
    for (const mode of ['click', 'direct', 'leave']) {
      assert.ok(await lateDiagrams(browser, origin, 'en', 1280, mode), 'Late diagram navigation: ' + mode);
    }
    // The old URL lands on a span above the heading, not on the heading itself.
    for (const lang of ['ko', 'en']) for (const width of [320, 1280]) {
      for (const mode of ['direct', 'leave']) {
        assert.ok(await lateDiagrams(browser, origin, lang, width, mode, true),
          'Legacy section link: ' + lang + ' ' + width + ' ' + mode);
      }
    }
  } finally {
    await browser.close();
  }
})().catch(error => { console.error(error); process.exitCode = 1; });
