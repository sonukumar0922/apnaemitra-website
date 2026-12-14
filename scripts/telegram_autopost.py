"""Generate a reviewable Telegram queue; never send unless explicitly --send."""
import argparse,json,os,re
from pathlib import Path
import requests
from content_safety import official_url, public_pdf, expired, fetch_published, RECRUITMENT
from generate_seo import make_slug
ROOT=Path(__file__).resolve().parents[1]
STATE_FILE=ROOT/'data'/'telegram_posted.json'
BASE_URL='https://apnaemitra.in'
def load_posted_ids():
    if not STATE_FILE.exists():return set()
    data=json.loads(STATE_FILE.read_text())
    if not isinstance(data,list): raise ValueError('Invalid state; stop to avoid duplicate sends')
    return set(data)
def save_posted_ids(ids):
    STATE_FILE.parent.mkdir(exist_ok=True)
    temp=STATE_FILE.with_suffix('.tmp');temp.write_text(json.dumps(sorted(ids),indent=2)+'\n');temp.replace(STATE_FILE)
def message(item):
    cat=item.get('category')
    if cat in RECRUITMENT and not official_url(item.get('official_url')):return None
    if cat=='jobs' and (expired(item.get('last_date')) or not item.get('last_date')):return None
    if cat in ('books','currentAffairs') and not (public_pdf(item.get('file_url')) or official_url(item.get('official_url'))):return None
    uid=str(item['id']);matches=sorted((ROOT/'updates').glob(f'*-{uid[:8]}.html'))
    slug=matches[0].stem if matches else make_slug(item['title'],uid)
    url=f'{BASE_URL}/updates/{slug}.html'
    lines=['Apna eMitra — आवेदन से सफलता तक',str(item.get('title','')),str(item.get('organization') or ''),f'पूरी जानकारी: {url}','आवेदन से पहले मूल विभागीय सूचना अवश्य जांचें।']
    return {'id':uid,'url':url,'text':'\n'.join(x for x in lines if x)[:3500]}
def main():
    parser=argparse.ArgumentParser();parser.add_argument('--send',action='store_true');a=parser.parse_args()
    base=os.environ.get('SUPABASE_URL','https://nldekfmoswqecdvydoee.supabase.co').strip().rstrip('/')
    items=fetch_published(requests,base,'sb_publishable_daAJCobNvEO5i8QPfhFA1A_V0YP0yCY')
    posted=load_posted_ids();queue=[m for i in reversed(items) if str(i['id']) not in posted and (m:=message(i))]
    Path('telegram-preview.json').write_text(json.dumps(queue,ensure_ascii=False,indent=2),encoding='utf-8')
    print(f'{len(queue)} social drafts ready.')
    if not a.send:return
    token=os.environ.get('TELEGRAM_BOT_TOKEN','').strip();chat=os.environ.get('TELEGRAM_CHAT_ID','').strip()
    if not token or not chat:raise ValueError('Missing authorized channel credentials')
    for m in queue[:10]:
        check=requests.get(m['url'],timeout=15,allow_redirects=False)
        if check.status_code!=200:continue
        # Persist attempt before sending; uncertain delivery requires manual review instead of retry.
        posted.add(m['id']);save_posted_ids(posted)
        try:
            res=requests.post(f'https://api.telegram.org/bot{token}/sendMessage',json={'chat_id':chat,'text':m['text']},timeout=20,allow_redirects=False)
            if res.status_code!=200 or not res.json().get('ok'):raise RuntimeError('Telegram refused message; review attempt state')
        except requests.RequestException:
            raise RuntimeError('Telegram delivery uncertain; review state before retry') from None
if __name__=='__main__':main()
