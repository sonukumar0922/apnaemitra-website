#!/usr/bin/env python3
"""Build static, crawlable pages from published public content only."""
import argparse, hashlib, html, json, os, re
from datetime import datetime, date
from pathlib import Path
from zoneinfo import ZoneInfo
from urllib.parse import quote
from content_safety import official_url, public_pdf, expired, fetch_published, RECRUITMENT
from library_series import build_library, load_series
from study_hub import study_intro, study_list, prep_intro

ROOT=Path(__file__).resolve().parents[1]
UPDATES_DIR=ROOT/'updates'
BASE_URL='https://apnaemitra.in'
TODAY_IST=datetime.now(ZoneInfo('Asia/Kolkata')).date().isoformat()
PUBLIC_KEY='sb_publishable_daAJCobNvEO5i8QPfhFA1A_V0YP0yCY'
# Reviewed legacy page from main at 43ecace73644b2103e37e4114cf76f7ca5ed3d65.
# Its exact bytes contain no official/PDF action, a noindex self-canonical, and
# a clear missing-source warning. Do not extend this list without review.
LEGACY_UNVERIFIED_PLACEHOLDERS={
    'rrb-ntpc-under-graduate-2026-4b3eef7c.html':
        '5673f89a76b0b7eb9dcc12534ac2e6d5ce489f9956ba7766944c547039115391',
}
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
CATEGORY_GUIDES={
 'latest-jobs': 'SSC, रेलवे, बैंकिंग और राज्य सरकारी भर्ती की प्रकाशित सूचनाएँ पढ़ें। मूल विज्ञापन में पात्रता, आवेदन शुल्क, अंतिम तिथि और आवेदन लिंक जांचें।',
 'rajasthan-jobs': 'राजस्थान भर्ती, RSSB, RPSC, CET और REET से जुड़ी प्रकाशित नौकरी सूचनाएँ। आवेदन से पहले संबंधित बोर्ड का मूल विज्ञापन देखें।',
 'admit-card': 'SSC, रेलवे, बैंकिंग और राजस्थान परीक्षाओं के प्रवेश पत्र की प्रकाशित जानकारी। परीक्षा केंद्र, समय और प्रवेश पत्र मूल भर्ती बोर्ड से जांचें।',
 'results': 'सरकारी प्रतियोगी परीक्षाओं के प्रकाशित परिणाम और चयन सूची की जानकारी। अपना परिणाम केवल संबंधित आधिकारिक बोर्ड पर जांचें।',
 'current-affairs': 'प्रतियोगी परीक्षाओं के लिए हिंदी करेंट अफेयर्स, प्रकाशित दैनिक अध्ययन सामग्री और उपलब्ध PDF। समाचार के मूल स्रोत की पुष्टि करें।',
 'study-material': 'सरकारी परीक्षा तैयारी के लिए प्रकाशित हिंदी नोट्स, करेंट अफेयर्स, पाठ्यपुस्तक और उपलब्ध PDF लिंक।',
 'services': 'राजस्थान ई-मित्र, SSO, DigiLocker, सरकारी योजनाओं और सार्वजनिक दस्तावेज़ मार्गदर्शन के लिए आधिकारिक पोर्टल और जानकारी।',
 'exam-preparation': 'SSC, रेलवे, बैंकिंग, राजस्थान CET, REET और अन्य प्रतियोगी परीक्षाओं के लिए पाठ्यक्रम, नियमित अभ्यास और अध्ययन सामग्री का मार्गदर्शन।'
}
# Original evergreen guidance; independent of database/news records.
PRACTICAL_GUIDES={
    "latest-jobs":"<section aria-labelledby=\"practical-guide\"><h2 id=\"practical-guide\">सरकारी नौकरी का फॉर्म भरने से पहले</h2><p>Apna eMitra का सामान्य मार्गदर्शन — यह किसी नई भर्ती या आधिकारिक घोषणा का दावा नहीं है।</p><ol><li>मूल नोटिफिकेशन की विज्ञापन संख्या, पद और आवेदन अवधि मिलाएँ। संशोधित सूचना भी देखें; पुरानी तारीख पर भरोसा न करें।</li><li>शैक्षणिक योग्यता, आयु की कटऑफ तारीख और आरक्षण की शर्तें अपने दस्तावेज़ों से मिलाएँ।</li><li>फीस और भुगतान की प्रक्रिया मूल आवेदन पोर्टल पर ही जाँचें। फॉर्म की रसीद और आवेदन संख्या अपने पास रखें।</li><li>आवेदन के बाद परीक्षा की सूचना और प्रवेश पत्र के लिए संबंधित बोर्ड का नोटिस पेज देखते रहें।</li></ol><p><strong>आगे की मदद:</strong> <a href=\"/rajasthan-jobs/\">राजस्थान भर्तियाँ</a> · <a href=\"/admit-card/\">एडमिट कार्ड</a> · <a href=\"/exam-preparation/\">परीक्षा तैयारी</a></p></section>",
    "rajasthan-jobs":"<section aria-labelledby=\"practical-guide\"><h2 id=\"practical-guide\">राजस्थान भर्ती की तैयारी और आवेदन जांच</h2><p>Apna eMitra का सामान्य मार्गदर्शन — यह किसी नई भर्ती या आधिकारिक घोषणा का दावा नहीं है।</p><ol><li>RSSB या RPSC की मूल विज्ञप्ति में परीक्षा का नाम, पद और विज्ञापन संख्या जाँचें। CET या REET से जुड़ी पात्रता हर भर्ती के अपने नियमों से मिलाएँ।</li><li>राजस्थान निवास, श्रेणी प्रमाणपत्र और शैक्षणिक दस्तावेज़ की जरूरत व वैधता मूल विज्ञप्ति के अनुसार तय करें।</li><li>यदि विज्ञप्ति में SSO से आवेदन का निर्देश है, तो केवल मूल राजस्थान SSO पोर्टल इस्तेमाल करें। अपना OTP किसी से साझा न करें।</li><li>सिलेबस डाउनलोड करें, राजस्थान इतिहास, भूगोल और सामान्य ज्ञान के विषयों को उसमें दिए भार व दायरे के अनुसार पढ़ें।</li></ol><p><strong>आगे की मदद:</strong> <a href=\"/#official-portals\">मूल भर्ती बोर्ड</a> · <a href=\"/services/\">सरकारी सेवाएँ</a> · <a href=\"/exam-preparation/\">अध्ययन योजना</a></p></section>",
    "admit-card":"<section aria-labelledby=\"practical-guide\"><h2 id=\"practical-guide\">एडमिट कार्ड मिलने के बाद क्या करें?</h2><p>Apna eMitra का सामान्य मार्गदर्शन — यह किसी नई भर्ती या आधिकारिक घोषणा का दावा नहीं है।</p><ol><li>बोर्ड के आधिकारिक पोर्टल में परीक्षा का नाम और आवेदन से संबंधित लॉगिन जानकारी मिलाएँ। असली लिंक पर ही निजी जानकारी दर्ज करें।</li><li>परीक्षा शहर सूचना और वास्तविक प्रवेश पत्र को एक जैसा न समझें; बोर्ड के निर्देश पर निर्भर करें।</li><li>प्रवेश पत्र में नाम, परीक्षा तारीख, पाली, केंद्र और रिपोर्टिंग समय पढ़ें। गलती दिखे तो बोर्ड के आधिकारिक सहायता माध्यम से संपर्क करें।</li><li>पहचान पत्र, प्रिंट और अनुमत सामग्री की सूची प्रवेश पत्र के निर्देश से तैयार करें।</li></ol><p><strong>आगे की मदद:</strong> <a href=\"/results/\">परीक्षा परिणाम</a> · <a href=\"/exam-preparation/\">अंतिम तैयारी</a></p></section>",
    "results":"<section aria-labelledby=\"practical-guide\"><h2 id=\"practical-guide\">रिजल्ट, कटऑफ और अगला चरण</h2><p>Apna eMitra का सामान्य मार्गदर्शन — यह किसी नई भर्ती या आधिकारिक घोषणा का दावा नहीं है।</p><ol><li>मूल परिणाम सूचना में परीक्षा, चरण और प्रकाशित सूची की तारीख पहचानें। सही रोल नंबर से ही अपना परिणाम खोजें।</li><li>परिणाम, कटऑफ, अंकपत्र और चयन सूची अलग-अलग सूचनाएँ हो सकती हैं; बोर्ड के निर्देश पढ़ें।</li><li>यदि अगले चरण में दस्तावेज़ सत्यापन, साक्षात्कार या अन्य परीक्षा है, तो संबंधित मूल नोटिस में तारीख और दस्तावेज़ सूची देखें।</li><li>चयन की पुष्टि के लिए किसी अनधिकृत व्यक्ति को भुगतान या OTP देने की जरूरत नहीं है।</li></ol><p><strong>आगे की मदद:</strong> <a href=\"/admit-card/\">अगले चरण का प्रवेश पत्र</a> · <a href=\"/latest-jobs/\">नई भर्तियाँ</a></p></section>",
    "current-affairs":"<section aria-labelledby=\"practical-guide\"><h2 id=\"practical-guide\">करेंट अफेयर्स कैसे पढ़ें और याद रखें</h2><p>Apna eMitra का सामान्य मार्गदर्शन — यह किसी नई भर्ती या आधिकारिक घोषणा का दावा नहीं है।</p><ol><li>समाचार की तारीख और मूल सरकारी विज्ञप्ति पहचानें। घटना, स्थान, संबंधित संस्था और परीक्षा के लिए महत्वपूर्ण तथ्य अलग लिखें।</li><li>अपनी भाषा में दो से तीन वाक्य के नोट्स बनाएँ; स्रोत लिंक और प्रकाशित तारीख साथ रखें।</li><li>हर विषय पर एक प्रश्न बनाएँ, फिर उत्तर को मूल तथ्य से मिलाएँ। बिना पुष्टि के उत्तर याद न करें।</li><li>रविवार को पूरे सप्ताह के नोट्स दोहराएँ और गलत उत्तरों की सूची बनाकर पुनः अभ्यास करें।</li></ol><p><strong>आगे की मदद:</strong> <a href=\"/study-material/\">नोट्स और PDF</a> · <a href=\"/exam-preparation/\">परीक्षा तैयारी</a></p></section>",
    "study-material":"<section aria-labelledby=\"practical-guide\"><h2 id=\"practical-guide\">सही किताब और PDF चुनने की विधि</h2><p>Apna eMitra का सामान्य मार्गदर्शन — यह किसी नई भर्ती या आधिकारिक घोषणा का दावा नहीं है।</p><ol><li>पहले परीक्षा का मूल पाठ्यक्रम देखें, फिर हर विषय के लिए एक मुख्य अध्ययन स्रोत चुनें।</li><li>NCERT जैसी मूल पाठ्यपुस्तकों और आधिकारिक अध्ययन पोर्टल से बुनियादी विषय पढ़ें। संस्करण और अध्याय मिलाकर देखें।</li><li>नोट्स में विषय, स्रोत और तारीख लिखें। PDF साझा करते समय लेखक या प्रकाशक की अनुमति तथा सार्वजनिक उपलब्धता जाँचें।</li><li>पिछले प्रश्नपत्र का अभ्यास समय सीमा के भीतर करें और गलत उत्तरों की अलग नोटबुक रखें।</li></ol><p><strong>आगे की मदद:</strong> <a href=\"/#books-section\">अध्ययन पोर्टल</a> · <a href=\"/current-affairs/\">दैनिक करेंट अफेयर्स</a></p></section>",
    "services":"<section aria-labelledby=\"practical-guide\"><h2 id=\"practical-guide\">सरकारी सेवाओं के लिए सुरक्षित आवेदन</h2><p>Apna eMitra का सामान्य मार्गदर्शन — यह किसी नई भर्ती या आधिकारिक घोषणा का दावा नहीं है।</p><ol><li>योजना या सेवा की पात्रता और आवश्यक दस्तावेज़ सूची मूल विभाग के पोर्टल से देखें। हर सेवा की प्रक्रिया अलग हो सकती है।</li><li>केवल आधिकारिक पोर्टल पर लॉगिन करें। आधार, OTP, बैंक विवरण और निजी दस्तावेज़ किसी अनधिकृत माध्यम पर न भेजें।</li><li>आवेदन संख्या, भुगतान रसीद (यदि लागू हो) और स्थिति जाँचने का आधिकारिक तरीका अपने पास रखें।</li><li>यह वेबसाइट मार्गदर्शन देती है; यहाँ नए आवेदन, निजी दस्तावेज़ या भुगतान स्वीकार नहीं किए जाते।</li></ol><p><strong>आगे की मदद:</strong> <a href=\"/#assistance\">सहायता केंद्र</a> · <a href=\"/privacy.html\">गोपनीयता नीति</a></p></section>",
    "exam-preparation":"<section aria-labelledby=\"practical-guide\"><h2 id=\"practical-guide\">आवेदन से परीक्षा तक अपनी साप्ताहिक योजना</h2><p>Apna eMitra का सामान्य मार्गदर्शन — यह किसी नई भर्ती या आधिकारिक घोषणा का दावा नहीं है।</p><ol><li>दिन 1: संबंधित बोर्ड से सिलेबस और परीक्षा पैटर्न पढ़कर मजबूत व कमजोर विषयों की सूची बनाएँ।</li><li>दिन 2–5: रोज एक मुख्य विषय, प्रश्न अभ्यास और छोटे करेंट अफेयर्स नोट्स पर काम करें। समय अपनी उपलब्धता के अनुसार रखें।</li><li>दिन 6: पुराने प्रश्नपत्र या अभ्यास टेस्ट दें। जो प्रश्न गलत हों, उनका कारण लिखें और सही तरीका दोहराएँ।</li><li>दिन 7: सप्ताह के नोट्स दोहराएँ, आने वाली आवेदन और परीक्षा तारीखें मूल बोर्ड पर जाँचें और अगला अध्ययन लक्ष्य तय करें।</li></ol><p><strong>आगे की मदद:</strong> <a href=\"/current-affairs/\">करेंट अफेयर्स</a> · <a href=\"/study-material/\">अध्ययन सामग्री</a> · <a href=\"/#practice-quiz\">मुफ्त अभ्यास क्विज़</a></p></section>",
}

CATEGORY_PATH={'jobs':'latest-jobs','admitCards':'admit-card','results':'results','currentAffairs':'current-affairs','books':'study-material','schemes':'services','documents':'services','emitraForms':'services'}
def date_only(value):
    try:
        d=date.fromisoformat(str(value or '')[:10])
        return str(d) if d <= date.fromisoformat(TODAY_IST) else ''
    except ValueError: return ''
def excerpt(value,limit=155):
    text=re.sub(r'\s+',' ',str(value or '')).strip()
    if len(text)<=limit: return text
    # Prefer complete words, including Hindi vowel signs, over a rigid character cap.
    if text[limit].isspace(): return text[:limit].rstrip(' |–—-,:')
    shortened=text[:limit].rsplit(' ',1)
    return shortened[0].rstrip(' |–—-,:') if len(shortened)>1 else text.split(' ',1)[0]
def branded_title(value,fallback):
    raw=re.sub(r'\s+',' ',str(value or fallback or '')).strip()
    raw=re.sub(r'(?:\s*[|:–—-]\s*Apna\s+eMitra)+\s*$','',raw,flags=re.I).strip()
    if not raw or re.fullmatch(r'Apna\s+eMitra',raw,re.I): return 'Apna eMitra'
    return excerpt(raw,70).rstrip(' |–—-,:')+' | Apna eMitra'
def detail_indexable(item):
    cat=item.get('category')
    source=official_url(item.get('official_url'))
    pdf=public_pdf(item.get('file_url'))
    if cat in RECRUITMENT and not source: return False
    if cat=='jobs' and expired(item.get('last_date')): return False
    return bool(source or pdf)
def breadcrumb(title,path,category=None):
    parts=[('होम','/')]
    if category and '/'+category+'/' != path:
        parts.append((PAGES[category][0], '/'+category+'/'))
    parts.append((title,path))
    markup='<nav class="breadcrumb" aria-label="पृष्ठ क्रम">'+''.join(
        f'<a href="{e(url)}">{e(label)}</a><span aria-hidden="true"> / </span>' if n<len(parts)-1 else f'<span aria-current="page">{e(label)}</span>' for n,(label,url) in enumerate(parts))+'</nav>'
    schema={'@context':'https://schema.org','@type':'BreadcrumbList','itemListElement':[{'@type':'ListItem','position':n,'name':label,'item':BASE_URL+url} for n,(label,url) in enumerate(parts,1)]}
    return markup,schema
def sitemap_xml(urls):
    return '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'+''.join(f'<url><loc>{BASE_URL}{e(p)}</loc>'+ (f'<lastmod>{e(d)}</lastmod>' if d else '')+'</url>\n' for p,d in urls)+'</urlset>\n'
def e(x): return html.escape(str(x or ''),quote=True)
def make_slug(title,item_id):
    clean=re.sub(r'[^a-zA-Z0-9]+','-',str(title or '').lower()).strip('-') or 'update'
    uid=re.sub(r'[^a-zA-Z0-9]','',str(item_id or ''))[:8]
    return f'{clean[:60]}-{uid}' if uid else clean[:60]

def preferred_slug(item, uid):
    custom=str(item.get('seo_slug') or '')
    if re.fullmatch(r'[a-z0-9]+(?:-[a-z0-9]+)*',custom) and len(custom)<=60:
        return make_slug(custom,uid)
    return make_slug(item.get('title'),uid)

def nav():
    return '<nav aria-label="मुख्य नेविगेशन"><a href="/">होम</a> '+''.join(f'<a href="/{p}/">{e(t)}</a> ' for p,(t,_) in PAGES.items())+'</nav>'
# Only share canonical, indexable public pages; no external requests happen
# until a visitor explicitly chooses a link. These are the existing home-page channels.
WHATSAPP_CHANNEL='https://whatsapp.com/channel/0029VbE1dcBJpe8bPO9ObN3C'
TELEGRAM_CHANNEL='https://t.me/apnaemitra_in'

def growth_enabled(path,robots):
    return robots=='index, follow' and (
        path in {f'/{key}/' for key in PAGES} or
        bool(re.fullmatch(r'/updates/[a-zA-Z0-9-]+\.html|/study-material/[a-z0-9-]+/',path))
    )

def growth_panel(title,path):
    canonical=BASE_URL+path
    share_url='https://wa.me/?text='+quote(f'Apna eMitra | {str(title)[:160]} — {canonical}',safe='')
    return f'''<section class="aem-growth" aria-labelledby="aem-growth-title" data-aem-growth>
<h2 id="aem-growth-title">मुफ्त दैनिक अपडेट पाएं</h2>
<p>सरकारी नौकरी, एडमिट कार्ड, रिजल्ट और करेंट अफेयर्स सीधे अपने फोन पर पाएं।</p>
<div class="aem-growth-actions"><a class="aem-growth-btn aem-growth-wa" href="{WHATSAPP_CHANNEL}" target="_blank" rel="noopener noreferrer">WhatsApp चैनल</a><a class="aem-growth-btn aem-growth-tg" href="{TELEGRAM_CHANNEL}" target="_blank" rel="noopener noreferrer">Telegram चैनल</a></div>
<div class="aem-growth-share"><h3>दोस्तों के साथ शेयर करें</h3><div class="aem-growth-actions"><a class="aem-growth-btn aem-growth-outline" href="{e(share_url)}" target="_blank" rel="noopener noreferrer">WhatsApp पर शेयर</a><button class="aem-growth-btn aem-growth-outline" data-aem-copy type="button" hidden>लिंक कॉपी करें</button></div>
<p class="aem-growth-status" data-aem-copy-status role="status" aria-live="polite"></p><input class="aem-growth-link" data-aem-copy-link type="text" readonly hidden aria-label="शेयर करने का लिंक" value="{e(canonical)}"></div>
<p class="aem-growth-note">जुड़ना और शेयर करना वैकल्पिक है। इन बटनों के लिए यहाँ कोई निजी जानकारी नहीं मांगी जाती।</p></section>'''

def layout(title,description,path,body,schema=None,robots='index, follow',category=None,seo_title=None):
    crumb,crumb_schema=breadcrumb(title,path,category)
    meta_title=branded_title(seo_title,title)
    schemas=[crumb_schema]+([schema] if schema else [])
    data=json.dumps(schemas,ensure_ascii=False).replace('</','<\\/')
    schema_tag=f'<script type="application/ld+json">{data}</script>'
    description=excerpt(description) or excerpt(title)
    og_type='article' if path.startswith('/updates/') and schema else 'website'
    study_assets = ('<link rel="stylesheet" href="/assets/study-hub.css">' + ('<script defer src="/assets/study-hub.js"></script>' if path=='/study-material/' else '')) if path in ('/study-material/','/exam-preparation/') else ''
    growth_assets=''
    if growth_enabled(path,robots):
        growth_assets='<script defer src="/assets/content-growth.js"></script>'
        panel=growth_panel(title,path)
        # Published details retain the primary PDF/official actions first.
        if path.startswith('/updates/') and '</article>' in body:
            body=body.replace('</article>','</article>'+panel,1)
        else:
            body+=panel
    return f'''<!doctype html><html lang="hi"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{e(meta_title)}</title><meta name="description" content="{e(description)}"><meta name="robots" content="{robots}"><link rel="canonical" href="{BASE_URL}{e(path)}"><meta property="og:type" content="{og_type}"><meta property="og:site_name" content="Apna eMitra"><meta property="og:locale" content="hi_IN"><meta name="twitter:card" content="summary"><meta name="twitter:title" content="{e(meta_title)}"><meta name="twitter:description" content="{e(description)}"><meta name="twitter:image" content="{BASE_URL}/apnaemitralogo.png"><meta property="og:title" content="{e(meta_title)}"><meta property="og:description" content="{e(description)}"><meta property="og:url" content="{BASE_URL}{e(path)}"><meta property="og:image" content="{BASE_URL}/apnaemitralogo.png"><link rel="icon" href="/apnaemitralogo.png"><link rel="stylesheet" href="/assets/content-pages.css">{study_assets}{growth_assets}{schema_tag}</head><body><a class="aem-content-skip" href="#main-content">मुख्य सामग्री पर जाएँ</a><header><a href="/" class="brand"><img width="40" height="40" src="/apnaemitralogo.png" alt="">Apna <span>eMitra</span></a><p>आवेदन से सफलता तक</p></header>{nav()}<main id="main-content" tabindex="-1">{crumb}{body}</main><footer>Apna eMitra स्वतंत्र शैक्षणिक मंच है, सरकारी वेबसाइट नहीं। आवेदन से पहले विभाग की मूल सूचना पढ़ें। <a href="/privacy.html">गोपनीयता नीति</a></footer></body></html>'''

def study_related_key(item):
    if item.get('category')=='currentAffairs': return 'current-affairs'
    if item.get('category')!='books': return ''
    title=str(item.get('title') or '')
    if re.search(r'rajasthan|rssb|rpsc|reet|राजस्थान',title,re.I): return 'rajasthan'
    if re.search(r'\bssc\b|एसएससी',title,re.I): return 'ssc'
    return ''
def related_study(item,path,entries):
    key=study_related_key(item)
    if not key or not detail_indexable(item): return ''
    choices=[]
    for other,target in entries:
        if target==path or study_related_key(other)!=key or not detail_indexable(other): continue
        choices.append(f'<li><a href="{e(target)}">{e(other.get("title"))}</a></li>')
        if len(choices)==3: break
    if not choices: return ''
    return '<section aria-labelledby="related-study"><h2 id="related-study">संबंधित अध्ययन सामग्री</h2><ul>'+''.join(choices)+'</ul></section>'
def render_individual_page(item,slug,related_entries=()):
    title=str(item.get('title') or 'अपडेट')
    cat=item.get('category')
    org=item.get('organization') or ''
    desc=str(item.get('description') or 'सटीक पात्रता और तिथियों की पुष्टि मूल स्रोत पर करें।')
    source=official_url(item.get('official_url'))
    pdf=public_pdf(item.get('file_url'))
    date=date_only(item.get('created_at'))
    path=f'/updates/{slug}.html'
    # Existing records have no independently verified date/employer/application data. Use Article,
    # never imply eligibility for the active jobs rich result.
    schema={'@context':'https://schema.org','@type':'Article','headline':title,'description':desc[:300],'mainEntityOfPage':BASE_URL+path,'publisher':{'@type':'Organization','name':'Apna eMitra','url':BASE_URL}}
    if date: schema['datePublished']=date
    modified=date_only(item.get('updated_at'))
    if modified and (not date or modified>=date): schema['dateModified']=modified
    fields=''.join(f'<dt>{label}</dt><dd>{e(item[key])}</dd>' for label,key in [('विभाग','organization'),('योग्यता','qualification'),('अंतिम तिथि','last_date'),('फीस','fee')] if item.get(key))
    msg='आवेदन की अंतिम तिथि समाप्त हो सकती है। नया आधिकारिक नोटिस देखें।' if cat=='jobs' and expired(item.get('last_date')) else 'मूल सूचना से पात्रता, शुल्क और महत्वपूर्ण तिथियों की पुष्टि करें।'
    if cat in RECRUITMENT and not source: msg='मूल आधिकारिक लिंक की पुष्टि बाकी है। इस सूचना के आधार पर आवेदन या भुगतान न करें। संबंधित भर्ती बोर्ड पर जाएँ।'
    links=(f'<a class="button" href="{e(source)}" target="_blank" rel="noopener noreferrer">आधिकारिक स्रोत देखें</a>' if source else '')+(f'<a class="button green" href="{e(pdf)}" target="_blank" rel="noopener noreferrer">सार्वजनिक PDF / संसाधन</a>' if pdf else '')
    if item.get('file_url') and not pdf: links+='<p>इस PDF का सार्वजनिक लिंक अभी उपलब्ध नहीं है।</p>'
    body=f'<article><p class="eyebrow">Apna eMitra • {e(date)}</p><h1>{e(title)}</h1><p class="notice">{e(msg)}</p><dl>{fields}</dl><p class="description">{e(desc)}</p><div class="actions">{links}<a class="button secondary" href="/#official-portals">भर्ती बोर्ड और सरकारी पोर्टल</a><a class="button secondary" href="/exam-preparation/">परीक्षा की तैयारी</a></div><p>नई आवेदन, दस्तावेज़ अपलोड और भुगतान सेवाएँ बंद हैं।</p></article>'
    tags=[tag.strip() for tag in str(item.get('seo_tags') or '')[:250].split(',') if tag.strip()][:15]
    if tags:
        body += '<p class="description"><strong>विषय:</strong> '+e(' · '.join(tags))+'</p>'
    body += related_study(item,path,related_entries)
    return layout(title, item.get('meta_description') or title+' — '+desc, path,body,schema if detail_indexable(item) else None,robots='index, follow' if detail_indexable(item) else 'noindex, follow',category=CATEGORY_PATH.get(cat),seo_title=item.get('seo_title'))
def match(item,group):
    c=item.get('category')
    if group=='rajasthan': return c=='jobs' and bool(re.search(r'rajasthan|rssb|rpsc|rsmssb|राजस्थान',str(item.get('title',''))+' '+str(item.get('organization','')),re.I))
    if group=='study': return c in ('currentAffairs','books')
    if group=='services': return c in ('schemes','documents','emitraForms')
    return c==group
def unavailable_page(path):
    # Neutral noindex tombstone: no unverified title, description, dates,
    # payment link, PDF, or recruitment details from the source row.
    return layout('सूचना अभी उपलब्ध नहीं है','यह सूचना वर्तमान प्रकाशित सूची में नहीं है।',path,'<h1>सूचना अभी उपलब्ध नहीं है</h1><p>वर्तमान सार्वजनिक जानकारी के लिए <a href="/latest-jobs/">नवीनतम नौकरियाँ</a> या <a href="/">होम</a> देखें।</p>',robots='noindex, follow')

def hold_unverified_recruitment(target,path):
    # A new unsourced row must never create a public file. If an existing URL
    # has lost its source, only the exact reviewed legacy bytes can remain;
    # any other old output is replaced by a neutral, unlisted noindex page.
    if not target.exists():
        return 'withheld (no detail file)'
    expected=LEGACY_UNVERIFIED_PLACEHOLDERS.get(target.name)
    if expected and hashlib.sha256(target.read_bytes()).hexdigest()==expected:
        return 'preserved reviewed noindex placeholder'
    target.write_text(unavailable_page(path),encoding='utf-8')
    return 'retired to neutral noindex placeholder'

def build(items, authoritative=False):
    load_series(ROOT)  # fail before generating files on an invalid manifest
    UPDATES_DIR.mkdir(exist_ok=True)
    existing={}
    for f in sorted(UPDATES_DIR.glob('*.html')):
        existing.setdefault(f.stem.rsplit('-',1)[-1],f.stem)
    if not items: raise ValueError('Empty response: refuse to replace website output')
    if any(item.get('status','published')!='published' for item in items): raise ValueError('Only published rows are accepted')
    entries=[]; held=[]; urls=[('/',None),('/privacy.html',None)]
    used=set()
    for item in items:
        uid=str(item.get('id') or '')
        if not re.fullmatch(r'[0-9a-fA-F-]{36}',uid): raise ValueError('Invalid record ID')
        slug=existing.get(uid[:8],preferred_slug(item,uid))
        if not re.fullmatch(r'[a-zA-Z0-9-]+',slug): raise ValueError('Unsafe slug')
        if slug in used: raise ValueError('Duplicate detail slug')
        used.add(slug)
        path=f'/updates/{slug}.html'
        if item.get('category') in RECRUITMENT and not official_url(item.get('official_url')):
            held.append(path)
            continue
        entries.append((item,path))
        if detail_indexable(item): urls.append((path,date_only(item.get('updated_at')) or date_only(item.get('created_at'))))
    # Avoid replacing all public output with an empty list if the source snapshot
    # contains nothing eligible to render. Validate every slug before any write.
    if not entries:
        raise ValueError('No renderable published records: refuse to replace website output')
    for path in held:
        result=hold_unverified_recruitment(UPDATES_DIR/Path(path).name,path)
        print(f'Unverified recruitment {path}: {result}')
    # Build links from the same generated snapshot, after all slugs are validated.
    for item,path in entries:
        target=UPDATES_DIR/Path(path).name
        target.write_text(render_individual_page(item,target.stem,entries),encoding='utf-8')
    # A complete successful live published-only snapshot is authoritative. Never retire pages
    # based on a partial local fixture; keep old URLs but remove stale public content.
    if authoritative:
        for f in UPDATES_DIR.glob('*.html'):
            if f.stem in used: continue
            f.write_text(unavailable_page(f'/updates/{f.name}'),encoding='utf-8')
    library_link=build_library(ROOT, entries, urls, layout)
    for page,(title,group) in PAGES.items():
        cards=[]
        for item,path in entries:
            if not match(item,group): continue
            suffix=' • अंतिम तिथि बीत चुकी है' if item.get('category')=='jobs' and expired(item.get('last_date')) else ''
            study_attr = f' data-category="{e(item.get("category"))}"' if group=='study' else ''
            cards.append(f'<li{study_attr}><a href="{e(path)}">{e(item.get("title"))}</a><small>{e(str(item.get("created_at") or "")[:10]+suffix)}</small></li>')
        if group=='prep':
            cards=['<li><strong>SSC / रेलवे / बैंकिंग:</strong> मूल सिलेबस देखें। रोज गणित, रीजनिंग, भाषा और सामान्य ज्ञान का अभ्यास करें।</li>','<li><strong>राजस्थान CET, REET, RPSC, RSSB:</strong> बोर्ड का नोटिफिकेशन, विषयवार पाठ्यक्रम और राजस्थान GK पढ़ें।</li>','<li><a href="/current-affairs/">करेंट अफेयर्स</a> तथा <a href="/study-material/">अध्ययन सामग्री</a>। NCERT की <a href="https://ncert.nic.in/textbook.php">मूल किताबें</a> देखें।</li>','<li>साप्ताहिक पुनरावृत्ति, पिछले प्रश्नपत्र और गलत उत्तरों की नोटबुक बनाएँ।</li>']
        if group=='services': cards.append('<li><a href="https://emitra.rajasthan.gov.in/">राजस्थान ई-मित्र</a> · <a href="https://sso.rajasthan.gov.in/">SSO</a> · <a href="https://digilocker.gov.in/">DigiLocker</a> — व्यक्तिगत जानकारी केवल मूल सरकारी पोर्टल पर दें।</li>')
        intro=f'<h1>{e(title)}</h1><p>{e(CATEGORY_GUIDES[page])}</p>'
        published=f'<h2>प्रकाशित जानकारी</h2><ul class="cards">{"".join(cards) or "<li>नई सत्यापित सामग्री आने पर यहाँ उपलब्ध होगी।</li>"}</ul>'
        if group=='study': body=intro+study_intro()+study_list(cards)+library_link
        elif group=='prep': body=intro+prep_intro()+published
        else: body=intro+published
        body+=PRACTICAL_GUIDES[page]
        directory=ROOT/page; directory.mkdir(exist_ok=True);(directory/'index.html').write_text(layout(title,CATEGORY_GUIDES[page],f'/{page}/',body),encoding='utf-8');urls.append((f'/{page}/',None))
    (ROOT/'sitemap.xml').write_text(sitemap_xml(urls),encoding='utf-8')
    print(f'Built {len(entries)} detail pages, {len(PAGES)} category pages, {len(urls)} sitemap entries; held {len(held)} unverified recruitment rows')
def main():
    a=argparse.ArgumentParser();a.add_argument('--input',help='Local snapshot of public published rows only, for offline build');args=a.parse_args()
    if args.input: items=json.loads(Path(args.input).read_text())
    else:
        import requests
        items=fetch_published(requests,os.environ.get('SUPABASE_URL','https://nldekfmoswqecdvydoee.supabase.co').strip().rstrip('/'),PUBLIC_KEY,include_seo=True)
    if not isinstance(items,list) or not items: raise ValueError('Empty response: refuse to replace website output')
    if args.input and any(item.get("status")!="published" for item in items): raise ValueError("Offline snapshot requires explicit published status")
    build(items,authoritative=not bool(args.input))
if __name__=='__main__':main()

