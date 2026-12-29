import test from 'node:test';
import assert from 'node:assert/strict';
import {assistanceFields,whatsappLink,nextRequestStatus,UUID} from '../assets/assistance-core.mjs';
const fixture={name:'Test Student',mobile:'6999999999',service:'Aadhaar guidance'};
test('assistance manager submits only three validated fields',()=>{
 assert.deepEqual(assistanceFields({...fixture,status:'Completed',document_url:'fixture'}),{student_name:'Test Student',mobile_number:'6999999999',form_name:'Aadhaar guidance'});
 assert.equal(assistanceFields({...fixture,name:'परीक्षा छात्र'}).student_name,'परीक्षा छात्र');
 for(const bad of [{name:'<img onerror>'},{mobile:'1234567890'},{name:'123456789012'},{service:'aadhar 123456789012'},{service:''}])assert.throws(()=>assistanceFields({...fixture,...bad}));
});
test('WhatsApp link accepts only valid Indian numbers and encodes message',()=>{
 assert.equal(whatsappLink('javascript:alert(1)','test'),'');
 const u=new URL(whatsappLink('6999999999','Test & # data'));
 assert.equal(u.origin,'https://wa.me');assert.equal(u.pathname,'/916999999999');assert.equal(u.searchParams.get('text'),'Test & # data');
});
test('updates accept only supported status options and UUIDs',()=>{
 assert(nextRequestStatus('Pending'));assert(nextRequestStatus('In Progress'));assert(nextRequestStatus('Completed'));assert(!nextRequestStatus('Injected'));
 assert(UUID.test('00000000-0000-4000-8000-000000000001'));assert(!UUID.test('12345'));
});
