# Saryu-Kamala Express — first direct train Ayodhya Cantt ↔ Janakpur Dham (Nepal). ~38 s.
# v2 (Harsh, 24 Nov 2026): hook "Ram ji ki AYODHYA se, Sita ji ke JANAKPUR tak… ab SEEDHI train!"; rivers line dropped;
#   v3: coach line dropped (shown on screen only), line 3 shortened, comma before 'Ayodhya Cantt' in line 5 (Ayodhya was misread there)
#   added approval (PIB, 14 Nov 2026: Ministry of Railways approved) + launch, and the India–Nepal ties line (option 3).
# Facts (launch reports 23–24 Nov 2026: AIR News, The Statesman, Open, NewsX; Indian Railways):
#   launched 23 Nov 2026 — India & Nepal PMs jointly, virtually (no names/photos of politicians on screen);
#   regular weekly service from 28 Nov 2026; 15596 Ayodhya Cantt (Mon 5:50 PM) → Janakpur Dham (Tue 12:40 PM, Nepal time);
#   15595 back (Sat 1:10 PM → Sun 8:10 AM); ~604 km, ~19 h; 10 stops: Ayodhya Dham, Mankapur, Basti, Gorakhpur,
#   Narkatiaganj, Raxaul, Sitamarhi, Shisho, Madhubani, Jaynagar; 17-coach LHB rake: 8 AC + 7 sleeper
#   + 1 luggage/divyang-friendly + 1 power car. Saryu flows past Ayodhya; Kamala river at Janakpur (Kartik Purnima bath).
# Quiz: Janakpur Dham Nepal ke kis province mein hai? A Bagmati B Madhesh C Lumbini D Koshi → B Madhesh.
#   "Madhesh" must NOT appear anywhere in the video before the quiz card.
#
# Voice: PARLER (Indic Parler-TTS, parvati) made on GitHub; LINES' Hindi = Kokoro fallback, [[...]] = IPA.
LINES = [
 ("Ram ji ki AYODHYA se, Sita ji ke JANAKPUR tak… ab SEEDHI TRAIN!",
  "राम जी की अयोध्या से, सीता जी के जनकपुर तक… अब सीधी ट्रेन!"),
 ("SARYU-KAMALA EXPRESS · Ayodhya Cantt (UP) ↔ Janakpur Dham (Nepal)",
  "नाम है, सरयू कमला [[ɛkspɾˈɛs]], अयोध्या कैंट से नेपाल के जनकपुर धाम तक।"),
 ("Manzoori: 14 Nov 2026 (Rail Mantralaya) · Launch: 23 Nov 2026",
  "चौदह नवंबर को मंज़ूरी, और तेईस नवंबर को भारत-नेपाल ने मिलकर शुरुआत की।"),
 ("604 km · ~19 ghante · 10 stops · Jaynagar ke baad NEPAL",
  "छह सौ चार किलोमीटर, लगभग उन्नीस घंटे, दस स्टॉप, और जयनगर के बाद नेपाल!"),
 ("Har MONDAY 5:50 PM · wapsi SATURDAY · Regular: 28 Nov se",
  "हफ़्ते में एक बार, हर सोमवार, अयोध्या कैंट से। अट्ठाईस नवंबर से नियमित सेवा।"),
 ("Ayodhya–Janakpur: sadiyon purana rishta… ab rail se aur bhi MAZBOOT",
  "अयोध्या और जनकपुर का सदियों पुराना रिश्ता… अब रेल से और भी मज़बूत!"),
 ("Exam Q: Janakpur Dham Nepal ke kis Province mein hai? A Bagmati B Madhesh C Lumbini D Koshi · Comment your answer!",
  "[[ɛɡzˈam kwˈɛstʃən]], जनकपुर धाम नेपाल के किस प्रांत में है? [[kˈɒmɛnt jɔːɹ ˈɑːnsə.]]"),
 ("Follow @thesmartstudyindia",
  "[[fˈɒləʊ, ðə smˈɑːɹt stˈʌdi ˈɪndiə.]]"),
]

# Indic Parler-TTS reads plain Hindi well (no IPA). English words in Devanagari, numbers in words.
PARLER = [
 "राम जी की अयोध्या से, सीता जी के जनकपुर तक… अब सीधी ट्रेन!",
 "नाम है, सरयू कमला एक्सप्रेस! अयोध्या कैंट से नेपाल के जनकपुर धाम तक।",
 "चौदह नवंबर को मंज़ूरी, और तेईस नवंबर को भारत-नेपाल ने मिलकर शुरुआत की।",
 "छह सौ चार किलोमीटर, लगभग उन्नीस घंटे, दस स्टॉप, और जयनगर के बाद नेपाल!",
 "हफ़्ते में एक बार, हर सोमवार, अयोध्या कैंट से। अट्ठाईस नवंबर से नियमित सेवा।",
 "अयोध्या और जनकपुर का सदियों पुराना रिश्ता… अब रेल से और भी मज़बूत!",
 "एग्ज़ाम क्वेश्चन, जनकपुर धाम नेपाल के किस प्रांत में है? कमेंट योर आन्सर!",
 "फ़ॉलो, द स्मार्ट स्टडी इंडिया!",
]
assert len(LINES) == len(PARLER)

GAPS = {1: 0.4, 6: 0.4}
