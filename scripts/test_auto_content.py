import unittest
from auto_content import extract, classify
class Test(unittest.TestCase):
    def test_extract(self):
        s={'name':'UPSC','hosts':['www.upsc.gov.in']}
        html='<a href="/notice.pdf">Examination Notification: CDS 2027</a><a href="https://evil.example/a">Examination Notification: NDA 2027</a><a href="/notice.pdf">Examination Notification: CDS 2027</a>'
        rows=list(extract(html,s,'https://www.upsc.gov.in/'))
        self.assertEqual(len(rows),1); self.assertEqual(rows[0]['status'],'draft'); self.assertEqual(rows[0]['category'],'jobs'); self.assertEqual(rows[0]['file_url'],'https://www.upsc.gov.in/notice.pdf')
    def test_categories(self):
        self.assertEqual(classify('Final Result 2026'),'results'); self.assertEqual(classify('Interview Call Letter 2026'),'admitCards'); self.assertIsNone(classify('Answer Key 2026'))

from unittest.mock import patch
import requests
from auto_content import robots_guard, extract_feed
class NetworkPolicyTests(unittest.TestCase):
    def test_missing_robots(self):
        response=requests.Response(); response.status_code=404
        with patch('auto_content.fetch',side_effect=requests.HTTPError(response=response)),patch('auto_content.time.sleep'):
            robots_guard('https://example.org/news',['example.org'],{})
    def test_forbidden_robots(self):
        response=requests.Response(); response.status_code=403
        with patch('auto_content.fetch',side_effect=requests.HTTPError(response=response)):
            with self.assertRaises(requests.HTTPError): robots_guard('https://example.org/news',['example.org'],{})
    def test_disallow(self):
        with patch('auto_content.fetch',return_value=(b'User-agent: *\nDisallow: /news','https://example.org/robots.txt')):
            with self.assertRaises(ValueError): robots_guard('https://example.org/news',['example.org'],{})
    def test_feed(self):
        raw=b'<rss><channel><item><title>Official government press release example</title><link>https://pib.gov.in/PressReleasePage.aspx?PRID=123</link></item></channel></rss>'
        rows=list(extract_feed(raw,{'name':'PIB','kind':'news','hosts':['pib.gov.in']},'https://pib.gov.in/feed'))
        self.assertEqual(rows[0]['category'],'currentAffairs'); self.assertEqual(rows[0]['status'],'draft')

if __name__=="__main__": unittest.main()
