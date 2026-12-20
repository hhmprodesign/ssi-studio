# Magnetic Hill, Ladakh — myth-buster (gravity hill = optical illusion). 20 Dec 2026.
# Hook (Harsh, option 1): "Is pahaad par gaadi apne aap UPAR chadhti hai… engine band karke!"
# Voice: Parvati (parvati_excited preset, 1.1x at render).
# Facts (checked 20 Dec 2026):
#   - Incredible India (Ministry of Tourism): on the Leh–Kargil–Baltic National Highway; optical illusion.
#   - Leh district administration: ~30 km from Leh on the Leh–Kargil highway.
#   - Bressan, Garlaschelli & Barracano, "Antigravity hills are visual illusions", Psychological Science 2003
#     (Universities of Padova and Pavia): tabletop models recreated the spots; cause = misperceived eye level from a
#     hidden / false horizon and nearby slopes; the real slope (~1%) measured opposite to the apparent one.
#   - Gravity hills exist in many countries (USA, Scotland, Italy...).
#   - Leh lies in the Indus (Sindhu) valley — quiz answer, never said in the video.
# Left out: altitude (sources say 11,000–14,000 ft), "planes fly higher here" claim kept only as a story to bust.
# Quiz: Leh shahar kis nadi ki ghaati mein basa hai? A Chenab B Sindhu C Jhelum D Shyok -> B (trap: Shyok, also Ladakh)
PARLER = [
 'इस पहाड़ पर गाड़ी अपने आप ऊपर चढ़ती है… इंजन बंद करके!',   # 1
 'ये है लद्दाख का मैग्नेटिक हिल! लेह से करीब तीस किलोमीटर दूर, लेह-कारगिल हाईवे पर।',   # 2
 'लोग कहते हैं, इस पहाड़ में एक बड़ा चुंबक है, जो गाड़ियों को ऊपर खींच लेता है!',   # 3
 'कहानी तो ये भी है, कि यहाँ से गुज़रते हवाई जहाज़ भी, इस चुंबक से बचने के लिए ऊँचा उड़ते हैं!',   # 4
 'पर सच ये है… यहाँ कोई चुंबक है ही नहीं!',   # 5
 'ये सड़क असल में नीचे की ओर ढलान है! गाड़ी नीचे ही लुढ़कती है… बस हमें ऊपर जाती दिखती है!',   # 6
 'वजह है होराइज़न! चारों तरफ़ के पहाड़, असली होराइज़न को छिपा देते हैं।',   # 7
 'और आस-पास की ढलानें आँखों को धोखा देती हैं… इसलिए हल्की उतराई भी, चढ़ाई जैसी दिखती है!',   # 8
 'इटली के वैज्ञानिकों ने, लैब में ऐसी सड़कों के मॉडल बनाकर, ये साबित किया!',   # 9
 'ऐसी जगहों पर जब असली ढलान नापी गई, तो वो दिखने वाली ढलान से बिल्कुल उल्टी निकली!',   # 10
 'ऐसी ग्रैविटी हिल्स दुनिया में कई जगह हैं: अमेरिका, स्कॉटलैंड, इटली… पर भारत में सबसे मशहूर, लद्दाख वाली ही है!',   # 11
 'एग्ज़ाम क्वेश्चन! लेह शहर किस नदी की घाटी में बसा है? चिनाब, सिंधु, झेलम, या श्योक?',   # 12
 'एग्ज़ाम क्वेश्चन! लेह शहर किस नदी की घाटी में बसा है?',   # 13
 'कमेंट योर आन्सर!',   # 14
 'सही जवाब, सिंधु नदी!',   # 15
 'सब्सक्राइब, द स्मार्ट स्टडी इंडिया!',   # 16
 'फ़ॉलो, द स्मार्ट स्टडी इंडिया!',   # 17
]
SCREEN = [
 'Is pahaad par gaadi apne aap UPAR chadhti hai… engine band karke!',
 'Magnetic Hill, Ladakh · Leh se ~30 km · Leh–Kargil highway',
 'Log kehte hain: pahaad mein CHUMBAK hai!',
 'Kahani: hawai jahaz bhi upar udte hain?',
 'Sach: koi chumbak NAHI!',
 'Asli dhalaan: NEECHE ki taraf · gaadi neeche hi ludhakti hai',
 'Wajah: HORIZON chhup jaata hai',
 'Aas-paas ki dhalaanein = aankhon ka DHOKHA',
 'Italy ke scientists: lab mein model bana kar saabit (2003)',
 'Asli dhalaan = dikhne wali dhalaan ki ULTI',
 'Gravity hills: USA · Scotland · Italy… India mein sabse mashhoor: Ladakh',
 'Exam Q: Leh kis nadi ki ghaati mein basa hai? A Chenab B Sindhu C Jhelum D Shyok',
 'Exam Q: Leh kis nadi ki ghaati mein basa hai? A Chenab B Sindhu C Jhelum D Shyok',
 'Comment your answer!',
 'Sahi jawab: B) Sindhu',
 'Subscribe — The Smart Study India',
 'Follow @thesmartstudyindia',
]
assert len(SCREEN) == len(PARLER)
LINES = list(zip(SCREEN, PARLER))
GAPS = {1: 0.5, 2: 0.3, 3: 0.3, 4: 0.4, 5: 0.4, 6: 0.3, 7: 0.3, 8: 0.3, 9: 0.3, 10: 0.4, 11: 0.4, 12: 5.6, 15: 0.4}
GAPS_SHORT = {1: 0.5, 2: 0.3, 3: 0.3, 5: 0.4, 6: 0.3, 7: 0.3, 10: 0.4, 13: 0.3, 14: 0.6}
CUTS = {"short": [1, 2, 3, 5, 6, 7, 10, 13, 14, 17],   # 9 dropped for length (~45 s)
        "long": [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 15, 16]}
