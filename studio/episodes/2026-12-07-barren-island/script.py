# Barren Island — India's only active volcano. One story → Short (9:16) + YouTube (16:9) (studio/build.py).
# Hook 1 + Parvati voice picked by Harsh 28 Nov 2026. Script waiting for approval.
# Facts (checked 28 Nov 2026):
#   Only confirmed active volcano in India / the Indian subcontinent (South Asia); only active volcano on the
#   Sumatra–Myanmar volcanic arc (Wikipedia, Smithsonian GVP via VolcanoDiscovery).
#   Andaman Sea, ~135 km NE of Port Blair (Current Science papers; other sources 138–140 km) — Port Blair is now Sri Vijaya Puram.
#   Summit 354 m above sea level; the volcano begins ~2,250 m below the surface (Smithsonian GVP / VolcanoDiscovery).
#   ~3 km across, ~8.3 km² (Wikipedia). Uninhabited; landing not allowed, seen from boats only.
#   First recorded eruption 1787; ~1.5 centuries quiet → 1991 eruption lasting ~6 months (Wikipedia/GVP).
#   Two mild eruptions on 13 and 20 Sept 2025 (PTI via ThePrint / Devdiscourse; Insights IAS).
#   Setting: Indian Plate subducting below the Burma Plate (Andaman subduction zone).
#   ~1,350 potentially active volcanoes worldwide (USGS FAQ) — added as line 3 on Harsh's request (28 Nov 2026).
# Quiz: India's DORMANT volcanic island in the Andaman Sea → B Narcondam (trap: D Baratang = mud volcano).
#   Narcondam is never shown or named before the quiz.
PARLER = [
 "इंडिया का एकमात्र ज़िंदा ज्वालामुखी, समुद्र के बीच!",                                   # 1 hook
 "बैरन आइलैंड! अंडमान सागर में।",                                                          # 2
 "पूरी दुनिया में, लगभग तेरह सौ पचास एक्टिव ज्वालामुखी हैं, और इंडिया में, सिर्फ़ एक!",          # 3 new (USGS)
 "श्री विजय पुरम, यानी पोर्ट ब्लेयर से, लगभग एक सौ पैंतीस किलोमीटर दूर।",                   # 3
 "सिर्फ़ इंडिया का नहीं, पूरे साउथ एशिया का एकमात्र एक्टिव ज्वालामुखी!",                    # 4
 "समुद्र के ऊपर, सिर्फ़ तीन सौ चौवन मीटर दिखता है।",                                       # 5
 "लेकिन असली पहाड़, पानी के नीचे, लगभग दो हज़ार दो सौ पचास मीटर गहराई से शुरू होता है!",   # 6
 "यहाँ इंडियन प्लेट, बर्मा प्लेट के नीचे धँसती है, और पिघला मैग्मा ऊपर आता है।",           # 7
 "पहला रिकॉर्डेड विस्फोट, सत्रह सौ सत्तासी में।",                                          # 8
 "फिर लगभग डेढ़ सौ साल शांत, और उन्नीस सौ इक्यानवे में, फिर जाग उठा!",                      # 9
 "सितंबर दो हज़ार पच्चीस में भी, दो छोटे विस्फोट हुए।",                                     # 10
 "यहाँ कोई इंसान नहीं रहता, और आइलैंड पर उतरना मना है।",                                   # 11
 "सुमात्रा से म्यांमार तक, ज्वालामुखियों की पूरी श्रृंखला में, यही इकलौता एक्टिव ज्वालामुखी है।",  # 12 long
 "आइलैंड छोटा सा है, सिर्फ़ लगभग तीन किलोमीटर चौड़ा।",                                      # 13 long
 "याद रखिए, बैरन आइलैंड, अंडमान सागर, इंडिया का एकमात्र एक्टिव ज्वालामुखी, पहला विस्फोट सत्रह सौ सत्तासी।",  # 14 long
 "एग्ज़ाम क्वेश्चन! अंडमान सागर में, इंडिया का शांत, यानी डॉर्मेंट ज्वालामुखी आइलैंड कौन सा है?",  # 15
 "कमेंट योर आन्सर!",                                                                      # 16 short
 "सही जवाब, नारकोंडम आइलैंड! ये भी अंडमान सागर में है, लेकिन अभी शांत ज्वालामुखी है।",       # 17 long
 "सब्सक्राइब, द स्मार्ट स्टडी इंडिया!",                                                     # 18 long
 "फ़ॉलो, द स्मार्ट स्टडी इंडिया!",                                                          # 19 short
]
SCREEN = [
 "India ka EKMATRA zinda jwalamukhi… samundar ke beech!",
 "BARREN ISLAND — Andaman Sagar",
 "Duniya mein ~1,350 active volcano… India mein sirf EK!",
 "Sri Vijaya Puram (Port Blair) se ~135 km",
 "Sirf India nahi — poore South Asia ka EKMATRA active volcano",
 "Samundar ke upar: sirf 354 m",
 "Asli pahad: ~2,250 m paani ke NEECHE se!",
 "Indian Plate, Burma Plate ke neeche → magma upar",
 "Pehla recorded eruption: 1787",
 "~150 saal shaant… 1991 mein JAAG utha!",
 "Sept 2025: 2 chhote eruptions",
 "Koi insaan nahi rehta · utarna MANA",
 "Sumatra → Myanmar volcano chain mein EKMATRA active",
 "Chhota sa island: ~3 km chauda",
 "YAAD RAKHO: Barren Island · Andaman Sagar · India ka ekmatra active volcano · 1787",
 "Exam Q: Andaman Sagar mein India ka DORMANT (shaant) volcanic island? A Barren B Narcondam C Havelock D Baratang",
 "Comment your answer!",
 "Sahi jawab: B) Narcondam Island — dormant volcano",
 "Subscribe — The Smart Study India",
 "Follow @thesmartstudyindia",
]
assert len(SCREEN) == len(PARLER)
LINES = list(zip(SCREEN, PARLER))
GAPS = {1: 0.5, 3: 0.4, 7: 0.4, 10: 0.4, 12: 0.4, 15: 0.4, 16: 5.6, 18: 0.4}
GAPS_SHORT = {16: 0.3, 17: 0.6}
CUTS = {"short": [1, 2, 3, 6, 7, 9, 10, 16, 17, 20],
        "long": [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 18, 19]}
