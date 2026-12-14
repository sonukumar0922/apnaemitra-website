# Apna eMitra 2.4 — दैनिक आधिकारिक स्रोत समीक्षा

## उपयोग
GitHub Actions → Daily Official Source Review (Read-only) → नवीनतम run → Artifacts → apnaemitra-daily-editor-review ZIP। HTML फ़ाइल को स्थानीय browser में खोलें। JSON तकनीकी समीक्षा के लिए है। स्रोत से सीधे प्राप्त उम्मीदवार शीर्षक केवल संपादकीय समीक्षा हेतु हैं।

- अलग pilot में SBI Careers तथा PIB का आधिकारिक national English Press Releases RSS है (PIB के RSS निर्देश: https://www.pib.gov.in/ViewRss.aspx?lang=1&reg=1)। PIB English सामग्री को हिंदी में तभी लिखें जब मूल सूचना पढ़कर तथ्य जाँच लें।
- SBI में सिर्फ खुले आवेदन की विज्ञापन PDF और घोषित अंतिम तारीख ली जाती है।
- PIB का नया endpoint मौजूदा writer के sources.json में नहीं जोड़ा गया है।
- सभी configured enabled sources का on-demand preview चुन सकते हैं। Unavailable स्रोत और कोई matching notice न मिलने का अंतर रिपोर्ट में दर्ज होता है। HTTP/robots रोक का सम्मान करें; bypass न करें।
- Main में स्वीकृत merge के बाद सुबह 06:30 IST का read-only daily run; GitHub scheduled runs में देरी संभव है। यह केवल artifact बनाता है, साइट, Supabase, storage, Telegram या WhatsApp में नहीं लिखता।
- HTML और JSON में कोई source candidate verified/public नहीं है। URLs और शीर्षक manually जाँचें; पुराने आवेदन, असंबंधित विज्ञापन, दस्तावेज और शुल्क का सत्यापन करें। स्रोत में तारीख नहीं मिले तो अनुमान न लगाएँ।

## अलग अगला चरण
सत्यापित सूचना का editorial approval, हिंदी current-affairs लेखन, MCQ/PDF और promotion अलग प्रकाशन प्रक्रिया हैं। नई workflow उन्हें अपने आप नहीं करती।
