import unittest
from auto_content import extract

SOURCE={'name':'SBI Careers','hosts':['sbi.bank.in','sbi.co.in']}
BASE='https://sbi.bank.in/web/careers/current-openings'
def fixture(code='CRPD/SCO/2099-00/1',date='31-12-2099',link='/documents/test/adv.pdf/uuid?t=123',title='RECRUITMENT OF SPECIALIST CADRE OFFICER'):
    return f'<div class="accordion" data-articleid="{code}" aria-controls="a_section0"><p>{title}</p><button>LAST DATE TO APPLY : {date}</button></div><div id="a_section0" class="accordion-content"><ul><li>DOWNLOAD ADVERTISEMENT <a href="{link}">English</a></li><li>BIODATA <a href="/documents/bio.pdf">Biodata</a></li></ul></div>'
class SBI(unittest.TestCase):
    def test_sibling_notice_and_pdf(self):
        rows=list(extract(fixture(),SOURCE,BASE))
        self.assertEqual(len(rows),1)
        r=rows[0]
        self.assertEqual(r['status'],'draft')
        self.assertEqual(r['last_date'],'2099-12-31')
        self.assertTrue(r['official_url'].endswith('/adv.pdf/uuid?t=123'))
        self.assertIn('CRPD/SCO/2099-00/1',r['title'])
        self.assertEqual(r['id'],list(extract(fixture(link='/documents/test/adv.pdf/uuid?t=456'),SOURCE,BASE))[0]['id'])
    def test_expired_and_spoofed_or_inactive(self):
        for raw in [fixture(date='01-01-2000'),fixture(link='https://sbi.bank.in.evil.test/adv.pdf'),fixture(title='RECRUITMENT RESULT ANNOUNCED'),fixture().replace('id="a_section0"','id="wrong"'),fixture().replace('DOWNLOAD ADVERTISEMENT','BIODATA')]:
            self.assertEqual(list(extract(raw,SOURCE,BASE)),[])
