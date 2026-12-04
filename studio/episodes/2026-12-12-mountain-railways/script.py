# Mountain Railways of India (UNESCO World Heritage, ref 944ter): how 3 toy trains climb the hills.
# Hook "Pahad par TRAIN kaise chadhti hai? India ki 3 UNESCO trains… 3 alag jugaad!" + Parvati picked by Harsh 4 Dec 2026.
# Facts:
#   UNESCO WHC 944ter: Darjeeling Himalayan Railway inscribed 1999, extended Nilgiri 2005, Kalka Shimla 2008;
#     criteria (ii)(iv). Tentative extension (submitted 2014): Matheran Light Railway + Kangra Valley Railway.
#   DHR: opened 1881, 2 ft (610 mm) gauge, New Jalpaiguri → Darjeeling; climbs with loops + zig-zag reverses
#     (numbers changed over the years → no count). Ghum 2,258 m = highest railway station in India (exam answer).
#   Long-only extras: Barog ~2.5 min at 25 km/h (Google Arts & Culture / KSR); KSR opened 1903; Kalka 656 m →
#     Shimla 2,075 m (ICOMOS 2008); NMR steam rack engines Mettupalayam–Coonoor, diesel Coonoor–Ooty.
#   NMR: metre gauge, Mettupalayam → Udhagamandalam (Ooty) 46 km, Abt rack-and-pinion between Kallar and Coonoor,
#     ruling gradient 1 in 12.5; only rack railway in India (Tamil Nadu Tourism); reached Ooty 1908.
#   KSR: 96 km (UNESCO), 762 mm gauge, Kalka 656 m → Shimla 2,075 m; tunnel count differs (102/103/107) → "100+";
#     Barog tunnel (No. 33) longest, 1,143.61 m. Bridge counts differ (864–988) → left out.
# Quiz: Which railway is on UNESCO's tentative list to join Mountain Railways of India? → B Matheran.
PARLER = [
 'पहाड़ पर ट्रेन कैसे चढ़ती है? इंडिया की तीन यूनेस्को ट्रेनें… तीन अलग जुगाड़!',   # 1 both
 'तीनों मिलकर एक ही वर्ल्ड हेरिटेज साइट हैं… माउंटेन रेलवेज़ ऑफ़ इंडिया।',   # 2 both
 'पहला जुगाड़… दार्जिलिंग हिमालयन रेलवे, अठारह सौ इक्यासी से।',   # 3 both
 'ये ट्रेन लूप में गोल घूमकर ऊपर चढ़ती है… और ज़िग-ज़ैग पर, पीछे चलकर!',   # 4 both
 'रास्ते में घूम स्टेशन… दो हज़ार दो सौ अट्ठावन मीटर, भारत का सबसे ऊँचा रेलवे स्टेशन।',   # 5 long
 'इसकी पटरी सिर्फ़ दो फ़ुट चौड़ी है… इसीलिए इसे टॉय ट्रेन कहते हैं।',   # 6 long
 'दूसरा जुगाड़… नीलगिरि माउंटेन रेलवे, दाँतों वाली पटरी!',   # 6 both
 'इंजन का गियर इन दाँतों को पकड़कर चढ़ता है… हर साढ़े बारह मीटर में, एक मीटर ऊपर!',   # 7 both
 'ये भारत की इकलौती रैक रेलवे है… मेट्टुपालयम से ऊटी तक।',   # 9 both
 'मेट्टुपालयम से कुन्नूर तक आज भी भाप के रैक इंजन चलते हैं… और कुन्नूर के बाद, डीज़ल इंजन।',   # 10 long
 'तीसरा जुगाड़… कालका-शिमला रेलवे, सुरंगें!',   # 9 both
 'छियानवे किलोमीटर में सौ से ज़्यादा सुरंगें… सबसे लंबी, बड़ोग सुरंग।',   # 13 both
 'बड़ोग सुरंग ग्यारह सौ तैंतालीस मीटर लंबी है… ट्रेन को इसे पार करने में क़रीब ढाई मिनट लगते हैं।',   # 14 long
 'उन्नीस सौ तीन में शुरू हुई ये लाइन… कालका, छह सौ छप्पन मीटर से, शिमला, दो हज़ार पचहत्तर मीटर तक चढ़ती है।',   # 15 long
 'दार्जिलिंग उन्नीस सौ निन्यानवे में, नीलगिरि दो हज़ार पाँच में, और कालका-शिमला दो हज़ार आठ में, यूनेस्को लिस्ट में जुड़ीं।',   # 11 long
 'एग्ज़ाम क्वेश्चन! माउंटेन रेलवेज़ ऑफ़ इंडिया में जुड़ने के लिए कौन सी रेलवे यूनेस्को की टेंटेटिव लिस्ट में है? कोंकण रेलवे, माथेरान रेलवे, उधमपुर-बारामूला रेलवे, या लुमडिंग-सिलचर रेलवे?',   # 12 long
 'एग्ज़ाम क्वेश्चन! यूनेस्को की टेंटेटिव लिस्ट में कौन सी रेलवे है?',   # 13 short
 'कमेंट योर आन्सर!',   # 14 short
 'सही जवाब, माथेरान रेलवे! महाराष्ट्र में। इसके साथ कांगड़ा वैली रेलवे भी लिस्ट में है।',   # 15 long
 'सब्सक्राइब, द स्मार्ट स्टडी इंडिया!',   # 16 long
 'फ़ॉलो, द स्मार्ट स्टडी इंडिया!',   # 17 short
]
SCREEN = [
 'Pahad par TRAIN kaise chadhti hai? 3 UNESCO trains · 3 alag JUGAAD!',
 'UNESCO World Heritage: Mountain Railways of India',
 'Jugaad 1: Darjeeling Himalayan Railway · 1881',
 'LOOP + ZIG-ZAG (reverse)',
 'Ghum: 2,258 m · India ka sabse ooncha railway station',
 '2 ft (610 mm) gauge → TOY TRAIN',
 'Jugaad 2: Nilgiri Mountain Railway · daanton wali patri',
 'Rack & Pinion · 1 in 12.5',
 'India ki EKMATRA rack railway · Mettupalayam → Ooty',
 'Mettupalayam–Coonoor: STEAM rack engine · Coonoor–Ooty: diesel',
 'Jugaad 3: Kalka–Shimla Railway · SURANGEIN',
 '96 km · 100+ tunnels · Barog 1,143 m',
 'Barog Tunnel (No. 33): 1,143.61 m · ~2.5 min',
 '1903 · Kalka 656 m → Shimla 2,075 m',
 'UNESCO: Darjeeling 1999 · Nilgiri 2005 · Kalka–Shimla 2008',
 'Exam Q: UNESCO tentative list? A Konkan B Matheran C Udhampur–Baramulla D Lumding–Silchar',
 'Exam Q: UNESCO tentative list? A Konkan B Matheran C Udhampur–Baramulla D Lumding–Silchar',
 'Comment your answer!',
 'Sahi jawab: B) Matheran Railway (Maharashtra) · + Kangra Valley',
 'Subscribe — The Smart Study India',
 'Follow @thesmartstudyindia',
]
assert len(SCREEN) == len(PARLER)
LINES = list(zip(SCREEN, PARLER))
GAPS = {1: 0.4, 2: 0.3, 6: 0.3, 10: 0.3, 14: 0.3, 16: 5.6, 19: 0.4}
GAPS_SHORT = {1: 0.4, 12: 0.3, 17: 0.3, 18: 0.6}
CUTS = {"short": [1, 3, 4, 7, 8, 9, 11, 12, 17, 18, 21],   # line 2 dropped for length (Claude, 4 Dec 2026)
        "long": [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 19, 20]}
