// Run from the repository root after building the site. No network requests.
const { chromium } = require('playwright-core')
const assert = require('node:assert/strict')
const fs = require('node:fs')
const html = fs.readFileSync('dist/search/07-context-assembly/index.html','utf8')
const modules = [...html.matchAll(/<script type="module">([\s\S]*?)<\/script>/g)]
const scripts = modules.map(m => m[1]).filter(s => s.includes('#placement-lab'))
assert.equal(scripts.length, 1)

;(async () => {
  const browser = await chromium.launch({channel:'chrome',headless:true})
  try {
    for (const run of [1,2]) for (const target of ['제목','heading','key-takeaway','bad%xx','other','wheel','newHash','earlier','click']) {
      const p = await browser.newPage()
      const errors = []
      p.on('pageerror', e => errors.push(e.message))
      const id = ['wheel','newHash','click'].includes(target) ? 'heading' : target
      const fixture = '<main><div class="sl-markdown-content"><h2 id="earlier">Before</h2>' +
        '<pre class="mermaid"></pre><a href="#heading">Jump</a><h2 id="제목"></h2>' +
        '<h3 id="heading"></h3><aside id="key-takeaway"></aside><div id="other"></div></div></main>'
      await p.route('**/*', r => r.fulfill({contentType:'text/html; charset=utf-8',body:fixture}))
      await p.goto('http://localhost/' + (target === 'click' ? '' : '#' + encodeURIComponent(id).replace('%25xx','%xx')))
      await p.evaluate(() => {
        window.calls = []
        Element.prototype.scrollIntoView = function() { window.calls.push(this.id) }
      })
      await p.addScriptTag({type:'module',content:scripts[0]})
      await p.evaluate(async key => {
        if (key === 'click') document.querySelector('a').click()
        if (key === 'wheel') window.dispatchEvent(new WheelEvent('wheel'))
        if (key === 'newHash') location.hash = 'other'
        document.querySelector('pre').dataset.processed = 'true'
        await document.fonts.ready
        await new Promise(resolve => requestAnimationFrame(() => requestAnimationFrame(() => resolve())))
      },target)
      const got = await p.evaluate(() => window.calls)
      console.log(JSON.stringify({run,target,got}))
      assert.deepEqual(errors,[])
      assert.deepEqual(got, ['제목','heading','key-takeaway','click'].includes(target) ? [id] : [])
      await p.close()
    }
  } finally {await browser.close()}
})()
