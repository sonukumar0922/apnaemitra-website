const { chromium }=require('playwright');
const assert=require('node:assert/strict');
const fs=require('node:fs');
const path=require('node:path');
(async()=>{
 const browser=await chromium.launch({headless:true,...(process.env.CHROMIUM_PATH?{executablePath:process.env.CHROMIUM_PATH}:{})});
 const base=process.env.TEST_ORIGIN||'http://127.0.0.1:8000';
 fs.mkdirSync('mobile-test-artifacts',{recursive:true});
 try{
  for(const width of [320,360,390,768,1366]){
    const context=await browser.newContext({viewport:{width,height:844},serviceWorkers:'block',acceptDownloads:true});
    const page=await context.newPage(),errors=[],external=[];
    await page.route('**/*',route=>{if(route.request().url().startsWith(base+'/'))return route.continue();external.push(route.request().url());return route.abort();});
    page.on('pageerror',err=>errors.push(err.message));
    await page.goto(base+'/editor.html');
    await page.locator('#calendar input').first().waitFor();
    assert(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth+2));
    const fixture={mode:'read_only_editor_review',published:false,sources:[{name:'Test Source',status:'no_matching_notices',count:0}],candidates:[{title:'Synthetic fixture',category:'jobs',status:'needs_editor_review',source_url:'https://ssc.gov.in/notice'}]};
    await page.locator('#report').setInputFiles({name:'review.json',mimeType:'application/json',buffer:Buffer.from(JSON.stringify(fixture))});
    await page.locator('#leads').getByText('Synthetic fixture',{exact:false}).waitFor();
    assert((await page.locator('#report-status').innerText()).includes('सत्यापित नहीं'));
    await page.locator('#edition').fill('2026-12-14');
    const values={category:'Test',fact:'Synthetic test answer is 30',answer:'30',question:'Test question?',wrong1:'20',wrong2:'40',wrong3:'50',url:'https://www.pib.gov.in/PressReleasePage.aspx?PRID=123',sourceTitle:'Synthetic test only',published:'2026-12-13',checkedDate:'2026-12-14'};
    for(const [name,value] of Object.entries(values))await page.locator('#fact-form [name="'+name+'"]').fill(value);
    await page.locator('#fact-form [name=checked]').check();
    await page.locator('#fact-form button[type=submit]').click();
    await page.locator('#facts li').waitFor();
    const pending=page.waitForEvent('download');
    await page.locator('#save-json').click();
    const download=await pending;
    const json=JSON.parse(fs.readFileSync(await download.path(),'utf8'));
    assert.equal(json.status,'source_checked_preview');assert.equal(json.mcq[0].options[json.mcq[0].answer],'30');
    await page.locator('#social-form [name=title]').fill('Synthetic post');
    await page.locator('#social-form [name=summary]').fill('Test summary only');
    await page.locator('#social-form [name=link]').fill('https://apnaemitra.in/latest-jobs/');
    await page.locator('#social-form input[type=checkbox]').check();
    await page.locator('#social-form button').click();
    assert.equal(await page.locator('#social-output pre').count(),5);
    assert(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth+2));
    assert.deepEqual(errors,[]);assert.deepEqual(external,[]);
    await page.screenshot({path:path.join('mobile-test-artifacts','editor-desk-'+width+'.png'),fullPage:true});
    console.log('PASS Editor Desk '+width+'px — JSON, MCQ and social draft; no network');
    await context.close();
  }
 }finally{await browser.close();}
})().catch(e=>{console.error(e);process.exitCode=1});
