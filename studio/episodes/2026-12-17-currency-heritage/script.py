# Monuments on Indian currency notes (Mahatma Gandhi New Series). Hook picked by Harsh 9 Dec 2026 (option 10),
# script + Parvati voice approved 9 Dec 2026. Konark spelled कोनार्क (Harsh picked option 1 of 5).
# Facts (RBI press releases / rbi.org.in note pages):
#   ₹10 Sun Temple, Konark (RBI 5 Jan 2018) · ₹20 Ellora Caves (RBI 26 Apr 2019) · ₹50 Hampi with Chariot
#   ₹100 Rani ki Vav (RBI 19 Jul 2018) · ₹200 Sanchi Stupa (RBI 24 Aug 2017) · ₹500 Red Fort
#   ₹2000 had Mangalyaan; RBI announced its withdrawal from circulation in May 2023.
# UNESCO years (education.gov.in / PIB list): Ellora 1983, Konark 1984, Hampi 1986, Sanchi 1989, Red Fort 2007,
#   Rani ki Vav 2014 (newest of the six).
#   Ellora: 34 temples + monasteries cut into a basalt cliff, 7th–11th c. Hampi: Vijayanagara capital, sacked 1565.
#   Rani ki Vav: 11th c., built as a memorial to a king, seven storeys (UNESCO), on the Saraswati river in Patan.
# Visuals: notes drawn as plain outlines (no RBI note images), real photos of the monuments.
# Never said before the reveal: Saraswati (quiz answer).
# Quiz: Rani ki Vav kis nadi ke kinare? A Sabarmati B Saraswati C Narmada D Mahi -> B
PARLER = [
 'हर नोट के पीछे छुपी है एक यूनेस्को साइट… आपको कितनी पता हैं?',   # 1 both
 'दस रुपये… कोनार्क का सूर्य मंदिर, ओडिशा!',   # 2 both
 'बीस रुपये… एलोरा की गुफाएँ, महाराष्ट्र!',   # 3 both
 'चौंतीस मंदिर और मठ, एक ही चट्टान को काटकर बनाए गए!',   # 4 long
 'पचास रुपये… हम्पी का पत्थर का रथ, कर्नाटक!',   # 5 both
 'हम्पी, विजयनगर साम्राज्य की राजधानी थी… पंद्रह सौ पैंसठ में लूटी गई, और फिर वीरान हो गई।',   # 6 long
 'सौ रुपये… रानी की वाव, गुजरात! ये मंदिर नहीं, ग्यारहवीं सदी की एक बावड़ी है!',   # 7 both
 'एक राजा की याद में बनी, और सात मंज़िल गहरी!',   # 8 long
 'दो सौ रुपये… साँची स्तूप, मध्य प्रदेश!',   # 9 both
 'और पाँच सौ रुपये… लाल किला, दिल्ली!',   # 10 both
 'बोनस… दो हज़ार के नोट पर था मंगलयान… पर ये नोट अब वापस ले लिया गया है!',   # 11 both
 'तो याद रखिए… दस कोनार्क, बीस एलोरा, पचास हम्पी, सौ रानी की वाव, दो सौ साँची, पाँच सौ लाल किला!',   # 12 long
 'एग्ज़ाम क्वेश्चन! रानी की वाव, किस नदी के किनारे बनी है? साबरमती, सरस्वती, नर्मदा, या माही?',   # 13 long
 'एग्ज़ाम क्वेश्चन! रानी की वाव, किस नदी के किनारे बनी है?',   # 14 short
 'कमेंट योर आन्सर!',   # 15 short
 'सही जवाब, सरस्वती! पाटन में, सरस्वती नदी के किनारे।',   # 16 long
 'सब्सक्राइब, द स्मार्ट स्टडी इंडिया!',   # 17 long
 'फ़ॉलो, द स्मार्ट स्टडी इंडिया!',   # 18 short
]
SCREEN = [
 'Har note ke peeche chhupi hai ek UNESCO site… aapko kitni pata hain?',
 '₹10 · SUN TEMPLE, KONARK · Odisha · UNESCO 1984',
 '₹20 · ELLORA CAVES · Maharashtra · UNESCO 1983',
 '34 mandir + math · ek hi chattan kaat kar',
 '₹50 · HAMPI STONE CHARIOT · Karnataka · UNESCO 1986',
 'Vijayanagara ki rajdhani · 1565 mein loot',
 '₹100 · RANI KI VAV · Patan, Gujarat · 11vi sadi · UNESCO 2014',
 'Ek raja ki yaad mein · 7 manzil gehri',
 '₹200 · SANCHI STUPA · Madhya Pradesh · UNESCO 1989',
 '₹500 · RED FORT · Delhi · UNESCO 2007',
 'BONUS: ₹2000 · MANGALYAAN · note wapas liya gaya (RBI, May 2023)',
 '10 Konark · 20 Ellora · 50 Hampi · 100 Rani ki Vav · 200 Sanchi · 500 Red Fort',
 'Exam Q: Rani ki Vav kis nadi ke kinare bani hai? A Sabarmati B Saraswati C Narmada D Mahi',
 'Exam Q: Rani ki Vav kis nadi ke kinare bani hai? A Sabarmati B Saraswati C Narmada D Mahi',
 'Comment your answer!',
 'Sahi jawab: B) SARASWATI',
 'Subscribe — The Smart Study India',
 'Follow @thesmartstudyindia',
]
assert len(SCREEN) == len(PARLER)
LINES = list(zip(SCREEN, PARLER))
GAPS = {1: 0.4, 2: 0.25, 3: 0.25, 5: 0.25, 7: 0.25, 9: 0.25, 10: 0.3, 11: 0.4, 12: 0.4, 13: 5.6, 16: 0.4}
GAPS_SHORT = {1: 0.4, 2: 0.25, 3: 0.25, 5: 0.25, 7: 0.25, 9: 0.25, 10: 0.3, 11: 0.4, 14: 0.3, 15: 0.6}
CUTS = {"short": [1, 2, 3, 5, 7, 9, 10, 11, 14, 15, 18],
        "long": [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 16, 17]}
