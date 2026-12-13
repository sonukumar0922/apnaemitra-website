import unittest
from unittest.mock import Mock, patch
import requests
from auto_content import allowed, validate_source, fetch, robots_guard, extract

HOSTS = ['www.upsc.gov.in', 'cms.upsc.gov.in']
BASE = 'https://www.upsc.gov.in'


def response(code=200, body=b'', redirect=None):
    r = Mock()
    r.status_code = code
    r.is_redirect = redirect is not None
    r.headers = {'Location': redirect} if redirect else {}
    r.iter_content.return_value = iter([body])
    r.__enter__ = Mock(return_value=r)
    r.__exit__ = Mock(return_value=False)
    return r


class Security(unittest.TestCase):
    def test_reject_unsafe_urls(self):
        for url in ['http://www.upsc.gov.in/a', 'https://www.upsc.gov.in.evil.example/a',
                    'https://user@www.upsc.gov.in/a', 'https://www.upsc.gov.in:80/a',
                    'https://www.upsc.gov.in:bad/a', 'https://[invalid/a',
                    'https://www.upsc.gov.in\\evil.example/a', 'https://www.upsc.gov.in/\na']:
            with self.subTest(url=url):
                self.assertFalse(allowed(url, HOSTS))
        self.assertTrue(allowed(BASE + '/a', HOSTS))

    def test_source_config(self):
        validate_source({'url': BASE, 'hosts': HOSTS})
        validate_source({'url': 'https://www.ibps.in/', 'hosts': ['www.ibps.in']})
        with self.assertRaises(ValueError):
            validate_source({'url': 'https://evil.example/', 'hosts': ['evil.example']})
        with self.assertRaises(ValueError):
            validate_source({'url': BASE, 'hosts': 'www.upsc.gov.in'})

    @patch('auto_content.SESSION.get')
    def test_tls_and_robots_cache(self, get):
        get.side_effect = [response(200, b'User-agent: *\nDisallow: /private'),
                           response(200, b'first'), response(200, b'second')]
        cache = {}
        self.assertEqual(fetch(BASE + '/a', HOSTS, cache=cache)[0], b'first')
        self.assertEqual(fetch(BASE + '/b', HOSTS, cache=cache)[0], b'second')
        self.assertEqual(get.call_count, 3)
        for call in get.call_args_list:
            self.assertTrue(call.kwargs['verify'])
            self.assertFalse(call.kwargs['allow_redirects'])

    @patch('auto_content.SESSION.get')
    def test_ssl_failure_blocks(self, get):
        get.side_effect = requests.exceptions.SSLError('bad certificate')
        with self.assertRaises(ValueError):
            fetch(BASE + '/a', HOSTS)
        self.assertEqual(get.call_count, 1)

    @patch('auto_content.SESSION.get')
    def test_robots_deny_and_allow_wildcards(self, get):
        get.return_value = response(200, b'User-agent: *\nDisallow: /\nUser-agent: ApnaEMitraBot\nDisallow: /*.pdf$\nAllow: /public/*.pdf$\nDisallow: /private')
        cache = {}
        self.assertTrue(robots_guard(BASE + '/public/a.pdf', HOSTS, cache))
        for path in ['/a.pdf', '/private', '/%70rivate']:
            with self.assertRaises(ValueError):
                robots_guard(BASE + path, HOSTS, cache)
        self.assertEqual(get.call_count, 1)

    @patch('auto_content.SESSION.get')
    def test_robots_error_blocks(self, get):
        for code in (401, 403, 429, 500, 503):
            get.return_value = response(code)
            with self.assertRaises(ValueError):
                fetch(BASE + '/a', HOSTS)

    @patch('auto_content.SESSION.get')
    def test_redirect_official_host_checked(self, get):
        get.side_effect = [response(404), response(302, redirect='https://evil.example/a')]
        with self.assertRaises(ValueError):
            fetch(BASE + '/a', HOSTS)
        self.assertEqual(get.call_count, 2)

    @patch('auto_content.SESSION.get')
    def test_redirect_robots_checked_again(self, get):
        get.side_effect = [response(404), response(302, redirect='https://cms.upsc.gov.in/private'),
                           response(200, b'User-agent: *\nDisallow: /private')]
        with self.assertRaises(ValueError):
            fetch(BASE + '/a', HOSTS)
        self.assertEqual(get.call_count, 3)

    @patch('auto_content.SESSION.get')
    def test_robots_redirect_offsite_blocked(self, get):
        get.return_value = response(302, redirect='https://evil.example/robots.txt')
        with self.assertRaises(ValueError):
            fetch(BASE + '/a', HOSTS)
        self.assertEqual(get.call_count, 1)

    def test_untrusted_links_not_drafts(self):
        html = '<a href="http://www.upsc.gov.in/a">Recruitment Advertisement 2027</a><a href="https://www.upsc.gov.in.evil.example/a">Recruitment Advertisement 2027</a><a href="/valid.pdf">Recruitment Advertisement 2027</a>'
        rows = list(extract(html, {'name': 'UPSC', 'hosts': HOSTS}, BASE))
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]['status'], 'draft')
        self.assertEqual(rows[0]['official_url'], BASE + '/valid.pdf')
