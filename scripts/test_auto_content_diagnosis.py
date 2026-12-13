import unittest
from unittest.mock import patch
import requests
from auto_content import robots_guard, extract
from test_auto_content_security import response, BASE, HOSTS

class Diagnosis(unittest.TestCase):
    @patch('auto_content.SESSION.get')
    def test_distinct_robots_errors(self, get):
        for cause, expected in [
            (requests.exceptions.SSLError('certificate'), 'SSLError'),
            (requests.exceptions.ConnectTimeout('timeout'), 'ConnectTimeout'),
            (response(403), 'HTTP 403'),
            (response(200, b'User-agent: *\nDisallow: /'), 'explicitly denies')
        ]:
            with self.subTest(expected=expected):
                get.side_effect = [cause]
                with self.assertRaisesRegex(ValueError, expected):
                    robots_guard(BASE+'/a', HOSTS)

    def test_ssc_pdf_icon_in_table_row(self):
        source = {'name':'SSC','hosts':['ssc.gov.in']}
        raw = '<table><tr><td>Admission Certificate for Combined Examination 2026</td><td><a href="/notice.pdf"><img alt="PDF"></a></td></tr></table>'
        rows = list(extract(raw, source, 'https://ssc.gov.in/'))
        self.assertEqual(len(rows),1)
        self.assertEqual(rows[0]['category'],'admitCards')
        self.assertEqual(rows[0]['status'],'draft')

    def test_ssc_excludes_answer_key(self):
        raw = '<table><tr><td>Answer Key and Result 2026</td><td><a href="/notice.pdf"><img alt="PDF"></a></td></tr></table>'
        self.assertEqual(list(extract(raw, {'name':'SSC','hosts':['ssc.gov.in']}, 'https://ssc.gov.in/')), [])
