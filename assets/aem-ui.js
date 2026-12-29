'use strict';
const el=id=>document.getElementById(id);
const tr=(hi,en)=>document.documentElement.lang==='en'?en:hi;
const opts={loading:'Loading…',ready_file:'Prepared file',
update_badge:'Digital Service',top_ticker:'From Govt Jobs to e-Mitra — Your Digital Partner',whatsapp_support:'WhatsApp support',brand_subtitle:'From application to success',nav_home:'Home',nav_jobs:'Latest updates',nav_exams:'Exams',nav_tools:'Free tools',nav_portals:'Recruitment portals',nav_books:'Books & PDF',nav_assistance:'Help center',mob_jobs:'Jobs, admit cards & results',hero_kicker:'From application to success',hero_title_1:'Government jobs, results',hero_title_2:'and e-Mitra services',hero_desc:'Apply • Guidance • Study • Succeed',search_btn:'Search',q_jobs:'Latest jobs',q_admit:'Admit card',q_result:'Results',q_ca:'Current affairs',q_pdf:'Free PDF',q_srv:'e-Mitra services',sec_updates:'Latest updates',sec_updates_sub:'Select a title to see full information.',view_all:'View all →',sec_tools:'Free digital tools for students',tool_age:'Age calculator',tool_photo:'Photo & signature resize (KB)',lbl_dob:'Date of birth',lbl_target_date:'Age as of',btn_calc_age:'Calculate age',tool_photo_title:'Photo & signature resize (processed on your device)',lbl_choose_img:'Select photo or signature',lbl_dimensions:'Dimensions',lbl_target_kb:'File size range (KB)',btn_resize:'Prepare photo (preview & download)',sec_exams:'Choose your exam',all_notes:'All notes →',quiz_title:'Daily quiz',quiz_sub:'Quick practice',quiz_panel_title:'Daily general knowledge quiz',quiz_panel_sub:'Practice without signing in',btn_score:'View score',btn_new_quiz:'New questions',sec_resources:'Preparation & essential resources',dir_books:'Books, notes & PDFs',dir_books_sub:'Exam preparation and current affairs',tab_all:'All',tab_books:'Books & PDF',tab_portals:'Govt portals',dir_portals:'Official recruitment boards and job portals',all_portals:'All portals',dir_govt:'Government services & application forms (PDF)',dir_govt_sub:'Official portals and printable forms',help_title:'Need help at any step?',help_desc:'Contact us for application, exam preparation and government service guidance.',help_time_lbl:'Support hours:',help_time_val:'9 AM to 8 PM',help_sec_lbl:'Safety advice:',help_sec_val:'Do not share private documents, OTPs, bank passwords or payment details.',btn_wa_direct:'Direct WhatsApp contact (not saved automatically)',tracker_box_title:'Online form assistance & status',tracker_notice:'Direct online payments and document uploads are not available. Contact us on WhatsApp for guidance; check existing applications below.',tracker_title:'Check application status',tracker_sub:'Use your mobile number and tracking token',btn_check_status:'Check status',footer_about:'A digital assistance and exam preparation platform for Rajasthan and beyond.',footer_links:'Quick links',footer_policies:'Policies',footer_contact:'Contact',mob_nav_jobs:'Jobs',mob_nav_study:'Study',mob_nav_srv:'Services',mob_nav_help:'Help',photo_hint:'JPG, PNG or WebP (max 10 MB). Image is fitted to a JPG; check the form requirements.',download:'Download ↓',form_title:'e-Mitra application forms (PDF)',rajasthan:'Rajasthan jobs',study_material:'Study material',services:'Services',exam_prep:'Exam preparation',whatsapp_channel:'Join WhatsApp channel',telegram_channel:'Join Telegram channel',disclaimer:'Apna eMitra is an independent educational and digital assistance portal. Verify the original department website before applying.',photo_dims:'Passport photo (200 × 230 px)',signature_dims:'Signature (140 × 60 px)',square_dims:'Square (300 × 300 px)',size_photo:'20–50 KB (photo)',size_sig:'10–20 KB (signature)',size_other:'Up to 100 KB',policies:'Policies:',privacy_refund:'Privacy & refund rules'
};
const hindi={};document.querySelectorAll('[data-translate]').forEach(x=>{hindi[x.dataset.translate]??=x.textContent.trim()});
function switchLanguage(l){
 if(!['hi','en'].includes(l))return;
 document.documentElement.lang=l;try{localStorage.setItem('aem_lang',l)}catch{}
 document.querySelectorAll('[data-translate]').forEach(x=>{const v=(l==='hi'?hindi:opts)[x.dataset.translate];if(v!==undefined)x.textContent=v});
 for(const k of ['hi','en']){const b=el('btn-'+k);b.setAttribute('aria-pressed',String(k===l));b.style.background=k===l?'#059669':'#1e293b';b.style.color='white'}
 el('global-search-input').placeholder=tr('भर्ती, किताब या सेवा खोजें…','Search jobs, books or services…');
 el('global-search-input').setAttribute('aria-label',tr('भर्ती, रिजल्ट, किताब या सेवा खोजें','Search jobs, results, books or services'));
 el('clear-search-btn').setAttribute('aria-label',tr('खोज साफ करें','Clear search'));
 el('mobile-menu-btn').setAttribute('aria-label',tr('मेनू खोलें','Open menu'));
 el('track-phone-input').setAttribute('aria-label',tr('मोबाइल नंबर','Mobile number'));
 el('track-token-input').setAttribute('aria-label',tr('ट्रैकिंग टोकन','Tracking token'));
 if(el('aem-skip')) el('aem-skip').textContent=tr('मुख्य सामग्री पर जाएँ','Skip to main content');
 el('track-phone-input').placeholder=tr('10 अंकों का मोबाइल नंबर','10-digit mobile number');
 handleGlobalSearch(false); window.refreshDataStatus?.(); if(quizBank.length) renderQuiz(false);
}
window.switchLanguage=switchLanguage;
const search=el('global-search-input'),drop=el('live-search-dropdown'),status=el('search-status');
const matches=(q,...values)=>values.join(' ').toLowerCase().includes(q);
let lastResults=[];
function showTab(id){
 document.querySelectorAll('.mobile-tab-btn').forEach(b=>{const active=b.dataset.target===id;b.classList.toggle('active',active);b.setAttribute('aria-pressed',String(active));b.setAttribute('aria-controls',b.dataset.target)});
 document.querySelectorAll('.update-column').forEach(c=>c.classList.toggle('mobile-active',c.id===id));
 window.closeUpdateDetail?.();const panel=el('update-expanded');if(panel)panel.hidden=true;
}
document.querySelectorAll('.mobile-tab-btn').forEach(b=>b.addEventListener('click',()=>showTab(b.dataset.target)));
showTab('col-jobs');
function reveal(id){const node=el(id);if(!node)return;const d=node.closest('details');if(d)d.open=true;node.scrollIntoView({block:'start',behavior:'smooth'});}
const route={jobs:'col-jobs',admitCards:'col-admitCards',results:'col-results',currentAffairs:'col-study',books:'books-section',emitraForms:'emitra-forms-section'};
function handleGlobalSearch(scroll=false){
 const q=search.value.trim().toLowerCase();el('clear-search-btn').classList.toggle('hidden',!q);
 const updates=(window.publishedUpdates||[]).filter(i=>route[i.category]&&matches(q,i.title,i.organization,i.description,i.category));
 const sources=(window.allJobSources||[]).filter(i=>matches(q,i.category,i.organization,window.shortPortalName?.(i.organization)) && window.officialUrl?.(i.official_url));
 const resources=(window.allGovtServices||[]).filter(i=>matches(q,i.title,i.description,i.category) && window.officialUrl?.(i.official_url));
 const study=(window.govtStudyPortals||[]).filter(i=>matches(q,i.title,i.description,i.category)&&window.officialUrl?.(i.official_url));
 window.renderLiveUpdates?.(q);window.renderCombinedStudyGrid?.(q?'all':window.studyType||'all',q); window.renderForms?.(q);window.renderJobSourcesGrid?.(sources);window.renderGovtServicesPortals?.(resources);
 lastResults=[...updates.map(i=>({title:i.title,section:route[i.category]||'books-section',item:i})),...sources.map(i=>({title:i.organization,section:'official-portals'})),...resources.map(i=>({title:i.title,section:'govt-services-section'})),...study.map(i=>({title:i.title,section:'books-section'}))];
 drop.replaceChildren();drop.classList.toggle('hidden',q.length<2||scroll||!lastResults.length);
 if(q.length>=2){status.textContent=(lastResults.length?tr(`कुल ${lastResults.length} परिणाम मिले`,`${lastResults.length} results found`):tr('कोई परिणाम नहीं मिला','No results found'))+(window.dataErrors&&Object.values(window.dataErrors).some(Boolean)?tr(' (कुछ डेटा उपलब्ध नहीं)',' (some data unavailable)'):'');
 lastResults.slice(0,6).forEach(r=>{const btn=document.createElement('button');btn.type='button';btn.className='search-result';btn.textContent=r.title;btn.addEventListener('click',()=>openSearch(r));drop.append(btn)});
 }else status.textContent='';
 if(scroll&&q&&lastResults.length) openSearch(lastResults[0]);
}
function openSearch(r){drop.classList.add('hidden');if(r.section.startsWith('col-')){showTab(r.section);reveal('latest-jobs-section');const items=el(r.section).querySelectorAll('.update-item');const item=[...items].find(b=>b.querySelector('.update-title')?.textContent===r.title);item?.click()}else reveal(r.section)}
function clearGlobalSearch(){search.value='';handleGlobalSearch(false);search.focus()}
function quickFilter(kw){search.value=kw;handleGlobalSearch(false);drop.classList.add('hidden');el('official-portals').closest('details').open=true}
Object.assign(window,{handleGlobalSearch,clearGlobalSearch,quickFilter});
search.addEventListener('input',()=>handleGlobalSearch(false));search.addEventListener('keydown',e=>{if(e.key==='Enter'){e.preventDefault();handleGlobalSearch(true)}if(e.key==='Escape')drop.classList.add('hidden')});
document.addEventListener('click',e=>{if(!drop.contains(e.target)&&e.target!==search)drop.classList.add('hidden')});
document.querySelectorAll('a[href^="#"]').forEach(a=>a.addEventListener('click',()=>{const target=el(a.hash.slice(1));if(target?.closest('details'))target.closest('details').open=true; if(a.closest('#mobile-bottom-nav')){document.querySelectorAll('#mobile-bottom-nav a').forEach(x=>x.removeAttribute('aria-current'));a.setAttribute('aria-current','location')}}));
document.querySelector('.tools-switch').addEventListener('click',e=>{const b=e.target.closest('[data-tool]');if(!b)return;const open=b.getAttribute('aria-expanded')!=='true';document.querySelectorAll('[data-tool]').forEach(x=>{const on=x===b&&open;x.setAttribute('aria-expanded',String(on));x.lastElementChild.textContent=on?'−':'+';el(x.getAttribute('aria-controls')).hidden=!on})});
const isoDate=()=>new Intl.DateTimeFormat('en-CA',{timeZone:'Asia/Kolkata',year:'numeric',month:'2-digit',day:'2-digit'}).format(new Date());
el('tool-target-date').value=isoDate();
function errorAt(id,msg){const n=el(id);n.textContent=msg;n.classList.toggle('hidden',!msg)}
function ageParts(a,b){
 const d=s=>{const [y,m,day]=s.split('-').map(Number);return new Date(Date.UTC(y,m-1,day))};
 const dob=d(a),target=d(b);if(!a||!b||!Number.isFinite(+dob)||!Number.isFinite(+target)||dob>target)return null;
 const anchor=(y,m)=>{const first=new Date(Date.UTC(dob.getUTCFullYear()+y,dob.getUTCMonth()+m,1));const max=new Date(Date.UTC(first.getUTCFullYear(),first.getUTCMonth()+1,0)).getUTCDate();first.setUTCDate(Math.min(dob.getUTCDate(),max));return first};
 let y=target.getUTCFullYear()-dob.getUTCFullYear();if(anchor(y,0)>target)y--;let m=0;while(m<11&&anchor(y,m+1)<=target)m++;return [y,m,Math.round((target-anchor(y,m))/86400000)];
}
function calculateStudentAge(){let v=ageParts(el('tool-dob').value,el('tool-target-date').value);errorAt('tool-age-error',v?'':tr('कृपया सही तिथियां चुनें।','Choose valid dates.'));let o=el('tool-age-output');o.classList.toggle('hidden',!v);o.textContent=v?tr(`${v[0]} वर्ष, ${v[1]} माह, ${v[2]} दिन`,`${v[0]} years, ${v[1]} months, ${v[2]} days`):''}
let photoUrl='',photoBusy=false,photoGeneration=0;
async function resizeStudentPhoto(){
 if(photoBusy)return;photoBusy=true;const generation=++photoGeneration;errorAt('tool-photo-error','');el('photo-preview-box').classList.add('hidden');if(photoUrl){URL.revokeObjectURL(photoUrl);photoUrl=''}
 let inputUrl='';
 try{
 const f=el('tool-img-input').files[0];if(!f||!['image/jpeg','image/png','image/webp'].includes(f.type)||f.size>10*1024*1024)throw Error(tr('10 MB तक JPG, PNG या WebP चुनें।','Choose JPG, PNG or WebP up to 10 MB.'));
 const [w,h]=el('tool-img-size').value.split('x').map(Number), [min,max]=el('tool-img-kb').value.split('-').map(Number);inputUrl=URL.createObjectURL(f);const img=new Image();img.src=inputUrl;await img.decode();if(img.naturalWidth*img.naturalHeight>40000000)throw Error(tr('फोटो के पिक्सेल बहुत अधिक हैं।','Image dimensions are too large.'));
 const c=el('tool-canvas');c.width=w;c.height=h;const ctx=c.getContext('2d');ctx.fillStyle='#fff';ctx.fillRect(0,0,w,h);const scale=Math.min(w/img.width,h/img.height);ctx.drawImage(img,(w-img.width*scale)/2,(h-img.height*scale)/2,img.width*scale,img.height*scale);
 let blob=null;for(let q=1;q>=0.04;q-=0.04){const candidate=await new Promise(resolve=>c.toBlob(resolve,'image/jpeg',q));if(candidate&&candidate.size<=max*1024){blob=candidate;break}}
 if(!blob)throw Error(tr('चुने हुए आकार में अधिकतम KB संभव नहीं।','Cannot meet the selected maximum KB.'));
 if(blob.size<min*1024)throw Error(tr('यह फोटो न्यूनतम KB से कम है। बड़ा/अधिक विस्तार वाला चित्र या दूसरा अनुमत आकार चुनें।','This image is below the minimum KB. Choose a more detailed image or another permitted range.'));
 if(generation!==photoGeneration)return;photoUrl=URL.createObjectURL(blob);el('photo-preview-img').src=photoUrl;el('photo-download-link').href=photoUrl;el('photo-download-link').download=`apnaemitra_${w}x${h}.jpg`;el('photo-final-info').removeAttribute('data-translate');el('photo-final-info').textContent=`${w} × ${h} px · JPG`;el('photo-final-kb').textContent=`${(blob.size/1024).toFixed(2)} KB`;el('photo-preview-box').classList.remove('hidden');
 }catch(e){errorAt('tool-photo-error',e.message||tr('फोटो नहीं खुली।','Could not open image.'))}finally{if(inputUrl)URL.revokeObjectURL(inputUrl);photoBusy=false}
}
Object.assign(window,{calculateStudentAge,resizeStudentPhoto});for(const id of ['tool-img-input','tool-img-size','tool-img-kb'])el(id).addEventListener('change',()=>{photoGeneration++;el('photo-preview-box').classList.add('hidden');if(photoUrl){URL.revokeObjectURL(photoUrl);photoUrl=''}errorAt('tool-photo-error','')});
let quizBank=[],quizSet=[],quizDate='',quizOffset=0;
function renderQuiz(next=true){const host=el('dynamic-quiz-questions');if(!quizBank.length)return;if(next){quizSet=Array.from({length:Math.min(5,quizBank.length)},(_,i)=>quizBank[(quizOffset+i)%quizBank.length]);quizOffset=(quizOffset+5)%quizBank.length}
 host.replaceChildren();el('practice-quiz-result').replaceChildren();const note=document.createElement('p');note.textContent=tr('प्रश्न स्रोत: ','Question source: ')+quizDate+tr(' | प्रश्न मूल हिंदी में हैं।',' | Questions are in original Hindi.');host.append(note);
 quizSet.forEach((q,i)=>{const fs=document.createElement('fieldset');fs.className='quiz-question';const title=document.createElement('legend');title.textContent=(i+1)+'. '+q.question;fs.append(title);q.options.forEach((option,j)=>{const label=document.createElement('label');const input=document.createElement('input');input.type='radio';input.name='quiz'+i;input.value=j;input.required=true;label.append(input,document.createTextNode(' '+option));fs.append(label)});host.append(fs)});
}
function acceptQuiz(data){if(data?.verified!==true||!Array.isArray(data.mcq)||!Array.isArray(data.facts)||!/^\d{4}-\d{2}-\d{2}$/.test(data.date)||data.date>isoDate())return false;
 const good=data.mcq.filter(q=>typeof q.question==='string'&&Array.isArray(q.options)&&q.options.length===4&&q.options.every(o=>typeof o==='string')&&Number.isInteger(q.answer)&&q.answer>=0&&q.answer<4&&Number.isInteger(q.fact)&&typeof data.facts[q.fact]?.text==='string');
 if(good.length<5)return false;quizBank=good.map(q=>({...q,source:data.facts[q.fact].url,explanation:q.explanation||data.facts[q.fact].text}));quizDate=data.date;renderQuiz();return true}
async function loadQuiz(){let host=el('dynamic-quiz-questions');host.textContent=tr('प्रश्न लोड हो रहे हैं…','Loading questions…');if(window.AEM_QUIZ&&acceptQuiz(window.AEM_QUIZ))return;
 const now=new Date(isoDate()+'T12:00:00Z');for(let i=0;i<14;i+=4){const records=await Promise.all(Array.from({length:Math.min(4,14-i)},async(_,j)=>{const d=new Date(+now-(i+j)*86400000).toISOString().slice(0,10);try{const r=await fetch('/study-data/'+d+'.json',{signal:AbortSignal.timeout(3500)});if(r.ok){const v=await r.json();return v.date===d?v:null}}catch{}return null}));for(const data of records)if(acceptQuiz(data))return;}
 host.textContent=tr('अभी सत्यापित क्विज़ उपलब्ध नहीं है।','No verified quiz is available yet.');}
let quizLoading=false;
function buildDynamicQuiz(){if(quizBank.length)renderQuiz();else if(!quizLoading){quizLoading=true;loadQuiz().finally(()=>quizLoading=false)}}
el('practice-quiz-form').addEventListener('submit',e=>{e.preventDefault();if(!quizSet.length)return;const fd=new FormData(e.target);const out=el('practice-quiz-result');out.replaceChildren();let score=0;quizSet.forEach((q,i)=>{if(fd.get('quiz'+i)===String(q.answer))score++;const p=document.createElement('p');p.className='quiz-answer';p.textContent=(i+1)+'. '+q.options[q.answer]+' — '+q.explanation;try{const u=new URL(q.source);if(u.protocol==='https:'){const a=document.createElement('a');a.href=u.href;a.target='_blank';a.rel='noopener noreferrer';a.textContent=tr(' स्रोत',' Source');p.append(a)}}catch{}out.append(p)});const title=document.createElement('strong');title.textContent=tr('स्कोर: ','Score: ')+score+' / '+quizSet.length;out.prepend(title)});
window.buildDynamicQuiz=buildDynamicQuiz;
const menu=el('mobile-menu'),menuBtn=el('mobile-menu-btn');
function closeMenu(){menu.classList.add('hidden');menuBtn.setAttribute('aria-expanded','false')}
menuBtn.addEventListener('click',()=>{const hidden=menu.classList.toggle('hidden');menuBtn.setAttribute('aria-expanded',String(!hidden))});document.querySelectorAll('.mobile-link').forEach(a=>a.addEventListener('click',closeMenu));document.addEventListener('keydown',e=>{if(e.key==='Escape')closeMenu()});
let promptEvent;const pwaBtn=el('pwa-install-btn');window.addEventListener('beforeinstallprompt',e=>{if(window.AEM_DEMO)return;e.preventDefault();promptEvent=e;pwaBtn.style.display='flex'});pwaBtn.addEventListener('click',async()=>{if(!promptEvent)return;try{await promptEvent.prompt();await promptEvent.userChoice}finally{promptEvent=null;pwaBtn.style.display='none'}});window.addEventListener('appinstalled',()=>{pwaBtn.style.display='none';promptEvent=null});
if(!window.AEM_DEMO&&'serviceWorker'in navigator&&isSecureContext)window.addEventListener('load',()=>navigator.serviceWorker.register('/sw.js').catch(()=>{}));
function revealHash(){const id=location.hash.slice(1);const target=el(id);if(target?.closest('details'))target.closest('details').open=true;}
window.addEventListener('hashchange',revealHash);revealHash();
const initial=new URLSearchParams(location.search).get('q');if(initial)search.value=initial.slice(0,150);
let lang='hi';try{lang=localStorage.getItem('aem_lang')||'hi'}catch{}switchLanguage(lang==='en'?'en':'hi');
if(el('practice-quiz').open)buildDynamicQuiz();
el('practice-quiz').addEventListener('toggle',()=>{if(el('practice-quiz').open&&!quizBank.length)buildDynamicQuiz()});
