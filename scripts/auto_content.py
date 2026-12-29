import argparse, json, os, re, sys, uuid, time
from pathlib import Path
from urllib.parse import urljoin, urlsplit, urldefrag, quote
import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry
from defusedxml import ElementTree as ET
from defusedxml.common import DefusedXmlException
from bs4 import BeautifulSoup
from review_report import write_review_report

ROOT = Path(__file__).resolve().parent
BOT = 'ApnaEMitraBot'
AGENT = BOT + '/1.0 (+https://apnaemitra.in/)'
SESSION = requests.Session()
SESSION.headers.update({
    'User-Agent': AGENT,
    'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
    'Accept-Language': 'en-US,en;q=0.9,hi;q=0.8',
    'Connection': 'keep-alive'
})
SESSION.mount('https://', HTTPAdapter(max_retries=Retry(total=2, connect=2, read=2, status=2, status_forcelist=(500,502,503,504), backoff_factor=1.5, respect_retry_after_header=True, raise_on_status=False)))

# Exact HTTPS authorities; malformed URLs and credentials are never accepted.
def allowed(url, hosts):
    try:
        if not isinstance(url, str) or re.search(r'[\\\x00-\x20\x7f]', url):
            return False
        p = urlsplit(url)
        return (p.scheme == 'https' and p.hostname in hosts
                and p.username is None and p.password is None
                and p.port in (None, 443)
                and p.netloc.lower() in (p.hostname, p.hostname + ':443'))
    except (ValueError, TypeError):
        return False


def validate_source(source):
    hosts = source.get('hosts')
    if not isinstance(hosts, list) or not hosts or any(
        not isinstance(host, str) or not re.fullmatch(r'[a-z0-9.-]+', host)
        or not (host.endswith(('.gov.in', '.nic.in')) or host in ('ibps.in', 'www.ibps.in', 'sbi.co.in', 'www.sbi.co.in', 'sbi.bank.in', 'www.sbi.bank.in'))
        for host in hosts
    ):
        raise ValueError('Invalid official source hosts')
    if not allowed(source.get('url'), hosts):
        raise ValueError('Invalid official source URL')
    if source.get('kind', 'jobs') not in ('jobs', 'news', 'books', 'forms'):
        raise ValueError('Invalid source kind')
    if source.get('format', 'html') not in ('html', 'rss'):
        raise ValueError('Invalid source format')


def _request(url):
    return SESSION.get(url, timeout=(15, 30), allow_redirects=False,
                       stream=True, verify=True)


def _body(response, limit):
    data = bytearray()
    for chunk in response.iter_content(65536):
        data.extend(chunk)
        if len(data) > limit:
            raise ValueError('Response too large')
    return bytes(data)


def _robots_rules(raw):
    """Parse groups, combining equally specific user-agent matches."""
    groups = []
    agents, rules = [], []
    has_rules = False
    for line in raw.decode('utf-8-sig', errors='strict').splitlines():
        line = line.split('#', 1)[0].strip()
        if ':' not in line:
            continue
        field, value = (part.strip() for part in line.split(':', 1))
        field = field.lower()
        if field == 'user-agent':
            if has_rules:
                groups.append((agents, rules))
                agents, rules, has_rules = [], [], False
            agents.append(value.lower())
        elif agents and field in ('allow', 'disallow'):
            has_rules = True
            if value:
                rules.append((field == 'allow', value))
    if agents:
        groups.append((agents, rules))
    specific = [rules for agents, rules in groups if BOT.lower() in agents]
    selected = specific or [rules for agents, rules in groups if '*' in agents]
    return [rule for rules in selected for rule in rules]


def _normalize_path(value):
    # Decode only unreserved percent escapes; retain encoded reserved bytes.
    def replace(match):
        byte = int(match.group(1), 16)
        char = chr(byte)
        return char if char in 'ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789-._~' else '%' + match.group(1).upper()
    value = quote(value, safe="/?:@!$&'()*+,;=%")
    return re.sub(r'%([0-9a-fA-F]{2})', replace, value)


def _robots_allowed(url, rules):
    p = urlsplit(url)
    target = _normalize_path((p.path or '/') + ('?' + p.query if p.query else ''))
    if len(target) > 8192:
        return False
    matches = []
    for permit, pattern in rules:
        anchored = pattern.endswith('$')
        pattern = _normalize_path(pattern[:-1] if anchored else pattern)
        # Avoid expensive backtracking on pathological patterns; fail closed.
        if len(pattern) > 2048 or pattern.count('*') > 4:
            return False
        regex = '^' + '.*'.join(re.escape(part) for part in pattern.split('*'))
        if anchored:
            regex += '$'
        if re.search(regex, target):
            matches.append((len(pattern.replace('*', '')), permit))
    return max(matches, default=(0, True))[1]


def robots_guard(url, hosts=None, cache=None):
    if hosts is None or not allowed(url, hosts):
        raise ValueError('Unapproved URL')
    if cache is None:
        cache = {}
    origin = 'https://' + urlsplit(url).netloc.lower()
    if origin not in cache:
        robots_url = origin + '/robots.txt'
        try:
            for _ in range(5):
                if not allowed(robots_url, hosts):
                    raise ValueError('Unapproved robots redirect')
                with _request(robots_url) as response:
                    if response.is_redirect:
                        robots_url = urljoin(robots_url, response.headers['Location'])
                        continue
                    if response.status_code in (404, 410):
                        cache[origin] = []
                    elif response.status_code == 200:
                        cache[origin] = _robots_rules(_body(response, 512000))
                    else:
                        raise ValueError('robots.txt unavailable: HTTP ' + str(response.status_code))
                    break
            else:
                raise ValueError('Too many robots redirects')
        except (requests.RequestException, ValueError, KeyError) as exc:
            cache[origin] = 'robots.txt unavailable: ' + type(exc).__name__ + ': ' + str(exc)[:150]
    rules = cache[origin]
    if isinstance(rules, str):
        raise ValueError(rules)
    if not _robots_allowed(url, rules):
        raise ValueError('robots.txt explicitly denies path or unsupported rule')
    return True


def fetch(url, hosts, guard=None, cache=None):
    if cache is None:
        cache = {}
    for _ in range(5):
        if not allowed(url, hosts):
            raise ValueError('Unapproved URL or redirect')
        url = requests.Request('GET', url).prepare().url
        if not allowed(url, hosts):
            raise ValueError('Unapproved normalized URL')
        robots_guard(url, hosts, cache)
        if guard is not None and guard(url) is False:
            raise ValueError('URL denied by additional guard')
        with _request(url) as response:
            if response.is_redirect:
                url = urljoin(url, response.headers['Location'])
                continue
            response.raise_for_status()
            return _body(response, 5_000_000), url
    raise ValueError('Too many redirects')

def classify(t):
    t=t.casefold()
    if re.search(r'answer key|उत्तर कुंजी|corrigendum|addendum|fraud|calendar|syllabus|time table|interview schedule|document verification|shortlisted',t): return None
    if re.search(r'\bresults?\b|परिणाम|परीक्षा फल',t): return 'results'
    if re.search(r'admit card|call letter|admission certificate|प्रवेश पत्र',t): return 'admitCards'
    if re.search(r'examination notification|notification for common recruitment|recruitment advertisement|advertisement no\.?|direct recruitment|भर्ती विज्ञापन|vacancy|recruitment|भर्ती',t): return 'jobs'
    return None

def extract_sbi(soup, source, base):
    """SBI's public notice headers and PDF panels are separate siblings.
    Only explicit, currently open advertisement PDFs become draft candidates.
    """
    from datetime import datetime
    from zoneinfo import ZoneInfo
    today=datetime.now(ZoneInfo('Asia/Kolkata')).date()
    seen=set()
    for header in soup.select('div.accordion[data-articleid][aria-controls]'):
        code=header.get('data-articleid','').strip()
        if not re.fullmatch(r'CRPD/[A-Z0-9/-]+',code,re.I) or code in seen: continue
        panel=header.find_next_sibling()
        if not panel or panel.get('id')!=header.get('aria-controls') or 'accordion-content' not in panel.get('class',[]): continue
        p=header.find('p')
        headline=' '.join(p.stripped_strings) if p else ''
        if not re.search(r'\b(?:recruitment|engagement)\b',headline,re.I): continue
        if re.search(r'interview|result|selected|shortlisted|withdrawn|cancelled|wait.?list',headline,re.I): continue
        cutoff=re.search(r'LAST DATE TO APPLY\s*:\s*(\d{2}-\d{2}-\d{4})',' '.join(header.stripped_strings),re.I)
        if not cutoff: continue
        try: last=datetime.strptime(cutoff.group(1),'%d-%m-%Y').date()
        except ValueError: continue
        if last<today: continue
        candidates=[]
        for a in panel.select('li a[href]'):
            li=a.find_parent('li')
            label=' '.join(li.stripped_strings)
            if not re.match(r'DOWNLOAD ADVERTISEMENT\b',label,re.I): continue
            try: url=urldefrag(urljoin(base,a['href']))[0]
            except ValueError: continue
            if not allowed(url,source['hosts']): continue
            if not re.search(r'\.pdf(?:/|$)',urlsplit(url).path,re.I): continue
            candidates.append((0 if 'english' in a.get_text(' ',strip=True).lower() else 1,url))
        if not candidates: continue
        url=min(candidates)[1]
        seen.add(code)
        title=(headline.split(' (')[0].strip()[:140]+' — '+code)[:180]
        yield dict(id=str(uuid.uuid5(uuid.NAMESPACE_URL,'SBI:'+code.upper())),category='jobs',status='draft',
                   title=title,organization='SBI Careers',last_date=last.isoformat(),
                   description='SBI के सार्वजनिक भर्ती पेज से संभावित सूचना। मूल विज्ञापन, पात्रता, शुल्क और आवेदन अवधि की पुष्टि Admin समीक्षा में करें।',
                   official_url=url,file_url=url)

def extract(html, source, base):
    soup=BeautifulSoup(html,'html.parser')
    if source['name']=='SBI Careers':
        yield from extract_sbi(soup,source,base)
        return
    seen=set()
    for a in soup.select('a[href]'):
        if a.find_parent(['nav','footer','header']): continue
        title=' '.join(a.stripped_strings)
        # SSC PDF icons sometimes have no visible anchor text. Only use
        # explicit link metadata or the containing table row, never a whole page.
        if source['name'] == 'SSC' and len(title) < 15:
            title = a.get('aria-label') or a.get('title') or ''
            if len(title) < 15:
                row = a.find_parent('tr')
                if row:
                    title = ' '.join(row.stripped_strings)
        if not 15<=len(title)<=180: continue
        try:
            url=urldefrag(urljoin(base,a['href']))[0]
        except ValueError:
            continue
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
            if not cat or not re.search(r'20\d{2}|CRP[-– ]|Advertisement No|Advt|भर्ती',title,re.I): continue
        seen.add(url)
        key=str(uuid.uuid5(uuid.NAMESPACE_URL,url))
        # नई सूचना Admin verification के लिए draft में रखें।
        yield dict(id=key,category=cat,status='draft',title=title,organization=source['name'],description={'news':'सरकारी प्रेस विज्ञप्ति का संदर्भ। परीक्षा हेतु महत्वपूर्ण तथ्य मूल लेख से पढ़ें।','books':'आधिकारिक अध्ययन सामग्री का लिंक। संस्करण और उपयोग की शर्तें मूल स्रोत पर जांचें।','forms':'आधिकारिक फॉर्म का संभावित लिंक। वर्तमान संस्करण और पात्रता विभाग से जांचें।'}.get(kind,'आधिकारिक स्रोत से प्राप्त सूचना। आवेदन की स्थिति, पात्रता, शुल्क और तिथियां मूल नोटिफिकेशन से जांचें।'),official_url=url,file_url=url if urlsplit(url).path.lower().endswith('.pdf') else '')

def extract_feed(raw, source, base):
    root=ET.fromstring(raw)
    if root.tag != 'rss': raise ValueError('Expected RSS document')
    from html import escape
    links=[]
    for item in root.findall('./channel/item'):
        title=item.findtext('title') or ''; url=item.findtext('link') or ''
        links.append(f'<a href="{escape(url,quote=True)}">{escape(title)}</a>')
    return extract(''.join(links),source,base)

def collect(robots_cache=None, source_name=None):
    if robots_cache is None: robots_cache={}
    rows=[]; failures=0; successes=0; report=[]
    for s in json.loads((ROOT/'sources.json').read_text(encoding='utf-8')):
        if source_name and s['name'] != source_name: continue
        if not s['enabled']:
            report.append(dict(source=s['name'],status='disabled',health_status='disabled',count=0))
            continue
        try:
            validate_source(s)
            time.sleep(1.5)
            if s.get('format')=='rss':
                raw,base=fetch(s['url'],s['hosts'],cache=robots_cache)
                found=list(extract_feed(raw,s,base))[:20]
            else:
                raw,base=fetch(s['url'],s['hosts'],cache=robots_cache)
                found=list(extract(raw,s,base))[:20]
            if not found:
                if s.get('format') != 'rss':
                    soup = BeautifulSoup(raw, 'html.parser')
                    print('LAYOUT_DIAG', s['name'], 'anchors', len(soup.select('a[href]')), 'scripts', len(soup.select('script')), 'pdf anchors', sum('.pdf' in a['href'].lower() for a in soup.select('a[href]')))
                # A retrieved page/feed without matches is distinct from an unavailable source.
                # It may still be parser/layout drift; preserve legacy skipped/failure totals
                # and the conservative zero-candidate failure exit.
                failures+=1
                message='No matching links detected; check layout / feed'
                report.append(dict(source=s['name'],status='skipped',health_status='no_matching_notices',count=0,error=message))
                print(s['name'],'SKIPPED',message,file=sys.stderr)
                continue
            rows.extend(found); successes+=1
            report.append(dict(source=s['name'],status='ok',health_status='candidates',count=len(found)))
            print(s['name'],len(found),'candidates')
        except (requests.RequestException,ValueError,KeyError,ET.ParseError,DefusedXmlException) as e:
            failures+=1; message=f'{type(e).__name__}: {str(e)[:200]}'
            report.append(dict(source=s['name'],status='skipped',health_status='unavailable',count=0,error=message))
            print(s['name'],'SKIPPED',message,file=sys.stderr)
    Path('source-report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
    return list({r['id']:r for r in rows}.values()),successes,failures

def normalize_title(t):
    return re.sub(r'\s+', ' ', re.sub(r'[^\w\s\u0900-\u097F]', ' ', str(t or '').casefold())).strip()

def archive_expired_jobs(db, endpoint):
    from datetime import datetime
    from zoneinfo import ZoneInfo
    today_ist = datetime.now(ZoneInfo('Asia/Kolkata')).date().isoformat()
    r = db.get(endpoint, params={'select': 'id,title,last_date', 'status': 'eq.published', 'category': 'eq.jobs', 'last_date': f'lt.{today_ist}', 'limit': 100}, timeout=20, allow_redirects=False)
    if r.status_code != 200:
        print(f'Archive check skipped: HTTP {r.status_code}', file=sys.stderr)
        return 0
    expired = [x for x in r.json() if re.fullmatch(r'\d{4}-\d{2}-\d{2}', str(x.get('last_date') or ''))]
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
    headers={'apikey':key}
    if not key.startswith('sb_secret_'): headers['Authorization']='Bearer '+key
    endpoint=base+'/rest/v1/portal_content'
    with requests.Session() as db:
        db.headers.update(headers)
        if do_archive:
            archive_expired_jobs(db, endpoint)
        existing_rows = []
        offset = 0
        while True:
            existing_res = db.get(endpoint, params={'select':'id,title,official_url,file_url','order':'id.asc','limit':200,'offset':offset}, timeout=20, allow_redirects=False)
            if existing_res.status_code != 200:
                raise RuntimeError(f'Existing records fetch failed: HTTP {existing_res.status_code}')
            batch = existing_res.json()
            existing_rows.extend(batch)
            if len(batch)<200: break
            offset += len(batch)
        known_urls = {x.get('official_url') for x in existing_rows if x.get('official_url')} | {x.get('file_url') for x in existing_rows if x.get('file_url')}
        known_titles = {normalize_title(x.get('title')) for x in existing_rows if x.get('title')}
        inserted_count = 0
        for row in rows:
            if row.get('status') != 'draft': raise ValueError('Automation may insert drafts only')
            norm_t = normalize_title(row.get('title'))
            if row.get('official_url') in known_urls or (row.get('file_url') and row.get('file_url') in known_urls) or norm_t in known_titles:
                continue
            r=db.post(endpoint,params={'on_conflict':'id'},json=row,headers={'Prefer':'resolution=ignore-duplicates,return=minimal'},timeout=20,allow_redirects=False)
            if r.status_code not in (200,201,204): raise RuntimeError(f'Insert failed: HTTP {r.status_code}')
            known_urls.add(row.get('official_url'))
            known_titles.add(norm_t)
            inserted_count += 1
            print('Draft candidate submitted:',row['title'])
        print(f'Total draft insert attempts accepted: {inserted_count}')

def report_source_coverage(candidate_count, ok, fail):
    """Surface partial coverage without relaxing verification or publishing anything."""
    heading = 'Partial coverage' if fail else 'Source coverage'
    if fail:
        print(f'::warning::{fail} official sources skipped; inspect source-report.json before editorial review.')
    summary_path = os.getenv('GITHUB_STEP_SUMMARY')
    if summary_path:
        try:
            with open(summary_path, 'a', encoding='utf-8') as summary:
                summary.write(f'## {heading} — official-source draft fetch\n\n'
                              f'- Candidates: {candidate_count}\n'
                              f'- Sources with candidates: {ok}\n'
                              f'- Sources skipped: {fail}\n\n'
                              'See source-report.json in auto-fetch-report for details. '
                              'Candidates require editorial review; no automatic publication.\n')
        except OSError:
            print('Source coverage summary unavailable; see source-report.json.', file=sys.stderr)

def main():
    p=argparse.ArgumentParser()
    p.add_argument('--write',action='store_true')
    p.add_argument('--archive-expired',action='store_true')
    p.add_argument('--source',help='Optional exact configured source for read-only preview') 
    args=p.parse_args()
    if args.source and args.write: p.error('--source is preview-only')
    rows,ok,fail=collect(source_name=args.source) if args.source else collect()
    Path('preview.json').write_text(json.dumps(rows,ensure_ascii=False,indent=2),encoding='utf-8')
    print(f'{len(rows)} candidates; {ok} sources successful; {fail} skipped')
    report_source_coverage(len(rows), ok, fail)
    write_review_report(rows, ok, fail, Path('source-report.json'), ROOT/'sources.json')
    if ok == 0:
        print('No source yielded candidates; inspect source-report.json.', file=sys.stderr)
        return 1
    if args.write and rows:
        insert(rows, do_archive=args.archive_expired)
    return 0

if __name__=='__main__': sys.exit(main())


