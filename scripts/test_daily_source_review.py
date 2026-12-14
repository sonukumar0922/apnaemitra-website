import unittest
from pathlib import Path
from daily_source_review import collect_review, render_html, safe_candidates, source_list, PIB
from requests.exceptions import HTTPError

class DailyReview(unittest.TestCase):
    def test_pilot_not_in_existing_writer(self):
        self.assertEqual({s['name'] for s in source_list('pilot')},{'SBI Careers',PIB['name']})
        self.assertNotIn(PIB['name'],(Path(__file__).parent/'sources.json').read_text(encoding='utf-8'))
    def test_rss_duplicates_and_untrusted_links(self):
        raw=b'''<rss><channel><item><title>New government education programme announcement</title><link>https://pib.gov.in/PressReleasePage.aspx?PRID=1234</link></item><item><title>New government education programme announcement</title><link>https://pib.gov.in/PressReleasePage.aspx?PRID=1234</link></item><item><title>Untrusted government news announcement</title><link>https://evil.test/PressReleasePage.aspx?PRID=56</link></item></channel></rss>'''
        report=collect_review([PIB],lambda *a,**k:(raw,PIB['url']))
        self.assertEqual(len(report['candidates']),1)
        self.assertFalse(report['published'])
        self.assertEqual(report['candidates'][0]['category'],'currentAffairs')
        self.assertNotIn('evil.test',render_html(report))
    def test_error_is_not_empty_success(self):
        def fail(*a,**k): raise HTTPError('HTTP 403')
        report=collect_review([PIB],fail)
        self.assertEqual(report['sources'][0]['status'],'unavailable')
        self.assertEqual(report['candidates'],[])
    def test_escaped_and_draft_only(self):
        rows=[dict(status='draft',category='currentAffairs',title='<script>alert(1)</script>',official_url='https://pib.gov.in/PressReleasePage.aspx?PRID=1'),
              dict(status='published',category='jobs',title='Already published',official_url='https://pib.gov.in/PressReleasePage.aspx?PRID=2')]
        candidates=list(safe_candidates(rows,PIB))
        self.assertEqual(len(candidates),1)
        result=render_html({'generated_at_ist':'today','sources':[],'candidates':candidates})
        self.assertNotIn('<script>',result)
        self.assertIn('&lt;script&gt;',result)
