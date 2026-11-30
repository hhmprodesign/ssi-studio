# Delimitation / Constitution (132nd Amendment) Bill, 2026 — explainer of a bill that is GOING TO BE INTRODUCED
# (special Lok Sabha sitting 30 Nov – 3 Dec 2026). Framed as "prastav", not law (Harsh, 30 Nov 2026).
# Hook reworked 30 Nov 2026 (old one got low reach): "AAJ Lok Sabha mein pesh hone wala… sabse bada bill!" — Parvati voice.
# One story → Short (9:16) + YouTube (16:9). Facts only, no parties / sides.
# Facts (cross-checked 30 Nov 2026):
#   Bills: Constitution (132nd Amendment) Bill + Delimitation (Second) Bill + UT Laws (Amendment) Second Bill, 2026
#     (AIR, Manorama Yearbook, Insights; DD News wrongly wrote "131st"). Cabinet cleared 27 Nov 2026.
#   Uniform 50% increase for every state/UT (Open, TNM, Organiser): 543 → ~816 (Indian Express via Quint, Business
#     Standard: 816 seats, 273 for women). Max limit (Art. 81) 550 → 850 (PRS). UP 80→120, Bihar 40→60, Kerala 20→30
#     (Policy Circle, Statesman, govt table). Assembly max (Art. 170) 500 → 650 (DD News, Insights).
#   Inter-state seat share frozen till first census after 2051 (Insights, Asianet, TNM).
#   April 2026: 131st Amendment Bill failed 17 Apr: 298 ayes / 230 noes of 528 voting, needed 352 → 54 short
#     (Outlook, The Wire, AIR, LiveLaw). Special majority = 2/3 of present & voting (+ majority of total).
#   Women: 106th Amendment Act 2023 (Nari Shakti Vandan Adhiniyam), Art. 330A/332A/334A; 1/3 seats incl. within SC/ST
#     seats; rotation; 15 years (extendable); not Rajya Sabha / Legislative Councils; in force 16 Apr 2026 (LiveLaw,
#     Drishti). 18th Lok Sabha: 74 women MPs, ~14% (PRS).
# Quiz: Lok Sabha seat freeze extended to 2026 by which Amendment? → B 84th (2001) (PRS, Business Standard).
# Lines in story order (30 Nov 2026) so scenes.py can own them by number; Short variants sit next to their long twins.
PARLER = [
 'आज लोकसभा में पेश होने वाला… सबसे बड़ा बिल!',   # 1 both
 'संविधान का एक सौ बत्तीसवां संशोधन… आज से शुरू विशेष सत्र में।',   # 2 long
 'संसद के विशेष सत्र में एक बड़ा संविधान संशोधन बिल पेश होने वाला है।',   # 3 short
 'संविधान का एक सौ बत्तीसवां संशोधन विधेयक।',   # 4 long
 'प्रस्ताव है कि हर राज्य की लोकसभा सीटें डेढ़ गुना हो जाएं।',   # 5 both
 'यानी कुल सीटें पांच सौ तैंतालीस से करीब आठ सौ सोलह… और अधिकतम सीमा आठ सौ पचास।',   # 6 long
 'उत्तर प्रदेश अस्सी से एक सौ बीस… बिहार चालीस से साठ… केरल बीस से तीस।',   # 7 long
 'विधानसभा की अधिकतम सीमा भी पांच सौ से साढ़े छह सौ करने का प्रस्ताव है।',   # 8 long
 'और इस बिल की असली वजह है… महिला आरक्षण।',   # 9 long
 'नारी शक्ति वंदन अधिनियम… यानी संविधान का एक सौ छठा संशोधन, दो हज़ार तेईस।',   # 10 long
 'इसकी असली वजह है… नारी शक्ति वंदन अधिनियम, यानी महिला आरक्षण।',   # 11 short
 'लोकसभा और विधानसभाओं में हर तीन में से एक सीट महिलाओं के लिए।',   # 12 long
 'यानी करीब आठ सौ सोलह में से लगभग दो सौ तिहत्तर सीटें।',   # 13 long
 'हर तीन में से एक सीट महिलाओं की… यानी लगभग दो सौ तिहत्तर सीटें।',   # 14 short
 'अभी लोकसभा में सिर्फ़ चौहत्तर महिला सांसद हैं… करीब चौदह प्रतिशत।',   # 15 long
 'अभी लोकसभा में सिर्फ़ चौहत्तर महिला सांसद हैं।',   # 16 short
 'अनुसूचित जाति और जनजाति की सीटों में भी एक तिहाई महिलाओं के लिए।',   # 17 long
 'ये सीटें रोटेशन से बदलेंगी… और आरक्षण पंद्रह साल के लिए है।',   # 18 long
 'ध्यान दें, राज्यसभा और विधान परिषद में ये आरक्षण लागू नहीं।',   # 19 long
 'ध्यान दें, राज्यसभा में ये आरक्षण लागू नहीं।',   # 20 short
 'कानून सोलह अप्रैल दो हज़ार छब्बीस से लागू है… अब लक्ष्य है दो हज़ार उनतीस का चुनाव।',   # 21 long
 'और राज्यों के बीच सीटों का अनुपात दो हज़ार इक्यावन तक फ्रीज़ रहेगा।',   # 22 long
 'याद रखिए, अप्रैल में ऐसा ही बिल सिर्फ़ चौवन वोट से गिर गया था।',   # 23 long
 'याद रखिए, अप्रैल में ऐसा बिल चौवन वोट से गिर गया था… अभी ये सिर्फ़ प्रस्ताव है।',   # 24 short
 'अभी ये सिर्फ़ प्रस्ताव है… पास होने के लिए चाहिए दो-तिहाई बहुमत।',   # 25 long
 'एग्ज़ाम क्वेश्चन! लोकसभा सीटों का फ्रीज़, दो हज़ार छब्बीस तक, किस संशोधन ने बढ़ाया? बयालीसवां, चौरासीवां, इक्यानवेवां, या एक सौ छठा?',   # 26 long
 'एग्ज़ाम क्वेश्चन! लोकसभा सीटों का फ्रीज़, दो हज़ार छब्बीस तक, किस संशोधन ने बढ़ाया?',   # 27 short
 'कमेंट योर आन्सर!',   # 28 short
 'सही जवाब, चौरासीवां संशोधन, दो हज़ार एक!',   # 29 long
 'सब्सक्राइब, द स्मार्ट स्टडी इंडिया!',   # 30 long
 'फ़ॉलो, द स्मार्ट स्टडी इंडिया!',   # 31 short
]
SCREEN = [
 'AAJ Lok Sabha mein pesh hone wala… SABSE BADA BILL!',
 '132nd Amendment Bill · Special Session aaj se',
 'Special Session (30 Nov–3 Dec) · 132nd Amendment Bill',
 '132nd Constitution Amendment Bill, 2026',
 'Har state ki Lok Sabha seats ×1.5',
 '543 → ~816 | Max limit 550 → 850',
 'UP 80→120 · Bihar 40→60 · Kerala 20→30',
 'Vidhan Sabha limit 500 → 650 (Art. 170)',
 'Asli wajah: MAHILA AARAKSHAN',
 'Nari Shakti Vandan Adhiniyam — 106th Amendment, 2023',
 'Asli wajah: Nari Shakti Vandan Adhiniyam',
 'Har 3 mein se 1 seat — mahila ke liye',
 '~816 mein se ~273 seats',
 'Har 3 mein se 1 seat mahila ki → ~273 seats',
 'Aaj: sirf 74 mahila MP (~14%)',
 'Aaj: sirf 74 mahila MP (~14%)',
 'SC/ST seats ke andar bhi 1/3 mahila',
 'Rotation + 15 saal ke liye',
 'Rajya Sabha & Vidhan Parishad mein NAHI',
 'Rajya Sabha mein lagu NAHI',
 'Lagu: 16 April 2026 | Target: 2029 chunav',
 'Seat share FREEZE till 2051',
 'April 2026: 298 vs 230 → 54 vote kam, FAIL',
 '⚠️ April mein 54 vote se FAIL · Abhi sirf PRASTAV',
 '⚠️ Abhi sirf PRASTAV — 2/3 majority chahiye',
 'Exam Q: Lok Sabha seats ka freeze 2026 tak kis Amendment ne badhaya? A 42nd B 84th C 91st D 106th',
 'Exam Q: Lok Sabha seats ka freeze 2026 tak kis Amendment ne badhaya? A 42nd B 84th C 91st D 106th',
 'Comment your answer!',
 'Sahi jawab: B) 84th Amendment (2001)',
 'Subscribe — The Smart Study India',
 'Follow @thesmartstudyindia',
]
assert len(SCREEN) == len(PARLER)
LINES = list(zip(SCREEN, PARLER))
GAPS = {1: 0.5, 4: 0.3, 8: 0.4, 9: 0.3, 21: 0.4, 25: 0.4, 26: 5.6, 29: 0.4}
GAPS_SHORT = {1: 0.4, 27: 0.3, 28: 0.6}
# Short trimmed 30 Nov 2026 (Harsh): dropped UP/Bihar/Kerala + Target 2029, merged 543→816 into ×1.5 (screen only), quiz options not read.
# 30 Nov 2026: line 2 rewritten (no repeat of the new hook) and used in both cuts; line 3 (Short) and 4 (YouTube) dropped.
CUTS = {"short": [1, 2, 5, 11, 14, 16, 20, 24, 27, 28, 31],
        "long": [1, 2, 5, 6, 7, 8, 9, 10, 12, 13, 15, 17, 18, 19, 21, 22, 23, 25, 26, 29, 30]}
