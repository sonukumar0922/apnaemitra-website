"""Offline regression tests. No actual URLs fetched, no Supabase credentials or changes."""
import json
import shutil
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from library_series import load_series, resolve, safe_library_pdf, managed_paths, CATALOG, series_path
from generate_seo import build, render_individual_page
from check_seo import check

ROOT=Path(__file__).resolve().parents[1]
CONFIG=ROOT/'data/library-series.json'
PATH=series_path('ssc-cgl-mains-gk-2026')
PREFIX='https://nldekfmoswqecdvydoee.supabase.co/storage/v1/object/public/portal-pdfs/books/'
class LibraryTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.addCleanup(self.temp.cleanup)
        self.root=Path(self.temp.name);(self.root/'data').mkdir()
        self.config=json.loads(CONFIG.read_text(encoding='utf-8'))
        self.s=self.config['series'][0]
        self.rows=[]
        for i,v in enumerate(self.s['volumes'],1):
            uid=f'{i:08d}-1234-1234-1234-123456789abc'
            url=PREFIX+f'fixture-{i}.pdf'
            v['record_id']=uid;v['approved_file_url']=url
            self.rows.append({'id':uid,'title':f'Test book {i}','category':'books','status':'published','file_url':url,'description':f'Fixture description {i}','seo_slug':f'test-book-{i}'})
        self.write()
        for f in ['index.html','privacy.html','admin.html','offline.html','robots.txt']:
            shutil.copyfile(ROOT/f,self.root/f)
    def write(self):
        (self.root/'data/library-series.json').write_text(json.dumps(self.config),encoding='utf-8')
    def run_build(self,rows=None):
        with patch('generate_seo.ROOT',self.root),patch('generate_seo.UPDATES_DIR',self.root/'updates'):
            build(self.rows if rows is None else rows,authoritative=True)
    def read(self,path):
        return (self.root/path.lstrip('/')/'index.html').read_text(encoding='utf-8')
    def sitemap(self):return (self.root/'sitemap.xml').read_text()
    def test_disabled_is_noindex_unlinked(self):
        self.run_build()
        self.assertIn('noindex, follow',self.read(PATH));self.assertNotIn(PREFIX,self.read(PATH))
        self.assertNotIn(PATH,self.sitemap());self.assertNotIn(CATALOG,self.read('/study-material/'))
        self.assertFalse(check(self.root)['errors'])
    def test_enabled_all_rows_and_existing_pages(self):
        self.s['enabled']=True;self.write();self.run_build()
        self.assertIn(PATH,self.sitemap());self.assertIn(CATALOG,self.sitemap())
        self.assertIn(CATALOG,self.read('/study-material/'));self.assertIn(PATH,self.read(CATALOG))
        self.assertEqual(self.read(PATH).count('PDF खोलें / डाउनलोड'),7)
        self.assertEqual(len(list((self.root/'updates').glob('*.html'))),7)
        self.assertFalse(check(self.root)['errors'])
    def test_archived_missing_revokes_all_links(self):
        self.s['enabled']=True;self.write();self.run_build()
        self.run_build(self.rows[:-1])
        self.assertIn('noindex, follow',self.read(PATH));self.assertNotIn(PREFIX,self.read(PATH));self.assertNotIn(PATH,self.sitemap())
        self.assertNotIn(CATALOG,self.read('/study-material/'))
        self.assertFalse(check(self.root)['errors'])
    def test_url_changed_revokes(self):
        self.s['enabled']=True;self.write()
        self.rows[0]['file_url']=PREFIX+'changed.pdf';self.run_build()
        self.assertIn('noindex, follow',self.read(PATH))
    def test_wrong_category_revokes(self):
        self.s['enabled']=True;self.write()
        self.rows[0]['category']='currentAffairs';self.run_build()
        self.assertIn('noindex, follow',self.read(PATH))
    def test_draft_rejected_by_existing_pipeline(self):
        self.rows[0]['status']='draft'
        with self.assertRaises(ValueError):self.run_build()
    def test_invalid_pdf_inputs(self):
        for url in ['javascript:alert(1)',PREFIX+'private.png',PREFIX+'x.pdf?token=secret',PREFIX+'x.pdf#fragment',PREFIX+'%2e%2e/x.pdf','https://example.com/x.pdf','https://nldekfmoswqecdvydoee.supabase.co/storage/v1/object/sign/portal-files/a.pdf']:
            self.assertFalse(safe_library_pdf(url),url)
        self.assertTrue(safe_library_pdf(PREFIX+'safe.pdf'))
    def test_slug_traversal_rejected(self):
        self.s['slug']='../admin';self.write()
        with self.assertRaises(ValueError):self.run_build()
    def test_unmanaged_page_never_overwritten(self):
        f=self.root/PATH.lstrip('/')/'index.html';f.parent.mkdir(parents=True);f.write_text('manual')
        with self.assertRaises(ValueError): self.run_build()
        self.assertEqual(f.read_text(),'manual')
    def test_removed_manifest_entry_retires_page(self):
        self.s['enabled']=True;self.write();self.run_build()
        self.config['series']=[];self.write();self.run_build()
        self.assertIn('noindex, follow',self.read(PATH));self.assertNotIn(PREFIX,self.read(PATH))
        self.assertFalse(check(self.root)['errors'])
    def test_multiple_series_supported(self):
        self.s['enabled']=True
        s2=json.loads(json.dumps(self.s));s2.update(slug='ssc-chsl-demo',title='CHSL Fixture',seo_title='CHSL Fixture PDF',description='CHSL fixture description',exam='SSC CHSL')
        self.config['series'].append(s2);self.write();self.run_build()
        self.assertIn('/study-material/ssc-chsl-demo/',self.sitemap())
        self.assertFalse(check(self.root)['errors'])
    def test_checker_detects_missing_managed_page(self):
        self.run_build()
        (self.root/PATH.lstrip('/')/'index.html').unlink()
        self.assertTrue(any('Missing managed library page' in e for e in check(self.root)['errors']))
if __name__=='__main__':unittest.main()
