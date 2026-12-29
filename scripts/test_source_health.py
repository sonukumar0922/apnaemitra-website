import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from auto_content import collect
from review_report import write_review_report


class SourceHealthTests(unittest.TestCase):
    def test_source_states_and_legacy_guard_counts(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            sources = [
                {'name':'candidate','url':'https://www.upsc.gov.in/a','hosts':['www.upsc.gov.in'],'enabled':True},
                {'name':'empty','url':'https://www.upsc.gov.in/b','hosts':['www.upsc.gov.in'],'enabled':True},
                {'name':'blocked','url':'https://www.upsc.gov.in/c','hosts':['www.upsc.gov.in'],'enabled':True},
                {'name':'disabled','url':'https://www.upsc.gov.in/d','hosts':['www.upsc.gov.in'],'enabled':False},
            ]
            cfg = root / 'sources.json'
            cfg.write_text(json.dumps(sources))
            valid = b'<a href="/notice.pdf">Examination Notification: CDS 2027</a>'
            old = os.getcwd()
            try:
                os.chdir(root)
                with patch('auto_content.ROOT', root), patch('auto_content.time.sleep'), patch('auto_content.fetch', side_effect=[(valid,sources[0]['url']),(b'<p>No matching link</p>',sources[1]['url']),ValueError('robots unavailable')]) as fetcher:
                    rows, ok, fail = collect()
                    self.assertEqual(fetcher.call_count,3)
                self.assertEqual((len(rows),ok,fail),(1,1,2))
                self.assertEqual(rows[0]['status'],'draft')
                report = json.loads((root/'source-report.json').read_text())
                self.assertEqual([r['health_status'] for r in report], ['candidates','no_matching_notices','unavailable','disabled'])
                self.assertEqual([r['status'] for r in report], ['ok','skipped','skipped','disabled'])
                write_review_report(rows,ok,fail,root/'source-report.json',cfg)
                editorial = json.loads((root/'review-report.json').read_text())
                self.assertEqual(editorial['source_health'],dict.fromkeys(['candidates','no_matching_notices','unavailable','disabled'],1))
                self.assertEqual(editorial['mode'],'editorial_review_only')
            finally:
                os.chdir(old)


if __name__ == '__main__':
    unittest.main()
