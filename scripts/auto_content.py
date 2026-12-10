import argparse, json, os, re, sys, uuid, time
from pathlib import Path
from urllib.parse import urljoin, urlsplit, urldefrag
from urllib.robotparser import RobotFileParser
import requests
from bs4 import BeautifulSoup

ROOT = Path(__file__).resolve().parent
AGENT = 'ApnaEMitraNoticeBot/1.0 (+https://apnaemitra.in/)'
SESSION = requests.Session()
SESSION.headers['User-Agent'] = AGENT

def allowed(url, hosts):
    p = urlsplit(url)
    return p.scheme == 'https' and p.hostname in hosts and not p.username and not p.password and p.port in (None,443)

def fetch(url, hosts):
    if not allowed(url, hosts): raise ValueError('Unapproved URL')
    for _ in range(4):
        r = SESSION.get(url, timeout=25, allow_redirects=False, stream=True)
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

def collect():
    rows=[]; failures=0; successes=0
    for s in json.loads((ROOT/'sources.json').read_text()):
        if not s['enabled']: continue
        try:
            p=urlsplit(s['url']); robots=f'{p.scheme}://{p.netloc}/robots.txt'
            raw,_=fetch(robots,s['hosts']); rp=RobotFileParser(); rp.parse(raw.decode('utf-8','replace').splitlines())
            if not rp.can_fetch(AGENT,s['url']): raise ValueError('robots.txt disallows fetch')
            time.sleep(max(2,rp.crawl_delay(AGENT) or 0))
            html,base=fetch(s['url'],s['hosts'])
            if not rp.can_fetch(AGENT,base): raise ValueError('redirect target disallowed')
            found=list(extract(html,s,base))[:20]
            if not found: raise ValueError('No matching links; check layout / JS rendering')
            rows.extend(found); successes+=1; print(s['name'],len(found),'candidates')
        except (requests.RequestException,ValueError,KeyError) as e:
            failures+=1; print(s['name'],'SKIPPED',type(e).__name__,str(e)[:150],file=sys.stderr)
    return list({r['id']:r for r in rows}.values()),successes,failures

def insert(rows):
    base=os.environ['SUPABASE_URL'].rstrip('/')
    if not re.fullmatch(r'https://[a-z0-9]+\.supabase\.co',base): raise ValueError('Invalid Supabase URL')
    key=os.environ['SUPABASE_SERVICE_ROLE_KEY']
    headers={'apikey':key,'Authorization':'Bearer '+key}
    endpoint=base+'/rest/v1/portal_content'
    with requests.Session() as db:
        db.headers.update(headers)
        for row in rows:
            # Exact URL, PDF URL or title match against existing manual entries.
            duplicate=False
            for field in ('official_url','file_url','title'):
                value=row.get(field) or (row['official_url'] if field=='file_url' else '')
                if not value: continue
                r=db.get(endpoint,params={'select':'id',field:'eq.'+value,'limit':1},timeout=20,allow_redirects=False)
                if r.status_code!=200: raise RuntimeError(f'Duplicate check failed: HTTP {r.status_code}')
                if r.json(): duplicate=True; break
            if duplicate: continue
            r=db.post(endpoint,params={'on_conflict':'id'},json=row,headers={'Prefer':'resolution=ignore-duplicates,return=minimal'},timeout=20,allow_redirects=False)
            if r.status_code not in (200,201,204): raise RuntimeError(f'Insert failed: HTTP {r.status_code}')
            print('Draft submitted:',row['title'])

def main():
    p=argparse.ArgumentParser(); p.add_argument('--write',action='store_true'); args=p.parse_args()
    rows,ok,fail=collect()
    Path('preview.json').write_text(json.dumps(rows,ensure_ascii=False,indent=2),encoding='utf-8')
    print(f'{len(rows)} candidates; {ok} sources successful; {fail} skipped')
    if not ok: return 1
    if args.write: insert(rows)
    return 0
if __name__=='__main__': sys.exit(main())
