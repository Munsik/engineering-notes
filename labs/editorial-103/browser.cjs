const assert = require('node:assert/strict');
const {chromium} = require('playwright-core');
const root = 'http://127.0.0.1:4719/engineering-notes/';

async function check(browser, width, lang) {
  const mobile = width < 800;
  const p = await browser.newPage({viewport: {width, height: 820}, isMobile: mobile, hasTouch: mobile});
  p.setDefaultTimeout(16000);
  const errors = [];
  p.on('pageerror', e => errors.push(e.message));
  try {
    const article = root + (lang === 'en' ? 'en/' : '') + 'search/12-context-metrics/';
    await p.goto(root + 'labs/context-metrics/?lang=' + lang);
    await p.waitForSelector('#choices button');
    assert.equal(await p.locator('html').getAttribute('lang'), lang);
    assert(await p.locator('#result').isHidden());
    assert(await p.locator('#takeaway').isHidden());
    assert.equal(await p.locator('#feedback').textContent(), '');
    await p.locator('#choices button').last().click();
    assert.match(await p.innerText('#verdict'), /2\/2.*1\/2/);
    assert.match(await p.innerText('#calc'), /0\.307$/);
    await p.selectOption('#cut','4');
    assert.match(await p.innerText('#calc'), /0\.571$/);
    assert.match(await p.innerText('#feedback'), /1\/2/);
    await p.selectOption('#limit','4');
    assert.match(await p.innerText('#feedback'), /2\/2/);
    assert(await p.evaluate(() => document.documentElement.scrollWidth <= innerWidth));
    await p.click('#reset');
    assert.equal(await p.inputValue('#cut'), '3');
    assert.equal(await p.inputValue('#limit'), '3');
    assert(await p.locator('#result').isHidden());
    await p.locator('#choices button').nth(1).click();
    assert.match(await p.innerText('#verdict'), /1\/2.*1\/2/);
    await p.click('#takeaway');
    await p.waitForURL(article+'#key-takeaway');
    assert.deepEqual(errors, []);
    console.log(width, lang, 'OK');
  } finally {await p.close()}
}

(async () => {
  const browser = await chromium.launch(process.env.CHROME_PATH ?
    {executablePath:process.env.CHROME_PATH} : {channel:'chrome'});
  try {
    for (const width of [320,390,768,1280]) {
      for (const lang of ['ko','en']) await check(browser,width,lang);
    }
  } finally {await browser.close()}
})().catch(e => {console.error(e); process.exitCode=1});
