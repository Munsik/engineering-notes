// Run against the built site at 127.0.0.1:4719 using the existing security lab setup.
const { chromium } = require('playwright-core');
const fs = require('node:fs');
const assert = require('node:assert/strict');
const base = 'http://127.0.0.1:4719/engineering-notes/';
const folder = 'labs/security/rechecks/';
const series = JSON.parse(fs.readFileSync('src/security-reading-order.mjs','utf8').split(' = ')[1].split(';')[0]);
const groups = fs.readdirSync(folder).filter(v=>/^\d\d$/.test(v));
const read = (n,name) => JSON.parse(fs.readFileSync(folder+n+'/'+name+'.json','utf8'));
const fmt = x => x===null ? '?' : String(x);
async function exercise(browser,width,lang) {
  const mobile=width<800, prefix=lang==='ko'?'':'en/';
  const p=await browser.newPage({viewport:{width,height:width===320?660:850},
    hasTouch:mobile,isMobile:mobile,colorScheme:width===390?'dark':'light'});
  p.setDefaultTimeout(20000);
  const errors=[];
  p.on('pageerror',e=>errors.push(e.message));
  const fit=async()=>assert(await p.evaluate(()=>document.documentElement.scrollWidth<=innerWidth &&
    [...document.querySelectorAll('[data-recheck] table,[data-replay]')].every(t=>t.scrollWidth<=t.clientWidth+1)),p.url());
  try {
    for(const n of groups){
      const url=base+prefix+series[Number(n)-1]+'/';
      const hash='#recheck-'+n;
      const raw=read(n,'run1').rows;
      const plan=read(n,'plan');
      const expected=read(n,'expected');
      const box=p.locator(hash), picker=box.locator('select'), out=box.locator('.rc-result');
      await p.goto(url);
      await p.locator('main a[href="'+hash+'"]').click();
      await p.waitForURL(url+hash);
      await picker.waitFor();
      const conf=await box.evaluate(x=>JSON.parse(x.dataset.recheck));
      assert.deepEqual(Object.keys(conf.rows),Object.keys(raw));
      const first=await picker.inputValue();
      assert.equal(await out.innerText(),'');
      for(const [k,r] of Object.entries(raw)){
        await picker.selectOption(k);
        const data=conf.rows[k];
        if(n==='21'){
          const caption=k+' · '+(lang==='ko'?'전송':'Transfer');
          assert.equal(await picker.locator('option:checked').textContent(),caption);
          assert.equal(await box.locator('tbody tr').nth(Object.keys(raw).indexOf(k)).locator('td').first().textContent(),caption);
        }
        if(n==='19'||n==='29'){
          assert.equal(first,'B');
          assert.equal(await out.textContent(),'');
          const label=n==='19'?(lang==='ko'?'발송 검토':'Send request'):(lang==='ko'?'위임 검토':'Delegation review');
          const caption=k+' · '+label;
          const cells=box.locator('tbody tr').nth(Object.keys(raw).indexOf(k)).locator('td');
          assert.equal(await picker.locator('option:checked').textContent(),caption);
          assert.equal(await cells.nth(0).textContent(),caption);
          assert.equal(await cells.nth(1).textContent(),data.display);
          const labels=lang==='ko'?['실행',n==='19'?'실행 중지':'거절','판단 보류']:['Execute',n==='19'?'Stop':'Deny','Unresolved'];
          const values=[r.before,r.after].map(v=>labels[['1','0','?'].indexOf(fmt(v))]);
          assert.equal(await cells.nth(2).textContent(),values.join(' → '));
          assert.deepEqual(conf.outcomes,labels);
        }
        if(n==='34'){
          assert.equal(first,'B');
          assert.equal(await out.textContent(),'');
          const en=lang==='en';
          const caption=k+' · '+(en?'Job review':'작업 대조');
          const cells=box.locator('tbody tr').nth(Object.keys(raw).indexOf(k)).locator('td');
          assert.equal(await picker.locator('option:checked').textContent(),caption);
          assert.equal(await cells.nth(0).textContent(),caption);
          const states={cancelled:['취소','Cancelled'],applied:['미정정','Uncorrected'],corrected:['정정','Corrected'],missing:['없음','None']};
          assert.equal(r.accepted.length,1);
          const visible=states[r.receipts[r.accepted[0]] ?? 'missing'][+en];
          const flight=r.in_flight.length, retries=r.retries.length;
          const line=en
            ? 'Queue '+r.queue_size+' · In flight '+flight+' · Scheduled retries '+retries+' · Visible receipt '+visible
            : '대기열 '+r.queue_size+'건 · 실행 중 '+flight+' · 재시도 예약 '+retries+' · 확인한 결과 '+visible;
          assert.equal(data.inputs,line);
          assert.equal(data.display,line);
          assert.equal(await cells.nth(1).textContent(),line);
          const labels=en?['Resolved','Continue response','Unresolved']:['정리 완료','대응 계속','판단 보류'];
          const values=[r.before,r.after].map(v=>labels[['1','0','?'].indexOf(fmt(v))]);
          assert.equal(await cells.nth(2).textContent(),values.join(' → '));
          assert.deepEqual(conf.outcomes,labels);
        }
        if(n==='35'){
          assert.equal(first,'B');
          const caption=k+' · '+(lang==='ko'?'마감 대조':'Closing review');
          const cells=box.locator('tbody tr').nth(Object.keys(raw).indexOf(k)).locator('td');
          assert.equal(await picker.locator('option:checked').textContent(),caption);
          assert.equal(await cells.nth(0).textContent(),caption);
          assert.equal(await out.textContent(),'');
          assert.equal(data.display,data.inputs);
          assert.equal(await cells.nth(1).textContent(),data.display);
          const results=[r.before,r.after].map(v=>conf.outcomes[['1','0','?'].indexOf(fmt(v))]);
          assert.equal(await cells.nth(2).textContent(),results.join(' → '));
        }
        if(n==='36'){
          const parts=data.display.split(' · ');
          const caption=k+' · '+parts[0]+' · '+parts.at(-1);
          assert.equal(await picker.locator('option:checked').textContent(),caption);
          assert.equal(await box.locator('tbody tr').nth(Object.keys(raw).indexOf(k)).locator('td').first().textContent(),caption);
        }
        assert.equal((await box.locator('.rc-input span').allInnerTexts()).join(' · '), data.display);
        assert.equal(data.before,fmt(r.before));
        assert.equal(data.after,fmt(r.after));
        if(!['21','28'].includes(n)) assert.equal(data.after,expected[k]);
        if(n!=='34'){
          const vals=data.inputs.split(' · ').map(x=>x.split(' ').at(-1));
          assert.deepEqual(vals,plan.cases[k].map(fmt));
        }
        const buttons=box.locator('.rc-choices button');
        await buttons.nth(['1','0','?'].indexOf(data.after)).click();
        assert((await out.locator('.sd-action').innerText()).length > 10);
        assert.equal(data.target,expected[k]);
        assert.equal(await out.locator('.rc-feedback').innerText(),lang==='ko'?'두 번째 규칙의 동작을 맞혔습니다.':'You predicted the second rule correctly.');
        assert((await out.locator('strong').innerText()).includes(data.reference));
        assert.deepEqual(await out.locator('.rc-line b').allInnerTexts(),
          [data.before,data.after].map(x=>conf.outcomes[['1','0','?'].indexOf(x)]));
        assert((await out.locator('.rc-ref').innerText()).includes(data.reference));
        await fit();
        if(k===first && width===390 && process.env.SECURITY_SHOTS) {
          await out.evaluate(node=>node.scrollIntoView({block:'center'}));
          await p.screenshot({path:process.env.SECURITY_SHOTS+'/recheck-'+n+'-'+lang+'.png'});
        }
      }
      await out.locator('button').click();
      assert.equal(await picker.inputValue(),'A');
      await box.locator('.rc-line button').first().click();
      assert.equal(await picker.inputValue(),first);
      assert.equal(await out.innerText(),'');
      await box.locator('summary').click();
      assert.equal(await box.locator('tbody tr').count(),Object.keys(raw).length);
      await fit();
      await p.goto(url+hash);
      await p.reload();
      await picker.waitFor();
      if(mobile) await p.click('.sl-menu-button');
      const langMenu=p.locator('starlight-lang-select select:visible').first();
      const opt=await langMenu.locator('option').evaluateAll((opts,en)=>opts.find(o=>o.value.includes('/en/')!==en)?.value,lang==='en');
      await langMenu.selectOption(opt);
      await p.waitForURL(base+(prefix?'':'en/')+series[Number(n)-1]+'/'+hash);
      await picker.waitFor();
      assert.equal(await picker.inputValue(),first);
      assert.deepEqual(errors,[]);
      console.log(lang,width,n,Object.keys(raw).length,'OK');
    }
  } finally { await p.close(); }
}
(async()=>{
  const browser=await chromium.launch(process.env.CHROME_PATH?{executablePath:process.env.CHROME_PATH}:{channel:'chrome'});
  try {
    const done=await Promise.allSettled([320,390,768,1280].flatMap(w=>['ko','en'].map(l=>exercise(browser,w,l))));
    for (const d of done) if(d.status==='rejected'){console.error(d.reason);process.exitCode=1;}
  } finally { await browser.close(); }
})();
