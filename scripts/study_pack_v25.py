"""Hindi source-reviewed study packs. Local artifacts only; never fetch or publish."""
import argparse
import calendar
import datetime as dt
import html
import json
import re
from collections import defaultdict
from pathlib import Path
from urllib.parse import parse_qs, urlsplit
from zoneinfo import ZoneInfo


def require(condition, message):
    if not condition:
        raise ValueError(message)


def date(value):
    require(isinstance(value, str) and bool(re.fullmatch(r"\d{4}-\d{2}-\d{2}", value)), "ISO date required")
    return dt.date.fromisoformat(value)


def text(value, limit):
    require(isinstance(value, str) and 0 < len(value.strip()) <= limit and value == value.strip()
            and not any(ord(c) < 32 for c in value), "Invalid text")
    return value


def official_release(url):
    # Initial allowlist is PIB article endpoints only, not arbitrary .gov.in pages.
    if not isinstance(url, str) or re.search(r"[\\\x00-\x20\x7f]", url):
        return False
    try:
        p = urlsplit(url)
        q = parse_qs(p.query, strict_parsing=True)
        return (p.scheme == "https" and p.netloc in ("www.pib.gov.in", "pib.gov.in")
                and p.path in ("/PressReleasePage.aspx", "/PressReleseDetailm.aspx", "/PressReleaseIframePage.aspx")
                and not p.fragment and set(q) <= {"PRID", "lang", "reg"}
                and len(q.get("PRID", [])) == 1 and bool(re.fullmatch(r"[0-9]+", q["PRID"][0]))
                and all(len(v) == 1 and bool(re.fullmatch(r"[0-9]+", v[0])) for v in q.values()))
    except ValueError:
        return False


def validate(day, today=None):
    today = today or dt.datetime.now(ZoneInfo("Asia/Kolkata")).date()
    require(isinstance(day, dict) and type(day.get("schema")) is int and day["schema"] == 1
            and day.get("status") == "source_checked_preview", "Only source-checked previews are accepted")
    edition = date(day.get("date"))
    require(edition <= today, "Future edition")
    facts, questions = day.get("facts"), day.get("mcq")
    require(isinstance(facts, list) and 1 <= len(facts) <= 25, "1-25 facts required")
    require(isinstance(questions, list) and len(questions) == len(facts), "One MCQ per fact required")
    by_id = {}
    seen = set()
    for f in facts:
        require(isinstance(f, dict), "Invalid fact")
        key = text(f.get("id"), 64)
        require(bool(re.fullmatch(r"[a-z0-9-]+", key)) and key not in by_id, "Duplicate/invalid fact id")
        text(f.get("category"), 60)
        body = text(f.get("text"), 700)
        require(body not in seen, "Duplicate fact")
        seen.add(body)
        answer = text(f.get("answer"), 120)
        require(answer in body, "Correct answer must occur in its fact")
        s = f.get("source")
        require(isinstance(s, dict) and official_release(s.get("url")), "Direct PIB source required")
        text(s.get("publisher"), 100)
        text(s.get("title"), 180)
        require(date(s.get("published")) <= date(s.get("checked")) <= edition, "Invalid source date order")
        by_id[key] = f
    used, prompts = set(), set()
    for q in questions:
        require(isinstance(q, dict), "Invalid question")
        key = text(q.get("fact"), 64)
        require(key in by_id and key not in used, "Invalid/duplicate fact reference")
        prompt = text(q.get("question"), 300)
        require(prompt not in prompts, "Duplicate question")
        options = q.get("options")
        require(isinstance(options, list) and len(options) == 4, "Four options required")
        options = [text(o, 120) for o in options]
        require(len({o.casefold() for o in options}) == 4, "Duplicate options")
        index = q.get("answer")
        require(type(index) is int and 0 <= index < 4 and options[index] == by_id[key]["answer"], "Answer mismatch")
        used.add(key)
        prompts.add(prompt)
    return edition


def groups(days):
    result = defaultdict(list)
    seen = set()
    for day in sorted(days, key=lambda d: d["date"]):
        d = validate(day)
        require(d not in seen, "Duplicate edition")
        seen.add(d)
        y, w, _ = d.isocalendar()
        for kind, label in (("daily", str(d)), ("weekly", f"{y}-W{w:02}"), ("monthly", d.strftime("%Y-%m"))):
            result[kind, label].append(day)
    for (kind, label), values in sorted(result.items()):
        expected = 1 if kind == "daily" else 7 if kind == "weekly" else calendar.monthrange(*map(int, label.split("-")))[1]
        if len(values) == expected:
            yield kind, label, values
        else:
            print(f"Incomplete {kind} {label}: {len(values)}/{expected}; skipped")


CSS = """
@page { size:A4; margin:14mm; @bottom-center {content:"apnaemitra.in | पृष्ठ " counter(page); font-size:9pt;} }
* {box-sizing:border-box}
body {font-family:'Noto Sans Devanagari',sans-serif; color:#172c43; font-size:11pt; line-height:1.55; margin:0}
main {max-width:760px; margin:auto; padding:16px}
header {background:#123653;color:white;padding:14px 18px;border-radius:10px}
h1 {font-size:20pt;margin:0} h2 {font-size:15pt;margin:16px 0 8px;color:#123653}
h3 {font-size:11pt;margin:0 0 3px} p {margin:4px 0}
.badge {color:#ffe1a1;font-size:10pt}
article,fieldset,.answer {border:1px solid #d9e2eb;border-radius:7px;padding:8px 12px;margin:6px 0;break-inside:avoid;min-width:0}
article {border-left:4px solid #16836c}
small {font-size:9pt;color:#41566e} a {color:#075c91;overflow-wrap:anywhere}
label {display:block;padding:4px;cursor:pointer} legend {font-weight:bold;padding:0 4px}
button {font:inherit;color:white;background:#123653;padding:10px 18px;border:0;border-radius:6px}
button:focus-visible,a:focus-visible,input:focus-visible {outline:3px solid #b76400;outline-offset:3px}
.print-only {display:none}
@media print {main {padding:0;max-width:none}.screen-only{display:none!important}.print-only{display:block}.answers{break-before:page}header{-webkit-print-color-adjust:exact;print-color-adjust:exact} fieldset{padding:6px 10px}}
"""
JS = """
document.querySelector('#score').addEventListener('click', () => {
  const groups = [...document.querySelectorAll('fieldset')];
  const selected = groups.map(g => g.querySelector('input:checked'));
  const result = document.querySelector('#result');
  if (selected.some(x => !x)) { result.textContent = 'कृपया सभी प्रश्नों के उत्तर चुनें।'; return; }
  const correct = selected.filter(x => x.value === x.closest('fieldset').dataset.correct).length;
  result.textContent = 'आपका स्कोर: ' + correct + ' / ' + groups.length;
  document.querySelector('#answers').open = true;
});
"""


def render(days, label):
    e = lambda value: html.escape(str(value), quote=True)
    facts, questions, answers = [], [], []
    i = 0
    for day in days:
        by_id = {f["id"]: f for f in day["facts"]}
        facts.append(f'<h3>{e(day["date"])}</h3>')
        for f in day["facts"]:
            s = f["source"]
            facts.append(f'<article><h3>{e(f["category"])}</h3><p>{e(f["text"])}</p>'
                         f'<small><a href="{e(s["url"])}">{e(s["publisher"])}: {e(s["title"])}</a>'
                         f' | जारी: {e(s["published"])} | जाँच: {e(s["checked"])}</small></article>')
        for q in day["mcq"]:
            i += 1
            f = by_id[q["fact"]]
            opts = "".join(f'<label><input class="screen-only" type="radio" name="q{i}" value="{j}"> '
                           f'{chr(65+j)}. {e(o)}</label>' for j, o in enumerate(q["options"]))
            questions.append(f'<fieldset data-correct="{q["answer"]}"><legend>{i}. {e(q["question"])}</legend>{opts}</fieldset>')
            answers.append(f'<div class="answer"><h3>{i}. {chr(65+q["answer"])}. {e(f["answer"])}</h3>'
                           f'<p>{e(f["text"])}</p><small><a href="{e(f["source"]["url"])}">आधिकारिक स्रोत</a></small></div>')
    answer_html = "".join(answers)
    return f"""<!DOCTYPE html><html lang="hi"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><meta name="robots" content="noindex,nofollow">
<title>Apna eMitra | करेंट अफेयर्स {e(label)}</title><style>{CSS}</style></head>
<body><main><header><h1>Apna eMitra</h1><p>आवेदन से सफलता तक | हिंदी करेंट अफेयर्स और MCQ</p>
<p>{e(label)} | {i} तथ्य और {i} प्रश्न</p><p class="badge">स्रोत-जाँचा समीक्षा संस्करण - सार्वजनिक प्रकाशन हेतु स्वीकृत नहीं</p></header>
<p><small>चयनित आधिकारिक विज्ञप्तियाँ; यह संपूर्ण समाचार सूची नहीं है। घोषणा और सम्पन्न घटना में अंतर ध्यान दें।</small></p>
<h2>महत्वपूर्ण तथ्य</h2>{''.join(facts)}<h2>अभ्यास प्रश्न</h2>{''.join(questions)}
<div class="screen-only"><button id="score" type="button">स्कोर देखें</button><p id="result" role="status" aria-live="polite"></p>
<details id="answers"><summary>उत्तरमाला एवं व्याख्या</summary>{answer_html}</details></div>
<section class="answers print-only"><h2>उत्तरमाला एवं व्याख्या</h2>{answer_html}</section>
</main><script>{JS}</script></body></html>"""


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--input", type=Path, default=Path("scripts/study_preview"))
    p.add_argument("--output", type=Path, default=Path("study-preview-output"))
    p.add_argument("--html-only", action="store_true")
    a = p.parse_args()
    paths = sorted(a.input.glob("*.json"))
    require(bool(paths), "No review inputs; nothing generated")
    days = [json.loads(path.read_text(encoding="utf-8")) for path in paths]
    packs = list(groups(days))  # Validate everything before generating anything.
    # Refuse to reuse a directory, preventing stale artifacts from prior editions.
    a.output.mkdir(parents=True, exist_ok=False)
    if not a.html_only:
        from weasyprint import HTML
    for kind, label, values in packs:
        base = a.output / f"{kind}-{label}"
        doc = render(values, label)
        base.with_suffix(".html").write_text(doc, encoding="utf-8")
        if not a.html_only:
            # All resources are embedded text/CSS. No external asset fetching.
            def blocked(url, *args, **kwargs):
                raise ValueError("External resources disabled")
            HTML(string=doc, url_fetcher=blocked).write_pdf(base.with_suffix(".pdf"))
        print(f"Generated review-only {kind}-{label}")


if __name__ == "__main__":
    main()
