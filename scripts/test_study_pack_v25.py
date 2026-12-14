import copy
import datetime as dt
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import study_pack_v25 as pack


class StudyPackTests(unittest.TestCase):
    def setUp(self):
        self.day = json.loads((Path(__file__).parent / 'study_preview/2026-12-14.json').read_text())
        self.today = dt.date(2026, 12, 14)

    def test_real_edition(self):
        self.assertEqual(pack.validate(self.day, self.today), self.today)

    def test_bad_sources(self):
        for url in ["http://pib.gov.in/PressReleasePage.aspx?PRID=1",
                    "https://pib.gov.in.evil.test/PressReleasePage.aspx?PRID=1",
                    "https://pib.gov.in@evil.test/PressReleasePage.aspx?PRID=1",
                    "https://www.pib.gov.in/",
                    "https://www.pib.gov.in/PressReleasePage.aspx?PRID=1&PRID=2",
                    "https://www.pib.gov.in/PressReleasePage.aspx?PRID=1&redirect=evil",
                    "https://www.pib.gov.in/PressReleasePage.aspx?PRID=1#foo"]:
            with self.subTest(url=url):
                self.assertFalse(pack.official_release(url))

    def test_status(self):
        self.day['status'] = 'published'
        with self.assertRaises(ValueError): pack.validate(self.day, self.today)

    def test_future(self):
        self.day['date'] = '2026-12-15'
        with self.assertRaises(ValueError): pack.validate(self.day, self.today)

    def test_invalid_source_date(self):
        self.day['facts'][0]['source']['checked'] = '2026-12-09'
        with self.assertRaises(ValueError): pack.validate(self.day, self.today)

    def test_answer_mismatch(self):
        self.day['mcq'][0]['answer'] = 0
        with self.assertRaises(ValueError): pack.validate(self.day, self.today)

    def test_answer_not_in_fact(self):
        self.day['facts'][0]['answer'] = 'असत्य'
        with self.assertRaises(ValueError): pack.validate(self.day, self.today)

    def test_bool_answer(self):
        self.day['mcq'][0]['answer'] = True
        with self.assertRaises(ValueError): pack.validate(self.day, self.today)

    def test_duplicate_option(self):
        self.day['mcq'][0]['options'][0] = self.day['mcq'][0]['options'][1]
        with self.assertRaises(ValueError): pack.validate(self.day, self.today)

    def test_duplicate_fact(self):
        self.day['facts'][1]['id'] = self.day['facts'][0]['id']
        with self.assertRaises(ValueError): pack.validate(self.day, self.today)

    def test_duplicate_question(self):
        self.day['mcq'][1]['question'] = self.day['mcq'][0]['question']
        with self.assertRaises(ValueError): pack.validate(self.day, self.today)

    def test_duplicate_day(self):
        with self.assertRaises(ValueError): list(pack.groups([self.day, self.day]))

    def test_only_complete_periods(self):
        self.assertEqual([p[0] for p in pack.groups([self.day])], ['daily'])
        days = []
        for offset in range(7):
            new = copy.deepcopy(self.day)
            new['date'] = str(dt.date(2026, 11, 30) + dt.timedelta(days=offset))
            for f in new['facts']:
                f['source']['published'] = f['source']['checked'] = new['date']
            days.append(new)
        self.assertEqual(len([p for p in pack.groups(days) if p[0]=='weekly']), 1)
        self.assertFalse(any(p[0]=='monthly' for p in pack.groups(days)))

    def test_complete_month(self):
        days = []
        for d in range(1, 31):
            new = copy.deepcopy(self.day)
            new['date'] = f'2026-11-{d:02}'
            for f in new['facts']:
                f['source']['published'] = f['source']['checked'] = new['date']
            days.append(new)
        self.assertEqual([p[1] for p in pack.groups(days) if p[0]=='monthly'], ['2026-11'])

    def test_render_escapes_input_and_has_source(self):
        self.day['facts'][0]['text'] += ' <script>alert(1)</script>'
        doc = pack.render([self.day], self.day['date'])
        self.assertIn('&lt;script&gt;alert(1)&lt;/script&gt;', doc)
        self.assertNotIn('<script>alert(1)</script>', doc)
        self.assertIn('PRID=2347893&amp;lang=1', doc)
        self.assertEqual(doc.count('data-correct='), 4)
        self.assertIn('noindex,nofollow', doc)

    def test_invalid_input_creates_no_artifact(self):
        self.day['mcq'][0]['answer'] = 0
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root/'day.json').write_text(json.dumps(self.day))
            output = root/'out'
            with patch('sys.argv', ['pack', '--input', str(root), '--output', str(output), '--html-only']):
                with self.assertRaises(ValueError): pack.main()
            self.assertFalse(output.exists())


if __name__ == '__main__':
    unittest.main()
