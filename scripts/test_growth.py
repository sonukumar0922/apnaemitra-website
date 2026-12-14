import unittest
from content_safety import official_url, public_pdf, clean_https
from generate_seo import render_individual_page,make_slug,match

class SafetyTests(unittest.TestCase):
    def test_official_domain(self):
        self.assertTrue(official_url('https://rssb.rajasthan.gov.in/news'))
        self.assertTrue(official_url('https://ibpsreg.ibps.in/test'))
        for x in ['https://news.google.com/a','https://rssb.rajasthan.gov.in.evil.example/a','https://a.gov.in@evil.example/a','http://ssc.gov.in/','https://ssc.gov.in:444/']:
            self.assertFalse(official_url(x),x)
    def test_private_pdf_not_public(self):
        base='https://nldekfmoswqecdvydoee.supabase.co/storage/v1/object/public/'
        self.assertFalse(public_pdf(base+'portal-files/currentAffairs/a.pdf'))
        self.assertTrue(public_pdf(base+'portal-pdfs/currentAffairs/a.pdf'))
    def test_detail_no_bad_cta_or_fake_jobposting(self):
        s=render_individual_page({'title':'Test <script>alert(1)</script>','category':'jobs','official_url':'https://news.google.com/a','file_url':'https://nldekfmoswqecdvydoee.supabase.co/storage/v1/object/public/portal-files/test.pdf'},'test-1234')
        self.assertNotIn('₹40',s);self.assertNotIn('JobPosting',s);self.assertNotIn('news.google.com',s);self.assertNotIn('portal-files',s);self.assertNotIn('<script>alert(1)</script>',s)
        self.assertIn('मूल आधिकारिक लिंक की पुष्टि बाकी',s)
    def test_slug_and_rajasthan(self):
        self.assertEqual(make_slug('RSSB Job','12345678-abc'),'rssb-job-12345678')
        self.assertTrue(match({'category':'jobs','title':'RSSB JE'},'rajasthan'))
        self.assertFalse(match({'category':'results','title':'RSSB JE'},'rajasthan'))
if __name__=='__main__':unittest.main()
