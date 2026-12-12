#!/usr/bin/env python3
"""Generate individual SEO pages and dynamic sitemap.xml from published Supabase records."""
import html
import json
import os
import re
from datetime import datetime
from pathlib import Path
from urllib.parse import urlparse
from zoneinfo import ZoneInfo
import requests

ROOT = Path(__file__).resolve().parents[1]
UPDATES_DIR = ROOT / "updates"
BASE_URL = "https://apnaemitra.in"
TODAY_IST = datetime.now(ZoneInfo("Asia/Kolkata")).date().isoformat()

STATIC_PAGES = [
    ("/", "1.0", "daily"),
    ("/privacy.html", "0.3", "monthly"),
]

CATEGORY_LABELS = {
    "jobs": ("Latest Govt Job", "सरकारी नौकरी भर्ती सूचना"),
    "admitCards": ("Admit Card", "परीक्षा प्रवेश पत्र डाउनलोड"),
    "results": ("Exam Result", "परीक्षा परिणाम एवं कट-ऑफ"),
    "currentAffairs": ("Current Affairs", "करेंट अफेयर्स एवं सामान्य ज्ञान"),
    "books": ("Books & Study PDF", "निःशुल्क अध्ययन सामग्री व किताबें"),
    "emitraForms": ("e-Mitra Form PDF", "ई-मित्र आवेदन फॉर्म व शपथ पत्र"),
    "schemes": ("Govt Scheme", "सरकारी एवं किसान योजना"),
    "documents": ("Document Guide", "दस्तावेज़ बनवाने की प्रक्रिया"),
}


def safe_https(url):
    try:
        p = urlparse(str(url or "").strip())
        return p.geturl() if p.scheme == "https" and p.netloc else ""
    except Exception:
        return ""


def make_slug(title, item_id):
    clean = re.sub(r"[^a-zA-Z0-9]+", "-", str(title or "").lower()).strip("-")
    short_id = re.sub(r"[^a-zA-Z0-9]", "", str(item_id or ""))[:8]
    if not clean:
        clean = "update"
    return f"{clean[:60]}-{short_id}" if short_id else clean[:60]


def render_individual_page(item, slug):
    esc = lambda v: html.escape(str(v or "").strip())
    cat = item.get("category", "jobs")
    en_label, hi_label = CATEGORY_LABELS.get(cat, ("Update", "नवीनतम सूचना"))
    title = esc(item.get("title") or "Apna eMitra Update")
    org = esc(item.get("organization") or "Official Board / Department")
    qual = esc(item.get("qualification"))
    last_date = esc(item.get("last_date"))
    fee = esc(item.get("fee"))
    desc = esc(item.get("description") or f"{title} की संपूर्ण जानकारी, पात्रता, महत्वपूर्ण तिथियां और आधिकारिक लिंक।")
    meta_desc = esc(re.sub(r"\s+", " ", item.get("description") or f"{title} - {hi_label} | Apna eMitra")[:155])
    official_url = safe_https(item.get("official_url"))
    file_url = safe_https(item.get("file_url"))
    page_url = f"{BASE_URL}/updates/{slug}.html"
    created_date = str(item.get("created_at") or TODAY_IST)[:10]

    schema_data = {
        "@context": "https://schema.org",
        "@type": "JobPosting" if cat == "jobs" else "Article",
        "headline": item.get("title") or "",
        "title": item.get("title") or "",
        "description": re.sub(r"\s+", " ", item.get("description") or item.get("title") or "")[:300],
        "datePosted": created_date,
        "publisher": {
            "@type": "Organization",
            "name": "Apna eMitra",
            "url": BASE_URL,
            "logo": {"@type": "ImageObject", "url": f"{BASE_URL}/apnaemitralogo.png"},
        },
        "mainEntityOfPage": page_url,
    }
    if cat == "jobs":
        schema_data["hiringOrganization"] = {"@type": "Organization", "name": item.get("organization") or "Government Department"}
        if item.get("last_date"):
            schema_data["validThrough"] = item["last_date"]
        schema_data["jobLocation"] = {"@type": "Place", "address": {"@type": "PostalAddress", "addressCountry": "IN"}}

    schema_json = json.dumps(schema_data, ensure_ascii=False).replace("</", "<\\/")

    rows = []
    if item.get("organization"):
        rows.append(f"<tr><th class='text-left py-2.5 px-3 bg-slate-100 w-1/3'>विभाग / बोर्ड</th><td class='py-2.5 px-3'>{org}</td></tr>")
    if qual:
        rows.append(f"<tr><th class='text-left py-2.5 px-3 bg-slate-100'>योग्यता (Qualification)</th><td class='py-2.5 px-3'>{qual}</td></tr>")
    if last_date:
        rows.append(f"<tr><th class='text-left py-2.5 px-3 bg-slate-100'>अंतिम तिथि (Last Date)</th><td class='py-2.5 px-3 font-bold text-red-700'>{last_date}</td></tr>")
    if fee:
        rows.append(f"<tr><th class='text-left py-2.5 px-3 bg-slate-100'>आवेदन शुल्क (Fee)</th><td class='py-2.5 px-3'>{fee}</td></tr>")

    table_html = f"<table class='w-full text-xs sm:text-sm border border-slate-200 rounded-xl overflow-hidden mb-5 divide-y divide-slate-200'>{''.join(rows)}</table>" if rows else ""

    return f"""<!DOCTYPE html>
<html lang="hi">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>{title} | Apna eMitra</title>
    <meta name="description" content="{meta_desc}">
    <meta name="robots" content="index, follow">
    <link rel="canonical" href="{page_url}">
    <link rel="icon" type="image/png" href="/apnaemitralogo.png">
    <meta property="og:type" content="article">
    <meta property="og:url" content="{page_url}">
    <meta property="og:title" content="{title} | Apna eMitra">
    <meta property="og:description" content="{meta_desc}">
    <meta property="og:image" content="{BASE_URL}/apnaemitralogo.png">
    <script src="https://cdn.tailwindcss.com"></script>
    <link href="https://fonts.googleapis.com/css2?family=Poppins:wght@400;600;700;800&display=swap" rel="stylesheet">
    <style>body {{ font-family: 'Poppins', sans-serif; }}</style>
    <script type="application/ld+json">{schema_json}</script>
</head>
<body class="bg-slate-50 text-slate-800 min-h-screen flex flex-col">
    <header class="bg-[#0f294a] text-white py-4 px-4 shadow">
        <div class="max-w-4xl mx-auto flex items-center justify-between gap-3">
            <a href="/" class="flex items-center gap-2.5">
                <img src="/apnaemitralogo.png" alt="Apna eMitra" class="w-9 h-9 rounded-xl border border-white/20">
                <div>
                    <span class="text-lg font-extrabold">Apna <span class="text-emerald-400">eMitra</span></span>
                    <p class="text-[10px] text-slate-300">आवेदन से सफलता तक</p>
                </div>
            </a>
            <a href="/" class="bg-white/10 hover:bg-white/20 text-xs font-bold px-3.5 py-2 rounded-xl">← सभी अपडेट्स देखें</a>
        </div>
    </header>

    <main class="max-w-4xl mx-auto w-full px-4 py-8 flex-1">
        <nav class="text-xs text-slate-500 mb-4">
            <a href="/" class="hover:underline">Home</a> &rsaquo; <span>{esc(en_label)}</span>
        </nav>

        <article class="bg-white border border-slate-200 rounded-2xl p-6 sm:p-8 shadow-sm">
            <span class="inline-block text-xs font-bold bg-emerald-100 text-emerald-800 px-3 py-1 rounded-full mb-3">{esc(hi_label)}</span>
            <h1 class="text-xl sm:text-3xl font-extrabold text-slate-900 leading-snug mb-2">{title}</h1>
            <p class="text-xs text-slate-500 mb-5">प्रकाशित तिथि: {esc(created_date)} · स्रोत: {org}</p>

            {table_html}

            <div class="bg-slate-50 border border-slate-200 rounded-xl p-4 text-sm text-slate-700 leading-relaxed whitespace-pre-line mb-6">{desc}</div>

            <div class="flex flex-wrap gap-3">
                {f'<a href="{esc(official_url)}" target="_blank" rel="noopener noreferrer" class="bg-[#0f294a] hover:bg-blue-900 text-white font-bold px-5 py-3 rounded-xl text-xs sm:text-sm">आधिकारिक वेबसाइट / लिंक खोलें →</a>' if official_url else ''}
                {f'<a href="{esc(file_url)}" target="_blank" rel="noopener noreferrer" class="bg-emerald-600 hover:bg-emerald-700 text-white font-bold px-5 py-3 rounded-xl text-xs sm:text-sm">आधिकारिक PDF डाउनलोड करें</a>' if file_url else ''}
                <a href="/#assistance" class="bg-amber-500 hover:bg-amber-600 text-slate-950 font-bold px-5 py-3 rounded-xl text-xs sm:text-sm">घर बैठे फॉर्म भरवाएं (₹40 शुल्क)</a>
            </div>
        </article>
    </main>

    <footer class="bg-slate-950 text-slate-400 text-xs py-6 px-4 text-center mt-10">
        <p class="max-w-3xl mx-auto mb-2">अस्वीकरण: Apna eMitra एक स्वतंत्र सूचना एवं डिजिटल सहायता मंच है। अंतिम पुष्टि संबंधित आधिकारिक वेबसाइट से अवश्य करें।</p>
        <p>&copy; 2026 Apna eMitra (apnaemitra.in)</p>
    </footer>
</body>
</html>
"""


def main():
    base = os.environ.get("SUPABASE_URL", "https://nldekfmoswqecdvydoee.supabase.co").strip().rstrip("/")
    # Public published records can be read safely with the publishable anon key
    public_key = "sb_publishable_daAJCobNvEO5i8QPfhFA1A_V0YP0yCY"
    endpoint = f"{base}/rest/v1/portal_content"

    res = requests.get(
        endpoint,
        params={"select": "*", "status": "eq.published", "order": "created_at.desc", "limit": "500"},
        headers={"apikey": public_key},
        timeout=25,
    )
    res.raise_for_status()
    items = res.json()

    UPDATES_DIR.mkdir(exist_ok=True)
    generated_files = set()
    urls = []

    for path, priority, freq in STATIC_PAGES:
        urls.append((f"{BASE_URL}{path}", TODAY_IST, priority, freq))

    for item in items:
        slug = make_slug(item.get("title"), item.get("id"))
        filename = f"{slug}.html"
        generated_files.add(filename)
        (UPDATES_DIR / filename).write_text(render_individual_page(item, slug), encoding="utf-8")
        lastmod = str(item.get("updated_at") or item.get("created_at") or TODAY_IST)[:10]
        urls.append((f"{BASE_URL}/updates/{filename}", lastmod, "0.8", "weekly"))

    for existing_file in UPDATES_DIR.glob("*.html"):
        if existing_file.name not in generated_files:
            existing_file.unlink()

    sitemap_entries = [
        f"  <url>\n    <loc>{html.escape(loc)}</loc>\n    <lastmod>{html.escape(lastmod)}</lastmod>\n    <changefreq>{freq}</changefreq>\n    <priority>{prio}</priority>\n  </url>"
        for loc, lastmod, prio, freq in urls
    ]
    sitemap_xml = (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
        + "\n".join(sitemap_entries)
        + "\n</urlset>\n"
    )
    (ROOT / "sitemap.xml").write_text(sitemap_xml, encoding="utf-8")
    print(f"SEO build complete: {len(generated_files)} individual pages and {len(urls)} sitemap URLs.")
    if __name__ == "__main__":
    main()
