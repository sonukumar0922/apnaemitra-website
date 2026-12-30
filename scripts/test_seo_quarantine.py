"""Offline regression tests. Synthetic rows only; no database or social writes."""
import hashlib
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from generate_seo import build, render_individual_page, BASE_URL
from check_seo import Page
from telegram_autopost import message

WARN='मूल आधिकारिक लिंक की पुष्टि बाकी है।'
UID='4b3eef7c-1111-2222-3333-444444444444'
LEGACY='rrb-ntpc-under-graduate-2026-4b3eef7c.html'
PDF='https://nldekfmoswqecdvydoee.supabase.co/storage/v1/object/public/portal-pdfs/books/test.pdf'

def row(uid,title,category,**kw):
    return dict(id=uid,title=title,category=category,status='published',created_at='2026-11-24',**kw)

class SeoQuarantine(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name)
        self.updates=self.root/'updates'
        self.updates.mkdir()
        self.legacy=row(UID,'Legacy missing source','admitCards')
        self.new=row('abcdef01-1111-2222-3333-444444444444','New unverified job','jobs',official_url='https://example.com/notice')
        self.verified=row('12345678-1111-2222-3333-444444444444','Verified fixture','admitCards',official_url='https://ssc.gov.in/notice')
        self.study=[row('aaaaaaaa-1111-2222-3333-444444444444','Rajasthan geography','books',file_url=PDF),row('bbbbbbbb-1111-2222-3333-444444444444','Rajasthan history','books',file_url=PDF)]
        started=patch('generate_seo.ROOT',self.root);started.start();self.addCleanup(started.stop)
        started=patch('generate_seo.UPDATES_DIR',self.updates);started.start();self.addCleanup(started.stop)

    def test_exact_reviewed_legacy_stays_unmodified_and_unlisted(self):
        # The marker added here is a synthetic, reviewed fixture. The production
        # pin is a hardcoded hash of the exact legacy noindex page, not arbitrary matching text.
        file=self.updates/LEGACY
        original=render_individual_page(self.legacy,file.stem).encode()+b'\n'
        file.write_bytes(original)
        with patch('generate_seo.LEGACY_UNVERIFIED_PLACEHOLDERS',{LEGACY:hashlib.sha256(original).hexdigest()}):
            build([self.legacy,self.new,self.verified,*self.study],authoritative=True)
            self.assertEqual(file.read_bytes(),original)
            self.assertIn(WARN,original.decode())
            self.assertEqual(Page(file.read_text()).meta['robots'],'noindex, follow')
            self.assertEqual(Page(file.read_text()).canon,[BASE_URL+'/updates/'+LEGACY])
            self.assertFalse((self.updates/'new-unverified-job-abcdef01.html').exists())
            sitemap=(self.root/'sitemap.xml').read_text()
            self.assertNotIn(LEGACY,sitemap)
            self.assertNotIn('abcdef01',sitemap)
            self.assertIn('verified-fixture-12345678.html',sitemap)
            listing=(self.root/'admit-card/index.html').read_text()
            self.assertNotIn(LEGACY,listing)
            self.assertNotIn('Legacy missing source',listing)
            self.assertIn('verified-fixture-12345678.html',listing)
            self.assertNotIn('abcdef01',(self.root/'latest-jobs/index.html').read_text())
            self.assertIn('related-study',(self.updates/'rajasthan-geography-aaaaaaaa.html').read_text())
            self.assertIn('rajasthan-history-bbbbbbbb.html',(self.updates/'rajasthan-geography-aaaaaaaa.html').read_text())
            library=(self.root/'study-material/index.html').read_text()
            self.assertIn('aem-study-search',library)
            self.assertIn('rajasthan-history-bbbbbbbb.html',library)
            # A changed unverified source string must never become a social draft.
            self.assertIsNone(message(self.legacy))
            self.assertIsNone(message(self.new))
            self.assertIsNotNone(message(self.verified))

    def test_mismatched_existing_bytes_become_neutral_tombstone(self):
        file=self.updates/LEGACY
        file.write_text('<html>Old unsafe recruitment details</html>',encoding='utf-8')
        # Even when the filename is pinned, a byte mismatch cannot be preserved.
        build([dict(self.legacy,title='UNVERIFIED NEW CONTENT',description='UNVERIFIED DETAILS',file_url=PDF),self.verified],authoritative=True)
        content=file.read_text()
        parsed=Page(content)
        self.assertEqual(parsed.meta['robots'],'noindex, follow')
        self.assertEqual(parsed.canon,[BASE_URL+'/updates/'+LEGACY])
        self.assertEqual([s['@type'] for s in parsed.schemas],['BreadcrumbList'])
        for invalid in ('Old unsafe recruitment details','UNVERIFIED NEW CONTENT','UNVERIFIED DETAILS',PDF,WARN):
            self.assertNotIn(invalid,content)
        self.assertNotIn(LEGACY,(self.root/'sitemap.xml').read_text())
        self.assertNotIn(LEGACY,(self.root/'admit-card/index.html').read_text())

    def test_verified_source_restores_existing_url(self):
        file=self.updates/LEGACY
        file.write_text(render_individual_page(self.legacy,file.stem))
        updated=dict(self.legacy,official_url='https://ssc.gov.in/notice')
        build([updated,self.verified],authoritative=True)
        p=Page(file.read_text())
        self.assertEqual(p.meta['robots'],'index, follow')
        self.assertEqual(p.canon,[BASE_URL+'/updates/'+LEGACY])
        self.assertIn(LEGACY,(self.root/'sitemap.xml').read_text())
        self.assertIn(LEGACY,(self.root/'admit-card/index.html').read_text())
        self.assertNotIn(WARN,file.read_text())

    def test_all_held_snapshot_preserves_existing_files(self):
        file=self.updates/LEGACY
        file.write_text('existing bytes')
        with self.assertRaisesRegex(ValueError,'No renderable'):
            build([self.legacy,self.new],authoritative=True)
        self.assertEqual(file.read_text(),'existing bytes')
        self.assertFalse((self.root/'sitemap.xml').exists())

    def test_later_invalid_row_fails_before_any_held_write(self):
        file=self.updates/LEGACY
        file.write_text('existing bytes')
        with self.assertRaises(ValueError):
            build([self.legacy,self.verified,dict(self.verified,id='bad')],authoritative=True)
        self.assertEqual(file.read_text(),'existing bytes')
        self.assertFalse((self.root/'sitemap.xml').exists())

if __name__=='__main__':unittest.main()
