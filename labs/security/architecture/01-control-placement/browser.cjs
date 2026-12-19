// Run against a local production build mounted at /engineering-notes/.
const { chromium } = require('playwright-core');
const assert = require('node:assert/strict');
// verify.py validates this replay against both archived sender/receiver pairs.
const {trials} = require('../../../../public/labs/control-placement/replay.json');
const clock = minute => '09:' + String(minute).padStart(2, '0');
const base = 'http://127.0.0.1:4719/engineering-notes/';
const slug = 'security/architecture/01-control-placement/';

async function exercise(browser, lang, width) {
  const prefix = lang === 'ko' ? '' : 'en/';
  const root = base + prefix;
  const mobile = width < 800;
  const p = await browser.newPage({ viewport: {width, height: 850}, isMobile: mobile,
    hasTouch: mobile, colorScheme: width === 390 ? 'dark' : 'light' });
  const errors = [];
  p.on('pageerror', e => errors.push(e.message));
  p.setDefaultTimeout(8500);
  try {
    const fits = async () => {
      assert(await p.evaluate(() => document.documentElement.scrollWidth <= innerWidth));
      assert.equal(await p.getAttribute('html','lang'), lang);
    };
    await p.goto(root);
    await fits();
    assert.equal(await p.getAttribute('[data-topic="security"] a[href$="#placement-lab"]','href'),
      new URL(root + slug).pathname + '#placement-lab');
    await p.click('[data-topic="security"] a[href$="#placement-lab"]');
    await p.waitForURL(root + slug + '#placement-lab');
    await p.waitForFunction(() => document.querySelectorAll('pre.mermaid svg').length === 2);
    await p.waitForSelector('#placement-lab [data-mode]');
    await p.evaluate(async () => {
      await document.fonts.ready;
      await new Promise(resolve => requestAnimationFrame(() => requestAnimationFrame(resolve)));
    });
    const lab = p.locator('#placement-lab');
    const y = await lab.evaluate(el => el.getBoundingClientRect().top);
    assert(y >= 50 && y < 270, 'anchor ' + y);
    assert(await p.locator('main table').evaluateAll(ts => ts.every(t => t.scrollWidth <= t.clientWidth + 1)));
    assert.doesNotMatch(await p.locator('main').innerText(), /\*\*/);
    const inputs = lab.locator('table tbody tr');
    const cells = await inputs.evaluateAll(rows => rows.map(row => [...row.cells].map(c => c.textContent)));
    assert.equal(cells.length, 9);
    trials.intake.forEach(({id,dispatch,online,request,end}, i) => {
      assert(cells[i][0].endsWith(' ' + id));
      assert.equal(cells[i][1], clock(dispatch));
      const expected = Number(request) >= Number(end) ? /접수|intake/
        : online === '0' ? /조회 불가|unavailable/
        : Number(dispatch) >= Number(end) ? /만료|Expired/ : /유효|Valid/;
      assert.match(cells[i][2], expected);
    });
    assert(await lab.evaluate(el => el.querySelector('table').getBoundingClientRect().bottom
      <= el.querySelector('[data-guess]').getBoundingClientRect().top));
    const field = key => lab.locator('[data-' + key + ']');
    const show = () => field('show').click();
    const stats = () => lab.locator('.cp-stats strong').allTextContents();
    const compare = async mode => {
      const traces = await lab.locator('details').evaluateAll(ds => ds.map(d =>
        [d.querySelector('summary').textContent, ...[...d.querySelectorAll('b')].map(b => b.textContent)]));
      assert.equal(traces.length, trials[mode].length);
      trials[mode].forEach((r,i) => {
        const [title, times, check, , numbers] = traces[i];
        assert(title.includes(' ' + r.id + ' ·'));
        assert.equal(times, clock(r.request) + ' → ' + clock(r.dispatch) + ' / ' + clock(r.end));
        if (r.gate.includes('/')) assert.equal(check, clock(r.gate.split('/')[0]) + ' · ' + r.gate.split('/')[1]);
        assert.equal(numbers, (r.ack || '–') + ' / ' + (r.receipt || '–'));
      });
    };
    assert.equal(await lab.locator('details').count(),0);
    await field('critical').check();
    await lab.locator('[data-guess="0"]').click();
    await show();
    assert.deepEqual(await stats(), ['3/3','1/4','1/2']);
    assert.match(await field('summary').innerText(), /P2/);
    await lab.locator('summary').filter({hasText:'P2'}).click();
    assert.match(await lab.locator('details[open]').innerText(), /27 \/ 27/);
    await compare('shared');
    assert.equal(await lab.locator('.cp-action').count(), 1);
    await field('critical').uncheck();
    assert.equal(await lab.locator('.cp-action').count(), 0);
    assert.equal(await lab.locator('details[open]').count(), 1);
    assert.deepEqual(await stats(), ['3/3','1/4','1/2']);
    await field('critical').check();
    if (process.env.CP_SHOTS) await lab.screenshot({path:process.env.CP_SHOTS + '/' + lang + width + '.png'});
    for (const [mode, expired, missing] of [['intake',3,2],['source',3,2],['desk',2,2],['direct',2,1],['all',0,0]]) {
      await field('mode').selectOption(mode);
      assert(await field('show').isDisabled());
      await lab.locator('[data-guess="0"]').click();
      await show();
      await compare(mode);
      assert.deepEqual(await stats(), ['3/3',expired+'/4',missing+'/2']);
      await fits();
    }
    for (const [scene, cases] of Object.entries({
      timing:{early:3,dispatch:1}, recovery:{reuse9:1,recheck9:1,reuse10:1,recheck10:0},
      lost:{route:2,business:1}, outage:{outage:1},
    })) {
      await field('scenario').selectOption(scene);
      for (const [mode,count] of Object.entries(cases)) {
        await field('mode').selectOption(mode);
        assert.match(await field('context').innerText(), /09:/);
        assert.equal(await lab.locator('details').count(),0);
        await show();
        await compare(mode);
        assert.equal((await field('summary').locator('strong').textContent()).split(' · ')[1], String(count));
        await fits();
      }
    }
    await field('reset').click();
    assert.equal(await field('mode').inputValue(),'shared');
    assert.equal(await lab.locator('details').count(),0);
    assert.equal(await field('critical').isChecked(),false);
    if (mobile) {
      await p.locator('.sd-enlarge').first().click();
      await p.locator('dialog.sd-viewer button').click();
      await p.click('.sl-menu-button');
    }
    const select = p.locator('starlight-lang-select select:visible').first();
    const other = lang === 'ko' ? 'en' : 'ko';
    const opt = await select.locator('option').evaluateAll((opts, en) =>
      opts.find(o => o.value.includes('/en/') === en)?.value, other === 'en');
    assert(opt, 'language option');
    await select.selectOption(opt);
    await p.waitForSelector('html[lang="'+other+'"] #placement-lab [data-mode]');
    assert.equal(new URL(p.url()).pathname, new URL(base+(other==='en'?'en/':'')+slug).pathname);
    await p.goto(root + 'security/');
    await fits();
    await p.locator('main a[href$="/architecture/"]').first().click();
    await p.waitForURL(root + 'security/architecture/');
    await fits();
    await p.locator('main a[href$="/01-control-placement/"]').first().click();
    await p.waitForURL(root + slug);
    await p.waitForSelector('#placement-lab [data-mode]');
    const intro = p.locator('.sl-markdown-content > ul').first();
    assert.deepEqual(await intro.locator('li strong').allTextContents(), ['09:01','09:02','09:10','09:11']);
    await p.goto(root + 'experiments/');
    await p.locator('#control-placement a[href$="#placement-lab"]').first().click();
    await p.waitForURL(root + slug + '#placement-lab');
    assert.deepEqual(errors, []);
    console.log(lang, width, 'home, hub, experiment, diagrams, 15 configurations, reset and language passed');
  } finally { await p.close(); }
}

(async () => {
  const browser = await chromium.launch(process.env.CHROME_PATH ?
    {executablePath:process.env.CHROME_PATH} : {channel:'chrome'});
  try {
    for (const width of [320,390,768,1280])
      await Promise.all(['ko','en'].map(lang => exercise(browser,lang,width)));
  } finally { await browser.close(); }
})().catch(e => { console.error(e); process.exitCode = 1; });
