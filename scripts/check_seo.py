"""Offline SEO validation. No credentials, HTTP, or database access."""
import argparse,json
from pathlib import Path
from html.parser import HTMLParser
from urllib.parse import urlsplit
from xml.etree import ElementTree as ET
from datetime import date
from generate_seo import BASE_URL,PAGES
from library_series import managed_paths, load_series, CATALOG, series_path

class Page(HTMLParser):
    def __init__(self,raw):
        super().__init__(convert_charrefs=True)
        self.meta={}; self.canon=[]; self.links=[]; self.schemas=[]; self.h1=0
        self.in_schema=False; self.buf=[]; self.title=''; self.in_title=False
        self.feed(raw)
    def handle_starttag(self,tag,attrs):
        a=dict(attrs)
        if tag=='meta':
            key=a.get('name') or a.get('property')
            if key: self.meta[key]=a.get('content','')
        if tag=='link' and a.get('rel')=='canonical': self.canon.append(a.get('href',''))
        if tag=='a' and a.get('href'): self.links.append(a['href'])
        if tag=='h1': self.h1+=1
        if tag=='title': self.in_title=True
        if tag=='script' and a.get('type')=='application/ld+json': self.in_schema=True; self.buf=[]
    def handle_data(self,data):
        if self.in_schema: self.buf.append(data)
        if self.in_title: self.title+=data
    def handle_endtag(self,tag):
        if tag=='title': self.in_title=False
        if tag=='script' and self.in_schema:
            data=json.loads(''.join(self.buf));self.schemas.extend(data if isinstance(data,list) else [data]);self.in_schema=False

def local_path(root,path):
    if path=='/': return root/'index.html'
    return root/path.lstrip('/')/ 'index.html' if path.endswith('/') else root/path.lstrip('/')

def check(root):
    root=Path(root);errors=[];ns={'s':'http://www.sitemaps.org/schemas/sitemap/0.9'}
    xml=ET.parse(root/'sitemap.xml')
    if xml.getroot().tag!='{'+ns['s']+'}urlset': errors.append('Invalid sitemap namespace')
    urls=[]
    for entry in xml.findall('s:url',ns):
        url=entry.findtext('s:loc',namespaces=ns) or ''
        u=urlsplit(url)
        if u.scheme!='https' or u.netloc!='apnaemitra.in' or u.query or u.fragment: errors.append('Invalid sitemap URL '+url); continue
        urls.append(u.path or '/')
        last=entry.findtext('s:lastmod',namespaces=ns)
        if last:
            try:
                if date.fromisoformat(last)>date.today(): errors.append('Future lastmod '+url)
            except ValueError: errors.append('Invalid lastmod '+url)
    if len(urls)!=len(set(urls)): errors.append('Duplicate sitemap URL')
    expected=['/','/privacy.html']+['/'+p+'/' for p in PAGES]
    detail_paths=['/updates/'+f.name for f in sorted((root/'updates').glob('*.html'))]
    library_paths=managed_paths(root)
    manifest=load_series(root)
    if manifest:
        for path in [CATALOG]+[series_path(s["slug"]) for s in manifest]:
            if path not in library_paths: errors.append("Missing managed library page "+path)
    paths=expected+detail_paths+library_paths
    titles={};descriptions={};noindex=[]
    for path in paths:
        try: p=Page(local_path(root,path).read_text(encoding='utf-8'))
        except Exception as exc: errors.append(f'Unreadable {path}: {exc}');continue
        robots=p.meta.get('robots','')
        if p.canon!=[BASE_URL+path]: errors.append('Canonical mismatch '+path)
        if p.h1!=1: errors.append('Expected one H1 '+path)
        if not p.title.strip() or not p.meta.get('description','').strip(): errors.append('Missing metadata '+path)
        blocked='noindex' in robots.lower()
        if blocked: noindex.append(path)
        if (path in urls)==blocked: errors.append('Sitemap and noindex mismatch '+path)
        if path not in ('/','/privacy.html'):
            if not any(s.get('@type')=='BreadcrumbList' for s in p.schemas): errors.append('Breadcrumb missing '+path)
            if any(s.get('@type')=='JobPosting' for s in p.schemas): errors.append('Unverified JobPosting '+path)
            for h in p.links:
                u=urlsplit(h)
                if not u.scheme and not u.netloc and u.path.startswith('/') and not local_path(root,u.path).exists(): errors.append(f'Broken internal link {path}: {h}')
        if not blocked:
            if p.title in titles: errors.append('Duplicate title '+path)
            titles[p.title]=path
            d=p.meta.get('description','')
            if d in descriptions: errors.append('Duplicate description '+path)
            descriptions[d]=path
    for path in urls:
        if path not in paths: errors.append('Unexpected sitemap URL '+path)
    for path in ['admin.html','offline.html']:
        p=Page((root/path).read_text(encoding='utf-8'))
        if 'noindex' not in p.meta.get('robots','').lower(): errors.append('Missing noindex '+path)
    robots=(root/'robots.txt').read_text()
    if 'Sitemap: '+BASE_URL+'/sitemap.xml' not in robots: errors.append('Missing robots sitemap')
    if 'Disallow: /admin.html' in robots: errors.append('Admin noindex blocked from crawling')
    return {'public_pages':len(paths),'sitemap_urls':len(urls),'noindex_detail_pages':noindex,'errors':errors}
def main():
    p=argparse.ArgumentParser();p.add_argument('--root',default=str(Path(__file__).resolve().parents[1]));p.add_argument('--report');a=p.parse_args()
    result=check(a.root)
    out=json.dumps(result,ensure_ascii=False,indent=2)
    if a.report: Path(a.report).write_text(out+'\n',encoding='utf-8')
    print(out)
    return int(bool(result['errors']))
if __name__=='__main__': raise SystemExit(main())
