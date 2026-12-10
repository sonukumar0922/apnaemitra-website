"""Generate Hindi study PDFs from editorially verified JSON; never invent facts."""
import argparse, json, datetime as dt, html, os, uuid
from pathlib import Path
from collections import defaultdict
import requests
from weasyprint import HTML
from auto_content import insert

ROOT=Path('study-output')
def validate(day):
    date=dt.date.fromisoformat(day['date'])
    if date>dt.date.today() or day.get('verified') is not True: raise ValueError('Unverified/future day')
    facts=day['facts']; questions=day['mcq']
    if len(facts)!=10 or len(questions)!=20: raise ValueError('Need 10 facts and 20 MCQs')
    for f in facts:
        if not f['text'].strip() or not f['url'].startswith('https://'): raise ValueError('Missing source')
    for q in questions:
        if len(q['options'])!=4 or len(set(q['options']))!=4 or type(q['answer']) is not int or not 0<=q['answer']<4 or type(q['fact']) is not int or not 0<=q['fact']<10 or not q['explanation'].strip(): raise ValueError('Invalid MCQ')
    if len({q['question'] for q in questions})!=20: raise ValueError('Duplicate questions')
    return date

def render(days,label,path):
    e=lambda x:html.escape(str(x))
    parts=['<h1>Apna eMitra</h1><h2>करेंट अफेयर्स — '+e(label)+'</h2><p>apnaemitra.in | निःशुल्क अध्ययन सामग्री</p>']
    for day in days:
        parts.append('<h2>'+e(day['date'])+' — महत्वपूर्ण समाचार</h2>')
        for i,f in enumerate(day['facts'],1): parts.append(f'<p>{i}. {e(f["text"])}<br><a href="{e(f["url"])}">आधिकारिक स्रोत</a></p>')
        parts.append('<h2>बहुविकल्पीय प्रश्न</h2>')
        for i,q in enumerate(day['mcq'],1):
            parts.append(f'<section><b>{i}. {e(q["question"])}</b><ol type="A">'+''.join('<li>'+e(o)+'</li>' for o in q['options'])+'</ol><p>उत्तर: '+e(q['options'][q['answer']])+' — '+e(q['explanation'])+f' (स्रोत तथ्य {q["fact"]+1})</p></section>')
    HTML(string='<html lang="hi"><meta charset="utf-8"><style>@page{size:A4;margin:18mm;@bottom-center{content:counter(page)}}body{font-family:"Noto Sans Devanagari",sans-serif;font-size:11pt;line-height:1.55;color:#182c43}h1,h2{color:#174c70}section{break-inside:avoid}a{color:#174c70}</style>'+''.join(parts)+'</html>').write_pdf(path)

def upload(path,label):
    base=os.environ['SUPABASE_URL'].rstrip('/'); key=os.environ['SUPABASE_SERVICE_ROLE_KEY']
    import re
    if not re.fullmatch(r'https://[a-z0-9]+\.supabase\.co',base): raise ValueError('Invalid Supabase URL')
    import hashlib
    data=path.read_bytes(); digest=hashlib.sha256(data).hexdigest()[:16]
    if len(data)>10*1024*1024: raise ValueError('PDF exceeds 10 MB')
    obj=f'currentAffairs/{path.stem}-{digest}.pdf'; url=base+'/storage/v1/object/public/portal-pdfs/'+obj
    r=requests.post(base+'/storage/v1/object/portal-pdfs/'+obj,data=data,headers={'apikey':key,'Authorization':'Bearer '+key,'Content-Type':'application/pdf','x-upsert':'false'},timeout=60,allow_redirects=False)
    if r.status_code not in (200,201):
        if r.status_code not in (400,409) or 'already exists' not in r.text.lower(): raise RuntimeError(f'Storage HTTP {r.status_code}')
    insert([dict(id=str(uuid.uuid5(uuid.NAMESPACE_URL,'apna-study:'+label)),category='currentAffairs',status='draft',title='हिंदी करेंट अफेयर्स '+label,description='संपादकीय सत्यापन वाली अध्ययन सामग्री और MCQ। PDF में स्रोत शामिल हैं।',official_url='',file_path=obj,file_url=url)])

def main():
    p=argparse.ArgumentParser(); p.add_argument('--write',action='store_true'); p.add_argument('--input',default='study-data'); a=p.parse_args()
    ROOT.mkdir(exist_ok=True); groups=defaultdict(list); seen=set()
    for f in sorted(Path(a.input).glob('*.json')):
        day=json.loads(f.read_text()); date=validate(day)
        if date in seen: raise ValueError('Duplicate date')
        seen.add(date); groups[('daily',str(date))].append(day); y,w,_=date.isocalendar(); groups[('weekly',f'{y}-W{w:02}')].append(day); groups[('monthly',date.strftime('%Y-%m'))].append(day)
    import calendar
    for (kind,label),days in sorted(groups.items()):
        expected=1 if kind=='daily' else 7 if kind=='weekly' else calendar.monthrange(*map(int,label.split('-')))[1]
        if len(days)!=expected: print('Incomplete period, skipped:',label); continue
        path=ROOT/f'{kind}-{label}.pdf'; render(sorted(days,key=lambda d:d['date']),label,path)
        if a.write: upload(path,label)
    print('Verified input days:',len(seen))
if __name__=='__main__': main()
