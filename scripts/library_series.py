"""Static study-series integration; uses existing published-only SEO snapshot, no DB writes."""
import html
import json
import re
from pathlib import Path
from urllib.parse import urlsplit, unquote
from uuid import UUID
from content_safety import public_pdf

CATALOG = '/study-material/library/'
MARKER = '<meta name="apnaemitra-library" content="managed-v1">'
SLUG = re.compile(r'[a-z0-9]+(?:-[a-z0-9]+)*')
# Existing portal content validator remains authoritative; library links narrower by design.
PDF_HOST = 'nldekfmoswqecdvydoee.supabase.co'
PDF_PREFIX = '/storage/v1/object/public/portal-pdfs/'
MANIFEST = 'data/library-series.json'

def e(value):
    return html.escape(str(value or ''), quote=True)

def text_field(obj, name, max_len):
    v = obj.get(name)
    if not isinstance(v, str) or not v.strip() or len(v) > max_len:
        raise ValueError('Invalid library field: '+name)
    return v.strip()

def safe_library_pdf(value):
    v = public_pdf(value)
    if not v: return ''
    p = urlsplit(v)
    path = unquote(p.path)
    if p.hostname != PDF_HOST or p.query or p.fragment or not path.startswith(PDF_PREFIX):
        return ''
    if not path.lower().endswith('.pdf') or any(x in ('.','..','') for x in path[len(PDF_PREFIX):].split('/')):
        return ''
    if re.search(r'[\\\x00-\x1f\x7f]', path): return ''
    return v

def load_series(root):
    file = Path(root)/MANIFEST
    if not file.exists(): return []
    raw = json.loads(file.read_text(encoding='utf-8'))
    if not isinstance(raw,dict) or raw.get('version') != 1 or not isinstance(raw.get('series'),list):
        raise ValueError('Invalid library manifest')
    slugs=set(); series=[]
    for s in raw['series']:
        slug=text_field(s,'slug',60)
        if not SLUG.fullmatch(slug) or slug=='library' or slug in slugs: raise ValueError('Invalid/duplicate library slug')
        slugs.add(slug)
        for field,length in [('title',130),('seo_title',70),('exam',60),('description',155)]:
            text_field(s,field,length)
        if type(s.get('enabled')) is not bool or type(s.get('year')) is not int or not 2000<=s['year']<=2100:
            raise ValueError('Invalid library status/year')
        vs=s.get('volumes')
        if not isinstance(vs,list) or not 1<=len(vs)<=30: raise ValueError('Invalid volumes')
        used=set()
        for v in vs:
            text_field(v,'title',130); text_field(v,'description',250)
            uid=v.get('record_id'); url=v.get('approved_file_url')
            if uid is None and url is None: continue
            if not isinstance(uid,str) or str(UUID(uid)) != uid or uid in used or not safe_library_pdf(url):
                raise ValueError('Invalid or duplicate approved PDF record')
            used.add(uid)
        series.append(s)
    return series

def series_path(slug):
    return '/study-material/'+slug+'/'

def managed_paths(root):
    # Only inspect one level of study-material, never touch other custom directories.
    root=Path(root)
    return sorted('/study-material/'+p.parent.name+'/' for p in (root/'study-material').glob('*/index.html')
                  if SLUG.fullmatch(p.parent.name) and MARKER in p.read_text(encoding='utf-8'))

def resolve(s, entries):
    if not s['enabled']: return None
    # IDs, not fuzzy titles or category guesses, bind a volume to a specific reviewed record.
    byid={str(row.get('id')):(row,path) for row,path in entries}
    result=[]
    for v in s['volumes']:
        found=byid.get(v.get('record_id'))
        if not found: return None
        row,path=found
        pdf=safe_library_pdf(row.get('file_url'))
        # Live SEO fetch already filters published; status omitted in existing snapshot schema.
        if row.get('status','published')!='published' or row.get('category')!='books' or not pdf or pdf!=v.get('approved_file_url'):
            return None
        if not re.fullmatch(r'/updates/[a-zA-Z0-9-]+\.html',path): return None
        result.append((v,pdf,path))
    if len({x[1] for x in result}) != len(result): return None
    return result

def cards(s, volumes=None):
    out=[]
    for i,v in enumerate(s['volumes'],1):
        resolved=volumes[i-1] if volumes is not None else None
        actions=(f'<a class="dl-primary" href="{e(resolved[1])}" target="_blank" rel="noopener noreferrer">PDF खोलें / डाउनलोड</a><a class="dl-details" href="{e(resolved[2])}">विवरण पढ़ें</a>' if resolved else '<span class="dl-disabled" aria-disabled="true">समीक्षा के बाद उपलब्ध</span>')
        out.append(f'<li class="dl-card"><span class="dl-volume">खंड {i:02d}</span><h2>{e(v["title"])}</h2><p>{e(v["description"])}</p><div class="dl-actions">{actions}</div></li>')
    return '<ul class="dl-grid">'+''.join(out)+'</ul>'

def series_body(s, volumes=None, preview=False):
    return f'''<div class="dl-shell"><section class="dl-hero"><p class="dl-kicker">Apna eMitra Digital Library</p><h1>{e(s["title"])}</h1><p>{e(s["description"])}</p><div class="dl-facts"><span>{len(s["volumes"])} खंड</span><span>हिंदी अध्ययन सामग्री</span><span>{e(s["exam"])}</span></div><a class="dl-hero-link" href="#volumes">विषयवार पुस्तकें देखें</a></section>{'<p class="notice">Staging preview — कोई PDF प्रकाशित नहीं है। बटन समीक्षा एवं अनुमति के बाद सक्रिय होंगे।</p>' if preview else ''}<section id="volumes" aria-label="अध्ययन सामग्री"><div class="dl-section-head"><h2>विषयवार PDF</h2><p>अपने विषय से शुरू करें और नियमित अभ्यास करें।</p></div>{cards(s,volumes)}</section><section class="dl-study"><h2>कैसे पढ़ें?</h2><ol><li>सबसे पहले SSC के मूल सिलेबस से अपने विषय मिलाएँ।</li><li>नोट्स पढ़ने के बाद MCQ हल करें और त्रुटि सूची बनाएँ।</li><li>समयबद्ध मॉक और रिवीजन से तैयारी जाँचें।</li></ol><a href="https://ssc.gov.in/" rel="noopener noreferrer">SSC का आधिकारिक पोर्टल</a></section><p class="dl-note">स्वतंत्र अध्ययन सामग्री, आधिकारिक SSC प्रश्नपत्र नहीं। परीक्षा की नवीनतम जानकारी मूल विभाग से जाँचें।</p></div>'''

def catalog_body(series, preview=False):
    cards=[]
    for s in series:
        path='#series' if preview else series_path(s['slug'])
        cards.append(f'<li class="dl-card"><span class="dl-volume">{e(s["exam"])} · {s["year"]}</span><h2>{e(s["title"])}</h2><p>{e(s["description"])}</p><a class="dl-primary" href="{e(path)}">श्रृंखला देखें</a></li>')
    return '<div class="dl-shell"><section class="dl-hero"><p class="dl-kicker">Apna eMitra</p><h1>परीक्षा आधारित Digital Library</h1><p>परीक्षा के अनुसार अध्ययन सामग्री और PDF श्रृंखलाएँ चुनें।</p></section><section><h2>पुस्तक श्रृंखलाएँ</h2><ul class="dl-grid">'+''.join(cards)+'</ul></section></div>'

def build_library(root, entries, urls, layout):
    root=Path(root)
    manifest=load_series(root)
    prior=managed_paths(root)
    if not manifest and not prior: return ''
    active=[]
    planned={CATALOG: None}
    for s in manifest:
        path=series_path(s['slug'])
        planned[path]=None
        result=resolve(s,entries)
        if result is not None:
            active.append(s)
            planned[path]=(s['title'],s['description'],series_body(s,result),s['seo_title'])
    # Keep former URLs safe when disabled or removed. No old cached PDF links in rebuilt page.
    for path in prior: planned.setdefault(path,None)
    if active:
        planned[CATALOG]=('परीक्षा आधारित Digital Library','Apna eMitra की परीक्षा अनुसार प्रकाशित हिंदी पुस्तक श्रृंखलाएँ और विषयवार PDF।',catalog_body(active),'Digital Library: Exam Wise Hindi PDFs')
    for path,data in planned.items():
        f=root/path.lstrip('/')/'index.html'
        if f.exists() and MARKER not in f.read_text(encoding='utf-8'):
            raise ValueError('Refusing overwrite of unmanaged library path: '+path)
    for path,data in planned.items():
        f=root/path.lstrip('/')/'index.html'
        if data:
            title,desc,body,seo=data
            page=layout(title,desc,path,body,category='study-material',seo_title=seo)
            urls.append((path,None))
        else:
            page=layout('अध्ययन श्रृंखला अभी उपलब्ध नहीं है','वर्तमान प्रकाशित अध्ययन सामग्री देखें।',path,'<h1>अध्ययन श्रृंखला अभी उपलब्ध नहीं है</h1><p>स्वीकृत होने तक इस पेज पर डाउनलोड उपलब्ध नहीं हैं। <a href="/study-material/">अध्ययन सामग्री देखें</a>।</p>',robots='noindex, follow',category='study-material')
        page=page.replace('</head>',MARKER+'<link rel="stylesheet" href="/assets/library-series.css"></head>',1)
        f.parent.mkdir(parents=True,exist_ok=True)
        f.write_text(page,encoding='utf-8')
    return '<section aria-label="परीक्षा आधारित पुस्तक श्रृंखला"><h2>Digital Library</h2><p><a href="'+CATALOG+'">परीक्षा अनुसार प्रकाशित PDF श्रृंखला देखें</a></p></section>' if active else ''
