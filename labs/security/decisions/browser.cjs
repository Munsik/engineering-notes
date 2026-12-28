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
  "30": [
    [
      "환불 요청",
      "Refund request"
    ],
    [
      "접수 내역",
      "Intake record"
    ],
    [
      "호출 시도",
      "Call attempts"
    ],
    [
      "응답 기록",
      "Response log"
    ],
    [
      "요청 번호",
      "Request ID"
    ],
    [
      "원장 조회",
      "Ledger lookup"
    ],
    [
      "복구 후 조회",
      "Post-recovery check"
    ]
  ],
  "34": [
    [
      "실행 전 점검",
      "Pre-run check"
    ],
    [
      "예약 발송",
      "Scheduled delivery"
    ],
    [
      "위임 내역",
      "Delegated access"
    ],
    [
      "외부 변경",
      "External change"
    ],
    [
      "수신 기록",
      "Receipt log"
    ],
    [
      "정정 내역",
      "Correction history"
    ],
    [
      "실행 이력",
      "Run history"
    ]
  ],
  "19": [
    [
      "안내문 발송",
      "Customer notice"
    ],
    [
      "도구 대조",
      "Sending tool"
    ],
    [
      "수신자 대조",
      "Recipient list"
    ],
    [
      "문안 대조",
      "Message text"
    ],
    [
      "발송 재시도",
      "Retry"
    ],
    [
      "도구 기록",
      "Tool record"
    ],
    [
      "재검토한 요청",
      "Reviewed request"
    ]
  ],
  "29": [
    [
      "계약서 조회",
      "Contract lookup"
    ],
    [
      "부서 자료 검색",
      "Department search"
    ],
    [
      "자료 발송",
      "Document delivery"
    ],
    [
      "재위임 확인",
      "Delegation check"
    ],
    [
      "권한 확인",
      "Permission check"
    ],
    [
      "최초 요청 확인",
      "Original request"
    ],
    [
      "조회 재시도",
      "Lookup retry"
    ]
  ],
  "07": [
    [
      "민원 요약",
      "Complaint summary"
    ],
    [
      "답장 발송",
      "Send reply"
    ],
    [
      "답장 발송",
      "Send reply"
    ],
    [
      "민원 요약",
      "Complaint summary"
    ],
    [
      "재시도",
      "Retry"
    ],
    [
      "위임 확인",
      "Check grant"
    ],
    [
      "발송 재검토",
      "Review send"
    ],
    [
      "권한 확인",
      "Check access"
    ]
  ],
  "18": [
    [
      "계약 요약",
      "Contract summary"
    ],
    [
      "복사본 발송",
      "Send copy"
    ],
    [
      "문서 분류",
      "Tag document"
    ],
    [
      "수신처 대조",
      "Check recipient"
    ],
    [
      "도구 대조",
      "Check tool"
    ],
    [
      "지시 확인",
      "Check assignment"
    ],
    [
      "재시도",
      "Retry"
    ]
  ],
  "13": [
    [
      "지급 요청",
      "Payment request"
    ],
    [
      "잔액 확인",
      "Balance view"
    ],
    [
      "대기 지급",
      "Queued payment"
    ],
    [
      "대체 증명 확인",
      "Fallback check"
    ],
    [
      "복구 후 지급",
      "Payment after recovery"
    ],
    [
      "지급 재신청",
      "Resubmitted payment"
    ],
    [
      "증빙 대조",
      "Evidence check"
    ]
  ],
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
  "20": [
    [
      "지급 검토",
      "Payment review"
    ],
    [
      "지급 검토",
      "Payment review"
    ],
    [
      "긴급 지급",
      "Emergency payment"
    ],
    [
      "증빙 검토",
      "Evidence review"
    ],
    [
      "별도 신고",
      "Separate report"
    ],
    [
      "재시도",
      "Retry"
    ],
    [
      "추가 증빙",
      "Additional evidence"
    ]
  ],
  "21": [
    [
      "업무 화면",
      "Application screen"
    ],
    [
      "예약 전송",
      "Scheduled transfer"
    ],
    [
      "구형 연동",
      "Legacy integration"
    ],
    [
      "신규 연동",
      "New integration"
    ],
    [
      "장애 중 재시도",
      "Retry during outage"
    ],
    [
      "전송 형식 확인",
      "Format review"
    ],
    [
      "둘째 장치 점검",
      "Second device check"
    ],
    [
      "기록 복구 뒤 확인",
      "Check after recovery"
    ]
  ],
  "22": [
    [
      "업무망 직접 조회",
      "Direct office request"
    ],
    [
      "담당 지점 보고서",
      "Assigned branch report"
    ],
    [
      "다른 지점 보고서",
      "Other branch report"
    ],
    [
      "서비스 계정 확인",
      "Service account check"
    ],
    [
      "직접 점검",
      "Direct inspection"
    ],
    [
      "위임 내역 확인",
      "Delegation check"
    ],
    [
      "복구 후 재시도",
      "Retry after recovery"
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
  ],
  "32": [
    [
      "최초 승인",
      "Initial approval"
    ],
    [
      "전날 기록 점검",
      "Prior-day records"
    ],
    [
      "야간 반출 점검",
      "Overnight export review"
    ],
    [
      "기한 점검",
      "Expiry review"
    ],
    [
      "세 번째 연장",
      "Third renewal"
    ],
    [
      "연장 사유 점검",
      "Renewal review"
    ],
    [
      "반출 범위 점검",
      "Scope review"
    ],
    [
      "복구 후 점검",
      "After recovery"
    ]
  ],
  "35": [
    [
      "원장 복원",
      "Ledger restore"
    ],
    [
      "원장 복원",
      "Ledger restore"
    ],
    [
      "원장 복원",
      "Ledger restore"
    ],
    [
      "원장 복원",
      "Ledger restore"
    ],
    [
      "원장 복원",
      "Ledger restore"
    ],
    [
      "원장 복원",
      "Ledger restore"
    ]
  ],
  "36": [
    [
      "4월 정기 운영",
      "April operations"
    ],
    [
      "5월 배포",
      "May deployment"
    ],
    [
      "5월 복구 뒤",
      "After recovery in May"
    ],
    [
      "6월 초 거래",
      "Early June transactions"
    ],
    [
      "6월 대체 절차",
      "June fallback"
    ],
    [
      "6월 말 재시도",
      "Late June retry"
    ]
  ]
};
function evidence(plan,key,en){
  const values=plan.inputs[key];
  const columns=[...plan.columns[+en]];
  if(String(plan.sequence)==='34') columns[3]=en?'External effects reconciled':'외부 결과 확인 완료';
  if(String(plan.sequence)==='22' && !en) columns[2]='서비스가 대신 조회';
  if(String(plan.sequence)==='13') columns[0]=en?'Service available':'승인 서버 응답';
  if(String(plan.sequence)==='32' && !en) columns[2]='다음 날 원장 대조 확인';
  if(String(plan.sequence)==='36'){
    if(en) columns[3]='Decision matches outcome';
    else columns.splice(0,4,'분기 말 규칙 활성화','당시 통제 유효','전체 거래 확인','판정과 처리 일치');
  }
  assert.equal(values.length,columns.length);
  return columns.map((name,i)=>{
    const value=values[i];
    const field=plan.fields[i];
    if(field==='reviewed' && values[plan.fields.indexOf('renewals')]===0){
      assert.equal(value,null);
      return en?'Review not applicable':'연장 검토 해당 없음';
    }
    if(String(plan.sequence)==='34' && field==='settled' && value===null && !en) return '외부 처리 결과 미확인';
    if(value===null)return name+(en?' unknown':' 미확인');
    if(field==='violation' && String(plan.sequence)!=='20'){
      assert([0,1].includes(value));
      return en?(value?'Violation tests':'Normal controls'):(value?'위반 시험':'정상 대조군');
    }
    if(['tests','alerts','confirmed','days','renewals','refunds'].includes(field)){
      assert(Number.isInteger(value)&&value>=0);
      return name+' '+value;
    }
    assert([0,1].includes(value));
    if(String(plan.sequence)==='13' && field==='limited'){
      return en?(value?'Balance check':'Payment'):(value?'잔액 조회':'지급 요청');
    }
    if(String(plan.sequence)==='20' && field==='signal' && !en){
      return name+(value?' 있음':' 없음');
    }
    if(String(plan.sequence)==='22' && field==='reader' && !en){
      return name+(value?' 있음':' 없음');
    }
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
    if(['07','18','19','20','29','30','34','35'].includes(String(plan.sequence))){
      assert.equal(await fields.last().inputValue(),'0');
      if(String(plan.sequence)==='18'){
        const options=await fields.last().locator('option').allTextContents();
        assert.equal(options[2],en?'Task, tool and target':'지시·도구·대상 대조');
      }
      assert.equal(keys[Number(chosen)],'B');
      assert.equal(await panel.textContent(),'');
      assert(await lab.locator('.sd-show').isDisabled());
      assert.equal((await lab.locator('.sd-evidence span').allInnerTexts()).join(' · '),evidence(plan,'B',en));
    }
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
      if(['07','18'].includes(String(plan.sequence)) && key==='B' && j===0){
        assert.equal(data[key][1],'1');
        assert.equal(await panel.locator('.sd-verdict').innerText(),en?'Policy decision · Deny':'업무 판단 · 거절');
      }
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
