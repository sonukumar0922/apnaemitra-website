const test=require('node:test'),assert=require('node:assert/strict'),fs=require('node:fs'),vm=require('node:vm'),path=require('node:path');
const root=path.resolve(__dirname,'..'), ui=fs.readFileSync(path.join(root,'assets/aem-ui.js'),'utf8'), data=fs.readFileSync(path.join(root,'assets/aem-data.js'),'utf8');
const ctx=vm.createContext({URL,Date,console,window:{},document:{documentElement:{lang:'hi'}},String,Number,Math});
vm.runInContext(data.slice(data.indexOf('const clean ='),data.indexOf('let detailRoutes')),ctx);
vm.runInContext(ui.slice(ui.indexOf('function ageParts'),ui.indexOf('function calculateStudentAge')),ctx);
test('safe public URLs, PDF bucket and HTML escaping',()=>{
 for(const x of ['https://ssc.gov.in','https://www.ibps.in','https://emitra.rajasthan.gov.in']) assert(ctx.window.officialUrl(x));
 for(const x of ['javascript:alert(1)','http://ssc.gov.in','https://ssc.gov.in.evil.com','https://user:pass@ssc.gov.in','https://ssc.gov.in:8080']) assert.equal(ctx.window.officialUrl(x),'');
 const bucket='https://nldekfmoswqecdvydoee.supabase.co/storage/v1/object/public/';
 assert(ctx.window.publicPdf(bucket+'portal-pdfs/currentAffairs/sample.pdf'));
 for(const x of ['portal-files/a.pdf','portal-pdfs/sample.pdf?token=private']) assert.equal(ctx.window.publicPdf(bucket+x),'');
 assert.equal(ctx.window.escapeHtml('<img onerror="bad">'),'&lt;img onerror=&quot;bad&quot;&gt;');
});
test('calendar age and invalid dates',()=>{
 for(const [a,b,v] of [['2000-01-31','2023-02-28',[23,1,0]],['2000-02-29','2024-02-29',[24,0,0]],['2000-05-12','2026-12-16',[26,7,4]],['2023-01-01','2022-01-01',null],['','2023-01-01',null]])assert.deepEqual(JSON.parse(JSON.stringify(ctx.ageParts(a,b))),v);
});
test('verified quiz file preserves questions and source references',()=>{
 const q=JSON.parse(fs.readFileSync(path.join(root,'study-data/2026-12-12.json')));
 assert.equal(q.verified,true);assert(q.mcq.length>=5);
 for(const x of q.mcq){assert.equal(x.options.length,4);assert(Number.isInteger(x.answer)&&x.answer>=0&&x.answer<4);assert(q.facts[x.fact].text)}
});
test('all static translation keys exist, no demo fixtures in public homepage',()=>{
 const h=fs.readFileSync(path.join(root,'index.html'),'utf8');
 for(const m of h.matchAll(/data-translate="([a-zA-Z0-9_]+)"/g))assert(new RegExp('\\b'+m[1]+':').test(ui),m[1]);
 assert(!h.includes('window.AEM_DEMO='));assert(!ui.includes('alert('));assert(data.includes("eq('status', 'published')"));
 const ids=Array.from(h.matchAll(/\sid="([^"]+)"/g),m=>m[1]);assert.equal(new Set(ids).size,ids.length);
});
