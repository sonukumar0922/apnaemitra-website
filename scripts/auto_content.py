import argparse, json, os, re, sys, uuid, time
from pathlib import Path
from urllib.parse import urljoin, urlsplit, urldefrag
from urllib.robotparser import RobotFileParser
import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry
from defusedxml import ElementTree as ET
from defusedxml.common import DefusedXmlException
from bs4 import BeautifulSoup

ROOT = Path(__file__).resolve().parent
AGENT = 'ApnaEMitraNoticeBot/1.0 (+https://apnaemitra.in/)'
SESSION = requests.Session()
SESSION.headers['User-Agent'] = AGENT
SESSION.mount('https://', HTTPAdapter(max_retries=Retry(total=1, connect=1, read=1, status=1, status_forcelist=(500,502,503,504), backoff_factor=1, respect_retry_after_header=False, raise_on_status=False)))

def allowed(url, hosts):
    p = urlsplit(url)
    return p.scheme == 'https' and p.hostname in hosts and not p.username and not p.password and p.port in (None,443)

def fetch(url, hosts, guard=None):
    if not allowed(url, hosts): raise ValueError('Unapproved URL')
    for _ in range(4):
        if guard: guard(url)
        r = SESSION.get(url, timeout=(8,15), allow_redirects=False, stream=True)
        with r:
            if r.is_redirect:
                url = urljoin(url, r.headers['Location'])
                if not allowed(url, hosts): raise ValueError('Unapproved redirect')
                continue
            r.raise_for_status()
            data = bytearray()
            for chunk in r.iter_content(65536):
                data.extend(chunk)
                if len(data)>5_000_000: raise ValueError('Response too large')
            return bytes(data), url
    raise ValueError('Too many redirects')

def classify(t):
    t=t.casefold()
    if re.search(r'answer key|उत्तर कुंजी|corrigendum|addendum|fraud|calendar|syllabus|time table|interview schedule|document verification|shortlisted',t): return None
    if re.search(r'\bresults?\b|परिणाम|परीक्षा फल',t): return 'results'
    if re.search(r'admit card|call letter|admission certificate|प्रवेश पत्र',t): return 'admitCards'
    if re.search(r'examination notification|notification for common recruitment|recruitment advertisement|advertisement no\.?|direct recruitment|भर्ती विज्ञापन',t): return 'jobs'
    return None

def extract(html, source, base):
    soup=BeautifulSoup(html,'html.parser')
    seen=set()
    for a in soup.select('a[href]'):
        if a.find_parent(['nav','footer','header']): continue
        title=' '.join(a.stripped_strings)
        if not 20<=len(title)<=150: continue
        url=urldefrag(urljoin(base,a['href']))[0]
        if not allowed(url,source['hosts']) or url==base or url in seen: continue
        kind=source.get('kind','jobs')
        path=urlsplit(url).path.lower()
        if kind=='news':
            if not re.search(r'/(?:pressrelease|pressreleases|pressrel)[^/]*\.aspx$',path) or not re.search(r'(?:^|&)prid=\d+',urlsplit(url).query,re.I): continue
            cat='currentAffairs'
        elif kind=='books':
            if not path.endswith('.pdf') or not re.search(r'textbook|book|chapter|पुस्तक|पाठ्य|कक्षा',title,re.I): continue
            cat='books'
        elif kind=='forms':
            if not path.endswith('.pdf') or not re.search(r'form|application|affidavit|आवेदन|प्रपत्र|शपथ|फॉर्म',title,re.I): continue
            cat='emitraForms'
        else:
            cat=classify(title)
            if not cat or not re.search(r'20\d{2}|CRP[-– ]|Advertisement No',title,re.I): continue
        seen.add(url)
        key=str(uuid.uuid5(uuid.NAMESPACE_URL,url))
        yield dict(id=key,category=cat,status='draft',title=title,organization=source['name'],description={'news':'सरकारी प्रेस विज्ञप्ति का संदर्भ। परीक्षा हेतु महत्वपूर्ण तथ्य मूल लेख से पढ़ें; संपादकीय सारांश अभी तैयार नहीं है।','books':'आधिकारिक अध्ययन सामग्री का लिंक। संस्करण और उपयोग की शर्तें मूल स्रोत पर जांचें।','forms':'आधिकारिक फॉर्म का संभावित लिंक। वर्तमान संस्करण और पात्रता विभाग से जांचें।'}.get(kind,'आधिकारिक स्रोत से प्राप्त सूचना। आवेदन की स्थिति, पात्रता, शुल्क और तिथियां मूल नोटिफिकेशन से जांचें।'),official_url=url,file_url=url if urlsplit(url).path.lower().endswith('.pdf') else '')

def robots_guard(url, hosts, cache):
    p=urlsplit(url); origin=f'{p.scheme}://{p.netloc}'
    if origin not in cache:
        rp=RobotFileParser()
        try:
            raw,_=fetch(origin+'/robots.txt',hosts)
            if raw.lstrip().lower().startswith((b'<html',b'<!doctype')):
                raise ValueError('Invalid robots response')
            rp.parse(raw.decode('utf-8','replace').splitlines())
        except requests.HTTPError as e:
            if e.response is not None and e.response.status_code in (404,410):
                rp.parse(['User-agent: *','Disallow:'])
            else: raise
        cache[origin]=rp
    rp=cache[origin]
    if not rp.can_fetch(AGENT,url): raise ValueError('robots.txt disallows fetch')
    delay=max(2,rp.crawl_delay(AGENT) or 0)
    rate=rp.request_rate(AGENT)
    if rate: delay=max(delay,rate.seconds/rate.requests)
    if delay>30: raise ValueError('Crawl delay too long for scheduled job')
    time.sleep(delay)

def extract_feed(raw, source, base):
    root=ET.fromstring(raw)
    if root.tag != 'rss': raise ValueError('Expected RSS document')
    from html import escape
    links=[]
    for item in root.findall('./channel/item'):
        title=item.findtext('title') or ''; url=item.findtext('link') or ''
        links.append(f'<a href="{escape(url,quote=True)}">{escape(title)}</a>')
    return extract(''.join(links),source,base)

def collect():
    rows=[]; failures=0; successes=0; report=[]; cache={}
    for s in json.loads((ROOT/'sources.json').read_text()):
        if not s['enabled']: continue
        try:
            guard=lambda url: robots_guard(url,s['hosts'],cache)
            # Published RSS endpoints are intended for feed consumption. No HTML fallback.
            if s.get('format')=='rss':
                # Still honor robots restrictions; no bypass of explicit denial.
                raw,base=fetch(s['url'],s['hosts'],guard)
                found=list(extract_feed(raw,s,base))[:20]
            else:
                raw,base=fetch(s['url'],s['hosts'],guard)
                found=list(extract(raw,s,base))[:20]
            if not found: raise ValueError('No matching links; check layout / feed')
            rows.extend(found); successes+=1
            report.append(dict(source=s['name'],status='ok',count=len(found)))
            print(s['name'],len(found),'candidates')
        except (requests.RequestException,ValueError,KeyError,ET.ParseError,DefusedXmlException) as e:
            failures+=1; message=f'{type(e).__name__}: {str(e)[:200]}'
            report.append(dict(source=s['name'],status='skipped',error=message))
            print(s['name'],'SKIPPED',message,file=sys.stderr)
    Path('source-report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
    return list({r['id']:r for r in rows}.values()),successes,failures

def normalize_title(t):
    return re.sub(r'\s+', ' ', re.sub(r'[^\w\s\u0900-\u097F]', ' ', str(t or '').casefold())).strip()

def archive_expired_jobs(db, endpoint):
    from datetime import datetime
    from zoneinfo import ZoneInfo
    today_ist = datetime.now(ZoneInfo('Asia/Kolkata')).date().isoformat()
    r = db.get(endpoint, params={'select': 'id,title,last_date', 'status': 'eq.published', 'last_date': f'lt.{today_ist}', 'limit': 100}, timeout=20, allow_redirects=False)
    if r.status_code != 200:
        print(f'Archive check skipped: HTTP {r.status_code}', file=sys.stderr)
        return 0
    expired = [x for x in r.json() if x.get('last_date')]
    archived_count = 0
    for item in expired:
        patch = db.patch(endpoint, params={'id': 'eq.' + str(item['id'])}, json={'status': 'archived'}, headers={'Prefer': 'return=minimal'}, timeout=20, allow_redirects=False)
        if patch.status_code in (200, 204):
            archived_count += 1
            print('Auto-archived expired item:', item.get('title'))
    return archived_count

def insert(rows, do_archive=False):
    base=os.environ['SUPABASE_URL'].rstrip('/')
    if not re.fullmatch(r'https://[a-z0-9]+\.supabase\.co',base): raise ValueError('Invalid Supabase URL')
    key=os.environ['SUPABASE_SERVICE_ROLE_KEY']
    headers={'apikey':key,'Authorization':'Bearer '+key}
    endpoint=base+'/rest/v1/portal_content'
    with requests.Session() as db:
        db.headers.update(headers)
        if do_archive:
            archive_expired_jobs(db, endpoint)
        existing_res = db.get(endpoint, params={'select': 'title,official_url,file_url', 'limit': 1000}, timeout=20, allow_redirects=False)
        if existing_res.status_code != 200:
            raise RuntimeError(f'Existing records fetch failed: HTTP {existing_res.status_code}')
        existing_rows = existing_res.json()
        known_urls = {x.get('official_url') for x in existing_rows if x.get('official_url')} | {x.get('file_url') for x in existing_rows if x.get('file_url')}
        known_titles = {normalize_title(x.get('title')) for x in existing_rows if x.get('title')}
        inserted_count = 0
        for row in rows:
            norm_t = normalize_title(row.get('title'))
            if row.get('official_url') in known_urls or (row.get('file_url') and row.get('file_url') in known_urls) or norm_t in known_titles:
                continue
            r=db.post(endpoint,params={'on_conflict':'id'},json=row,headers={'Prefer':'resolution=ignore-duplicates,return=minimal'},timeout=20,allow_redirects=False)
            if r.status_code not in (200,201,204): raise RuntimeError(f'Insert failed: HTTP {r.status_code}')
            known_urls.add(row.get('official_url'))
            known_titles.add(norm_t)
            inserted_count += 1
            print('Draft submitted:',row['title'])
        print(f'Total new drafts inserted: {inserted_count}')

def main():
    p=argparse.ArgumentParser()
    p.add_argument('--write',action='store_true')
    p.add_argument('--archive-expired',action='store_true')
    args=p.parse_args()
    rows,ok,fail=collect()
    Path('preview.json').write_text(json.dumps(rows,ensure_ascii=False,indent=2),encoding='utf-8')
    print(f'{len(rows)} candidates; {ok} sources successful; {fail} skipped')
    if not ok: return 1
    if args.write: insert(rows, do_archive=args.archive_expired)
    return 0
if __name__=='__main__': sys.exit(main())
