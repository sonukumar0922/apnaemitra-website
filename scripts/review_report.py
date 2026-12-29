"""Generate a review-only handoff from official-source discovery, without any writes to Supabase."""
from collections import Counter
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo
import json
from content_safety import official_url

def write_review_report(rows, successes, failures, source_report, config):
    reports = json.loads(source_report.read_text(encoding='utf-8')) if source_report.exists() else []
    sources = json.loads(config.read_text(encoding='utf-8'))
    candidates = [r for r in rows if r.get('status') == 'draft' and official_url(r.get('official_url'))]
    out = {
        'generated_at_ist': datetime.now(ZoneInfo('Asia/Kolkata')).isoformat(),
        'mode': 'editorial_review_only',
        'successful_sources': successes,
        'skipped_sources': failures,
        'categories': dict(Counter(r.get('category','unknown') for r in candidates)),
        # New, additive diagnostics; retain the original source reports and counts.
        'source_health': dict(Counter(row.get('health_status', 'unknown') for row in reports)),
        'sources': reports,
        'manual_review_sources': [{'name':s['name'],'url':s['url']} for s in sources if s.get('enabled') and official_url(s.get('url'))],
        'current_affairs_leads': [{'title':r['title'],'source_url':r['official_url']} for r in candidates if r.get('category')=='currentAffairs'],
        'warning': 'Candidate links are not verified facts. Do not publish without editorial review.'
    }
    Path('review-report.json').write_text(json.dumps(out, ensure_ascii=False, indent=2)+'\n',encoding='utf-8')
    # Unverified editorial worksheet; never put it into study-data or generate a public PDF.
    Path('current-affairs-review.json').write_text(json.dumps({
        'date': datetime.now(ZoneInfo('Asia/Kolkata')).date().isoformat(),
        'verified':False,'facts':[],'mcq':[],
        'leads_for_editor':out['current_affairs_leads'],
        'instructions':'मूल स्रोत पढ़ें; पुष्टि किए तथ्य और MCQ स्वयं भरें। सत्यापन के बाद ही study-data में रखें।'
    },ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print('Review report ready;', len(candidates), 'editorial candidates (not published).')
