# New Pamban Bridge — India's first vertical-lift railway sea bridge. ~36 s. (v2: lines shortened, '3 m higher' moved to screen only)
# Hook (picked 23 Nov 2026): "Ye bridge khud UPAR uth jaata hai… train ke liye neeche, jahaaz ke liye upar!"
# Facts (PIB, Ministry of Railways, 4 & 7 Apr 2025): India's first vertical-lift railway sea bridge; Pamban Strait,
# links mainland with Rameswaram Island (Tamil Nadu); 2.07 km; 72.5 m span lifts up to 17 m; 3 m higher than the
# old bridge; built by RVNL (Navratna PSU, Ministry of Railways); replaced the 1914 bridge (Scherzer rolling lift,
# opened like scissors, manually operated). Opened April 2025 — no politician names/photos.
# Avoid: cost (₹535–700 cr in reports), 2.08/2.2 km, "16 people / 45 minutes" (newspaper only).
# Quiz: New Pamban Bridge kisne banaya? A IRCON B RVNL C L&T D RITES → B RVNL.
#   Video and photos must NOT show "RVNL" (blur any text). Quiz teaser dropped from the hook (Harsh, 23 Nov 2026); question at ~27 s.
#
# Voice: PARLER (Indic Parler-TTS, rudra) made on GitHub; LINES' Hindi = Kokoro fallback, [[...]] = IPA.
# Keep both lists the same length. If over 40 s, shorten line 6 first.
LINES = [
 ("Ye bridge khud UPAR uth jaata hai… train ke liye NEECHE, jahaaz ke liye UPAR!",
  "ये ब्रिज ख़ुद ऊपर उठ जाता है… ट्रेन के लिए नीचे, जहाज़ के लिए ऊपर!"),
 ("New Pamban Bridge — India ka PEHLA vertical-lift railway sea bridge",
  "ये है न्यू पंबन ब्रिज, भारत का पहला [[vˈəːʈɪkəl lˈɪfʈ]] रेलवे सी ब्रिज।"),
 ("Pamban Strait · Mainland ↔ Rameswaram island · 2.07 km",
  "तमिलनाडु में पंबन स्ट्रेट के ऊपर, ये मेनलैंड को रामेश्वरम द्वीप से जोड़ता है।"),
 ("72.5 m hissa LIFT ki tarah → 17 m UPAR · jahaaz neeche se · purane se 3 m OONCHA",
  "बीच का हिस्सा लिफ़्ट की तरह सत्रह मीटर ऊपर उठता है, ताकि जहाज़ नीचे से निकल सकें।"),
 ("1914 ka purana bridge: KAINCHI ki tarah khulta · haath se",
  "उन्नीस सौ चौदह का पुराना ब्रिज, कैंची की तरह खुलता था, वो भी हाथ से।"),
 ("Exam Q: New Pamban Bridge kisne banaya? A IRCON B RVNL C L&T D RITES · Comment your answer!",
  "[[ɛɡzˈam kwˈɛstʃən]], न्यू पंबन ब्रिज किसने बनाया? [[kˈɒmɛnt jɔːɹ ˈɑːnsə.]]"),
 ("Follow @thesmartstudyindia",
  "[[fˈɒləʊ, ðə smˈɑːɹt stˈʌdi ˈɪndiə.]]"),
]

# Indic Parler-TTS reads plain Hindi well (no IPA). English words in Devanagari, numbers in words.
PARLER = [
 "ये ब्रिज ख़ुद ऊपर उठ जाता है… ट्रेन के लिए नीचे, जहाज़ के लिए ऊपर!",
 "ये है न्यू पंबन ब्रिज, भारत का पहला वर्टिकल लिफ़्ट रेलवे सी ब्रिज।",
 "तमिलनाडु में पंबन स्ट्रेट के ऊपर, ये मेनलैंड को रामेश्वरम द्वीप से जोड़ता है।",
 "बीच का हिस्सा लिफ़्ट की तरह सत्रह मीटर ऊपर उठता है, ताकि जहाज़ नीचे से निकल सकें।",
 "उन्नीस सौ चौदह का पुराना ब्रिज, कैंची की तरह खुलता था, वो भी हाथ से।",
 "एग्ज़ाम क्वेश्चन, न्यू पंबन ब्रिज किसने बनाया? कमेंट योर आन्सर!",
 "फ़ॉलो, द स्मार्ट स्टडी इंडिया!",
]
assert len(LINES) == len(PARLER)
