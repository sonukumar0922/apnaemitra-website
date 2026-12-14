"""Read-only daily source discovery. Never accesses Supabase or publishes content."""
import argparse
from datetime import datetime
from html import escape
import json
from pathlib import Path
import re
import sys
from zoneinfo import ZoneInfo
from urllib.parse import urlsplit
import requests
from defusedxml.common import DefusedXmlException
from defusedxml import ElementTree as ET
from auto_content import validate_source, fetch, extract, extract_feed, allowed, normalize_title

ROOT = Path(__file__).resolve().parent
# The national English RSS endpoint is listed by PIB itself. Used only here,
# not in sources.json (which is also consumed by the existing draft writer).
PIB = {
    'name': 'PIB National RSS (English)',
    'url': 'https://pib.gov.in/RssMain.aspx?ModId=6&Lang=1&Regid=1',
    'hosts': ['pib.gov.in', 'www.pib.gov.in'],
    'enabled': True, 'kind': 'news', 'format': 'rss',
}
PILOT = {'SBI Careers', PIB['name']}
CATEGORY = {'jobs':'भर्तियाँ','admitCards':'एडमिट कार्ड','results':'रिजल्ट',
            'currentAffairs':'करेंट अफेयर्स','books':'किताबें/PDF','emitraForms':'फॉर्म'}

def source_list(scope):
    sources=json.loads((ROOT/'sources.json').read_text(encoding='utf-8'))+[PIB]
    return [s for s in sources if s.get('enabled') and (scope=='all' or s['name'] in PILOT)]

def safe_candidates(rows, source):
    for row in rows:
        if (row.get('status')!='draft' or row.get('category') not in CATEGORY
                or not allowed(row.get('official_url'), source['hosts'])):
            continue
        title=str(row.get('title','')).strip()
        if not title or len(title)>180: continue
        cutoff=str(row.get('last_date') or '')
        if not re.fullmatch(r'\d{4}-\d{2}-\d{2}',cutoff): cutoff=''
        yield {'title':title,'category':row['category'],'source_name':source['name'],
               'source_url':row['official_url'],'last_date':cutoff or None,
               'status':'needs_editor_review'}

def collect_review(sources, fetcher=fetch):
    cache={}; reports=[]; leads=[]; urls=set(); names=set()
    for s in sources:
        status={'name':s['name'],'url':s['url'],'status':'unavailable','count':0}
        try:
            validate_source(s)
            raw,base=fetcher(s['url'],s['hosts'],cache=cache)
            rows=extract_feed(raw,s,base) if s.get('format')=='rss' else extract(raw,s,base)
            usable=list(safe_candidates(rows,s))[:20]
            for item in usable:
                key=(item['category'],normalize_title(item['title']))
                if item['source_url'] in urls or key in names: continue
                urls.add(item['source_url']);names.add(key);leads.append(item)
            status.update(status='candidates' if usable else 'no_matching_notices',count=len(usable))
        except (requests.RequestException,ValueError,KeyError,ET.ParseError,DefusedXmlException) as exc:
            status['reason']=type(exc).__name__+': '+str(exc)[:180]
        reports.append(status)
    return {'generated_at_ist':datetime.now(ZoneInfo('Asia/Kolkata')).isoformat(),
            'mode':'read_only_editor_review','sources':reports,'candidates':leads,
            'published':False,'instructions':'मूल सरकारी स्रोत पढ़कर ही सत्यापित जानकारी प्रकाशित करें।'}

def render_html(report):
    e=lambda v:escape(str(v),quote=True)
    def link(url,label):
        # Report content is untrusted; only exact validated official URLs supplied by collection.
        p=urlsplit(url)
        if p.scheme!='https' or p.username or p.password or not p.hostname: return e(label)
        return f'<a href="{e(url)}" target="_blank" rel="noopener noreferrer">{e(label)}</a>'
    health=''.join(f'<tr><td>{link(s["url"],s["name"])}</td><td>{e(s["status"])}</td><td>{s["count"]}</td><td>{e(s.get("reason",""))}</td></tr>' for s in report['sources'])
    cards=[]
    for key,label in CATEGORY.items():
        rows=[r for r in report['candidates'] if r['category']==key]
        if not rows: continue
        items=''.join(f'<li><strong>{e(r["title"])}</strong><p>{e(r["source_name"])} · अंतिम तारीख: {e(r.get("last_date") or "मूल सूचना पर जांचें")}</p>{link(r["source_url"],"मूल सरकारी सूचना खोलें")} <small>समीक्षा बाकी</small></li>' for r in rows)
        cards.append(f'<section><h2>{label} ({len(rows)})</h2><ol>{items}</ol></section>')
    return f'''<!doctype html><html lang="hi"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><meta name="robots" content="noindex,nofollow"><title>Apna eMitra — दैनिक संपादकीय समीक्षा</title>
<style>body{{font:16px system-ui,sans-serif;color:#132b44;background:#f5f7fa;max-width:900px;margin:auto;padding:16px}}header,section{{background:white;border:1px solid #dbe3ea;border-radius:12px;padding:16px;margin:12px 0}}h1{{font-size:24px}}h2{{font-size:19px}}a{{color:#075985}}li{{padding:10px;border-bottom:1px solid #e2e8f0;overflow-wrap:anywhere}}p{{margin:5px 0}}small{{color:#9a3412}}.scroll{{overflow:auto}}table{{width:100%;border-collapse:collapse}}td,th{{padding:8px;text-align:left;border-bottom:1px solid #ddd;overflow-wrap:anywhere}}</style>
<header><h1>Apna eMitra — दैनिक संपादकीय समीक्षा</h1><p>{e(report["generated_at_ist"])}</p><p>कुल संभावित सूचनाएँ: {len(report["candidates"])}</p><p><strong>केवल समीक्षा हेतु। खुद से प्रकाशित नहीं।</strong> मूल विज्ञापन, तारीख, पात्रता, शुल्क और स्रोत की पुष्टि आवश्यक है।</p></header>
{''.join(cards) or '<section>कोई योग्य सूचना नहीं मिली। इसका अर्थ यह नहीं कि कोई भर्ती उपलब्ध नहीं है।</section>'}
<section><h2>स्रोतों की स्थिति</h2><div class="scroll"><table><thead><tr><th>स्रोत</th><th>स्थिति</th><th>संख्या</th><th>कारण</th></tr></thead><tbody>{health}</tbody></table></div></section><footer>आवेदन से सफलता तक · कोई निजी दस्तावेज या डेटाबेस अपडेट नहीं।</footer></html>'''

def main():
    p=argparse.ArgumentParser()
    p.add_argument('--scope', choices=['pilot','all'], default='pilot')
    p.add_argument('--output', type=Path, default=Path('daily-review'))
    args=p.parse_args()
    report=collect_review(source_list(args.scope))
    args.output.mkdir(parents=True,exist_ok=True)
    (args.output/'review.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    (args.output/'review.html').write_text(render_html(report),encoding='utf-8')
    print(f"{len(report['candidates'])} candidates; {len(report['sources'])} sources checked; no publication")
    for s in report['sources']: print(s['name'],s['status'],s['count'],s.get('reason',''))
    return 1 if not report['sources'] or all(s['status']=='unavailable' for s in report['sources']) else 0

if __name__=='__main__': sys.exit(main())
