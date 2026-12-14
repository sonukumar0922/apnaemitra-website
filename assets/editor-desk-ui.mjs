import {CATEGORIES,todayIST,reviewReport,makeStudyDay,socialDraft} from './editor-desk.mjs';
const $=id=>document.getElementById(id), el=(tag,value)=>{const e=document.createElement(tag);if(value!==undefined)e.textContent=value;return e;};
const notice=t=>{$('status').textContent=t;};
const entries=[];
$('edition').value=todayIST();
for(const task of ['नई भर्ती एवं परिणाम का Draft Review','मूल स्रोत और अंतिम तिथि जाँच','हिंदी करेंट अफेयर्स व MCQ','समीक्षित PDF Admin में Publish','लाइव पेज जाँच और सोशल पोस्ट','साप्ताहिक Search Console समीक्षा']){
  const label=el('label'),check=el('input');check.type='checkbox';label.append(check,document.createTextNode(' '+task));$('calendar').append(label);
}
async function copy(value){try{await navigator.clipboard.writeText(value);notice('कॉपी हो गया।');}catch{notice('कॉपी उपलब्ध नहीं; टेक्स्ट चुनकर कॉपी करें।');}}
$('report').addEventListener('change',async e=>{
  try{
    const file=e.target.files[0];if(!file)return;if(file.size>2*1024*1024)throw Error('अधिकतम 2 MB JSON');
    const {rows,sources}=reviewReport(JSON.parse(await file.text()));
    $('health').replaceChildren();$('leads').replaceChildren();
    $('report-status').textContent=rows.length+' संभावित सूचनाएँ; प्रकाशन के लिए सत्यापित नहीं।';
    for(const s of sources){$('health').append(el('p',s.name+': '+s.status+' ('+s.count+') '+s.reason));}
    for(const r of rows){
      const box=el('div');box.className='entry';box.append(el('strong',CATEGORIES[r.category]+' · '+r.title),el('p',r.source_name+' · '+(r.last_date||'अंतिम तिथि मूल सूचना में देखें')));
      const a=el('a','मूल सूचना खोलें');a.href=r.source_url;a.target='_blank';a.rel='noopener noreferrer';
      const b=el('button','समीक्षा के लिए कॉपी');b.type='button';b.addEventListener('click',()=>copy(r.title+'\n'+r.source_url+'\n'+(r.last_date||'तारीख की पुष्टि बाकी')+'\nसमीक्षा बाकी — स्वयं सत्यापित करें।'));
      box.append(a,document.createTextNode(' '),b);$('leads').append(box);
    }
  }catch(err){$('health').replaceChildren();$('leads').replaceChildren();$('report-status').textContent=err.message;}
});
function renderFacts(){
  $('facts').replaceChildren();entries.forEach((v,i)=>{const li=el('li',v.fact+' '),b=el('button','हटाएँ');b.type='button';b.onclick=()=>{entries.splice(i,1);renderFacts();};li.append(b);$('facts').append(li);});
}
$('fact-form').addEventListener('submit',e=>{
  e.preventDefault();try{
    const f=new FormData(e.target),v=Object.fromEntries(f);v.checked=f.has('checked');v.distractors=[v.wrong1,v.wrong2,v.wrong3];
    makeStudyDay($('edition').value,[...entries,v]);entries.push(v);renderFacts();e.target.reset();notice('तथ्य जोड़ा गया। यह अभी केवल समीक्षा हेतु है।');
  }catch(err){notice(err.message);}
});
function day(){return makeStudyDay($('edition').value,entries);}
$('save-json').onclick=()=>{try{const d=day(),a=el('a');a.href=URL.createObjectURL(new Blob([JSON.stringify(d,null,2)+'\n'],{type:'application/json'}));a.download=d.date+'.json';a.click();setTimeout(()=>URL.revokeObjectURL(a.href),1000);notice('Review JSON तैयार।');}catch(err){notice(err.message);}};
$('print').onclick=()=>{try{
  const d=day(),p=$('print-area');p.replaceChildren(el('h1','Apna eMitra — हिंदी करेंट अफेयर्स'),el('p',d.date+' · समीक्षा प्रति · apnaemitra.in'));
  d.facts.forEach((f,i)=>{const a=el('article');a.append(el('h3',(i+1)+'. '+f.category),el('p',f.text),el('p','स्रोत: '+f.source.title+' · '+f.source.published+' · जाँच '+f.source.checked));const link=el('a',f.source.url);link.href=f.source.url;a.append(link);p.append(a);});
  p.append(el('h2','अभ्यास प्रश्न'));d.mcq.forEach((q,i)=>{const a=el('article');a.append(el('h3',(i+1)+'. '+q.question));q.options.forEach((o,j)=>a.append(el('p',String.fromCharCode(65+j)+'. '+o)));p.append(a);});p.append(el('h2','उत्तरमाला'));d.mcq.forEach((q,i)=>p.append(el('p',(i+1)+'. '+q.options[q.answer])));window.print();
}catch(err){notice(err.message);}};
$('social-form').addEventListener('submit',e=>{e.preventDefault();try{
  const drafts=socialDraft(Object.fromEntries(new FormData(e.target)));$('social-output').replaceChildren();
  for(const [platform,value] of Object.entries(drafts)){const h=el('h3',platform),pre=el('pre',value),b=el('button','कॉपी करें');b.type='button';b.onclick=()=>copy(value);$('social-output').append(h,pre,b);}
}catch(err){notice(err.message);}});
