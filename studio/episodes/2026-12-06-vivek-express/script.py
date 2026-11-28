# Vivek Express — India's longest train route. One story → Short (9:16) + YouTube (16:9) (studio/build.py).
# Script approved by Harsh 26 Nov 2026 (hook A, Parvati voice).
# Facts (checked 26 Nov 2026):
#   22504/22503 Dibrugarh–Kanniyakumari Vivek Superfast Express: 4,154.1 km, 58 stops (57 halts), daily, 75 h 30 m —
#   longest in India by distance and time (Wikipedia "Longest train services of Indian Railways"; timetable sites 4,155–4,156 km).
#   22504: Dibrugarh 19:00 (Day 1) → Guwahati 06:45, New Jalpaiguri 15:35 (Day 2) → Bhubaneswar 08:49, Vijayawada 21:10 (Day 3)
#   → Coimbatore 10:47, Thiruvananthapuram Central 19:10 (Day 4) → Kanniyakumari (erail / confirmtkt / ixigo).
#   9 states: Assam, Nagaland, West Bengal, Bihar, Jharkhand, Odisha, Andhra Pradesh, Tamil Nadu, Kerala (Wikipedia; NFR via Business Standard).
#   Vivek Express trains announced in the 2011–12 Railway Budget for Swami Vivekananda's 150th birth anniversary (2013) (ANI/OneIndia);
#   first service 19 Nov 2011; operator Northeast Frontier Railway, HQ Maligaon, Guwahati.
#   #2: 15607/15608 Aronai Express Silchar–Thiruvananthapuram 3,915.5 km (Wikipedia list).
# Quiz: Vivek Express kaunsa railway zone chalata hai? → B Northeast Frontier (answer only in the long cut).
PARLER = [
 "इंडिया में सबसे लंबी दूरी तय करने वाली ट्रेन कौन सी है?",
 "विवेक एक्सप्रेस! भारत का सबसे लंबा ट्रेन रूट।",
 "असम के डिब्रूगढ़ से, तमिलनाडु के कन्याकुमारी तक।",
 "चार हज़ार एक सौ पचपन किलोमीटर, और लगभग पचहत्तर घंटे का सफ़र।",
 "दूरी और समय, दोनों में नंबर वन!",
 "पहला दिन, शाम सात बजे, डिब्रूगढ़ से शुरुआत।",
 "दूसरा दिन, गुवाहाटी, और फिर न्यू जलपाईगुड़ी।",
 "सिलीगुड़ी कॉरिडोर, यानी चिकन्स नेक से होकर।",
 "तीसरा दिन, भुवनेश्वर, और फिर विजयवाड़ा।",
 "चौथा दिन, कोयंबटूर, तिरुवनंतपुरम, और आख़िर में, कन्याकुमारी!",
 "नौ राज्य, और सत्तावन हॉल्ट।",
 "असम, नागालैंड, वेस्ट बंगाल, बिहार, झारखंड, ओडिशा, आंध्र प्रदेश, तमिलनाडु, और केरल।",
 "ये ट्रेन रोज़ चलती है। ट्रेन नंबर, दो दो पाँच शून्य चार, और दो दो पाँच शून्य तीन।",
 "नाम, स्वामी विवेकानंद के नाम पर। उनकी एक सौ पचासवीं जयंती, दो हज़ार तेरह, की याद में।",
 "पहली बार ये ट्रेन, उन्नीस नवंबर, दो हज़ार ग्यारह को चली।",
 "और कन्याकुमारी में ही है, विवेकानंद रॉक मेमोरियल!",
 "नंबर दो कौन? अरोनाई एक्सप्रेस, सिलचर से तिरुवनंतपुरम, लगभग तीन हज़ार नौ सौ पंद्रह किलोमीटर।",
 "याद रखिए, चार हज़ार एक सौ पचपन किलोमीटर, पचहत्तर घंटे, नौ राज्य, और स्वामी विवेकानंद।",
 "एग्ज़ाम क्वेश्चन! विवेक एक्सप्रेस, कौन सा रेलवे ज़ोन चलाता है?",
 "सही जवाब, नॉर्थईस्ट फ्रंटियर रेलवे! इसका मुख्यालय, मालीगांव, गुवाहाटी में है।",
 "सब्सक्राइब, द स्मार्ट स्टडी इंडिया!",
 "फ़ॉलो, द स्मार्ट स्टडी इंडिया!",
]
SCREEN = [
 "India ki SABSE LAMBI doori tay karne wali train kaunsi?",
 "VIVEK EXPRESS — India ka sabse LAMBA train route",
 "Dibrugarh (Assam) → Kanyakumari (Tamil Nadu)",
 "4,155 km · ~75 ghante",
 "Distance AUR time — dono mein #1",
 "Day 1 · shaam 7 baje — Dibrugarh se shuru",
 "Day 2 — Guwahati → New Jalpaiguri",
 "Siliguri Corridor (\"Chicken's Neck\") se hokar",
 "Day 3 — Bhubaneswar → Vijayawada",
 "Day 4 — Coimbatore → Thiruvananthapuram → KANYAKUMARI",
 "9 rajya · 57 halts",
 "Assam · Nagaland · West Bengal · Bihar · Jharkhand · Odisha · Andhra Pradesh · Tamil Nadu · Kerala",
 "Roz chalti hai — 22504 / 22503",
 "Naam: Swami Vivekananda ki 150th jayanti (2013) ki yaad mein",
 "Pehli run: 19 Nov 2011",
 "Aur Kanyakumari mein hi hai — Vivekananda Rock Memorial!",
 "#2 kaun? Aronai Express (Silchar → Thiruvananthapuram) · ~3,915 km",
 "YAAD RAKHO: 4,155 km · ~75 ghante · 9 rajya · Swami Vivekananda",
 "Exam Q: Vivek Express kaunsa railway zone chalata hai? A Northern B Northeast Frontier C Southern D East Coast",
 "Sahi jawab: B) Northeast Frontier Railway — HQ: Maligaon (Guwahati)",
 "Subscribe — The Smart Study India",
 "Follow @thesmartstudyindia",
]
assert len(SCREEN) == len(PARLER)
LINES = list(zip(SCREEN, PARLER))
GAPS = {1: 0.5, 5: 0.5, 10: 0.5, 13: 0.4, 16: 0.5, 17: 0.4, 18: 0.4, 19: 5.6, 20: 0.4}
GAPS_SHORT = {19: 0.6}
CUTS = {"short": [1, 2, 3, 4, 5, 14, 19, 22],
        "long": list(range(1, 22))}
