import { test } from 'node:test';
import assert from 'node:assert/strict';
import {officialLink,publicFile,safeHttps,reviewIssues,reviewRows,reviewCounts} from '../assets/admin-review.mjs';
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
