import unittest
from auto_content import extract
class Study(unittest.TestCase):
 def test_news(self):
  s={'name':'PIB','hosts':['www.pib.gov.in'],'kind':'news'}
  r=list(extract('<a href="/PressReleasePage.aspx?PRID=123">सरकार ने नई राष्ट्रीय नीति की घोषणा की</a> ',s,'https://www.pib.gov.in/'))
  self.assertEqual(r[0]['category'],'currentAffairs')
 def test_pdf(self):
  for kind,cat,title in [('books','books','Official textbook for class ten'),('forms','emitraForms','Application form for certificate')]:
   s={'name':'Official','hosts':['example.gov.in'],'kind':kind}
   r=list(extract(f'<a href="/a.pdf">{title}</a><a href="https://bad.example/b.pdf">{title}</a>',s,'https://example.gov.in/'))
   self.assertEqual(len(r),1); self.assertEqual(r[0]['category'],cat); self.assertEqual(r[0]['status'],'draft')
