import {test} from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import vm from 'node:vm';
import * as helpers from '../assets/admin-review.mjs';
const html=readFileSync(new URL('../admin.html',import.meta.url),'utf8');
const source=html.match(/<script type="module">([\s\S]*?)<\/script>/)[1].replace(/^\s*import .*;\s*$/gm,'');
function fixture(){
 const els=new Map(), writes=[],uploads=[],removals=[];
 const get=id=>{if(!els.has(id))els.set(id,{value:'',files:[],checked:false,disabled:false,textContent:'',classList:{toggle(){}},handlers:{},addEventListener(k,fn){this.handlers[k]=fn},reset(){},querySelectorAll(){return []},scrollIntoView(){}});return els.get(id)};
 const defer=()=>{let resolve;let promise=new Promise(r=>resolve=r);return{promise,resolve}};
 const upload=defer();
 let authCallback;
 const supabase={auth:{onAuthStateChange(fn){authCallback=fn},signOut:async()=>authCallback('SIGNED_OUT',null)},from(table){const q={select(){return q},order(){return q},limit(){return Promise.resolve({data:[],error:null})},insert(rows){writes.push(...rows);return Promise.resolve({error:null})},update(row){writes.push(row);return q},eq(){return Promise.resolve({error:null})}};return q},storage:{from(bucket){return{upload(path,file){uploads.push({bucket,path,file});return upload.promise},getPublicUrl(path){return{data:{publicUrl:'https://example.invalid/'+path}}},remove(paths){removals.push(...paths);return Promise.resolve({error:null})}}}}};
 const context=vm.createContext({document:{getElementById:get},createClient:()=>supabase,createAssistanceManager:()=>({load(){},clear(){}}),setTimeout:fn=>fn(),...helpers,confirm:()=>true});
 vm.runInContext(source,context);
 const admin=vm.runInContext('ADMIN_UID',context);
 authCallback('SIGNED_IN',{user:{id:admin,email:'fixture@example.invalid'}});
 const fill=(category='books',status='draft',url='')=>{get('content-category').value=category;get('content-status').value=status;get('content-title').value='Synthetic fixture';get('content-url').value=url;get('content-lastdate').value='';get('review-confirm').checked=true;get('content-file').files=[]};
 const save=()=>get('content-form').handlers.submit({preventDefault(){}});
 const quick=async row=>{
   // Drain initial stub reads before setting an explicit local fixture.
   await new Promise(resolve=>setImmediate(resolve));
   context.fixtureRows=[row]; vm.runInContext('cachedRows = fixtureRows',context);
   return get('admin-content-list').handlers.click({target:{dataset:{quickPub:row.id}}});
 };
 return{get,writes,uploads,removals,upload,fill,save,quick};
}
test('draft save and rejected publish are exercised against stub, not production',async()=>{
 const f=fixture();f.fill('jobs','draft');await f.save();assert.equal(f.writes.length,1);assert.equal(f.writes[0].status,'draft');
 f.fill('jobs','published');await f.save();assert.equal(f.writes.length,1);
 f.fill('books','draft');f.get('content-file').files=[{name:'x.svg',type:'image/svg+xml',size:100}];await f.save();assert.equal(f.uploads.length,0);
});
test('in-flight PDF save rejects duplicate submission and preserves reviewed category',async()=>{
 const f=fixture();f.fill('books','published');f.get('content-file').files=[{name:'test.pdf',type:'application/pdf',size:100}];
 const first=f.save();f.get('content-category').value='jobs';f.get('content-title').value='Changed while uploading';
 const second=f.save();f.upload.resolve({error:null});await Promise.all([first,second]);
 assert.equal(f.uploads.length,1);assert.equal(f.writes.length,1);assert.equal(f.writes[0].category,'books');assert.equal(f.writes[0].title,'Synthetic fixture');
});

test('duplicate submission while a valid PDF is uploading creates a single row',async()=>{
 const f=fixture();f.fill();f.get('content-file').files=[{name:'test.pdf',type:'application/pdf',size:100}];
 const first=f.save(),second=f.save();f.upload.resolve({error:null});await Promise.all([first,second]);
 assert.equal(f.uploads.length,1);assert.equal(f.writes.length,1);
});

test('custom SEO metadata saves and validates without affecting public PDF checks',async()=>{
 const f=fixture(); await new Promise(resolve=>setImmediate(resolve));
 f.fill('books','draft');
 f.get('seo-title').value='राजस्थान इतिहास PDF';
 f.get('seo-description').value='परीक्षा के लिए इतिहास';
 f.get('seo-slug').value='rajasthan-history';
 f.get('seo-tags').value='CET, REET';
 await f.save();
 assert.equal(f.writes[0].seo_title,'राजस्थान इतिहास PDF');
 assert.equal(f.writes[0].meta_description,'परीक्षा के लिए इतिहास');
 assert.equal(f.writes[0].seo_slug,'rajasthan-history');
 assert.equal(f.writes[0].seo_tags,'CET, REET');
 f.get('seo-slug').value='../private';await f.save();assert.equal(f.writes.length,1);
});

test('regular publish blocks expired jobs before writes and allows drafts and open jobs',async()=>{
 const f=fixture(), url='https://ssc.gov.in/notice';
 f.fill('jobs','published',url); f.get('content-lastdate').value='2000-01-01'; await f.save();
 assert.equal(f.writes.length,0); assert.equal(f.uploads.length,0);
 f.fill('jobs','draft',url); f.get('content-lastdate').value='2000-01-01'; await f.save();
 assert.equal(f.writes.length,1); assert.equal(f.writes[0].last_date,'2000-01-01');
 f.fill('jobs','published',url); f.get('content-lastdate').value='2099-12-31'; await f.save();
 assert.equal(f.writes.length,2); assert.equal(f.writes[1].last_date,'2099-12-31');
});
test('quick publish shares the expiry guard and preserves rolling and historical notices',async()=>{
 const f=fixture();
 const base={id:'fixture-id',status:'draft',title:'Fixture',category:'jobs',official_url:'https://ssc.gov.in/notice'};
 await f.quick({...base,last_date:'2000-01-01'}); assert.equal(f.writes.length,0);
 await f.quick({...base,last_date:'2026-02-30'}); assert.equal(f.writes.length,0);
 await f.quick({...base,last_date:''}); assert.equal(f.writes.length,1); assert.equal(f.writes[0].status,'published');
 await f.quick({...base,category:'results',last_date:'2000-01-01'}); assert.equal(f.writes.length,2);
});
