"""Generate Hindi study PDFs from editorially verified JSON; never invent facts."""
import argparse
import calendar
import datetime as dt
import html
import json
from collections import defaultdict
from pathlib import Path
from weasyprint import HTML
from content_safety import official_url
from zoneinfo import ZoneInfo

ROOT = Path("study-output")


def validate(day):
    # यदि तारीख में गलती से लंबा डैश (—) आ गया हो तो उसे सामान्य डैश (-) में बदलें
    raw_date = str(day.get("date", "")).replace("—", "-").replace("–", "-").strip()
    date = dt.date.fromisoformat(raw_date)
    day["date"] = str(date)

    if date > dt.datetime.now(ZoneInfo('Asia/Kolkata')).date() or day.get("verified") is not True:
        raise ValueError("Unverified or future date is not allowed")

    facts = day.get("facts") or []
    questions = day.get("mcq") or []

    if not (1 <= len(facts) <= 25):
        raise ValueError("Need between 1 and 25 verified facts")
    if not (1 <= len(questions) <= 50):
        raise ValueError("Need between 1 and 50 MCQs")

    for f in facts:
        if not str(f.get("text", "")).strip() or not official_url(f.get("url")):
            raise ValueError("Each fact must have text and a valid https:// source URL")

    for q in questions:
        opts = q.get("options") or []
        ans = q.get("answer")
        fact_idx = q.get("fact")
        if (
            not isinstance(q.get('question'), str) or not q['question'].strip()
            or not isinstance(opts, list)
            or any(not isinstance(o, str) or not o.strip() for o in opts)
            or len(opts) != 4
            or len(set(opts)) != 4
            or type(ans) is not int
            or not (0 <= ans < 4)
            or type(fact_idx) is not int
            or not (0 <= fact_idx < len(facts))
            or not str(q.get("explanation", "")).strip()
        ):
            raise ValueError(f"Invalid MCQ format: {q.get('question', '')[:40]}")

    if len({q["question"].strip() for q in questions}) != len(questions):
        raise ValueError("Duplicate questions found in JSON")

    return date


def render(days, label, path):
    e = lambda x: html.escape(str(x))
    parts = [
        '<div class="header">'
        "<h1>Apna eMitra (apnaemitra.in)</h1>"
        f"<h2>दैनिक करेंट अफेयर्स एवं सामान्य ज्ञान — {e(label)}</h2>"
        "<p>सरकारी परीक्षाओं हेतु सत्यापित अध्ययन सामग्री | आवेदन से सफलता तक</p>"
        "</div>"
    ]

    for day in days:
        parts.append(f'<h2 class="sec-title">📌 {e(day["date"])} — प्रमुख तथ्य एवं समाचार</h2>')
        for i, f in enumerate(day["facts"], 1):
            parts.append(f'<div class="fact-box"><b>{i}.</b> {e(f["text"])}<br><a href="{e(f["url"])}">स्रोत: {e(f["url"])}</a></div>')

        parts.append('<h2 class="sec-title">📝 अभ्यास प्रश्न (MCQs & व्याख्या)</h2>')
        for i, q in enumerate(day["mcq"], 1):
            opts_html = "".join(f"<li>{e(o)}</li>" for o in q["options"])
            parts.append(
                f'<section class="q-box">'
                f"<p><b>प्रश्न {i}. {e(q['question'])}</b></p>"
                f'<ol type="A">{opts_html}</ol>'
                f'<p class="ans"><b>✅ सही उत्तर:</b> {e(q["options"][q["answer"]])} — '
                f'{e(q["explanation"])} <span>(स्रोत तथ्य {q.get("fact", 0) + 1})</span></p>'
                f"</section>"
            )

    html_doc = f"""<!DOCTYPE html>
<html lang="hi">
<head>
<meta charset="utf-8">
<style>
@page {{
  size: A4;
  margin: 16mm;
  @bottom-center {{ content: "apnaemitra.in | पृष्ठ " counter(page); font-size: 9pt; color: #64748b; }}
}}
body {{ font-family: "Noto Sans Devanagari", sans-serif; font-size: 10.5pt; line-height: 1.55; color: #1e293b; }}
.header {{ background: #0f294a; color: #ffffff; padding: 14px 18px; border-radius: 8px; margin-bottom: 16px; }}
.header h1 {{ margin: 0; font-size: 18pt; color: #34d399; }}
.header h2 {{ margin: 4px 0; font-size: 13pt; color: #ffffff; }}
.header p {{ margin: 0; font-size: 9.5pt; color: #cbd5e1; }}
.sec-title {{ color: #0f294a; border-bottom: 2px solid #0f294a; padding-bottom: 4px; margin-top: 18px; font-size: 12.5pt; }}
.fact-box {{ background: #f8fafc; border-left: 3px solid #059669; padding: 7px 10px; margin-bottom: 8px; border-radius: 4px; }}
.q-box {{ border: 1px solid #e2e8f0; border-radius: 6px; padding: 9px 12px; margin-bottom: 10px; break-inside: avoid; }}
.q-box p {{ margin: 0 0 5px 0; }}
.q-box ol {{ margin: 4px 0 6px 20px; padding: 0; }}
.ans {{ background: #ecfdf5; color: #065f46; padding: 5px 8px; border-radius: 4px; font-size: 9.8pt; }}
a {{ color: #0369a1; text-decoration: none; font-size: 9pt; }}
</style>
</head>
<body>{''.join(parts)}</body>
</html>"""
    HTML(string=html_doc).write_pdf(path)


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--write", action="store_true")
    p.add_argument("--input", default="study-data")
    a = p.parse_args()
    if a.write: raise SystemExit("Public PDF upload paused: review artifact and publish via Admin.")

    ROOT.mkdir(exist_ok=True)
    groups = defaultdict(list)
    seen = set()

    for f in sorted(Path(a.input).glob("*.json")):
        day = json.loads(f.read_text(encoding="utf-8"))
        date = validate(day)
        if date in seen:
            raise ValueError(f"Duplicate date: {date}")
        seen.add(date)
        groups[("daily", str(date))].append(day)
        y, w, _ = date.isocalendar()
        groups[("weekly", f"{y}-W{w:02}")].append(day)
        groups[("monthly", date.strftime("%Y-%m"))].append(day)

    for (kind, label), days in sorted(groups.items()):
        expected = 1 if kind == "daily" else 7 if kind == "weekly" else calendar.monthrange(*map(int, label.split("-")))[1]
        if len(days) != expected:
            print("Incomplete period, skipped:", label)
            continue
        path = ROOT / f"{kind}-{label}.pdf"
        render(sorted(days, key=lambda d: d["date"]), label, path)
        if a.write:
            upload(path, label)

    print("Verified input days:", len(seen))


if __name__ == "__main__":
    main()
