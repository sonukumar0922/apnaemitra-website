import unittest
from generate_seo import preferred_slug, render_individual_page, build
from content_safety import fetch_published
from unittest.mock import patch
from pathlib import Path
import tempfile

UID='12345678-1234-1234-1234-123456789abc'
class AdminSeoTests(unittest.TestCase):
    def test_render_custom_metadata_safely(self):
        item={'id':UID,'title':'Original title','category':'books','description':'Main description','seo_title':'<custom>','meta_description':'"custom description"','seo_tags':'CET, <script>','file_url':'https://nldekfmoswqecdvydoee.supabase.co/storage/v1/object/public/portal-pdfs/books/x.pdf'}
        page=render_individual_page(item,'book-12345678')
        self.assertIn('<title>&lt;custom&gt; | Apna eMitra</title>',page)
        self.assertIn('content="&quot;custom description&quot;"',page)
        self.assertIn('<h1>Original title</h1>',page)
        self.assertIn('CET · &lt;script&gt;',page)
        self.assertNotIn('CET · <script>',page)
    def test_slug(self):
        self.assertEqual(preferred_slug({'title':'Fallback','seo_slug':'history-book'},UID),'history-book-12345678')
        self.assertEqual(preferred_slug({'title':'Fallback','seo_slug':'../private'},UID),'fallback-12345678')
    def test_preserve_existing_slug(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp); updates=root/'updates'; updates.mkdir(); file=updates/'old-book-12345678.html';file.write_text('old')
            with patch('generate_seo.ROOT',root),patch('generate_seo.UPDATES_DIR',updates):
                build([{'id':UID,'title':'Book','category':'books','status':'published','seo_slug':'new-book','file_url':'https://nldekfmoswqecdvydoee.supabase.co/storage/v1/object/public/portal-pdfs/books/x.pdf'}])
            self.assertTrue(file.exists());self.assertFalse((updates/'new-book-12345678.html').exists())
            self.assertIn('old-book-12345678.html',(root/'sitemap.xml').read_text())
    def test_old_schema_fallback(self):
        class R:
            def __init__(self,status,data): self.status_code=status;self.data=data
            def json(self):return self.data
            def raise_for_status(self):
                if self.status_code!=200:raise ValueError('HTTP error')
        class Fake:
            def get(self,url,params,**kwargs):
                if 'seo_title' in params['select']:return R(400,{'code':'42703','message':'column seo_title does not exist'})
                return R(200,[{'id':UID}])
        self.assertEqual(fetch_published(Fake(),'https://abc.supabase.co','test',include_seo=True),[{'id':UID}])
if __name__=='__main__':unittest.main()
