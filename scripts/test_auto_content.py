import unittest
import io, os, tempfile
from pathlib import Path
from contextlib import redirect_stdout
from unittest.mock import patch
from auto_content import extract, classify, extract_feed, report_source_coverage

class Test(unittest.TestCase):
    def test_extract(self):
        s={'name':'UPSC','hosts':['www.upsc.gov.in']}
        html='<a href="/notice.pdf">Examination Notification: CDS 2027</a><a href="https://evil.example/a">Examination Notification: NDA 2027</a><a href="/notice.pdf">Examination Notification: CDS 2027</a>'
        rows=list(extract(html,s,'https://www.upsc.gov.in/'))
        self.assertEqual(len(rows),1)
        self.assertEqual(rows[0]['status'],'draft')
        self.assertEqual(rows[0]['category'],'jobs')
        self.assertEqual(rows[0]['file_url'],'https://www.upsc.gov.in/notice.pdf')

    def test_categories(self):
        self.assertEqual(classify('Final Result 2026'),'results')
        self.assertEqual(classify('Interview Call Letter 2026'),'admitCards')
        self.assertIsNone(classify('Answer Key 2026'))

    def test_feed(self):
        raw=b'<rss><channel><item><title>Official government press release example</title><link>https://pib.gov.in/PressReleasePage.aspx?PRID=123</link></item></channel></rss>'
        rows=list(extract_feed(raw,{'name':'PIB','kind':'news','hosts':['pib.gov.in']},'https://pib.gov.in/feed'))
        self.assertEqual(rows[0]['category'],'currentAffairs')
        self.assertEqual(rows[0]['status'],'draft')

    def test_partial_source_coverage_summary(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'summary.md'
            with patch.dict(os.environ, {'GITHUB_STEP_SUMMARY': str(path)}), redirect_stdout(io.StringIO()) as output:
                report_source_coverage(3, 1, 9)
            self.assertIn('::warning::9 official sources skipped', output.getvalue())
            self.assertIn('Sources skipped: 9', path.read_text())
            self.assertIn('no automatic publication', path.read_text())

if __name__=="__main__":
    unittest.main()
