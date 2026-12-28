// Run against the built site mounted at /engineering-notes/ on loopback.
const { chromium } = require('playwright-core')
const assert = require('node:assert/strict')
const [origin, mode] = process.argv.slice(2)
assert(/^http:\/\/127\.0\.0\.1:\d+$/.test(origin))
assert(['before', 'after'].includes(mode))

async function test(browser, width, lang, slug, id, run) {
  const page = await browser.newPage({
    viewport: {width, height: width === 320 ? 660 : 900},
    isMobile: width === 320, hasTouch: width === 320, reducedMotion: 'reduce',
  })
  page.setDefaultTimeout(12000)
  await page.route('**/*', r => new URL(r.request().url()).origin === origin ? r.continue() : r.abort())
  const url = origin + '/engineering-notes/' + (lang === 'en' ? 'en/' : '') + slug + '/#' + encodeURIComponent(id)
  try {
    const res = await page.goto(url, { waitUntil: 'networkidle' })
    assert(res.ok())
    await page.waitForFunction(() => {
      const diagrams = [...document.querySelectorAll('main pre.mermaid')]
      return diagrams.length && diagrams.every(d => d.querySelector('svg') && !d.querySelector('.error-icon'))
    })
    await page.evaluate(() => document.fonts.ready)
    await page.waitForTimeout(850)
    const result = await page.evaluate(key => {
      const heading = document.getElementById(key)
      const r = heading.getBoundingClientRect()
      const atTitle = document.elementFromPoint(r.left + 3, r.top + 5)
      return {top:r.top, bottom:r.bottom, visible:r.top >= 0 && r.bottom <= innerHeight &&
        heading.contains(atTitle), overflow:document.documentElement.scrollWidth - innerWidth}
    }, id)
    console.log(JSON.stringify({mode, run, width, lang, id, ...result}))
    assert.equal(result.overflow, 0)
    if (mode === 'after') assert(result.visible)
  } finally { await page.close() }
}

;(async () => {
  const browser = await chromium.launch({channel:'chrome', headless:true})
  console.error(browser.version())
  try {
    for (const run of [1,2]) for (const lang of ['ko','en']) for (const width of [1280,320]) {
      await test(browser, width, lang, 'search/07-context-assembly',
        lang === 'ko' ? '출처와-날짜' : 'sources-and-dates', run)
      await test(browser, width, lang, 'ml/anomaly-detection/09-manufacturing-aiops',
        lang === 'ko' ? 'a2-핵심-mes-트랜잭션-mes-apm-key-tx' : 'a2-key-mes-transactions-mes-apm-key-tx', run)
    }
  } finally { await browser.close() }
})()
