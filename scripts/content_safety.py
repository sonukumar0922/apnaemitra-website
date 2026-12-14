"""Shared rules for public content. Domain ownership is not proof of notice accuracy."""
from urllib.parse import urlsplit
import re
from datetime import datetime
from zoneinfo import ZoneInfo

EXACT_HOSTS = {'ibps.in','www.ibps.in','ibpsreg.ibps.in','sbi.co.in','www.sbi.co.in','sbi.bank.in','www.sbi.bank.in','rbi.org.in','www.rbi.org.in','nta.ac.in','www.nta.ac.in','rrcnr.org','www.rrcnr.org','app.rrcnr.org','ndl.iitkgp.ac.in'}
PUBLIC_FIELDS = 'id,title,category,organization,qualification,last_date,fee,description,official_url,file_url,created_at,updated_at'
RECRUITMENT = {'jobs','admitCards','results'}
def clean_https(value):
    try:
        v=str(value or '').strip()
        if re.search(r'[\\\x00-\x20\x7f]',v): return ''
        p=urlsplit(v)
        if p.scheme=='https' and p.hostname and p.port in (None,443) and not p.username and not p.password: return v
    except (ValueError,TypeError): pass
    return ''
def official_url(value):
    v=clean_https(value)
    if not v: return ''
    host=urlsplit(v).hostname.lower()
    return v if host.endswith(('.gov.in','.nic.in')) or host in EXACT_HOSTS else ''
def public_pdf(value):
    v=clean_https(value)
    if not v: return ''
    p=urlsplit(v)
    if p.hostname=='nldekfmoswqecdvydoee.supabase.co':
        return v if p.path.startswith('/storage/v1/object/public/portal-pdfs/') and not p.query else ''
    return official_url(v)
def expired(date):
    return bool(re.fullmatch(r'\d{4}-\d{2}-\d{2}', str(date or '')) and str(date) < datetime.now(ZoneInfo('Asia/Kolkata')).date().isoformat())
def fetch_published(requests, base, key):
    if not re.fullmatch(r'https://[a-z0-9]+\.supabase\.co',base):
        raise ValueError('Invalid Supabase URL')
    items=[]; offset=0
    while True:
        res=requests.get(base+'/rest/v1/portal_content',params={'select':PUBLIC_FIELDS,'status':'eq.published','order':'created_at.desc,id.asc','limit':'200','offset':str(offset)},headers={'apikey':key},timeout=25,allow_redirects=False)
        res.raise_for_status()
        rows=res.json()
        if not isinstance(rows,list): raise ValueError('Invalid public response')
        items.extend(rows)
        if len(rows)<200: return items
        offset+=len(rows)
