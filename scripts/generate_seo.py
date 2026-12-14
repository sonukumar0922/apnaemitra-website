#!/usr/bin/env python3
"""Build static, crawlable pages from published public content only."""
import argparse, html, json, os, re
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo
from content_safety import official_url, public_pdf, expired, fetch_published, RECRUITMENT

ROOT=Path(__file__).resolve().parents[1]
UPDATES_DIR=ROOT/'updates'
BASE_URL='https://apnaemitra.in'
TODAY_IST=datetime.now(ZoneInfo('Asia/Kolkata')).date().isoformat()
PUBLIC_KEY='sb_publishable_daAJCobNvEO5i8QPfhFA1A_V0YP0yCY'
PAGES={
 'latest-jobs':('नवीनतम सरकारी नौकरियाँ','jobs'),
 'rajasthan-jobs':('राजस्थान सरकारी भर्तियाँ','rajasthan'),
 'admit-card':('एडमिट कार्ड','admitCards'),
 'results':('परीक्षा परिणाम','results'),
 'current-affairs':('करेंट अफेयर्स हिंदी','currentAffairs'),
 'study-material':('किताबें, नोट्स और PDF','study'),
 'services':('ऑनलाइन ई-मित्र एवं सरकारी सेवाएँ','services'),
 'exam-preparation':('प्रतियोगी परीक्षा तैयारी','prep'),
}
def e(x): return html.escape(str(x or ''),quote=True)
def make_slug(title,item_id):
    clean=re.sub(r'[^a-zA-Z0-9]+','-',str(title or '').lower()).strip('-') or 'update'
    uid=re.sub(r'[^a-zA-Z0-9]','',str(item_id or ''))[:8]
    return f'{clean[:60]}-{uid}' if uid else clean[:60]

def nav():
    return '<nav aria-label="मुख्य नेविगेशन"><a href="/">होम</a> '+''.join(f'<a href="/{p}/">{e(t)}</a> ' for p,(t,_) in PAGES.items())+'</nav>'
def layout(title,description,path,body,schema=None,robots='index, follow'):
    data=json.dumps(schema,ensure_ascii=False).replace('</','<\\/') if schema else ''
    schema_tag=f'<script type="application/ld+json">{data}</script>' if schema else ''
    return f'''<!doctype html><html lang="hi"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{e(title)} | Apna eMitra</title><meta name="description" content="{e(description[:155])}"><meta name="robots" content="{robots}"><link rel="canonical" href="{BASE_URL}{e(path)}"><meta property="og:title" content="{e(title)} | Apna eMitra"><meta property="og:description" content="{e(description[:155])}"><meta property="og:url" content="{BASE_URL}{e(path)}"><meta property="og:image" content="{BASE_URL}/apnaemitralogo.png"><link rel="icon" href="/apnaemitralogo.png"><link rel="stylesheet" href="/assets/content-pages.css">{schema_tag}</head><body><header><a href="/" class="brand"><img width="40" height="40" src="/apnaemitralogo.png" alt="">Apna <span>eMitra</span></a><p>आवेदन से सफलता तक</p></header>{nav()}<main>{body}</main><footer>Apna eMitra स्वतंत्र शैक्षणिक मंच है, सरकारी वेबसाइट नहीं। आवेदन से पहले विभाग की मूल सूचना पढ़ें। <a href="/privacy.html">गोपनीयता नीति</a></footer></body></html>'''

def render_individual_page(item,slug):
    title=str(item.get('title') or 'अपडेट')
    cat=item.get('category')
    org=item.get('organization') or ''
    desc=str(item.get('description') or 'सटीक पात्रता और तिथियों की पुष्टि मूल स्रोत पर करें।')
    source=official_url(item.get('official_url'))
    pdf=public_pdf(item.get('file_url'))
    date=str(item.get('created_at') or TODAY_IST)[:10]
    path=f'/updates/{slug}.html'
    # Existing records have no independently verified date/employer/application data. Use Article,
    # never imply eligibility for the active jobs rich result.
    schema={'@context':'https://schema.org','@type':'Article','headline':title,'description':desc[:300],'datePublished':date,'mainEntityOfPage':BASE_URL+path,'publisher':{'@type':'Organization','name':'Apna eMitra','url':BASE_URL}}
    fields=''.join(f'<dt>{label}</dt><dd>{e(item[key])}</dd>' for label,key in [('विभाग','organization'),('योग्यता','qualification'),('अंतिम तिथि','last_date'),('फीस','fee')] if item.get(key))
    msg='आवेदन की अंतिम तिथि समाप्त हो सकती है। नया आधिकारिक नोटिस देखें।' if cat=='jobs' and expired(item.get('last_date')) else 'मूल सूचना से पात्रता, शुल्क और महत्वपूर्ण तिथियों की पुष्टि करें।'
    if cat in RECRUITMENT and not source: msg='मूल आधिकारिक लिंक की पुष्टि बाकी है। इस सूचना के आधार पर आवेदन या भुगतान न करें। संबंधित भर्ती बोर्ड पर जाएँ।'
    links=(f'<a class="button" href="{e(source)}" target="_blank" rel="noopener noreferrer">आधिकारिक स्रोत देखें</a>' if source else '')+(f'<a class="button green" href="{e(pdf)}" target="_blank" rel="noopener noreferrer">सार्वजनिक PDF / संसाधन</a>' if pdf else '')
    if item.get('file_url') and not pdf: links+='<p>इस PDF का सार्वजनिक लिंक अभी उपलब्ध नहीं है।</p>'
    body=f'<article><p class="eyebrow">Apna eMitra • {e(date)}</p><h1>{e(title)}</h1><p class="notice">{e(msg)}</p><dl>{fields}</dl><p class="description">{e(desc)}</p><div class="actions">{links}<a class="button secondary" href="/#official-portals">भर्ती बोर्ड और सरकारी पोर्टल</a><a class="button secondary" href="/exam-preparation/">परीक्षा की तैयारी</a></div><p>नई आवेदन, दस्तावेज़ अपलोड और भुगतान सेवाएँ बंद हैं।</p></article>'
    return layout(title,desc,path,body,schema)
def match(item,group):
    c=item.get('category')
    if group=='rajasthan': return c=='jobs' and bool(re.search(r'rajasthan|rssb|rpsc|rsmssb|राजस्थान',str(item.get('title',''))+' '+str(item.get('organization','')),re.I))
    if group=='study': return c in ('currentAffairs','books')
    if group=='services': return c in ('schemes','documents','emitraForms')
    return c==group
def build(items):
    UPDATES_DIR.mkdir(exist_ok=True)
    existing={}
    for f in sorted(UPDATES_DIR.glob('*.html')):
        existing.setdefault(f.stem.rsplit('-',1)[-1],f.stem)
    entries=[]; urls=[('/',TODAY_IST),('/privacy.html',TODAY_IST)]
    for item in items:
        uid=str(item.get('id') or '')
        if not re.fullmatch(r'[0-9a-fA-F-]{36}',uid): raise ValueError('Invalid record ID')
        slug=existing.get(uid[:8],make_slug(item.get('title'),uid))
        if not re.fullmatch(r'[a-zA-Z0-9-]+',slug): raise ValueError('Unsafe slug')
        path=f'/updates/{slug}.html'
        (UPDATES_DIR/(slug+'.html')).write_text(render_individual_page(item,slug),encoding='utf-8')
        entries.append((item,path))
        urls.append((path,str(item.get('updated_at') or item.get('created_at') or TODAY_IST)[:10]))
    # Do not silently delete older files or rewrite them without positive knowledge of their identity.
    for page,(title,group) in PAGES.items():
        cards=[]
        for item,path in entries:
            if not match(item,group): continue
            suffix=' • अंतिम तिथि बीत चुकी है' if item.get('category')=='jobs' and expired(item.get('last_date')) else ''
            if item.get('category') in RECRUITMENT and not official_url(item.get('official_url')): suffix+=' • आधिकारिक लिंक की पुष्टि बाकी'
            cards.append(f'<li><a href="{e(path)}">{e(item.get("title"))}</a><small>{e(str(item.get("created_at") or "")[:10]+suffix)}</small></li>')
        if group=='prep':
            cards=['<li><strong>SSC / रेलवे / बैंकिंग:</strong> मूल सिलेबस देखें। रोज गणित, रीजनिंग, भाषा और सामान्य ज्ञान का अभ्यास करें।</li>','<li><strong>राजस्थान CET, REET, RPSC, RSSB:</strong> बोर्ड का नोटिफिकेशन, विषयवार पाठ्यक्रम और राजस्थान GK पढ़ें।</li>','<li><a href="/current-affairs/">करेंट अफेयर्स</a> तथा <a href="/study-material/">अध्ययन सामग्री</a>। NCERT की <a href="https://ncert.nic.in/textbook.php">मूल किताबें</a> देखें।</li>','<li>साप्ताहिक पुनरावृत्ति, पिछले प्रश्नपत्र और गलत उत्तरों की नोटबुक बनाएँ।</li>']
        if group=='services': cards.append('<li><a href="https://emitra.rajasthan.gov.in/">राजस्थान ई-मित्र</a> · <a href="https://sso.rajasthan.gov.in/">SSO</a> · <a href="https://digilocker.gov.in/">DigiLocker</a> — व्यक्तिगत जानकारी केवल मूल सरकारी पोर्टल पर दें।</li>')
        body=f'<h1>{e(title)}</h1><p>मूल आधिकारिक जानकारी की पुष्टि करें। नवीनतम प्रकाशित सामग्री नीचे है।</p><ul class="cards">{"".join(cards) or "<li>नई सत्यापित सामग्री आने पर यहाँ उपलब्ध होगी।</li>"}</ul>'
        directory=ROOT/page; directory.mkdir(exist_ok=True);(directory/'index.html').write_text(layout(title,title+' — Apna eMitra',f'/{page}/',body),encoding='utf-8');urls.append((f'/{page}/',TODAY_IST))
    (ROOT/'sitemap.xml').write_text('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'+''.join(f'<url><loc>{BASE_URL}{e(p)}</loc><lastmod>{e(d)}</lastmod></url>\n' for p,d in urls)+'</urlset>\n',encoding='utf-8')
    print(f'Built {len(entries)} detail pages, {len(PAGES)} category pages, {len(urls)} sitemap entries')
def main():
    a=argparse.ArgumentParser();a.add_argument('--input',help='Local snapshot of public published rows only, for offline build');args=a.parse_args()
    if args.input: items=json.loads(Path(args.input).read_text())
    else:
        import requests
        items=fetch_published(requests,os.environ.get('SUPABASE_URL','https://nldekfmoswqecdvydoee.supabase.co').strip().rstrip('/'),PUBLIC_KEY)
    if not isinstance(items,list) or not items: raise ValueError('Empty response: refuse to replace website output')
    build(items)
if __name__=='__main__':main()
