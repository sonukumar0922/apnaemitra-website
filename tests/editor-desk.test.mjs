import test from 'node:test';
import assert from 'node:assert/strict';
import {safeOfficial,pibRelease,isoDate,makeStudyDay,reviewReport,socialDraft,campaignLinks,socialCampaignDraft} from '../assets/editor-desk.mjs';
const fact={checked:true,url:'https://www.pib.gov.in/PressReleasePage.aspx?PRID=123',published:'2026-12-13',checkedDate:'2026-12-14',sourceTitle:'TEST ONLY',category:'Test',fact:'Synthetic test answer is 30',answer:'30',question:'Test question?',distractors:['20','40','50']};
test('reject unsafe sources, malformed dates and fake PIB host',()=>{
  for(const x of ['javascript:alert(1)','https://pib.gov.in.evil.example/a','https://evil.example/?pib.gov.in','https://user@pib.gov.in/a'])assert.equal(safeOfficial(x),false);
  assert(pibRelease(fact.url));assert(!pibRelease('https://pib.gov.in/PressReleasePage.aspx?PRID=1&PRID=2'));
  assert(!isoDate('2026-02-30'));
});
test('verified editor entry yields compatible schema, no publishing',()=>{
  const d=makeStudyDay('2026-12-14',[fact],'2026-12-14');assert.equal(d.status,'source_checked_preview');assert.equal(d.mcq[0].options[d.mcq[0].answer],'30');
  for(const v of [{...fact,checked:false},{...fact,answer:'99'},{...fact,distractors:['30','40','50']},{...fact,checkedDate:'2026-12-15'}])assert.throws(()=>makeStudyDay('2026-12-14',[v],'2026-12-14'));
  assert.throws(()=>makeStudyDay('2026-12-14',[fact,fact],'2026-12-14'));
});
test('review import never approves candidates and excludes external links',()=>{
  const r={mode:'read_only_editor_review',published:false,sources:[],candidates:[{title:'TEST ONLY',category:'jobs',status:'needs_editor_review',source_url:'https://ssc.gov.in/notice'}]};assert.equal(reviewReport(r).rows.length,1);
  r.candidates.push({...r.candidates[0],source_url:'https://evil.example/'});assert.equal(reviewReport(r).rows.length,1);assert.throws(()=>reviewReport({...r,published:true}));
});
test('social output only uses actual-site link format; no side effect',()=>{
  const v={category:'jobs',title:'TEST ONLY',summary:'Synthetic content',link:'https://apnaemitra.in/latest-jobs/'};
  const s=socialDraft(v);assert.equal(Object.keys(s).length,5);assert(s.whatsapp.includes(v.link));
  assert.throws(()=>socialDraft({...v,link:'https://apnaemitra.in.evil.example/'}));
});

test('campaign links attribute each platform without changing canonical path',()=>{
 const path='https://apnaemitra.in/current-affairs/';
 const links=campaignLinks(path,'study-pack');assert.equal(Object.keys(links).length,5);
 for(const [platform,value] of Object.entries(links)){const u=new URL(value);assert.equal(u.origin+u.pathname,path);assert.equal(u.searchParams.get('utm_source'),platform);assert.equal(u.searchParams.get('utm_medium'),'social');assert.equal(u.searchParams.get('utm_campaign'),'study-pack');assert.equal([...u.searchParams].length,3);}
 assert.deepEqual(Object.values(campaignLinks(path)),Array(5).fill(path));
});
test('campaign links reject private pages, preexisting queries, lookalike hosts and arbitrary tracking values',()=>{
 for(const link of ['https://apnaemitra.in/admin.html','https://apnaemitra.in/editor.html','https://apnaemitra.in/latest-jobs/?x=1','https://apnaemitra.in/latest-jobs/#a','https://apnaemitra.in.evil.example/latest-jobs/','https://apnaemitra.in/latest-jobs/\n','https://apnaemitra.in@evil.example/latest-jobs/','https://apnaemitra.in/updates/../latest-jobs/'])assert.throws(()=>campaignLinks(link,'daily-updates'));
 assert.throws(()=>campaignLinks('https://apnaemitra.in/latest-jobs/','someone@example.com'));
});
test('platform drafts preserve summary and separate Instagram profile link',()=>{
 const link='https://apnaemitra.in/latest-jobs/';
 const v={category:'jobs',title:'TEST ONLY',summary:'Synthetic content '+link,link,campaign:'daily-updates'};
 const {drafts,links}=socialCampaignDraft(v);
 for(const platform of ['whatsapp','telegram','facebook','youtube']){assert(drafts[platform].includes(links[platform]));assert(drafts[platform].includes(v.summary));}
 assert(drafts.instagram.includes('प्रोफाइल'));assert(!drafts.instagram.includes('utm_source'));assert(links.instagram.includes('utm_source=instagram'));
 assert.throws(()=>socialCampaignDraft({...v,category:'unknown'}));
});
