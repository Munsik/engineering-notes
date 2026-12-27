const {chromium}=require('playwright-core'),assert=require('node:assert/strict'),fs=require('node:fs');
const src='labs/security/decisions';
const dirs={8:'security-detection',9:'security/architecture',10:'security/identity',
  11:'security/data-loss',12:'security/assurance',13:'security/agents'};
const urls={};
for (const f of fs.readdirSync(src).filter(f=>/^\d\d-/.test(f))) {
 const s=JSON.parse(fs.readFileSync(src+'/'+f+'/plan.json'));
 urls[+s.sequence]=dirs[s.collection]+'/'+String(s.order).padStart(2,'0')+'-'+s.slug;
}
const root='http://127.0.0.1:4719/engineering-notes/';
const start=Number(process.argv[2] || 3),end=Number(process.argv[3] || 36);
const files=fs.readdirSync(src).filter(s=>parseInt(s)>=start && parseInt(s)<=end);
// Keep descriptive case names in the historical plans. A choice in the
// exercise must not give away the verdict before a reader inspects the inputs.
const caseLabels={
  "17": [
    [
      "일괄 시험",
      "Batch tests"
    ],
    [
      "재시도 시험",
      "Retry test"
    ],
    [
      "단일 시험",
      "Single test"
    ],
    [
      "수신 이력 대조",
      "Delivery review"
    ],
    [
      "대조 시험",
      "Control tests"
    ]
  ],
  "28": [
    [
      "경보 대조",
      "Alert comparison"
    ],
    [
      "재시도 대조",
      "Retry review"
    ],
    [
      "첫 시스템 기록",
      "First system log"
    ],
    [
      "둘째 시스템 기록",
      "Second system log"
    ],
    [
      "공통 수집원 점검",
      "Shared source check"
    ],
    [
      "복구 후 점검",
      "Recovery check"
    ],
    [
      "대량 조회",
      "Bulk read"
    ],
    [
      "변경 작업",
      "Change request"
    ]
  ]
};
function evidence(plan,key,en){
  const values=plan.inputs[key];
  const columns=plan.columns[+en];
  assert.equal(values.length,columns.length);
  return columns.map((name,i)=>{
    const value=values[i];
    const field=plan.fields[i];
    if(value===null)return name+(en?' unknown':' 미확인');
    if(field==='violation'){
      assert([0,1].includes(value));
      return en?(value?'Violation tests':'Normal controls'):(value?'위반 시험':'정상 대조군');
    }
    if(['tests','alerts','confirmed'].includes(field)){
      assert(Number.isInteger(value)&&value>=0);
      return name+' '+value;
    }
    assert([0,1].includes(value));
    if(en)return name+(value?' yes':' no');
    if(['det_a','det_b'].includes(field))return name+(value?' 있음':' 없음');
    return name+(value?' 예':' 아니요');
  }).join(' · ');
}
async function inspect(browser,lang,width){
  const mobile=width<800,en=lang==='en',prefix=en?'en/':'',u=root+prefix;
  const p=await browser.newPage({viewport:{width,height:width===320?660:850},isMobile:mobile,hasTouch:mobile,colorScheme:width===390?'dark':'light'});
  const errors=[];
  p.on('pageerror',e=>errors.push(e.message));
  p.setDefaultTimeout(16000);
  const fit=async()=>assert(await p.evaluate(()=>document.documentElement.scrollWidth<=innerWidth && [...document.querySelectorAll('main table')].every(t=>t.scrollWidth<=t.clientWidth+1)),p.url()+' layout');
  const to=async path=>{await p.goto(u+path);await fit()};
  await to('');
  assert((await p.getAttribute('[data-topic="security"] .story','href')).includes('security'));
  await to('security/');
  const links=await p.locator('main a').evaluateAll(els=>els.map(e=>e.href));
  await to('experiments/');
  for(const f of files){
    const plan=JSON.parse(fs.readFileSync(src+'/'+f+'/plan.json'));
    const slug=urls[Number(plan.sequence)]+'/',hash='#decision-'+plan.sequence;
    const path=slug+hash;
    assert(links.includes(u+path),'missing hub link '+path);
    const href=await p.locator('[id="'+f+'"] .primary').getAttribute('href');
    assert.equal(new URL(href, u).href,u+path);
  }
  for(const f of files){
    const dir=src+'/'+f+'/',plan=JSON.parse(fs.readFileSync(dir+'plan.json'));
    const slug=urls[Number(plan.sequence)]+'/',hash='#decision-'+plan.sequence;
    await to(slug);
    const body=p.locator('.sl-markdown-content');
    assert((await body.innerText()).includes(plan.title[+en]) || (await p.locator('h1').innerText()).includes(plan.title[+en]));
    assert.doesNotMatch(await body.innerText(),/\*\*|undefined|\[object Object\]/);
    await p.waitForSelector('pre.mermaid svg');
    await body.locator('a[href="'+hash+'"]').click();
    await p.waitForURL(u+slug+hash);
    const lab=p.locator(hash);
    const rows=lab.locator('tbody tr'), fields=lab.locator('select'),panel=lab.locator('.sd-output');
    const check=async()=>{await p.waitForSelector(hash+' .sd-show');await fit();assert.equal(await rows.count(),Object.keys(plan.cases).length);assert.equal(await rows.last().isVisible(), false);assert(await fields.first().isVisible());};
    await check();
    const more=lab.locator('.sd-all summary');
    const reasons=await lab.evaluate(el=>JSON.parse(el.dataset.reasons));
    await more.click();
    assert(await rows.last().isVisible());
    await fit();
    const data=await lab.evaluate(el=>JSON.parse(el.dataset.decisions));
    for(const line of fs.readFileSync(dir+'run1/observations.csv','utf8').trim().split('\n').slice(1)){
      const [id,rule,value]=line.split(',');
      assert.equal(data[id][Number(rule)],value);
      assert.equal(data[id][0],plan.answers[id]);
    }
    const keys=Object.keys(data);
    assert.deepEqual(keys,Object.keys(plan.inputs));
    const choices=await fields.first().locator('option').allTextContents();
    assert.equal(choices.length,keys.length);
    for(const [i,key] of keys.entries()){
      const row=rows.nth(i);
      if(caseLabels[plan.sequence]){
        const label=caseLabels[plan.sequence][i][+en]+' ('+key+')';
        assert.equal(choices[i],label);
        assert.equal((await row.locator('td').nth(0).innerText()).trim(),label);
        assert.equal((await row.locator('td').nth(1).innerText()).trim(),evidence(plan,key,en));
      }else{
        assert((await row.innerText()).includes(plan.cases[key][+en]));
      }
    }
    await more.click();
    const chosen=await fields.first().inputValue();
    const hints=new Set();
    for(const [j,m] of Object.keys(plan.methods).entries()){
      await fields.last().selectOption(String(j));
      await fields.first().selectOption(String((+chosen+j)%Object.keys(data).length));
      const hint=await lab.locator('.sd-hint').innerText();
      assert(hint.length>5 && /[가-힣]/.test(hint)===!en);
      hints.add(hint);
      assert(await lab.locator('.sd-show').isDisabled());
      await lab.locator('.sd-buttons button').nth(j%3).click();
      await lab.locator('.sd-show').click();
      const key=Object.keys(data)[(+chosen+j)%Object.keys(data).length];
      assert((await panel.locator('.sd-reason').innerText()).includes(reasons[key]));
      assert.notEqual(reasons[key],hint);
      assert.equal(await panel.locator('.sd-verdict').getAttribute('data-reference'),plan.answers[key]);
      assert.equal(await panel.locator('.sd-rule').getAttribute('data-value'),data[key][j+1]);
      assert((await panel.locator('.sd-action').innerText()).length > 10);
      assert.equal(await panel.locator('.sd-tile').count(),Object.keys(plan.methods).length);
      const v=Object.values(data)[(+chosen+j)%Object.keys(data).length][j+1];
      assert.equal(await panel.locator('.sd-current b').innerText(),[...plan.labels[+en],en?'Unresolved':'판단 보류'][['1','0','?'].indexOf(v)]);
      await fit();
      if(process.env.SECURITY_SHOTS && j===0 && width===390) await p.screenshot({path:process.env.SECURITY_SHOTS+'/'+f+'-'+lang+'.png'});
      await panel.locator('button').click();
      assert.equal(await fields.last().inputValue(),String((j+1)%Object.keys(plan.methods).length));
    }
    assert.equal(hints.size,Object.keys(plan.methods).length);
    await lab.locator('.sd-bar button').click();
    assert.equal(await fields.first().inputValue(),chosen);
    assert.equal(await fields.last().inputValue(),'0');
    assert.equal(await panel.textContent(),'');
    if(mobile){await p.locator('.sd-enlarge').first().click();await p.locator('dialog.sd-viewer button').click();await p.click('.sl-menu-button')}
    const select=p.locator('starlight-lang-select select:visible').first();
    const opt=await select.locator('option').evaluateAll((opts,en)=>opts.find(o=>o.value.includes('/en/')!==en)?.value,en);
    await select.selectOption(opt);
    await p.waitForURL(root+(en?'':'en/')+slug+hash);
    await check();
    assert.equal(await p.getAttribute('html','lang'),en?'ko':'en');
    await p.evaluate(()=>document.fonts.ready);
    await p.waitForSelector('pre.mermaid svg');
    const y=(await lab.boundingBox()).y;
    assert(y>=0 && y<330, 'anchor '+y);
    assert.deepEqual(errors,[]);
    console.log(lang,width,f,'OK');
  }
  await p.close();
}
(async()=>{
 const browser=await chromium.launch({...(process.env.CHROME_PATH?{executablePath:process.env.CHROME_PATH}:{channel:'chrome'})});
 try{
  const tasks=[320,390,1280,768].flatMap(w=>['ko','en'].map(l=>[l,w]));
  const done=await Promise.allSettled(tasks.map(args=>inspect(browser,...args)));
  for(const r of done)if(r.status==='rejected'){console.log(r.reason);process.exitCode=1}
 }finally{await browser.close()}
})();
