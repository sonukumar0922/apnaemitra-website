const { chromium } = require('playwright');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const { execFileSync } = require('node:child_process');
const growthFixture=execFileSync('python3',['-c',`
import sys
sys.path.insert(0, 'scripts')
from generate_seo import render_individual_page
print(render_individual_page({'title':'Fixture study PDF','category':'books','file_url':'https://nldekfmoswqecdvydoee.supabase.co/storage/v1/object/public/portal-pdfs/books/fixture.pdf'}, 'fixture-growth-12345678'))
`],{encoding:'utf8'});


// Synthetic fixtures only. All external requests are intercepted; no live DB reads/writes.
const fixtures = {
  portal_content: [
    { id:'fixture-1', title:'Fixture RSSB Recruitment', category:'jobs', organization:'RSSB', official_url:'https://rssb.rajasthan.gov.in/', last_date:'2026-12-16', description:'Practice fixture, not a live job' },
    { id:'fixture-expired', title:'Fixture Expired Recruitment', category:'jobs', organization:'SSC', last_date:'2026-12-15', official_url:'https://ssc.gov.in/' },
    { id:'fixture-unknown', title:'Fixture Unknown Deadline', category:'jobs', organization:'UPSC', official_url:'https://upsc.gov.in/' },
    { id:'fixture-future', title:'Fixture Future Recruitment', category:'jobs', organization:'SBI', last_date:'2026-12-20', official_url:'https://sbi.bank.in/' },
    { id:'fixture-invalid', title:'Fixture Invalid Deadline', category:'jobs', organization:'SSC', last_date:'2026-02-30', official_url:'https://ssc.gov.in/' },
    { id:'fixture-2', title:'Fixture IBPS Admit Card', category:'admitCards', organization:'IBPS', official_url:'https://www.ibps.in/' },
    { id:'fixture-3', title:'Fixture SSC Exam Result', category:'results', organization:'SSC', official_url:'https://ssc.gov.in/' },
    { id:'fixture-4', title:'Fixture Current Affairs', category:'currentAffairs', description:'Practice fixture, not real news' },
    { id:'fixture-5', title:'Fixture Study PDF', category:'books', file_url:'https://nldekfmoswqecdvydoee.supabase.co/storage/v1/object/public/portal-pdfs/fixture.pdf' },
    { id:'fixture-6', title:'Fixture Current Affairs 2', category:'currentAffairs' },
    { id:'fixture-7', title:'Fixture Current Affairs 3', category:'currentAffairs' },
    { id:'fixture-8', title:'Fixture Study PDF 2', category:'books' },
    { id:'fixture-9', title:'Fixture Study PDF 3', category:'books' },
    { id:'fixture-form', title:'Fixture Application Form', category:'emitraForms' },
  ],
  job_sources: [
    { category:'UPSC', organization:'Union Public Service Commission (UPSC)', official_url:'https://upsc.gov.in/', notice_board_urls:[], source_type:'Official' },
    { category:'Banking', organization:'Institute of Banking Personnel Selection (IBPS)', official_url:'https://www.ibps.in/', notice_board_urls:['https://www.ibps.in/'], source_type:'Official Recruitment Body' },
    { category:'Banking', organization:'State Bank of India (SBI Careers)', official_url:'https://sbi.bank.in/', notice_board_urls:['https://sbi.bank.in/web/careers/current-openings'], source_type:'Official Bank Career Portal' },
    { category:'SSC', organization:'Staff Selection Commission (SSC)', official_url:'https://ssc.gov.in/', notice_board_urls:[], source_type:'Official' },
    { category:'Invalid', organization:'Fixture Unsafe Portal', official_url:'https://fake.example/', notice_board_urls:[], source_type:'Untrusted' }
  ],
  public_resources: [
    { resource_type:'study_portal', category:'NCERT', title:'Fixture NCERT Books', official_url:'https://ncert.nic.in/', description:'Practice fixture' },
    { resource_type:'study_portal', category:'Current Affairs', title:'Fixture PIB India', official_url:'https://pib.gov.in/', description:'Practice fixture' },
    { resource_type:'study_portal', category:'Digital Library', title:'Fixture NDLI', official_url:'https://ndl.iitkgp.ac.in/', description:'Practice fixture' },
    { resource_type:'govt_service', category:'Identity', title:'Fixture DigiLocker', official_url:'https://digilocker.gov.in/', description:'Practice fixture' },
  ]
};
const stub = `export function createClient(){const data=${JSON.stringify(fixtures)};return {from(name){const q={select(){return q},eq(){return q},order(){return q},limit(){return q},then(resolve){return Promise.resolve({data:data[name]||[],error:null}).then(resolve)}};return q},rpc(){return Promise.resolve({data:[],error:null})}}}`;
const base = process.env.TEST_ORIGIN || 'http://127.0.0.1:8000';
const out = 'mobile-test-artifacts';
fs.mkdirSync(out,{recursive:true});
(async()=>{
 const browser=await chromium.launch({headless:true,...(process.env.CHROMIUM_PATH?{executablePath:process.env.CHROMIUM_PATH}:{})});
 const failures=[];
 for(const width of [320,360,390,768,1366]){
  const mobile=width<1024,context=await browser.newContext({viewport:{width,height:844},isMobile:mobile,hasTouch:mobile,serviceWorkers:'block',acceptDownloads:true});
  const page=await context.newPage(),errors=[];
  page.on('pageerror',e=>errors.push(e.message));
  await page.clock.setFixedTime(new Date('2026-12-16T12:00:00Z'));
  await context.route('**/*',route=>{
   const url=route.request().url();
   if(url===base+'/updates/fixture-growth-12345678.html')return route.fulfill({status:200,contentType:'text/html; charset=utf-8',body:growthFixture});
   if(url.startsWith(base+'/'))return route.continue();
   if(url.startsWith('https://esm.sh/@supabase/supabase-js@2'))return route.fulfill({status:200,contentType:'application/javascript',headers:{'access-control-allow-origin':'*'},body:stub});
   return route.abort();
  });
  try{
   await page.goto(base+'/',{waitUntil:'domcontentloaded'});
   await page.locator('#jobs-container [data-update-key]').first().waitFor();
   const fits=async()=>assert(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth+2),'horizontal overflow');
   await fits();assert.equal(await page.locator('h1').count(),1);
   assert.equal(await page.locator('.quick-card').count(),6);
   const visible=async()=>page.locator('.update-column:visible').evaluateAll(nodes=>nodes.map(n=>n.id));
   assert.deepEqual(await visible(),mobile?['col-jobs']:['col-jobs','col-admitCards','col-results','col-study']);
   if(mobile){
    for(const id of ['col-admitCards','col-results','col-study','col-jobs']){
     const tab=page.locator('[data-target="'+id+'"]');await tab.click();
     assert.equal(await tab.getAttribute('aria-pressed'),'true');assert.deepEqual(await visible(),[id]);await fits();
    }
    await page.locator('#mobile-menu-btn').click();assert.equal(await page.locator('#mobile-menu-btn').getAttribute('aria-expanded'),'true');
    await page.keyboard.press('Escape');assert.equal(await page.locator('#mobile-menu-btn').getAttribute('aria-expanded'),'false');
   }else assert(!(await page.locator('#mobile-update-tabs').isVisible()));
   const checkGrid=async(id)=>{const box=await page.locator(id).boundingBox();assert(box&&box.x>=-2&&box.x+box.width<=width+2,id+' overflow')};
   for(const id of ['#global-search-input','#quick-services','#live-updates-wrapper']) await checkGrid(id);
   await page.locator('[data-quick="jobs"]').click();assert((await page.locator('#quick-panel').innerText()).includes('Fixture RSSB'));
   await page.locator('[data-quick="admitCards"]').click();assert((await page.locator('#quick-panel').innerText()).includes('Fixture IBPS'));
   await page.locator('[data-quick="admitCards"]').click();assert(!(await page.locator('#quick-panel').isVisible()));
   const states=await page.locator('#jobs-container [data-job-state]').evaluateAll(n=>n.map(x=>x.dataset.jobState));
   assert.deepEqual(states,['dated','dated','unknown','unknown','expired']);
   const expired=page.locator('#jobs-container [data-update-key]').filter({hasText:'Fixture Expired Recruitment'});
   await expired.click();assert.equal(await page.locator('#update-expanded [data-job-state]').getAttribute('data-job-state'),'expired');
   await page.locator('[data-close-update]').click();
   const update=page.locator('#jobs-container [data-update-key]').first();
   await update.click();assert.equal(await update.getAttribute('aria-expanded'),'true');assert((await page.locator('#update-expanded').innerText()).includes('Fixture RSSB'));
   assert.equal(await page.locator('#update-expanded a').first().getAttribute('href'),'https://rssb.rajasthan.gov.in/');
   await page.locator('[data-close-update]').click();assert(!(await page.locator('#update-expanded').isVisible()));
   const search=page.locator('#global-search-input');
   await search.fill('IBPS');assert(await page.locator('#live-search-dropdown').isVisible());assert((await page.locator('#search-status').innerText()).includes('परिणाम'));
   await search.press('Enter');assert(await page.locator('#col-admitCards').isVisible());assert((await page.locator('#update-expanded').innerText()).includes('Fixture IBPS'));
   await search.fill('Fixture Current Affairs');await search.press('Enter');assert(await page.locator('#col-study').isVisible());
   await search.fill('DigiLocker');await search.press('Enter');assert(await page.locator('#govt-services-portals-grid a[href="https://digilocker.gov.in/"]').isVisible());
   await search.fill('NCERT');await search.press('Enter');assert(await page.locator('#books-public-grid a[href="https://ncert.nic.in/"]').isVisible());
   await search.fill('Fixture Application Form');await search.press('Enter');assert(await page.locator('#emitra-forms-section').isVisible());
   await search.fill('zzzz-no-match');assert((await page.locator('#search-status').innerText()).includes('कोई परिणाम नहीं मिला'));
   await page.locator('#clear-search-btn').click();assert.equal(await search.inputValue(),'');
   await page.locator('#btn-en').click();assert.equal(await page.locator('html').getAttribute('lang'),'en');assert.equal(await page.locator('#jobs-container [data-job-state=expired]').innerText(),'Deadline passed');await page.reload();
   assert.equal(await page.locator('html').getAttribute('lang'),'en');await page.locator('#jobs-container [data-update-key]').first().waitFor();
   await page.locator('#btn-hi').click();assert.equal(await page.locator('html').getAttribute('lang'),'hi');
   await page.locator('[data-tool=age]').click();await page.locator('#tool-dob').fill('2000-01-31');await page.locator('#tool-target-date').fill('2023-02-28');
   await page.locator('button[onclick="calculateStudentAge()"]').click();assert((await page.locator('#tool-age-output').innerText()).includes('23 वर्ष, 1 माह, 0 दिन'));
   await page.locator('#tool-target-date').fill('1999-01-01');await page.locator('button[onclick="calculateStudentAge()"]').click();assert(await page.locator('#tool-age-error').isVisible());
   await page.locator('[data-tool=photo]').click();assert(!(await page.locator('#age-tool-panel').isVisible()));
   // Generated random-looking pixel fixture, no real personal photo.
   const b64=await page.evaluate(()=>{const c=document.createElement('canvas');c.width=500;c.height=575;const x=c.getContext('2d'),im=x.createImageData(500,575);let seed=12345;for(let i=0;i<im.data.length;i+=4){for(let j=0;j<3;j++){seed=(1664525*seed+1013904223)>>>0;im.data[i+j]=seed>>>24;}im.data[i+3]=255;}x.putImageData(im,0,0);return c.toDataURL('image/png').split(',')[1]});
   await page.locator('#tool-img-input').setInputFiles({name:'fixture.png',mimeType:'image/png',buffer:Buffer.from(b64,'base64')});
   await page.locator('#tool-img-kb').selectOption('20-50');await page.locator('button[onclick="resizeStudentPhoto()"]').click();
   await page.locator('#photo-preview-box').waitFor();const kb=parseFloat(await page.locator('#photo-final-kb').innerText());assert(kb>=20&&kb<=50);
   const downloadPromise=page.waitForEvent('download');await page.locator('#photo-download-link').click();const download=await downloadPromise;
   const f=await download.path();assert(fs.statSync(f).size>=20*1024&&fs.statSync(f).size<=50*1024);
   await page.locator('[data-tool=photo]').click();
   await page.locator('#practice-quiz summary').click();await page.locator('.quiz-question').first().waitFor();assert.equal(await page.locator('.quiz-question').count(),5);
   const questions=JSON.parse(fs.readFileSync('study-data/2026-12-12.json','utf8'));
   for(const [i,q] of questions.mcq.slice(0,5).entries())await page.locator('input[name="quiz'+i+'"][value="'+q.answer+'"]').check();
   await page.locator('#practice-quiz button[type=submit]').click();assert((await page.locator('#practice-quiz-result').innerText()).includes('5 / 5'));
   const old=await page.locator('.quiz-question legend').first().innerText();await page.locator('[onclick="buildDynamicQuiz()"]').click();assert.notEqual(await page.locator('.quiz-question legend').first().innerText(),old);
   await page.locator('#practice-quiz summary').click();
   await page.locator('#status-tracker summary').click();await page.locator('#track-status-btn').click();assert((await page.locator('#track-status-result').innerText()).includes('10 अंकों'));
   await page.goto(base+'/#status-tracker');assert(await page.locator('#track-phone-input').isVisible());
   await page.goto(base+'/');await page.locator('#jobs-container [data-update-key]').first().waitFor();
   await page.locator('#official-portals').evaluate(n=>n.closest('details').open=true);
   assert.equal(await page.locator('#public-job-sources-grid a[href="https://fake.example/"]').count(),0);
   assert(await page.locator('#public-job-sources-grid a[href="https://upsc.gov.in/"]').isVisible());
   await fits();await page.screenshot({path:path.join(out,'homepage-'+width+'.png'),fullPage:true});
   for(const p of ['latest-jobs/','rajasthan-jobs/','admit-card/','results/','current-affairs/','study-material/','services/','exam-preparation/','offline.html']){
    const r=await page.goto(base+'/'+p);assert(r.ok(),p);await fits();assert.equal(await page.locator('h1').count(),1,p);
    if(p==='study-material/'){
     await page.locator('#aem-study-controls').waitFor();
     const rows=page.locator('#aem-study-grid li:visible'), count=await rows.count();
     assert(count>0,'study material should retain published resources');
     await page.locator('#aem-study-collection').selectOption('ssc');
     const ssc=await rows.count();assert(ssc>0&&ssc<count,'SSC filter should narrow results');
     await page.locator('#aem-study-subject').selectOption('english');
     assert(await rows.count()>0,'SSC English resources should be discoverable');
     await page.locator('#aem-study-search').fill('grammar');
     assert(await rows.count()>0,'published grammar resource should remain discoverable');
     assert((await rows.allTextContents()).every(x=>/grammar|व्याकरण/i.test(x)),'Grammar search should not match unrelated vocabulary');
     await page.locator('#aem-study-search').fill('zzz-no-match-123');
     assert(await page.locator('#aem-study-empty').isVisible(),'no-results message');
     await page.locator('.aem-study-reset').click();
     await page.waitForFunction(n=>document.querySelectorAll('#aem-study-grid li:not([hidden])').length===n,count);
     await page.goto(base+'/study-material/?collection=rajasthan#materials');
     await page.locator('#aem-study-controls').waitFor();
     const raj=await rows.count();assert(raj>0&&raj<count,'Rajasthan deep link should filter resources');
     assert.equal(await page.locator('#aem-study-collection').inputValue(),'rajasthan');
     await fits();await page.screenshot({path:path.join(out,'study-material-'+width+'.png'),fullPage:true});
    }
   }
   // Test the generator's real share/follow panel at every viewport, without contacting a channel.
   await page.addInitScript(()=>{
    Object.defineProperty(navigator,'clipboard',{configurable:true,value:{writeText:async(value)=>{
     if(window.__rejectFixtureCopy) throw Error('Clipboard unavailable');
     window.__fixtureCopied=value;
    }}});
   });
   await page.goto(base+'/updates/fixture-growth-12345678.html');
   const growth=page.locator('[data-aem-growth]');
   await growth.waitFor();await fits();
   assert.equal(await growth.locator('a[href="https://whatsapp.com/channel/0029VbE1dcBJpe8bPO9ObN3C"]').count(),1);
   assert.equal(await growth.locator('a[href="https://t.me/apnaemitra_in"]').count(),1);
   const share=new URL(await growth.locator('a[href^="https://wa.me/?text="]').getAttribute('href'));
   const canonical='https://apnaemitra.in/updates/fixture-growth-12345678.html';
   assert(share.searchParams.get('text').endsWith(canonical));
   const copy=growth.locator('[data-aem-copy]');
   await copy.click();
   assert.equal(await page.evaluate(()=>window.__fixtureCopied),canonical);
   assert((await growth.locator('[data-aem-copy-status]').innerText()).includes('कॉपी हो गया'));
   await page.evaluate(()=>window.__rejectFixtureCopy=true);
   await copy.click();
   const fallback=growth.locator('[data-aem-copy-link]');
   assert(await fallback.isVisible());assert.equal(await fallback.inputValue(),canonical);
   assert(await fallback.evaluate(el=>el.selectionStart===0&&el.selectionEnd===el.value.length));
   await fits();
   await growth.screenshot({path:path.join(out,'growth-panel-'+width+'.png')});
   assert.deepEqual(errors,[]);console.log('PASS viewport '+width+'px: tabs, search, detail, language, age, real JPEG bytes, quiz, tracker, category pages and growth share/copy panel');
  }catch(e){failures.push(width+': '+e.stack);await page.screenshot({path:path.join(out,'failure-'+width+'.png')}).catch(()=>{});}
  await context.close();
 }
 await browser.close();if(failures.length){console.error(failures.join('\n'));process.exitCode=1;}
})().catch(e=>{console.error(e);process.exitCode=1;});
