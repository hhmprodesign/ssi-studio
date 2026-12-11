# Mumbai–Pune Expressway "Missing Link" — hook (Harsh's pick, 11 Dec 2026): option 2 with the lake's name,
# "Duniya ki sabse CHAUDI surang… LONAVALA LAKE ke neeche se!" · voice Parvati (1.1×).
# Facts (cross-checked): 13.3 km, 8-lane greenfield bypass Khopoli exit → Kusgaon, by MSRDC, opened 1 May 2026
#   (Maharashtra Day). Guinness: twin tunnel 22.33 m wide = world's widest underground road tunnel. Each tunnel:
#   4 lanes + emergency lane. Longer bore ~9 km (sources 8.87 / 8.92 km) passes beneath Lonavala Lake.
#   Tiger Valley cable-stayed bridge 650 m, pylons 182 m (one source 184 → say "180 m se zyada"), 240 stay cables,
#   designed for winds up to 240 km/h; India's tallest road cable-stayed bridge. Saves ~6 km, ~25–30 min.
# Left out (sources disagree): depth below the lake (170 ft vs 180 m), deck height (125 vs 136 m), cost.
# Never said before the reveal: MSRDC (quiz answer). Quiz: kis sanstha ne banaya? A NHAI B MSRDC C MMRDA D CIDCO -> B
PARLER = [
 'दुनिया की सबसे चौड़ी सुरंग… लोनावला लेक के नीचे से!',   # 1 both
 'मुंबई पुणे एक्सप्रेसवे पर अब खंडाला घाट की घुमावदार चढ़ाई नहीं… सीधा पहाड़ के अंदर से रास्ता!',   # 2 both
 'नाम है मिसिंग लिंक… तेरह दशमलव तीन किलोमीटर, आठ लेन… एक मई, दो हज़ार छब्बीस को खुला।',   # 3 both
 'सुरंग बाईस दशमलव तीन तीन मीटर चौड़ी है… दुनिया में सबसे ज़्यादा! गिनीज़ वर्ल्ड रिकॉर्ड!',   # 4 both
 'हर सुरंग में चार लेन… और एक इमरजेंसी लेन।',   # 5 long
 'लंबी सुरंग लगभग नौ किलोमीटर की है… और ये लोनावला लेक के नीचे से गुज़रती है!',   # 6 both
 'सुरंग से निकलते ही… टाइगर वैली पर छह सौ पचास मीटर का केबल स्टेड ब्रिज… खंभे एक सौ अस्सी मीटर से भी ऊँचे!',   # 7 both
 'दो सौ चालीस केबल… और ये दो सौ चालीस किलोमीटर प्रति घंटे की हवा भी झेल सकता है।',   # 8 long
 'फ़ायदा? छह किलोमीटर छोटा रास्ता… और पच्चीस से तीस मिनट की बचत!',   # 9 both
 'एग्ज़ाम क्वेश्चन! मिसिंग लिंक प्रोजेक्ट किस संस्था ने बनाया? एन एच ए आई, एम एस आर डी सी, एम एम आर डी ए, या सिडको?',   # 10 long
 'एग्ज़ाम क्वेश्चन! मिसिंग लिंक प्रोजेक्ट किस संस्था ने बनाया?',   # 11 short
 'कमेंट योर आन्सर!',   # 12 short
 'सही जवाब, एम एस आर डी सी… महाराष्ट्र स्टेट रोड डेवलपमेंट कॉर्पोरेशन!',   # 13 long
 'सब्सक्राइब, द स्मार्ट स्टडी इंडिया!',   # 14 long
 'फ़ॉलो, द स्मार्ट स्टडी इंडिया!',   # 15 short
]
SCREEN = [
 'Duniya ki sabse CHAUDI surang… LONAVALA LAKE ke neeche se!',
 'Khandala Ghat ki chadhai nahi… seedha pahad ke ANDAR se!',
 'MISSING LINK · 13.3 km · 8 lane · khula 1 May 2026',
 '22.33 m chaudi · DUNIYA MEIN SABSE ZYADA · Guinness World Record',
 'Har surang: 4 lane + 1 emergency lane',
 'Lambi surang ~9 km · Lonavala Lake ke NEECHE',
 'Tiger Valley · 650 m cable-stayed bridge · khambe 180 m+',
 '240 cables · 240 km/h hawa jhel sakta hai',
 '6 km chhota · 25–30 min ki bachat',
 'Exam Q: Missing Link kis sanstha ne banaya? A NHAI B MSRDC C MMRDA D CIDCO',
 'Exam Q: Missing Link kis sanstha ne banaya? A NHAI B MSRDC C MMRDA D CIDCO',
 'Comment your answer!',
 'Sahi jawab: B) MSRDC',
 'Subscribe — The Smart Study India',
 'Follow @thesmartstudyindia',
]
assert len(SCREEN) == len(PARLER)
LINES = list(zip(SCREEN, PARLER))
GAPS = {1: 0.4, 2: 0.25, 3: 0.3, 4: 0.3, 6: 0.3, 7: 0.3, 9: 0.4, 10: 5.6, 13: 0.4}
GAPS_SHORT = {1: 0.4, 2: 0.3, 4: 0.3, 6: 0.3, 7: 0.3, 9: 0.4, 11: 0.3, 12: 0.6}
CUTS = {"short": [1, 2, 4, 6, 7, 9, 11, 12, 15],  # line 3 shown on screen only in the Short (length)
        "long": [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 13, 14]}
