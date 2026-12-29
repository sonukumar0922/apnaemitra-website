const {chromium}=require('playwright');
const assert=require('node:assert/strict');
const fs=require('node:fs');
const base=process.env.TEST_ORIGIN||'http://127.0.0.1:8000';
const token='00000000-0000-4000-8000-000000000001';
const stub=`export function createClient(){
 let authCb;let rows=[{id:'00000000-0000-4000-8000-000000000010',student_name:'Fixture Completed',mobile_number:'6999999998',form_name:'Railway NTPC',status:'Completed',created_at:'2026-12-28T12:00:00Z',tracking_token:'${token}'}];
 window.fixtureWrites=[];
 const auth={onAuthStateChange(fn){authCb=fn;queueMicrotask(()=>fn('SIGNED_IN',{user:{id:'2f557264-45f3-40e3-a9ac-8d41ea08ad87',email:'fixture@example.invalid'}}))},signOut(){authCb('SIGNED_OUT',null);return Promise.resolve({error:null})}};
 return {auth,from(table){let mode='read',payload,id,old;
 const q={select(){return q},order(){return q},limit(){return q},range(){return Promise.resolve({data:rows,error:null})},eq(field,val){if(field==='id')id=val;if(field==='status')old=val;return q},is(){return q},insert(fields){mode='insert';payload=fields;return q},update(fields){mode='update';payload=fields;return q},
 async single(){window.fixtureWrites.push({table,mode,payload});if(mode==='insert'){let row={...payload,id:'00000000-0000-4000-8000-000000000011',tracking_token:'${token}',created_at:'2026-12-29T12:00:00Z',status:'Pending'};rows=[row,...rows];return{data:{id:row.id,tracking_token:row.tracking_token},error:null}}const row=rows.find(r=>r.id===id&&r.status===old);if(!row)return{error:true};row.status=payload.status;return{data:{id:row.id,status:row.status},error:null}},
 then(resolve){return Promise.resolve({data:[],error:null}).then(resolve)}};return q}}};`;
(async()=>{let browser=await chromium.launch({headless:true,executablePath:process.env.CHROMIUM_PATH||undefined});try{
 for(const width of (process.env.ASSISTANCE_TEST_WIDTHS || "320,360,390,768,1366").split(",").map(Number)){
  const ctx=await browser.newContext({viewport:{width,height:850},serviceWorkers:'block'});const p=await ctx.newPage(),errors=[];
  p.on('pageerror',e=>errors.push(e.message));
  await ctx.route('**/*',route=>{const u=route.request().url();
   if(u.startsWith(base+'/'))return route.continue();
   if(u.startsWith('https://esm.sh/@supabase/supabase-js@2'))return route.fulfill({contentType:'application/javascript',body:stub});
   return route.abort();
  });
  await p.goto(base+'/admin.html');await p.getByText('Fixture Completed').waitFor();
  await p.getByText('+ Add Request (WhatsApp / अन्य संपर्क)').click();
  await p.locator('#admin-request-name').fill('Fixture Student');await p.locator('#admin-request-mobile').fill('6999999999');await p.locator('#admin-request-service').fill('Aadhaar guidance');await p.locator('#admin-request-consent').check();
  await p.locator('#admin-request-add').click();await p.getByText('Fixture Student',{exact:true}).waitFor();
  let card=p.locator('.assistance-admin-card').filter({hasText:'Fixture Student'});
  assert.equal(await card.locator('select').inputValue(),'Pending');await card.locator('select').selectOption('In Progress');await card.getByRole('button',{name:'Save status'}).click();
  await p.locator('#assistance-admin-message').filter({hasText:'Status सेव हो गया'}).waitFor();
  await p.locator('#assistance-filter').selectOption('Completed');assert.equal(await p.locator('.assistance-admin-card').count(),1);
  await p.locator('#assistance-filter').selectOption('In Progress');assert.equal(await p.locator('.assistance-admin-card').count(),1);
  const writes=await p.evaluate(()=>window.fixtureWrites);assert.equal(writes.length,2);assert.deepEqual(writes[0].payload,{student_name:'Fixture Student',mobile_number:'6999999999',form_name:'Aadhaar guidance'});assert.deepEqual(writes[1].payload,{status:'In Progress'});
  assert(await p.evaluate(()=>document.documentElement.scrollWidth<=innerWidth+2));fs.mkdirSync('mobile-test-artifacts',{recursive:true});await p.locator('#assistance-admin-form').screenshot({path:'mobile-test-artifacts/assistance-admin-'+width+'.png'});
  await p.locator('#admin-logout').click();assert.equal(await p.locator('#admin-requests-list').textContent(),'');
  assert.deepEqual(errors,[]);await ctx.close();
  console.log('PASS assistance admin only '+width+'px (synthetic only)');
 }
}finally{await browser.close()}})().catch(e=>{console.error(e);process.exitCode=1});
