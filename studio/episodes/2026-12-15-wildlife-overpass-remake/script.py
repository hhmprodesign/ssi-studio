# REMAKE (Short only) of 2026-12-08-wildlife-overpass — Harsh, 7 Dec 2026: the reel did well; wants a more
# realistic hook animation (fewer vehicles) and more information. Script approved 7 Dec 2026 (line "July 2026" kept
# on screen only), voice Parvati.
# Facts (checked 28 Nov 2026, see the original episode's script.py):
#   NHAI: 12 km stretch through the Ranthambore Tiger Reserve buffer zone; 5 wildlife overpasses, each 500 m;
#   1.2 km wildlife underpass = India's longest; designed with the Wildlife Institute of India + MoEFCC;
#   monitoring captured tigers and bears using them. Mukundra Hills tunnel near Kota: 4.9 km, 8 lanes (2 tubes × 4),
#   first tube opened 27 July 2026 (IANS). Quiz: Mukundra Hills = Rajasthan's 3rd tiger reserve (2013, NTCA).
PARLER = [
 "ये ब्रिज इंसानों के लिए नहीं बना!",                                                                  # 1 hook
 "ये जानवरों के लिए है! ऊपर जंगल, और नीचे, आठ लेन का दिल्ली मुंबई एक्सप्रेसवे।",                        # 2
 "राजस्थान में, रणथंभौर टाइगर रिज़र्व के पास, बारह किलोमीटर के हिस्से में।",                              # 3
 "यहां पांच ओवरपास हैं, हर एक पांच सौ मीटर लंबा।",                                     # 4 (option A2, picked 7 Dec)
 "ऊपर मिट्टी, घास और पेड़, ताकि जानवरों को लगे, ये जंगल ही है।",                          # 5 (option B1, picked 7 Dec)
 "साथ में, एक दशमलव दो किलोमीटर का अंडरपास, जानवरों के लिए इंडिया का सबसे लंबा!",                       # 6
 "इसे वाइल्डलाइफ इंस्टिट्यूट ऑफ़ इंडिया के साथ मिलकर डिज़ाइन किया गया।",                                  # 7
 "कैमरों में, बाघ और भालू, इन रास्तों से गुज़रते दिखे हैं।",                                              # 8
 "और कोटा के पास, मुकुंदरा टाइगर रिज़र्व के नीचे, चार दशमलव नौ किलोमीटर की, आठ लेन की टनल!",             # 9
 "एग्ज़ाम क्वेश्चन! मुकुंदरा हिल्स, राजस्थान का कौन सा टाइगर रिज़र्व है? पहला, दूसरा, तीसरा, या चौथा?",       # 10
 "कमेंट योर आन्सर!",                                                                                   # 11
 "फ़ॉलो, द स्मार्ट स्टडी इंडिया!",                                                                       # 12
]
SCREEN = [
 "Ye bridge INSAANO ke liye NAHI bana!",
 "Ye JAANWARON ke liye hai! Upar jungle · neeche 8-lane expressway",
 "Rajasthan · Ranthambore Tiger Reserve · 12 km stretch",
 "5 OVERPASS · har ek 500 m",
 "Upar mitti, ghaas, ped — jungle jaisa",
 "1.2 km UNDERPASS — janwaron ke liye India ka sabse lamba",
 "Design: Wildlife Institute of India (WII)",
 "Camera mein dikhe: TIGER aur BHALU",
 "Mukundra Tiger Reserve ke NEECHE: 4.9 km, 8-lane tunnel · July 2026: pehli tube khuli",
 "Exam Q: Mukundra Hills, Rajasthan ka kaunsa Tiger Reserve hai? A Pehla B Doosra C Teesra D Chautha",
 "Comment your answer!",
 "Follow @thesmartstudyindia",
]
assert len(SCREEN) == len(PARLER)
LINES = list(zip(SCREEN, PARLER))
GAPS = {1: 0.5, 2: 0.3, 4: 0.2, 5: 0.3, 8: 0.3, 10: 0.3, 11: 0.6}
CUTS = {"short": [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12]}
