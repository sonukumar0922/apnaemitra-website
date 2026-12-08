'use strict';
const $=id=>document.getElementById(id);
const config={url:'https://nldekfmoswqecdvydoee.supabase.co',key:'sb_publishable_daAJCobNvEO5i8QPfhFA1A_V0YP0yCY'};
const demo={content:[
{category:'jobs',title:'उदाहरण: SSC भर्ती सूचना',description:'यह वास्तविक भर्ती नहीं है। पात्रता और अंतिम तिथि आधिकारिक सूचना से जांचें।'},
{category:'admitCards',title:'उदाहरण: रेलवे एडमिट कार्ड',description:'केवल डिजाइन का उदाहरण।'},
{category:'results',title:'उदाहरण: परीक्षा परिणाम',description:'कोई वास्तविक परिणाम नहीं।'},
{category:'currentAffairs',title:'दैनिक करेंट अफेयर्स – उदाहरण',description:'महत्वपूर्ण समाचार और MCQ',period:'daily'},
{category:'currentAffairs',title:'साप्ताहिक रिवीजन – उदाहरण',description:'सप्ताह के प्रमुख तथ्य',period:'weekly'},
{category:'currentAffairs',title:'मासिक करेंट अफेयर्स – उदाहरण',description:'महीने का संक्षिप्त अध्ययन',period:'monthly'},
{category:'books',title:'गणित की किताब – उदाहरण',description:'सिलेबस के अनुसार अध्याय चुनें।'},
{category:'notes',title:'विषयवार नोट्स – उदाहरण',description:'पुनरावृत्ति के लिए सारांश।'},
{category:'tests',title:'मॉक टेस्ट – उदाहरण',description:'परीक्षा पैटर्न के अनुसार अभ्यास।'},
{category:'schemes',title:'छात्रवृत्ति मार्गदर्शन – उदाहरण',description:'पात्रता और आवेदन की जानकारी आधिकारिक पोर्टल से जांचें।'}],
sources:[{organization:'SSC',category:'भर्ती पोर्टल',source_type:'आधिकारिक लिंक',official_url:'https://ssc.gov.in/'},{organization:'UPSC',category:'भर्ती पोर्टल',source_type:'आधिकारिक लिंक',official_url:'https://upsc.gov.in/'}],resources:[{title:'NCERT',category:'Study Portal',resource_type:'study_portal',description:'आधिकारिक शैक्षिक सामग्री',official_url:'https://ncert.nic.in/'},{title:'DigiLocker',category:'दस्तावेज',resource_type:'govt_service',description:'आधिकारिक दस्तावेज सेवा',official_url:'https://www.digilocker.gov.in/'}]};
const emptyData={content:[],sources:[],resources:[]};
const preview=new URLSearchParams(location.search).get('demo')==='1'||location.protocol==='file:';
let data=preview?demo:emptyData, mode=preview?'demo':'pending', jobTab='jobs', studyTab='all';
const quick=[['▣','नई भर्तियां','jobs'],['▤','सही किताबें','study','books'],['◷','करेंट अफेयर्स','study','currentAffairs'],['▧','PDF नोट्स','study','notes'],['✓','टेस्ट सीरीज','study','tests'],['♡','फॉर्म सहायता','help']];
const exams=[['SSC','CGL, CHSL, GD, MTS','गणित, रीजनिंग, सामान्य ज्ञान और भाषा'],['Railway','NTPC, Group D, ALP','गणित, रीजनिंग और सामान्य विज्ञान'],['Rajasthan','CET, REET, RPSC, RSSB','राजस्थान सामान्य ज्ञान और परीक्षा-विशिष्ट विषय'],['Banking','IBPS, SBI, RBI','गणित, रीजनिंग, अंग्रेजी और बैंकिंग जागरूकता'],['Police & Defence','Police, Army, Agniveer','सामान्य ज्ञान, रीजनिंग और शारीरिक पात्रता'],['UPSC','Civil Services','सामान्य अध्ययन, CSAT और उत्तर लेखन']];
function el(tag,text,cls){const n=document.createElement(tag);if(text)n.textContent=text;if(cls)n.className=cls;return n}
function safeUrl(value){try{const u=new URL(value);return u.protocol==='https:'&&!u.username&&!u.password?u.href:null}catch{return null}}
function link(text,url){const href=safeUrl(url);if(!href)return null;const a=el('a',text);a.href=href;a.target='_blank';a.rel='noopener noreferrer';return a}
function category(r){return String(r.category||'')}
function period(r){if(r.period)return r.period;const t=String(r.title||'').toLowerCase();if(/weekly|साप्ताहिक/.test(t))return 'weekly';if(/monthly|मासिक/.test(t))return 'monthly';if(/daily|दैनिक/.test(t))return 'daily';return 'other'}
function matches(r){const q=$('search').value.trim().toLowerCase();return !q||[r.title,r.organization,r.description,r.category,r.source_type,r.qualification].some(x=>String(x||'').toLowerCase().includes(q))}
function cards(id,rows,type){const host=$(id);host.replaceChildren();const filtered=rows.filter(matches);if(!filtered.length){host.append(el('p',mode==='pending'?'सामग्री लोड हो रही है…':mode==='error'?'सार्वजनिक डेटा फिलहाल उपलब्ध नहीं है। ऊपर से पुनः प्रयास करें।':'इस श्रेणी में अभी सामग्री उपलब्ध नहीं है।','empty'));return}for(const r of filtered){const card=el('article',null,'item');card.append(el('span',mode==='demo'?'डेमो / उदाहरण':'प्रकाशित सार्वजनिक सामग्री','tag '+(mode==='demo'?'demo':'')),el('h3',r.title||r.organization||'संसाधन'),el('p',r.description||r.source_type||''));if(r.qualification)card.append(el('p','मार्गदर्शन: '+r.qualification));if(type==='jobs'&&r.organization)card.append(el('p',r.organization));const url=type==='jobs'||type==='portals'||['jobs','admitCards','results'].includes(category(r))?r.official_url:(r.official_url||r.file_url);const a=link(type==='jobs'?'स्रोत देखें — आधिकारिक सूचना की पुष्टि करें':'संसाधन खोलें →',url);if(a)card.append(a);else if(type==='jobs')card.append(el('p','सत्यापित लिंक उपलब्ध नहीं।'));host.append(card)}}
const jobTabs=[['jobs','नई भर्तियां'],['admitCards','एडमिट कार्ड'],['results','रिजल्ट']];
const studyTabs=[['all','सभी'],['books','किताबें'],['currentAffairs','करेंट अफेयर्स'],['daily','दैनिक'],['weekly','साप्ताहिक'],['monthly','मासिक'],['notes','नोट्स'],['tests','टेस्ट सीरीज'],['syllabus','सिलेबस'],['pyq','पिछले प्रश्नपत्र']];
function tabs(id,items,active,set){const host=$(id);host.replaceChildren();for(const [key,label] of items){const b=el('button',label);b.type='button';b.setAttribute('aria-pressed',String(key===active));b.addEventListener('click',()=>{set(key);render()});host.append(b)}}
function render(){const searching=!!$('search').value.trim();$('search-results').hidden=!searching;if(searching){const rows=[...data.content,...data.sources,...data.resources].filter(matches);$('search-status').textContent=rows.length+' मिलते-जुलते रिकॉर्ड (लोड की गई सामग्री में)';cards('search-list',rows,'search')}else $('search-status').textContent='';tabs('job-tabs',jobTabs,jobTab,v=>jobTab=v);tabs('study-tabs',studyTabs,studyTab,v=>studyTab=v);cards('job-list',data.content.filter(x=>category(x)===jobTab),'jobs');cards('portal-list',data.sources,'portals');const study=data.content.filter(x=>['books','currentAffairs','notes','tests','syllabus','pyq'].includes(category(x)));cards('study-list',studyTab==='all'?[...study,...data.resources.filter(x=>x.resource_type==='study_portal')]:['daily','weekly','monthly'].includes(studyTab)?study.filter(x=>category(x)==='currentAffairs'&&period(x)===studyTab):study.filter(x=>category(x)===studyTab),'study');cards('service-list',[...data.resources.filter(x=>x.resource_type==='govt_service'),...data.content.filter(x=>['services','documents','schemes'].includes(category(x)))],'service');$('deadline').textContent=mode==='demo'?'डेमो: अंतिम तिथि का कोई वास्तविक दावा नहीं।':'प्रमाणित अंतिम तिथि का संरचित डेटा उपलब्ध नहीं है। आधिकारिक सूचना देखें।'}
for(const [icon,label,target,tab] of quick){const a=el('a',null,'tile');a.href='#'+target;a.append(el('i',icon),el('span',label));a.addEventListener('click',()=>{if(tab){studyTab=tab;render()}});$('quick').append(a)}
for(const [name,sub,subjects] of exams){const b=el('button',null,'exam');b.type='button';b.setAttribute('aria-pressed','false');b.append(el('i','◎'),el('strong',name),el('small',sub));b.addEventListener('click',()=>{for(const e of $('exam-grid').children)e.setAttribute('aria-pressed','false');b.setAttribute('aria-pressed','true');const panel=$('exam-detail');panel.hidden=false;panel.replaceChildren(el('h3',name+' — तैयारी का मार्गदर्शन'),el('p','सामान्य विषय सुझाव: '+subjects+'। सटीक सिलेबस आधिकारिक सूचना से जांचें।'),el('p','पहले सिलेबस देखें, फिर विषयवार किताबें, नोट्स, पिछले प्रश्नपत्र और मॉक टेस्ट चुनें।'));const a=el('a','अध्ययन सामग्री देखें →');a.href='#study';panel.append(a)});$('exam-grid').append(b)}
$('search').addEventListener('input',()=>{if($('search').value.trim()){jobTab='jobs';studyTab='all';const count=[...data.content,...data.sources,...data.resources].filter(matches).length;$('search-status').textContent=count+' मिलते-जुलते सार्वजनिक रिकॉर्ड';}else $('search-status').textContent='';render()});$('clear').addEventListener('click',()=>{$('search').value='';$('search-status').textContent='';render();$('search').focus()});
async function read(table,fields,filter){const params=new URLSearchParams({select:fields,...filter,limit:'100'});const res=await fetch(config.url+'/rest/v1/'+table+'?'+params,{headers:{apikey:config.key},signal:AbortSignal.timeout(12000)});if(!res.ok)throw Error('HTTP '+res.status);const rows=await res.json();if(!Array.isArray(rows))throw Error('Invalid response');return rows}
const queries=[
['portal_content','category,title,description,organization,qualification,file_url,official_url',{status:'eq.published',order:'created_at.desc'}],
['job_sources','organization,category,source_type,official_url',{is_active:'eq.true',order:'category.asc'}],
['public_resources','title,category,resource_type,description,official_url',{is_active:'eq.true',order:'created_at.asc'}]];
async function loadLive(){
const button=$('live-toggle');button.disabled=true;mode='pending';data=emptyData;$('mode-label').textContent='सार्वजनिक सामग्री लोड हो रही है…';render();
const results=await Promise.allSettled(queries.map(q=>read(...q)));
const ok=results.filter(r=>r.status==='fulfilled').length;
data=Object.fromEntries(['content','sources','resources'].map((key,i)=>[key,results[i].status==='fulfilled'?results[i].value:[]]));
mode=ok?'live':'error';
$('mode-label').textContent=ok===3?'लाइव · प्रकाशित सार्वजनिक सामग्री · '+new Date().toLocaleTimeString('hi-IN',{timeZone:'Asia/Kolkata'}):ok?'आंशिक लाइव डेटा · कुछ सेवाएं अनुपलब्ध':'लाइव डेटा अनुपलब्ध · कोई डेमो सूचना नहीं दिखाई जा रही';
button.textContent='फिर से लोड करें';button.disabled=false;render();
}
$('live-toggle').addEventListener('click',loadLive);
const tasks=['सिलेबस का एक विषय पढ़ें','आज के करेंट अफेयर्स का रिवीजन','पिछले प्रश्नपत्र से अभ्यास','गलत उत्तरों के नोट्स बनाएं'];
const planKey='apnaemitra-study-'+new Intl.DateTimeFormat('en-CA',{timeZone:'Asia/Kolkata',year:'numeric',month:'2-digit',day:'2-digit'}).format(new Date());
let completed=[];
try{const saved=JSON.parse(localStorage.getItem(planKey)||'[]');if(Array.isArray(saved))completed=saved.filter(i=>Number.isInteger(i)&&i>=0&&i<tasks.length)}catch{}
function showPlan(){const list=$('plan-list');list.replaceChildren();tasks.forEach((task,i)=>{const label=el('label',null,'task');const cb=el('input');cb.type='checkbox';cb.checked=completed.includes(i);cb.addEventListener('change',()=>{completed=completed.filter(x=>x!==i);if(cb.checked)completed.push(i);savePlan();updateProgress()});label.append(cb,el('span',task));list.append(label)});updateProgress()}
function savePlan(){try{localStorage.setItem(planKey,JSON.stringify(completed))}catch{}}
function updateProgress(){$('plan-progress').value=completed.length;$('plan-status').textContent=completed.length+' / '+tasks.length+' कार्य पूरे'}
$('reset-plan').addEventListener('click',()=>{completed=[];savePlan();showPlan()});showPlan();
if(preview){$('mode-label').textContent='डेमो · केवल उदाहरणात्मक सामग्री';$('live-toggle').textContent='वास्तविक सार्वजनिक डेटा लोड करें';render()}else{loadLive()}
