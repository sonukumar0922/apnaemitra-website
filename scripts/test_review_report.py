import json, os, tempfile, unittest
from pathlib import Path
from review_report import write_review_report

class ReviewReportTests(unittest.TestCase):
    def test_no_unverified_public_content(self):
        old=os.getcwd()
        with tempfile.TemporaryDirectory() as tmp:
            try:
                os.chdir(tmp)
                Path('sources.json').write_text(json.dumps([{'name':'PIB','enabled':True,'url':'https://pib.gov.in/'}]))
                rows=[{'title':'Lead','category':'currentAffairs','status':'draft','official_url':'https://pib.gov.in/PressReleasePage.aspx?PRID=1'},{'title':'Bad','category':'currentAffairs','status':'draft','official_url':'https://evil.test/'},{'title':'Already live','category':'currentAffairs','status':'published','official_url':'https://pib.gov.in/'}]
                write_review_report(rows,1,2,Path('missing.json'),Path('sources.json'))
                report=json.loads(Path('review-report.json').read_text())
                worksheet=json.loads(Path('current-affairs-review.json').read_text())
                self.assertEqual(report['categories'],{'currentAffairs':1})
                self.assertFalse(worksheet['verified'])
                self.assertEqual(worksheet['facts'],[])
                self.assertEqual(worksheet['mcq'],[])
                self.assertEqual(len(worksheet['leads_for_editor']),1)
                self.assertFalse(Path('study-data').exists())
            finally:
                os.chdir(old)
