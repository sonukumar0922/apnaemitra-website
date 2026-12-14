import unittest,tempfile,xml.etree.ElementTree as ET
from pathlib import Path
from unittest.mock import patch
from generate_seo import detail_indexable,render_individual_page,build,date_only,PAGES,CATEGORY_GUIDES,sitemap_xml
from check_seo import Page

class SEOQuality(unittest.TestCase):
    def test_index_guard_and_schema(self):
        job={'title':'Fixture job','category':'jobs','official_url':'https://ssc.gov.in/notice','last_date':'2000-01-01'}
        self.assertFalse(detail_indexable(job))
        p=Page(render_individual_page(job,'fixture'))
        self.assertEqual(p.meta['robots'],'noindex, follow')
        self.assertEqual([s['@type'] for s in p.schemas],['BreadcrumbList'])
        job['last_date']='2099-01-01'
        self.assertTrue(detail_indexable(job))
        p=Page(render_individual_page(job,'fixture'))
        self.assertEqual(p.meta['robots'],'index, follow')
        self.assertEqual(p.canon,['https://apnaemitra.in/updates/fixture.html'])
        self.assertEqual([s['@type'] for s in p.schemas],['BreadcrumbList','Article'])
        self.assertFalse(detail_indexable({'category':'jobs','file_url':'https://ssc.gov.in/n.pdf'}))
        self.assertFalse(detail_indexable({'category':'currentAffairs','official_url':'https://example.com/x'}))
    def test_sitemap_omits_unreliable_lastmod(self):
        self.assertEqual(date_only('2099-01-01'),'')
        self.assertEqual(date_only('not-date'),'')
        self.assertNotIn('lastmod',sitemap_xml([('/',None)]))
        self.assertEqual(len(set(CATEGORY_GUIDES.values())),len(PAGES))
    def test_stale_urls_only_retire_authoritative_snapshot(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp); updates=root/'updates'; updates.mkdir()
            stale=updates/'old-abcdef01.html';stale.write_text('old public text')
            row={'id':'12345678-0000-0000-0000-000000000000','title':'Fixture','status':'published','category':'jobs','official_url':'https://ssc.gov.in/notice','created_at':'2025-01-01'}
            with patch('generate_seo.ROOT',root),patch('generate_seo.UPDATES_DIR',updates):
                build([row],authoritative=False)
                self.assertEqual(stale.read_text(),'old public text')
                build([row],authoritative=True)
                self.assertIn('noindex, follow',stale.read_text())
                self.assertNotIn('old public text',stale.read_text())
                self.assertNotIn('old-abcdef01', (root/'sitemap.xml').read_text())
                with self.assertRaises(ValueError): build([dict(row,status='draft')],authoritative=True)
                with self.assertRaises(ValueError): build([],authoritative=True)
