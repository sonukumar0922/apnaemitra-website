import unittest
from html.parser import HTMLParser
from urllib.parse import urlsplit, parse_qs
from generate_seo import (
    BASE_URL, PAGES, WHATSAPP_CHANNEL, TELEGRAM_CHANNEL, layout,
    render_individual_page, unavailable_page,
)

PDF='https://nldekfmoswqecdvydoee.supabase.co/storage/v1/object/public/portal-pdfs/books/example.pdf'

class Page(HTMLParser):
    def __init__(self, markup):
        super().__init__()
        self.tags=[]
        self.feed(markup)
    def handle_starttag(self, tag, attrs):
        self.tags.append((tag,dict(attrs)))
    def one(self, tag, attribute, value=None):
        items=[a for t,a in self.tags if t==tag and attribute in a
               and (value is None or a[attribute]==value)]
        assert len(items)==1, items
        return items[0]

class ContentGrowthTests(unittest.TestCase):
    def assert_growth(self, markup, path):
        p=Page(markup)
        p.one('section','data-aem-growth')
        p.one('script','src','/assets/content-growth.js')
        p.one('link','href',BASE_URL+path)
        p.one('a','href',WHATSAPP_CHANNEL)
        p.one('a','href',TELEGRAM_CHANNEL)
        links=[a for t,a in p.tags if t=='a' and a.get('href','').startswith('https://wa.me/?text=')]
        self.assertEqual(len(links),1)
        self.assertEqual(set(links[0]['rel'].split()),{'noopener','noreferrer'})
        self.assertEqual(links[0]['target'],'_blank')
        shared=parse_qs(urlsplit(links[0]['href']).query)['text'][0]
        self.assertTrue(shared.endswith(BASE_URL+path))
        self.assertNotIn(PDF,shared)
        field=p.one('input','data-aem-copy-link')
        self.assertEqual(field['value'],BASE_URL+path)
        self.assertIn('readonly',field)
        self.assertIn('hidden',field)
        self.assertIn('hidden',p.one('button','data-aem-copy'))
        self.assertEqual(p.one('p','data-aem-copy-status')['aria-live'],'polite')
        return shared

    def test_indexable_study_detail_keeps_download_before_panel(self):
        markup=render_individual_page(
            {'title':'Rajasthan & <GK> हिंदी','category':'books','file_url':PDF},
            'fixture-study-12345678')
        shared=self.assert_growth(markup,'/updates/fixture-study-12345678.html')
        self.assertIn('Rajasthan & <GK> हिंदी',shared)
        self.assertFalse(any(tag=='gk' for tag,_ in Page(markup).tags))
        self.assertLess(markup.index(PDF),markup.index('data-aem-growth'))

    def test_public_recruitment_and_results(self):
        for category in ['jobs','admitCards','results']:
            with self.subTest(category=category):
                markup=render_individual_page({'title':'Fixture','category':category,
                    'official_url':'https://ssc.gov.in/notice'},'fixture-12345678')
                self.assert_growth(markup,'/updates/fixture-12345678.html')
                self.assertIn('https://ssc.gov.in/notice',markup)

    def test_all_category_hubs_and_managed_library(self):
        for path in [f'/{p}/' for p in PAGES]+['/study-material/library/','/study-material/ssc-cgl-mains-gk-2026/']:
            with self.subTest(path=path):
                self.assert_growth(layout('Fixture','Verified snapshot',path,'<h1>Fixture</h1>'),path)

    def test_quarantine_and_expired_never_shared(self):
        for markup in [
            unavailable_page('/updates/fixture-12345678.html'),
            layout('Unavailable','Held','/study-material/library/','<h1>Held</h1>',robots='noindex, follow'),
            render_individual_page({'title':'Missing source','category':'jobs'},'fixture-12345678'),
            render_individual_page({'title':'Expired','category':'jobs','official_url':'https://ssc.gov.in/notice',
                'last_date':'2020-01-01'},'fixture-12345678'),
            render_individual_page({'title':'Study without public source','category':'books'},'fixture-12345678'),
            layout('Admin','Private','/admin.html','<h1>Private</h1>'),
        ]:
            self.assertNotIn('data-aem-growth',markup)
            self.assertNotIn('content-growth.js',markup)
            self.assertNotIn(WHATSAPP_CHANNEL,markup)

    def test_injection_safe_title_and_invalid_path(self):
        title='"><script>alert(1)</script>'
        markup=render_individual_page({'title':title,'category':'books','file_url':PDF},'fixture-12345678')
        self.assertNotIn('<script>alert(1)</script>',markup)
        self.assertIn(title,self.assert_growth(markup,'/updates/fixture-12345678.html'))
        self.assertNotIn('data-aem-growth',layout('Test','Test','/updates/test.html?tracking=1','<h1>Test</h1>'))

if __name__=='__main__':unittest.main()
