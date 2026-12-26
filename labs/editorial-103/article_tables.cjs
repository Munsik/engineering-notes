const {chromium}=require('playwright-core')
const assert=require('node:assert/strict')
const slugs=process.argv.slice(3)
if (!slugs.length) slugs.push('ingest/05-count-reconciliation','search/03-esql')
;(async()=>{
const browser=await chromium.launch({channel:'chrome',headless:true})
try {
for (const slug of slugs) for(const width of [320,1280]) for(const lang of ['ko','en']){
 const page=await browser.newPage({viewport:{width,height:width<400?640:900},isMobile:width<400,hasTouch:width<400,reducedMotion:'reduce'})
 const host=process.argv[2] || 'http://127.0.0.1:4917'
 await page.route('**/*',r=>new URL(r.request().url()).origin===host?r.continue():r.abort())
 const res=await page.goto(host+'/engineering-notes/'+(lang==='en'?'en/':'') +slug+'/',{waitUntil:'networkidle'})
 assert.equal(res.status(),200)
 await page.evaluate(()=>document.fonts.ready)
 const checks=await page.evaluate(async()=>{
 const root=document.documentElement
 const tables=[]
 for(const t of document.querySelectorAll('main table')){
  const end=t.querySelector('tbody tr:last-child > :last-child')
  end.scrollIntoView({inline:'end',block:'center',behavior:'instant'})
  await new Promise(r=>requestAnimationFrame(r))
  const box=end.getBoundingClientRect()
  tables.push([Math.round(box.right),Math.round(box.left),end.innerText.slice(-24)])
 }
 return {lang:root.lang,extra:root.scrollWidth-root.clientWidth,tables}
 })
 console.log(slug,lang,width,checks.tables.length,'tables, overflow',checks.extra)
 assert.equal(checks.extra,0)
 assert(checks.tables.length>0)
 assert(checks.tables.every(([r,l])=>r<=width+1 && r>0 && l<width))
 const links=page.locator('main a[href$="#key-takeaway"]')
 assert(await links.count()>=2)
 for(const link of [links.first(),links.last()]){
 await link.click()
 await page.waitForFunction(()=>{let b=document.querySelector('#key-takeaway').getBoundingClientRect();return b.top>=0&&b.top<innerHeight})
 await page.evaluate(()=>history.replaceState(null,'',location.pathname))
 }
 const to='/engineering-notes/'+(lang==='en'?'':'en/')+slug+'/'
 page.setDefaultTimeout(4000)
 const select=page.locator('select:visible').filter({has:page.locator('option[value*="/engineering-notes/"]')}).first()
 if(!await select.count() && width===320)await page.locator('button[popovertarget="starlight__sidebar"]').first().click()

 await select.selectOption({value:to})
 await page.waitForURL(u=>u.pathname===to)
 await page.waitForSelector('main #key-takeaway',{state:'attached'})
 console.log('PASS',slug,lang,width)
 await page.close()
}
} finally {await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1})
