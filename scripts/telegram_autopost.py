#!/usr/bin/env python3
"""Auto-post newly published Apna eMitra updates to Telegram channel without duplicates."""
import json
import os
import re
from pathlib import Path
import requests

ROOT = Path(__file__).resolve().parents[1]
STATE_FILE = ROOT / "data" / "telegram_posted.json"
BASE_URL = "https://apnaemitra.in"
SUPABASE_URL = os.environ.get("SUPABASE_URL", "https://nldekfmoswqecdvydoee.supabase.co").strip().rstrip("/")
PUBLIC_KEY = "sb_publishable_daAJCobNvEO5i8QPfhFA1A_V0YP0yCY"

CATEGORY_HEADERS = {
    "jobs": "🚨 नई सरकारी भर्ती (Latest Govt Job)",
    "admitCards": "🎫 एडमिट कार्ड जारी (Admit Card)",
    "results": "🏆 परीक्षा परिणाम जारी (Exam Result)",
    "currentAffairs": "📰 करेंट अफेयर्स PDF (Current Affairs)",
    "books": "📚 निःशुल्क अध्ययन सामग्री / किताबें",
    "emitraForms": "📄 ई-मित्र आवेदन फॉर्म PDF",
    "schemes": "🏛️ सरकारी योजना अपडेट",
}


def make_slug(title, item_id):
    clean = re.sub(r"[^a-zA-Z0-9]+", "-", str(title or "").lower()).strip("-")
    short_id = re.sub(r"[^a-zA-Z0-9]", "", str(item_id or ""))[:8]
    if not clean:
        clean = "update"
    return f"{clean[:60]}-{short_id}" if short_id else clean[:60]


def load_posted_ids():
    if not STATE_FILE.exists():
        return set()
    try:
        data = json.loads(STATE_FILE.read_text(encoding="utf-8"))
        return set(data if isinstance(data, list) else [])
    except Exception:
        return set()


def save_posted_ids(posted_ids):
    STATE_FILE.parent.mkdir(parents=True, exist_ok=True)
    STATE_FILE.write_text(json.dumps(sorted(posted_ids), indent=2) + "\n", encoding="utf-8")


def main():
    token = os.environ.get("TELEGRAM_BOT_TOKEN", "").strip()
    chat_id = os.environ.get("TELEGRAM_CHAT_ID", "@apnaemitra_in").strip()
    if not token:
        print("TELEGRAM_BOT_TOKEN not set; skipping Telegram auto-post.")
        return

    res = requests.get(
        f"{SUPABASE_URL}/rest/v1/portal_content",
        params={"select": "*", "status": "eq.published", "order": "created_at.asc", "limit": "100"},
        headers={"apikey": PUBLIC_KEY},
        timeout=25,
    )
    res.raise_for_status()
    items = res.json()

    posted_ids = load_posted_ids()
    new_count = 0

    for item in items:
        item_id = str(item.get("id") or "")
        if not item_id or item_id in posted_ids:
            continue

        cat = item.get("category", "jobs")
        header = CATEGORY_HEADERS.get(cat, "📢 Apna eMitra अपडेट")
        title = str(item.get("title") or "").strip()
        org = str(item.get("organization") or "").strip()
        qual = str(item.get("qualification") or "").strip()
        last_date = str(item.get("last_date") or "").strip()
        slug = make_slug(title, item_id)
        page_url = f"{BASE_URL}/updates/{slug}.html"

        lines = [header, "", f"📌 *{title}*"]
        if org:
            lines.append(f"🏛️ विभाग: {org}")
        if qual:
            lines.append(f"🎓 योग्यता: {qual}")
        if last_date:
            lines.append(f"⏳ अंतिम तिथि: *{last_date}*")
        lines.extend([
            "",
            f"🔗 पूरी जानकारी व लिंक: {page_url}",
            "💻 घर बैठे फॉर्म भरवाने हेतु: https://apnaemitra.in/#assistance",
            "",
            "👉 जुड़ें: @apnaemitra_in",
        ])

        tg_res = requests.post(
            f"https://api.telegram.org/bot{token}/sendMessage",
            json={
                "chat_id": chat_id,
                "text": "\n".join(lines),
                "parse_mode": "Markdown",
                "disable_web_page_preview": False,
            },
            timeout=20,
        )
        if tg_res.status_code == 200 and tg_res.json().get("ok"):
            posted_ids.add(item_id)
            new_count += 1
            print(f"Posted to Telegram: {title}")
        else:
            print(f"Telegram post failed ({tg_res.status_code}): {tg_res.text}")

    save_posted_ids(posted_ids)
    print(f"Telegram sync complete. New posts sent: {new_count}")


if __name__ == "__main__":
    main()
