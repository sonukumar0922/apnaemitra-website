import { assistanceFields, nextRequestStatus, REQUEST_STATUSES, UUID, whatsappLink } from './assistance-core.mjs';
export function createAssistanceManager({client,isAdmin,doc=document}) {
 const $=id=>doc.getElementById(id);
 const list=$('admin-requests-list'), message=$('assistance-admin-message'), form=$('assistance-admin-form'), refreshButton=$('refresh-requests');
 let rows=[], offset=0, hasMore=false, loading=false, saving=false, generation=0;
 const PAGE=50;
 function say(text){message.textContent=text;}
 function node(tag,text,cls){const el=doc.createElement(tag);if(text)el.textContent=text;if(cls)el.className=cls;return el;}
 function render() {
  list.replaceChildren();
  const filter=$('assistance-filter').value;
  const shown=rows.filter(r=>filter==='all'||(r.status||'Pending')===filter);
  $('assistance-counts').textContent=rows.length+' loaded · '+shown.length+' shown';
  $('assistance-more').hidden=!hasMore;
  if(!shown.length)list.append(node('p','इस सूची में कोई रिक्वेस्ट नहीं है।','text-xs text-slate-600'));
  for(const r of shown){
   const card=node('div','','assistance-admin-card');
   card.append(node('strong',r.student_name||'Unnamed'),node('p',(r.mobile_number||'')+' · '+(r.form_name||'')+' · '+(r.created_at?new Date(r.created_at).toLocaleString('en-IN',{timeZone:'Asia/Kolkata'}):'')));
   const actions=node('div','','assistance-admin-actions');
   const status=node('select','','assistance-control');status.setAttribute('aria-label','Request status for '+(r.student_name||''));
   const current=r.status||'Pending';
   for(const value of [...new Set([current,...REQUEST_STATUSES])]){const option=node('option',value);option.value=value;status.append(option);}
   status.value=current;
   const save=node('button','Save status','assistance-action');save.type='button';save.disabled=!UUID.test(String(r.id));
   save.addEventListener('click',async()=>{
    if(!isAdmin()||!nextRequestStatus(status.value)||save.disabled)return;
    const g=generation;save.disabled=true;status.disabled=true;
    try{
     let q=client.from('form_submissions').update({status:status.value}).eq('id',r.id);
     q=r.status==null?q.is('status',null):q.eq('status',r.status);
     const {data,error}=await q.select('id,status').single();
     if(g!==generation||!isAdmin())return;
     if(error||data?.id!==r.id||data.status!==status.value)throw new Error('unconfirmed');
     r.status=data.status;say('Status सेव हो गया।');render();
    }catch{if(g===generation&&isAdmin())say('Status सेव होने की पुष्टि नहीं मिली। Refresh करके फिर जांचें।');}
    finally{save.disabled=false;status.disabled=false;}
   });
   const link=whatsappLink(r.mobile_number,UUID.test(String(r.tracking_token))?'Namaste, Apna eMitra assistance request. Tracking token: '+r.tracking_token:'Namaste, Apna eMitra assistance request.');
   if(link){const wa=node('a','WhatsApp','assistance-action');wa.href=link;wa.target='_blank';wa.rel='noopener noreferrer';actions.append(wa);}
   actions.append(status,save);card.append(actions);list.append(card);
  }
 }
 async function load({more=false}={}) {
  if(!isAdmin()||loading)return;
  const g=generation;loading=true;refreshButton.disabled=true;
  if(!more){offset=0;rows=[];hasMore=false;render();}
  try{
   const {data,error}=await client.from('form_submissions').select('id,student_name,mobile_number,form_name,status,created_at,tracking_token').order('created_at',{ascending:false}).order('id',{ascending:false}).range(offset,offset+PAGE);
   if(g!==generation||!isAdmin())return;
   if(error||!Array.isArray(data))throw new Error('load');
   hasMore=data.length>PAGE;rows.push(...data.slice(0,PAGE));offset+=Math.min(data.length,PAGE);
   render();
  }catch{if(g===generation&&isAdmin())say('रिक्वेस्ट लोड नहीं हो सकीं। Refresh दबाएँ।');}
  finally{if(g===generation){loading=false;refreshButton.disabled=false;}}
 }
 form.addEventListener('submit',async e=>{
  e.preventDefault();if(!isAdmin()||saving)return;
  let fields;
  try{fields=assistanceFields({name:$('admin-request-name').value,mobile:$('admin-request-mobile').value,service:$('admin-request-service').value});}
  catch{say('सही नाम, मोबाइल और सेवा दर्ज करें।');return;}
  if(!$('admin-request-consent').checked){say('संपर्ककर्ता की सहमति की पुष्टि करें।');return;}
  const g=generation;saving=true;const button=$('admin-request-add');button.disabled=true;
  try{
   const {data,error}=await client.from('form_submissions').insert(fields).select('id,tracking_token').single();
   if(g!==generation||!isAdmin())return;
   if(error||!UUID.test(String(data?.id))||!UUID.test(String(data?.tracking_token)))throw new Error('unconfirmed');
   form.reset();say('नई रिक्वेस्ट Pending में सेव हो गई। Tracking token: '+data.tracking_token);await load();
  }catch{if(g===generation&&isAdmin())say('रिक्वेस्ट सेव होने की पुष्टि नहीं मिली। दोबारा जोड़ने से पहले Refresh करें।');}
  finally{if(g===generation){saving=false;button.disabled=false;}}
 });
 refreshButton.addEventListener('click',()=>{say('');void load();});
 $('assistance-more').addEventListener('click',()=>void load({more:true}));
 $('assistance-filter').addEventListener('change',render);
 function clear(){generation++;rows=[];offset=0;loading=saving=hasMore=false;list.replaceChildren();form.reset();say('');$('assistance-counts').textContent='';$('assistance-more').hidden=true;$('admin-request-add').disabled=false;refreshButton.disabled=false;}
 return {load,clear};
}
