# Apna eMitra — Digital Library | स्टेजिंग कार्यान्वयन
आधार: main पर पढ़ी गई 16 दिसंबर 2026 की SEO generation revision 31d4ba8af282a4f3e616c395b92c0b3ab0ce7149; fetched blobs के SHA अलग नीचे दिए गए हैं। यह प्रस्तावित patch है, GitHub पर लागू नहीं है।

## Architecture
- Catalog: /study-material/library/
- SSC CGL GK: /study-material/ssc-cgl-mains-gk-2026/
- मौजूदा portal_content की Books / Notes entries; किसी नई Supabase table, RLS, storage policy या key की आवश्यकता नहीं।
- Generator के मौजूदा published-only snapshot से exact ID + approved_file_url मिलते हैं। केवल मौजूदा portal-pdfs bucket की HTTPS .pdf वस्तु स्वीकार होती है। Signed/private URL, query, fragment, path traversal और external host अस्वीकार। MIME/HTTP availability की पुष्टि संपादक अलग से करें; URL की बनावट सत्यापन का विकल्प नहीं।
- सभी volumes और अलग editorial approval मिलने पर ही series indexable होती है। कोई entry archived/delete/URL बदलने पर पूरा series noindex हो जाता है, catalog link व sitemap हटते हैं। पहले से प्रकाशित individual pages की अपनी मौजूदा policy अपरिवर्तित है।
- Disabled series में केवल सामान्य unavailable notice; कोई preview या PDF URL नहीं। Manifest से हटाने पर पुराना managed route noindex में retire होता है।
- /study-material/ में Catalog link generator से बनाया जाता है, ताकि daily build हटाए नहीं।
- Existing check_seo.py में managed pages validate होते हैं। मौजूदा daily workflow study-material/ और sitemap.xml पहले से stage करता है; workflow file, homepage, admin, editor, SW, Supabase integration unchanged।
- Library config में कोई private URL या unpublished PDF नहीं रखना। Public repo में केवल approved public metadata रखें।
- यह manual manifest mapping है; admin से series बनाने की नई UI या automatic classification नहीं जोड़ी गई है। गलत series auto-match होने से बचने के लिए exact IDs जरूरी हैं।

## 1 — पहले review; live कोई बदलाव नहीं
स्टेजिंग HTML अलग खोलें; preview पर सात विषय दिखते हैं, PDF buttons intentionally inactive हैं। कोई PDF सहित नहीं है। पहले बनाए GK PDFs का editorial review अधूरा है (350 मूल fact entries, संपूर्ण 2000 one-liners नहीं); इन्हें approved मानकर प्रकाशित न करें।

## 2 — patch को fresh local branch में, केवल मालिक की अलग अनुमति के बाद
GitHub repository की fresh clone में:
```bash
git switch main
git pull --ff-only
git switch -c digital-library-staging
git apply --check /path/to/digital-library.patch
git apply /path/to/digital-library.patch
python -m unittest discover -s scripts -p 'test_*.py'
```
यदि apply check fail हो तो रुकें; latest main के साथ manual review करें, overwrite नहीं। ZIP के files/ में प्रस्तावित पूर्ण changed files भी हैं (manual fallback, blind overwrite नहीं)।
नई module/config/CSS और test, तथा दो existing scripts में सीमित diff है। GitHub Actions में python-unit job पहले से tests discover करती है।
Workflow dispatch न करें और main branch पर commit न करें जब तक अलग अनुमति न हो।

## 3 — Approved content जोड़ना (अभी नहीं)
1. प्रत्येक छात्र PDF में तथ्य/MCQ, वर्तमानता, editorial review, copyright और accessibility जाँचें। Admin/SEO PDF और Social TXT सार्वजनिक न करें।
2. केवल मालिक की अनुमति से /admin.html में Books / Notes का अलग record बनाएँ। Draft में अपलोड किया PDF भी सार्वजनिक हो सकता है; बिना अनुमति Draft में भी PDF upload न करें।
3. सातों approved PDF के प्रकाशित records का canonical UUID और वास्तविक portal-pdfs HTTPS URL Admin या authorized read-only record से लें। incognito में PDF डाउनलोड खोलें; 200 status, application/pdf और सही दस्तावेज़ सुनिश्चित करें। ChatGPT/sandbox links नहीं।
4. data/library-series.json में हर volume की record_id और approved_file_url भरें। दोनों fields एक साथ। सही version का PDF है यह confirm करें। फिर enabled: true करें।
5. QA के लिए sanitized, published-only snapshot उपयोग करें (सिर्फ approved public records, status: published explicitly)। snapshot repo के बाहर रखें:
```bash
python scripts/generate_seo.py --input /path/to/published-review-fixture.json
python scripts/check_seo.py --report /tmp/library-seo-health.json
python -m http.server 8000 --bind 127.0.0.1
```
Fixture test data से generated pages कभी production में commit नहीं करें। Browser में 360/390/768/1280 px, navigation और links जाँचें। Full production generation केवल approval के बाद मौजूदा workflow से। इस proposal की local tests synthetic snapshots पर चली हैं; live storage access नहीं किया गया।
6. अलग merge/deployment approval के बाद main में reviewed patch और approved manifest merge करें। SEO workflow सफल होने तथा deployment verified होने पर public routes, sitemap, noindex, canonical और वास्तविक सात PDF buttons सत्यापित करें। Search Console URL Inspection से केवल उपलब्ध, indexable page ही request करें।

## 4 — नई परीक्षा/श्रृंखला
Manifest की series array में नया unique slug/exam/year/title/seo_title/description/volumes जोड़ें; enabled false, record_id:null, approved_file_url:null। उदाहरण: ssc-cgl-english-2026, ssc-chsl-2026, rajasthan-cet-2026। प्रमाणित content और approval मिलने पर ही IDs/URLs और enabled true। प्रत्येक series के URL को बदलने से बचें। एक ही PDF अलग series में जानबूझकर इस्तेमाल हो सकता है।
कोई syllabus या future vacancies अनुमान से न लिखें।

## 5 — rollback और limitations
Series रोकने के लिए enabled false और अनुमोदित SEO rebuild; independent Books records/PDF objects पूर्ववत रहते हैं। PDF URL को storage से हटाना/restrict करना अलग मालिक-अनुमोदित कार्रवाई है। पूर्ण rollback में patch revert के साथ managed pages और sitemap links हटाने की अलग review आवश्यक है।
Preview स्थानीय HTML है; hosted staging URL नहीं। Local Chromium binary अनुपलब्ध था; वास्तविक मोबाइल browser smoke test अभी बाकी है। यह patch सुरक्षित fixture tests में सफल रहा, पूर्ण production regression test का दावा नहीं है।
