# Apna eMitra 2.5 | हिंदी अध्ययन सामग्री - समीक्षा संस्करण

यह अलग, सुरक्षित pipeline है। मौजूदा `study-data`, वेबसाइट, 2.4 official review, Supabase और PDF scheduler बदले नहीं गए हैं। `scripts/` Jekyll के `_config.yml` में excluded है। आउटपुट GitHub Actions artifact है; कोई upload-to-site, DB, credentials या publishing step नहीं है।

## संपादकीय प्रक्रिया
1. 2.4 daily source review में मिली कड़ी को खोलें। केवल मूल आधिकारिक विज्ञप्ति पढ़ें; 403, संदिग्ध या अपूर्ण सूचना शामिल न करें। इस प्रारंभिक version में केवल सीधे PIB PRID links अनुमत हैं।
2. तारीख, संस्थान, संख्या, इकाई, स्थिति (घोषित/सम्पन्न) सत्यापित करें; अपनी भाषा में छोटा तथ्य लिखें। स्रोत प्रकाशन और जाँच तिथि दर्ज करें। हर तथ्य में सही उत्तर का पाठ रखें और उसी तथ्य से चार विकल्प वाला एक प्रश्न बनाएं। विकल्पों की तथ्यात्मक विशिष्टता संपादक जाँचे।
3. `2026-12-14.json` जैसे दिनवार input में `status: source_checked_preview` दें। यह प्रकाशन की अनुमति नहीं है। उदाहरण वाला डेटा वास्तविक PIB विज्ञप्तियों से जाँचा गया है; 10-12 दिसंबर के चयनित स्रोत हैं, 14 दिसंबर का संपूर्ण समाचार संग्रह नहीं।
4. GitHub PR बनाएं। Action में tests एवं preview artifact देखें: HTML मोबाइल-अनुकूल offline अभ्यास, स्कोर, उत्तरमाला; A4 PDF में उत्तरमाला अलग पृष्ठ से। सात अलग ISO सप्ताह की तिथियाँ या पूरे कैलेंडर माह की तिथियाँ होने पर ही साप्ताहिक/मासिक PDF बनती है। अपूर्ण अवधि छोड़ी जाती है।
5. मालिक तथ्य, प्रश्न, PDF और स्रोत की पुनः समीक्षा करे। सार्वजनिक प्रकाशन अलग अनुमति/अलग परिवर्तन है। स्वतः स्रोत-जाँच या तथ्य निर्माण नहीं होता: schema tests provenance format जाँचते हैं, समाचार की सत्यता नहीं।

## स्थानीय उपयोग
```sh
python -m pip install 'weasyprint==70.0'
python -m unittest discover -s scripts -p 'test_study_pack_v25.py' -v
python scripts/study_pack_v25.py
# केवल HTML: python scripts/study_pack_v25.py --html-only
```
Noto Sans Devanagari और Pango की आवश्यकता PDF के लिए है। आउटपुट नई directory में बनेगा; पुरानी directory को हटाने के बजाय `--output` से अलग directory चुनें। कोई `--write` या publish command नहीं है। पुराने records नहीं पढ़े/बदले जाते।
