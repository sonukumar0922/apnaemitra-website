// Review-only pure helpers: no network, database, or publishing side effects.
export const CATEGORIES = {jobs:'भर्ती',admitCards:'एडमिट कार्ड',results:'रिजल्ट',currentAffairs:'करेंट अफेयर्स',books:'किताबें/PDF',emitraForms:'फॉर्म'};
export const todayIST = () => new Intl.DateTimeFormat('en-CA',{timeZone:'Asia/Kolkata',year:'numeric',month:'2-digit',day:'2-digit'}).format(new Date());
export function isoDate(s) {
  return typeof s==='string' && /^\d{4}-\d{2}-\d{2}$/.test(s) && !Number.isNaN(Date.parse(s)) && new Date(s).toISOString().slice(0,10)===s;
}
export function safeOfficial(value) {
  if(typeof value!=='string'||/[\\\x00-\x20\x7f]/.test(value))return false;
  try {
    const u=new URL(value), exceptions=['ibps.in','www.ibps.in','sbi.co.in','www.sbi.co.in','sbi.bank.in','www.sbi.bank.in','ndl.iitkgp.ac.in'];
    return u.protocol==='https:'&&!u.username&&!u.password&&!u.port&&(u.hostname.endsWith('.gov.in')||u.hostname.endsWith('.nic.in')||exceptions.includes(u.hostname));
  } catch{return false;}
}
export function pibRelease(value) {
  if(!safeOfficial(value))return false;
  const u=new URL(value), keys=[...u.searchParams.keys()];
  return ['pib.gov.in','www.pib.gov.in'].includes(u.hostname)&&['/PressReleasePage.aspx','/PressReleseDetailm.aspx','/PressReleaseIframePage.aspx'].includes(u.pathname)&&!u.hash&&keys.includes('PRID')&&new Set(keys).size===keys.length&&keys.every(k=>['PRID','lang','reg'].includes(k)&&/^\d+$/.test(u.searchParams.get(k)));
}
function clean(v,n){if(typeof v!=='string'||!v.trim()||v.trim().length>n||/[\x00-\x1f]/.test(v.trim()))throw Error('खाली, बहुत लंबा या अमान्य पाठ');return v.trim();}
export function reviewReport(raw){
  if(raw?.mode!=='read_only_editor_review'||raw.published!==false||!Array.isArray(raw.candidates)||!Array.isArray(raw.sources))throw Error('Daily Source Review का review.json चुनें।');
  const seen=new Set(),rows=[];
  for(const r of raw.candidates.slice(0,500)){
    if(!r||r.status!=='needs_editor_review'||!Object.hasOwn(CATEGORIES,r.category)||!safeOfficial(r.source_url)||typeof r.title!=='string'||!r.title.trim()||r.title.length>180||seen.has(r.source_url))continue;
    seen.add(r.source_url);rows.push({title:r.title.trim(),category:r.category,source_url:r.source_url,source_name:String(r.source_name||'').slice(0,100),last_date:isoDate(r.last_date)?r.last_date:''});
  }
  return {rows,sources:raw.sources.slice(0,100).map(s=>({name:String(s?.name||'').slice(0,100),status:String(s?.status||'').slice(0,100),count:Number.isInteger(s?.count)?s.count:0,reason:String(s?.reason||'').slice(0,200)}))};
}
export function makeStudyDay(edition, entries, now=todayIST()){
  if(!isoDate(edition)||edition>now||!Array.isArray(entries)||entries.length<1||entries.length>25)throw Error('मान्य संस्करण तारीख और 1–25 तथ्य आवश्यक।');
  const facts=[],mcq=[],unique=new Set(),prompts=new Set();
  entries.forEach((v,i)=>{
    if(v.checked!==true||!pibRelease(v.url)||!isoDate(v.published)||!isoDate(v.checkedDate)||v.published>v.checkedDate||v.checkedDate>edition)throw Error('प्रत्येक तथ्य का प्रत्यक्ष PIB स्रोत, सही तारीख और संपादकीय पुष्टि आवश्यक है।');
    const fact=clean(v.fact,700),answer=clean(v.answer,120),question=clean(v.question,300),options=[answer,...v.distractors.map(x=>clean(x,120))];
    if(!fact.includes(answer)||options.length!==4||new Set(options.map(x=>x.toLowerCase())).size!==4||unique.has(fact)||prompts.has(question))throw Error('उत्तर तथ्य में हो; चार अलग विकल्प, तथ्य और प्रश्न अनोखे हों।');
    unique.add(fact);prompts.add(question);
    const id='fact-'+(i+1),position=i%4;options.splice(0,1);options.splice(position,0,answer);
    facts.push({id,category:clean(v.category,60),text:fact,answer,source:{publisher:'PIB',title:clean(v.sourceTitle,180),url:v.url,published:v.published,checked:v.checkedDate}});
    mcq.push({fact:id,question,options,answer:position});
  });
  return {schema:1,status:'source_checked_preview',date:edition,facts,mcq};
}
export function socialDraft({title,summary,link,category}){
  const t=clean(title,180),s=clean(String(summary||'').replace(/\s+/g,' '),1200);
  if(typeof link!=='string'||!/^https:\/\/apnaemitra\.in\/(?:updates\/[a-z0-9-]+\.html|latest-jobs\/|rajasthan-jobs\/|admit-card\/|results\/|current-affairs\/|study-material\/|services\/|exam-preparation\/)$/i.test(link))throw Error('केवल वास्तविक Apna eMitra सार्वजनिक पेज का लिंक दें।');
  const label=CATEGORIES[category]||'अध्ययन';
  const full='Apna eMitra | आवेदन से सफलता तक\n'+t+'\n'+s+'\nपूरी जानकारी: '+link+'\nआधिकारिक स्रोत अवश्य देखें।';
  const tags='#ApnaEMitra #'+({jobs:'RajasthanJobs',admitCards:'AdmitCard',results:'SarkariResult',currentAffairs:'CurrentAffairsHindi',books:'StudyPDF',emitraForms:'eMitraServices'}[category]||'ExamPreparation');
  return {whatsapp:full,telegram:full,facebook:full+'\n'+tags,instagram:t+'\n'+s+'\nवेबसाइट: '+link+'\n'+tags,youtube:label+' | '+t+'\n\n'+full+'\n'+tags};
}

// Fixed campaign labels contain no personal identifiers. No network or storage.
export const CAMPAIGNS = Object.freeze(['daily-updates','study-pack','exam-guide','weekly-recap']);
const PLATFORMS = Object.freeze(['whatsapp','telegram','facebook','instagram','youtube']);
export function campaignLinks(link,campaign=''){
  // Require the exact canonical public URL, not tracking parameters, fragments or private paths.
  if(typeof link!=='string'||link!==link.trim()||!/^https:\/\/apnaemitra\.in\/(?:updates\/[a-z0-9-]+\.html|latest-jobs\/|rajasthan-jobs\/|admit-card\/|results\/|current-affairs\/|study-material\/|services\/|exam-preparation\/)$/.test(link))throw Error('सार्वजनिक पेज का साफ, सही लिंक दें।');
  if(campaign!==''&&!CAMPAIGNS.includes(campaign))throw Error('मान्य प्रचार समूह चुनें।');
  return Object.fromEntries(PLATFORMS.map(platform=>{
    const url=new URL(link);
    if(campaign){url.searchParams.set('utm_source',platform);url.searchParams.set('utm_medium','social');url.searchParams.set('utm_campaign',campaign);}
    return [platform,url.href];
  }));
}
export function socialCampaignDraft(input){
  if(!Object.hasOwn(CATEGORIES,input.category))throw Error('मान्य सामग्री श्रेणी चुनें।');
  const drafts=socialDraft(input),links=campaignLinks(input.link,input.campaign??'');
  // Rebuild per platform to avoid replacing text within the editor's summary.
  const t=clean(input.title,180),s=clean(String(input.summary||'').replace(/\s+/g,' '),1200);
  const tags='#ApnaEMitra #'+({jobs:'RajasthanJobs',admitCards:'AdmitCard',results:'SarkariResult',currentAffairs:'CurrentAffairsHindi',books:'StudyPDF',emitraForms:'eMitraServices'}[input.category]);
  for(const platform of PLATFORMS){
    const full='Apna eMitra | आवेदन से सफलता तक\n'+t+'\n'+s+'\nपूरी जानकारी: '+links[platform]+'\nआधिकारिक स्रोत अवश्य देखें।';
    drafts[platform]=platform==='instagram'?'Apna eMitra | आवेदन से सफलता तक\n'+t+'\n'+s+'\nमूल सूचना अवश्य देखें। वेबसाइट लिंक प्रोफाइल में जोड़ें।\n'+tags:platform==='youtube'?CATEGORIES[input.category]+' | '+t+'\n\n'+full+'\n'+tags:platform==='facebook'?full+'\n'+tags:full;
  }
  return {drafts,links,title:t,label:CATEGORIES[input.category]};
}
