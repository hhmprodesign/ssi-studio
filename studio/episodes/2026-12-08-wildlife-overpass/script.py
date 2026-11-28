# Wildlife overpasses on the Delhi–Mumbai Expressway (Ranthambore) + Mukundra tunnel.
# One story → Short (9:16) + YouTube (16:9) (studio/build.py). Hook 1 + Rudra voice picked by Harsh 28 Nov 2026.
# Facts (checked 28 Nov 2026):
#   NHAI: 12 km stretch through the Ranthambore Tiger Reserve buffer zone; 5 wildlife overpasses, each 500 m;
#   1.2 km wildlife underpass = India's longest; designed with the Wildlife Institute of India + MoEFCC;
#   monitoring has captured tigers and bears using them; 4 m walls + 2 m sound barriers (ANI / Construction World / adda247).
#   Delhi–Mumbai Expressway: 1,386 km, 8 lanes; Haryana, Rajasthan, MP, Gujarat, Maharashtra (+ Delhi).
#   Mukundra Hills tunnel near Kota: 4.9 km, 8 lanes in two 4-lane tubes, India's first 8-lane road tunnel, under the
#   Mukundra Hills Tiger Reserve; first tube opened to traffic 27 July 2026 (IANS / GKToday); 2nd tube "later".
# Quiz (Harsh picked, 28 Nov 2026): Mukundra Hills = Rajasthan's which tiger reserve? → C Teesra (2013, after Ranthambore and
#   Sariska; Ramgarh Vishdhari = 4th, Dhaulpur-Karauli = 5th) — NTCA brief, Drishti, TOI 2013.
PARLER = [
 "ये ब्रिज इंसानों के लिए नहीं बना!",                                                        # 1 hook
 "ये जानवरों के लिए है! ऊपर जंगल, और नीचे, आठ लेन का दिल्ली मुंबई एक्सप्रेसवे।",              # 2
 "राजस्थान में, रणथंभौर टाइगर रिज़र्व के पास।",                                               # 3
 "यहाँ पाँच ओवरपास हैं, हर एक पाँच सौ मीटर लंबा।",                                           # 4
 "ऊपर मिट्टी, घास और पेड़, ताकि जानवरों को लगे, ये जंगल ही है।",                              # 5 long
 "साथ में, एक दशमलव दो किलोमीटर का अंडरपास, जानवरों के लिए इंडिया का सबसे लंबा!",             # 6
 "कैमरों में, बाघ और भालू, इन रास्तों से गुज़रते दिखे हैं।",                                    # 7
 "और कोटा के पास, मुकुंदरा टाइगर रिज़र्व के नीचे, चार दशमलव नौ किलोमीटर की, आठ लेन की टनल!",   # 8
 "जुलाई दो हज़ार छब्बीस में, इसकी पहली ट्यूब, ट्रैफ़िक के लिए खुली।",                            # 9 long
 "पूरा दिल्ली मुंबई एक्सप्रेसवे, लगभग एक हज़ार तीन सौ छियासी किलोमीटर लंबा है।",                # 10 long
 "ये हरियाणा, राजस्थान, मध्य प्रदेश, गुजरात और महाराष्ट्र से गुज़रता है।",                        # 11 long
 "ओवरपास के पास, ऊँची दीवारें और साउंड बैरियर भी हैं, ताकि गाड़ियों का शोर, जंगल तक न पहुँचे।",   # 12 long
 "याद रखिए, रणथंभौर, पाँच ओवरपास, हर एक पाँच सौ मीटर, और मुकुंदरा में, आठ लेन की टनल।",          # 13 long
 "एग्ज़ाम क्वेश्चन! मुकुंदरा हिल्स, राजस्थान का कौन सा टाइगर रिज़र्व है? पहला, दूसरा, तीसरा, या चौथा?",   # 14
 "कमेंट योर आन्सर!",                                                                         # 15 short
 "सही जवाब, तीसरा! रणथंभौर और सरिस्का के बाद, दो हज़ार तेरह में।",                                  # 16 long
 "सब्सक्राइब, द स्मार्ट स्टडी इंडिया!",                                                        # 17 long
 "फ़ॉलो, द स्मार्ट स्टडी इंडिया!",                                                             # 18 short
]
SCREEN = [
 "Ye bridge INSAANO ke liye NAHI bana!",
 "Ye JAANWARON ke liye hai! Upar jungle · neeche 8-lane expressway",
 "Rajasthan · Ranthambore Tiger Reserve ke paas",
 "5 OVERPASS · har ek 500 m",
 "Upar mitti, ghaas, ped — jungle jaisa",
 "1.2 km UNDERPASS — janwaron ke liye India ka sabse lamba",
 "Camera mein dikhe: TIGER aur BHALU",
 "Mukundra Tiger Reserve ke NEECHE: 4.9 km, 8-lane tunnel",
 "July 2026: pehli tube traffic ke liye khuli",
 "Delhi–Mumbai Expressway: ~1,386 km",
 "Haryana · Rajasthan · MP · Gujarat · Maharashtra",
 "Oonchi deewarein + sound barrier",
 "YAAD RAKHO: Ranthambore · 5 overpass × 500 m · 1.2 km underpass · Mukundra 8-lane tunnel",
 "Exam Q: Mukundra Hills, Rajasthan ka kaunsa Tiger Reserve hai? A Pehla B Doosra C Teesra D Chautha",
 "Comment your answer!",
 "Sahi jawab: C) Teesra — Ranthambore, Sariska ke baad (2013)",
 "Subscribe — The Smart Study India",
 "Follow @thesmartstudyindia",
]
assert len(SCREEN) == len(PARLER)
LINES = list(zip(SCREEN, PARLER))
GAPS = {1: 0.5, 2: 0.3, 7: 0.4, 9: 0.4, 12: 0.4, 13: 0.4, 14: 5.6, 16: 0.4}
GAPS_SHORT = {14: 0.3, 15: 0.6}
CUTS = {"short": [1, 2, 3, 4, 7, 8, 14, 15, 18],
        "long": [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 16, 17]}
