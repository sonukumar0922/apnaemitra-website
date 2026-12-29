import { test } from 'node:test';
import assert from 'node:assert/strict';
import {officialLink,publicFile,safeHttps,reviewIssues,publicationIssues,publicUploadIssues,reviewRows,reviewCounts,todayIST,validISODate,jobDeadlineState} from '../assets/admin-review.mjs';
test('official and public links reject credentials, wrong ports, spoofing and private storage',()=>{
 for (const v of ['javascript:alert(1)','https://rssb.rajasthan.gov.in.evil.test/x','https://foo@rssb.rajasthan.gov.in/x','https://rssb.rajasthan.gov.in:80/x','https://rssb.rajasthan.gov.in/ x']) assert.equal(officialLink(v),'');
 assert.equal(safeHttps(' https://ssc.gov.in'),'');
 assert.equal(publicFile('https://nldekfmoswqecdvydoee.supabase.co/storage/v1/object/sign/portal-files/private.pdf'),'');
 assert.ok(publicFile('https://nldekfmoswqecdvydoee.supabase.co/storage/v1/object/public/portal-pdfs/a.pdf'));
 assert.ok(officialLink('https://ssc.gov.in/home/notice-board'));
});
test('publication gates; an official host alone does not prove editorial verification',()=>{
 assert.ok(reviewIssues({title:'Job',category:'jobs',official_url:''}).length);
 assert.equal(reviewIssues({title:'Job',category:'jobs',official_url:'https://ssc.gov.in/notice'}).length,0);
 assert.ok(reviewIssues({title:'CA',category:'currentAffairs'}).length);
 assert.equal(reviewIssues({title:'CA',category:'currentAffairs'},true).length,0);
});
test('draft search and totals preserve all records',()=>{
 const rows=[{title:'RSSB',status:'draft',category:'jobs'},{title:'IBPS',status:'published',category:'admitCards'},{title:'old',status:'archived',category:'jobs'}];
 assert.equal(reviewRows(rows,'jobs','draft','rssb').length,1);
 assert.deepEqual(reviewCounts(rows),{draft:1,published:1,archived:1,other:0});
 assert.equal(rows.length,3);
});

test('regular publish cannot bypass review gate while drafts remain editable',()=>{
 const job={title:'Job',category:'jobs',status:'published',official_url:'https://example.com/job'};
 assert.ok(publicationIssues(job,false,true).length);
 assert.ok(publicationIssues({...job,official_url:'https://ssc.gov.in/notice'},false,false).length);
 assert.deepEqual(publicationIssues({...job,official_url:'https://ssc.gov.in/notice'},false,true),[]);
 assert.deepEqual(publicationIssues({...job,status:'draft'},false,false),[]);
 assert.ok(publicationIssues({title:'CA',category:'currentAffairs',status:'published'},false,true).length);
});
test('public upload accepts only nonempty PDF or raster image within 10MB',()=>{
 for (const [name,type] of [['notice.pdf','application/pdf'],['photo.jpg','image/jpeg'],['notice.png','image/png'],['notice.webp','image/webp']]) assert.deepEqual(publicUploadIssues({name,type,size:100}),[]);
 for (const file of [{name:'active.svg',type:'image/svg+xml',size:100},{name:'notice.html',type:'application/pdf',size:100},{name:'notice.pdf',type:'application/pdf',size:0},{name:'notice.pdf',type:'application/pdf',size:10*1024*1024+1}]) assert.ok(publicUploadIssues(file).length);
});

test('deadlines use Indian midnight and valid calendar dates',()=>{
 const before=new Date('2026-12-28T18:29:59Z'), after=new Date('2026-12-28T18:30:00Z');
 assert.equal(todayIST(before),'2026-12-28'); assert.equal(todayIST(after),'2026-12-29');
 assert.ok(validISODate('2028-02-29'));
 for (const value of ['2026-02-29','2026-02-30','2026-13-01','0000-01-01','2026-2-01']) assert.equal(validISODate(value),false);
 const row={category:'jobs',last_date:'2026-12-28'};
 assert.equal(jobDeadlineState(row,todayIST(before)),'open');
 assert.equal(jobDeadlineState(row,todayIST(after)),'expired');
 assert.equal(jobDeadlineState({category:'jobs',last_date:null},todayIST(after)),'missing');
 assert.equal(jobDeadlineState({category:'jobs',last_date:'2026-12-32'},todayIST(after)),'invalid');
});
test('deadline gate rejects expired or invalid jobs but retains no-deadline and historical notices',()=>{
 const notice={title:'Official notice',category:'jobs',status:'published',official_url:'https://ssc.gov.in/notice'};
 const today='2026-12-29';
 for(const last_date of ['2026-12-28','2026-02-30']) assert.ok(publicationIssues({...notice,last_date},false,true,today).length);
 for(const last_date of ['2026-12-29','2026-12-30','',null,undefined]) assert.deepEqual(publicationIssues({...notice,last_date},false,true,today),[]);
 assert.deepEqual(publicationIssues({...notice,status:'draft',last_date:'2026-12-28'},false,false,today),[]);
 for (const category of ['admitCards','results']) assert.deepEqual(publicationIssues({...notice,category,last_date:'2026-12-28'},false,true,today),[]);
});
