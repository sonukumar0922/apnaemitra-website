const { chromium } = require('playwright');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');

// Synthetic fixtures only. All external requests are intercepted; no live DB reads/writes.
const fixtures = {
  portal_content: [
    { id:'fixture-1', title:'Fixture RSSB Recruitment', category:'jobs', organization:'RSSB', official_url:'https://rssb.rajasthan.gov.in/', description:'Practice fixture, not a live job' },
    { id:'fixture-2', title:'Fixture IBPS Admit Card', category:'admitCards', organization:'IBPS', official_url:'https://www.ibps.in/' },
    { id:'fixture-3', title:'Fixture SSC Exam Result', category:'results', organization:'SSC', official_url:'https://ssc.gov.in/' },
    { id:'fixture-4', title:'Fixture Current Affairs', category:'currentAffairs', description:'Practice fixture, not real news' },
    { id:'fixture-5', title:'Fixture Study PDF', category:'books', file_url:'https://nldekfmoswqecdvydoee.supabase.co/storage/v1/object/public/portal-pdfs/fixture.pdf' },
  ],
  job_sources: [{ category:'UPSC', organization:'Fixture UPSC', official_url:'https://upsc.gov.in/', notice_board_urls:[], source_type:'Official' }],
  public_resources: [
    { resource_type:'study_portal', category:'NCERT', title:'Fixture NCERT Books', official_url:'https://ncert.nic.in/', description:'Practice fixture' },
    { resource_type:'govt_service', category:'Identity', title:'Fixture DigiLocker', official_url:'https://digilocker.gov.in/', description:'Practice fixture' },
  ]
};
const stub = `export function createClient(){const data=${JSON.stringify(fixtures)};return {from(name){const q={select(){return q},eq(){return q},order(){return q},limit(){return q},then(resolve){return Promise.resolve({data:data[name]||[],error:null}).then(resolve)}};return q},rpc(){return Promise.resolve({data:[],error:null})}}}`;
const base = process.env.TEST_ORIGIN || 'http://127.0.0.1:8000';
const out = 'mobile-test-artifacts';
fs.mkdirSync(out,{recursive:true});
(async()=>{
 const browser = await chromium.launch({headless:true,...(process.env.CHROMIUM_PATH ? {executablePath:process.env.CHROMIUM_PATH}: {})});
 let failures=[];
 for(const width of [320,360,390,768,1366]) {
  const mobile=width<1024, context=await browser.newContext({viewport:{width,height:width===320?700:844},isMobile:mobile,hasTouch:mobile,serviceWorkers:'block',deviceScaleFactor:1});
  const page=await context.newPage();
  const pageErrors=[];
  page.on('pageerror',error=>pageErrors.push(error.message));
  await context.route('**/*', route=>{
   const url=route.request().url();
   if(url.startsWith(base+'/')) return route.continue();
   if(url.startsWith('https://esm.sh/@supabase/supabase-js@2')) return route.fulfill({status:200,contentType:'application/javascript',headers:{'access-control-allow-origin':'*'},body:stub});
   return route.abort();
  });
  try {
   await page.goto(base+'/',{waitUntil:'domcontentloaded'});
   await page.locator('#jobs-container [data-update-key]').first().waitFor();
   const metrics=await page.evaluate(()=>({viewport:innerWidth,scroll:document.documentElement.scrollWidth,h1:document.querySelectorAll('h1').length}));
   assert.equal(metrics.h1,1); assert(metrics.scroll<=metrics.viewport+2,JSON.stringify(metrics));
   for(const id of ['#global-search-input','#quick-services','#live-updates-wrapper']) {
     const b=await page.locator(id).boundingBox();assert(b&&b.x>=-2&&b.x+b.width<=metrics.viewport+2,id+' exceeds viewport');
   }
   const layout=await page.evaluate(()=>{
      const boxes=sel=>[...document.querySelectorAll(sel)].map(el=>{const r=el.getBoundingClientRect();return {x:r.x,y:r.y,w:r.width,h:r.height,right:r.right,bottom:r.bottom}});
      return {quick:boxes('.quick-card'),columns:boxes('#live-updates-wrapper .update-column'),exam:boxes('#exam-categories .grid>a'),tools:boxes('.tools-switch button'),title:boxes('#jobs-container .update-title')[0],plus:boxes('#jobs-container .update-toggle')[0],vw:innerWidth};
   });
   assert.equal(layout.quick.length,6);assert.equal(layout.columns.length,4);
   const sameRow=a=>a.every(x=>Math.abs(x.y-a[0].y)<2);
   assert(sameRow(layout.quick.slice(0,3))&&sameRow(layout.quick.slice(3))&&layout.quick[3].y>layout.quick[0].y,'3x2 shortcuts');
   assert(sameRow(layout.columns)&&layout.columns.every((x,i,a)=>i===0||x.x>a[i-1].x),'four left-to-right columns');
   assert(sameRow(layout.exam.slice(0,3))&&sameRow(layout.exam.slice(3,6))&&layout.exam[3].y>layout.exam[0].y,'3 exam cards per row');
   assert(sameRow(layout.tools)&&layout.tools.length===2,'tools side by side');
   assert(layout.plus.x>=layout.title.right-1&&layout.plus.y>=layout.title.y-2&&layout.plus.y<=layout.title.bottom+2,'plus at right of title');
   assert(layout.quick.every(x=>x.h>=44&&x.w>=44),'quick card targets');
   assert(layout.columns.every(x=>x.w>0&&x.right<=layout.vw+2),'columns visible without overflow');
   assert.equal(await page.locator('#category-directory').count(),0);
   assert.equal(await page.locator('#mobile-update-tabs').count(),0);
   assert(!(await page.locator('#quick-panel').isVisible()));
   for(const key of ['study','official','services','tracker']) {
     assert.equal(await page.locator('[data-purpose="'+key+'"]').getAttribute('open'),null,key+' initially collapsed');
   }
   const originalHeight=await page.evaluate(()=>document.documentElement.scrollHeight);
   const help=await page.locator('#assistance>div').boundingBox();
   const helpText=await page.locator('#assistance .max-w-xl').boundingBox();
   assert(help && helpText && helpText.width >= (mobile ? help.width*0.7 : help.width*0.35),'help text column stays readable');
   if(!mobile) assert(help.height<450,'desktop assistance stays compact');
   await page.locator('[data-purpose="study"] > summary').click();
   assert(await page.locator('#books-public-grid').isVisible());
   assert(await page.locator('#books-public-grid a[href="https://ncert.nic.in/"]').count()>=1);
   await page.locator('[data-purpose="study"] > summary').press('Enter');
   assert(!(await page.locator('#books-public-grid').isVisible()));
   await page.locator('#exam-categories a[href="#official-portals"]').first().click();
   assert(await page.locator('#public-job-sources-grid').isVisible());
   await page.locator('[data-purpose="official"] > summary').click();
   await page.locator('#global-search-input').fill('DigiLocker');
   await page.locator('#global-search-input').press('Enter');
   assert(await page.locator('#govt-services-portals-grid').isVisible());
   assert(await page.locator('#govt-services-portals-grid a[href="https://digilocker.gov.in/"]').count()>=1);
   await page.locator('#global-search-input').fill('');
   await page.locator('[data-purpose="services"] > summary').click();
   await page.locator('#global-search-input').fill('NCERT');
   await page.locator('#global-search-input').press('Enter');
   assert(await page.locator('#books-public-grid').isVisible());
   await page.locator('#global-search-input').fill('');
   await page.locator('[data-purpose="study"] > summary').click();
   if(mobile) {
     await page.locator('#mobile-bottom-nav a[href="#books-section"]').click();
     assert(await page.locator('#books-public-grid').isVisible());
     await page.locator('[data-purpose="study"] > summary').click();
   }
   await page.goto(base+'/#status-tracker',{waitUntil:'domcontentloaded'});
   assert(await page.locator('#track-phone-input').isVisible());
   await page.locator('#status-tracker > summary').click();
   await page.goto(base+'/',{waitUntil:'domcontentloaded'});
   console.log('Collapsed homepage height '+width+'px: '+originalHeight);
   await page.locator('[data-quick="jobs"]').click();
   assert((await page.locator('#quick-panel').innerText()).includes('Fixture RSSB'));
   await page.locator('[data-quick="admitCards"]').click();
   assert((await page.locator('#quick-panel').innerText()).includes('Fixture IBPS'));
   assert.equal(await page.locator('[data-quick="jobs"]').getAttribute('aria-expanded'),'false');
   await page.locator('[data-quick="admitCards"]').click();assert(!(await page.locator('#quick-panel').isVisible()));
   const update=page.locator('#jobs-container [data-update-key]').first();
   await update.click();assert.equal(await update.getAttribute('aria-expanded'),'true');
   assert.equal(await update.locator('.update-toggle').innerText(),'−');
   assert((await page.locator('#update-expanded').innerText()).includes('Fixture RSSB'));
   assert.equal(await page.locator('#update-expanded a').first().getAttribute('href'),'https://rssb.rajasthan.gov.in/');
   const admit=page.locator('#admit-container [data-update-key]').first();
   await admit.click();assert.equal(await update.getAttribute('aria-expanded'),'false');
   assert((await page.locator('#update-expanded').innerText()).includes('Fixture IBPS'));
   await admit.click();assert(!(await page.locator('#update-expanded').isVisible()));
   if(mobile){
     await page.locator('#mobile-menu-btn').click();
     assert.equal(await page.locator('#mobile-menu-btn').getAttribute('aria-expanded'),'true');
     await page.keyboard.press('Escape');
     assert.equal(await page.locator('#mobile-menu-btn').getAttribute('aria-expanded'),'false');
     for(const a of await page.locator('#mobile-bottom-nav a').all()){
       const b=await a.boundingBox();assert(b&&b.height>=44&&b.width>=44,'navigation touch targets');
     }
   }
   const search=page.locator('#global-search-input');
   await search.fill('IBPS');await search.press('Enter');
   assert(await page.locator('#col-admitCards.search-highlight').isVisible());
   assert((await page.locator('#admit-container').innerText()).includes('Fixture IBPS'));
   await search.fill('zzzz-no-match'); await search.press('Enter');
   assert((await page.locator('#search-status').innerText()).includes('कोई परिणाम नहीं मिला'));
   await search.fill('');await search.press('Enter');
   assert(!(await page.locator('#age-tool-panel').isVisible()));
   await page.locator('[data-tool=age]').click();
   await page.locator('#tool-dob').fill('2000-01-01');await page.locator('#tool-target-date').fill('2026-12-14');
   await page.locator('button[onclick="calculateStudentAge()"]').click();
   assert((await page.locator('#tool-age-output').innerText()).includes('26 वर्ष'));
   await page.locator('[data-tool=photo]').click();
   assert(!(await page.locator('#age-tool-panel').isVisible()));
   assert(await page.locator('#photo-tool-panel').isVisible());
   // Synthetic 1px PNG only, processed on-device with a download.
   await page.locator('#tool-img-input').setInputFiles({name:'fixture.png',mimeType:'image/png',buffer:Buffer.from('iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8/x8AAwMCAO+jDuoAAAAASUVORK5CYII=','base64')});
   const downloadPromise=page.waitForEvent('download',{timeout:10000});
   await page.locator('button[onclick="resizeStudentPhoto()"]').click();
   const download=await downloadPromise;assert(download.suggestedFilename().endsWith('.jpg')||download.suggestedFilename().endsWith('.png'));
   await page.locator('[data-tool=photo]').click();
   await page.locator('#status-tracker > summary').click();
   await page.locator('#track-status-btn').click();
   assert((await page.locator('#track-status-result').innerText()).includes('10 अंकों'));
   await page.locator('#btn-en').click();assert.equal(await page.locator('html').getAttribute('lang'),'en');
   await page.locator('#btn-hi').click();assert.equal(await page.locator('html').getAttribute('lang'),'hi');
   await page.goto(base+'/',{waitUntil:'domcontentloaded'});await page.locator('#jobs-container [data-update-key]').first().waitFor();
   await page.screenshot({path:path.join(out,'homepage-'+width+'.png'),fullPage:true});
   await page.locator('#jobs-container [data-update-key]').first().click();
   await page.screenshot({path:path.join(out,'expanded-'+width+'.png')});
   await page.locator('[data-purpose=official] > summary').click();
   assert(await page.locator('#public-job-sources-grid a[href="https://upsc.gov.in/"]').isVisible());
   await page.screenshot({path:path.join(out,'official-links-'+width+'.png'),fullPage:true});
   for(const p of ['latest-jobs/','current-affairs/','exam-preparation/','offline.html']){
    const r=await page.goto(base+'/'+p,{waitUntil:'domcontentloaded'});assert(r.ok(),p);
    const m=await page.evaluate(()=>({viewport:innerWidth,scroll:document.documentElement.scrollWidth,h1:document.querySelectorAll('h1').length}));
    assert.equal(m.h1,1,p);assert(m.scroll<=m.viewport+2,p+' '+JSON.stringify(m));
   }
   assert.deepEqual(pageErrors,[]);
   console.log('PASS viewport '+width+'px: 3x2, 4 columns, inline plus, detail, tools, search, tracker validation, language, category pages');
  }catch(e){failures.push(width+': '+e.stack);await page.screenshot({path:path.join(out,'failure-'+width+'.png')}).catch(()=>{});}
  await context.close();
 }
 await browser.close();
 if(failures.length){console.error(failures.join('\n'));process.exitCode=1;}
})().catch(e=>{console.error(e);process.exitCode=1;});
