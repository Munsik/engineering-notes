// Exercise the production build, including the actual Pagefind index and Mermaid renderer.
const assert = require('node:assert/strict');
const { chromium } = require('playwright-core');
const base = (process.argv[2] || 'http://127.0.0.1:4719') + '/engineering-notes/';
const root = lang => base + (lang === 'en' ? 'en/' : '');
const slug = {
  ko: '실측-같은-문서를-여섯-가지로-자르기',
  en: 'measured-the-same-documents-split-six-ways',
};
const article = 'search/06-retrieval-layer/';

async function checkCodeControls(page, lang, mobile) {
  const en = lang === 'en';
  const buttonName = en ? 'Copy to clipboard' : '클립보드로 복사';
  const copyButton = page.getByRole('button', { name: buttonName, exact: true });
  assert(await copyButton.count() > 0, page.url());
  await page.goto(root(lang) + 'search/05-synonyms/');
  const frame = page.locator('.expressive-code .is-terminal').filter({ has: page.locator('details.ec-section') }).first();
  assert.equal(await frame.locator('figcaption .sr-only').textContent(), en ? 'Terminal window' : '터미널 창');
  assert.match(await frame.locator('summary .text').first().textContent(), en ? /collapsed lines?/ : /줄 더 보기/);
  // Capture the payload without touching the developer's system clipboard.
  await page.evaluate(() => Object.defineProperty(navigator, 'clipboard', {
    value: { writeText: async text => { window.copiedCode = text; } },
  }));
  const button = frame.getByRole('button', { name: buttonName, exact: true });
  const expected = (await button.getAttribute('data-code')).replaceAll('\x7f', '\n');
  if (mobile) await button.tap();
  else await button.press('Enter');
  assert.equal(await frame.locator('.copy [aria-live] .feedback').textContent(), en ? 'Copied!' : '복사 완료!');
  assert.equal(await page.evaluate(() => window.copiedCode), expected);
}

async function check(browser, lang, width) {
  const mobile = width < 800;
  const other = lang === 'ko' ? 'en' : 'ko';
  const prefix = root(lang);
  const label = lang + ' ' + width;
  const page = await browser.newPage({
    viewport: { width, height: width === 320 ? 640 : mobile ? 844 : 720 },
    isMobile: mobile, hasTouch: mobile, colorScheme: width === 390 || width === 1280 ? 'dark' : 'light',
  });
  const errors = [];
  page.on('pageerror', error => errors.push(error.message));
  page.setDefaultTimeout(10000);
  const fit = async () => {
    assert(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth + 1), page.url());
  };
  const landed = async (id) => {
    await page.waitForFunction(id => document.querySelector(':target')?.id === id &&
      !document.querySelector('pre.mermaid:not([data-processed])'), id);
    const y = await page.evaluate(async () => {
      await document.fonts.ready;
      await new Promise(done => requestAnimationFrame(() => requestAnimationFrame(done)));
      return Math.round(document.querySelector(':target').getBoundingClientRect().top);
    });
    assert(y >= 55 && y < 285, label + ' ' + page.url() + ' y=' + y);
    await fit();
    return y;
  };
  try {
    // Two independent navigations, including after other documents have loaded.
    const positions = [];
    for (let attempt = 0; attempt < 2; attempt++) {
      await page.goto(prefix);
      await page.goto(prefix + article + '#' + slug[lang]);
      positions.push(await landed(slug[lang]));
    }
    console.log('PASS direct', label, positions);
    for (const next of [other, lang]) {
      if (mobile) await page.click('.sl-menu-button');
      await page.locator('starlight-lang-select select:visible').selectOption(new URL(root(next) + article).pathname);
      await page.waitForURL(url => url.pathname === new URL(root(next) + article).pathname);
      console.log('PASS language', label, next, await landed(slug[next]));
    }
    await checkCodeControls(page, lang, mobile);
    await fit();
    console.log('PASS code controls', label);
    // The revised article mentions RAG in the overview. Search for the
    // measurement heading separately so we still cross a rendered diagram.
    const overview = lang === 'ko' ? '검색-계층의-구성-요소' : 'parts-of-the-retrieval-layer';
    for (const [query, selected] of [
      ['RAG', overview],
      [lang === 'ko' ? '여섯 가지로' : 'six ways', slug[lang]],
    ]) {
      await page.goto(prefix + 'workshops/');
      await page.click('[data-open-modal]');
      await page.fill('site-search input[type="text"],site-search input[type="search"]', query);
      const results = page.locator('site-search .pagefind-ui__result-nested a[href*="06-retrieval-layer/"]');
      await results.first().waitFor();
      const relevant = await results.evaluateAll(links => links.map(link => decodeURIComponent(link.hash.slice(1))));
      assert(relevant.includes(selected), query + ' missing ' + selected + ': ' + JSON.stringify(relevant));
      if (query === 'RAG') {
        const intros = await page.locator('site-search .pagefind-ui__result-nested a[href$="#_top"]').allTextContents();
        assert(intros.length && intros.every(text => text === (lang === 'ko' ? '글 도입부' : 'Introduction')));
      }
      await results.nth(relevant.indexOf(selected)).click();
      console.log('PASS search', label, query, selected, await landed(selected));
    }

    await page.goto(prefix);
    await page.click('.hub-intro nav a[href*="updates"], .hub-intro nav a[href="#최근-소식"]');
    await landed(lang === 'ko' ? '최근-소식' : 'latest-updates');
    await page.goto(prefix);
    await page.click('.topics [data-topic="elastic"] header a');
    await page.waitForURL(prefix + 'elastic/');
    const route = page.locator('[data-path="routing"]');
    await page.locator('.finder > summary').press('Enter');
    await route.locator('summary').press('Space');
    await route.locator('a').first().click();
    await page.waitForURL(prefix + 'search/07-context-assembly/');
    await page.goBack();
    await route.locator('a').first().waitFor();
    assert(await route.evaluate(el => el.open && el.closest('.finder').open));
    await page.goto(prefix);
    await page.click('[data-topic="security"] a[href$="#placement-lab"]');
    const lab = page.locator('#placement-lab');
    const top = await landed('placement-lab');
    const title = lab.locator('.lab-context > span');
    assert.equal(await title.innerText(), await page.locator('h1#_top').innerText());
    const rect = await title.boundingBox();
    assert(rect && rect.y >= 55 && rect.y + rect.height < page.viewportSize().height);
    assert(await lab.locator('.lab-context a[href="#_top"]').isVisible());
    await lab.locator('[data-show]').waitFor();
    assert(await lab.locator('[data-show]').isDisabled());
    await lab.locator('[data-guess="1"]').click();
    await lab.locator('[data-show]').click();
    await lab.locator('a[href="#key-takeaway"]').waitFor();
    await lab.locator('[data-reset]').click();
    assert(await lab.locator('[data-show]').isDisabled());
    await lab.locator('.lab-context a[href="#_top"]').click();
    assert.equal(new URL(page.url()).hash, '#_top');
    assert(!await title.isVisible());
    console.log('PASS updates, keyboard, back, lab and reset', label, top);

    await page.goto(prefix + 'experiments/#group-9');
    await landed('group-9');
    const legacy = ['quality','setup','rag','design','identity','loss','assurance','agents','architecture','triage'];
    assert.deepEqual(await page.evaluate(() => Array.from({ length: 10 }, (_, n) =>
      document.getElementById('group-' + n)?.parentElement.id)), legacy.map(id => 'topic-' + id));
    assert.equal(await page.locator('.topic-row a').count(), 10);
    await page.click('a[href="#topic-design"]');
    await landed('topic-design');
    for (const kind of ['tools','workshops']) {
      await page.goto(prefix + kind + '/');
      const link = page.locator('[data-asset] .primary');
      assert.match(await link.innerText(), /GitHub/);
      assert(!await link.getAttribute('target'));
      assert.equal(new URL(await link.getAttribute('href')).host, 'github.com');
      await fit();
    }
    assert.deepEqual(errors, []);
    console.log('PASS topics and GitHub', label);
  } finally { await page.close(); }
}
(async () => {
  const browser = await chromium.launch({channel: 'chrome'});
  const failures = [];
  try {
    for (const width of [1280, 390, 320, 768, 1024, 1440]) {
      await Promise.all(['ko','en'].map(async lang => {
        try { await check(browser, lang, width); }
        catch (err) { console.error('FAIL', lang, width, err); failures.push([lang, width]); }
      }));
    }
    assert.deepEqual(failures, []);
  } finally { await browser.close(); }
})().catch(err => { console.error(err); process.exitCode = 1; });
