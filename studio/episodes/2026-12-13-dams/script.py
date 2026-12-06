# India's highest dam (Tehri) and longest dam (Hirakud). Hook v1 (5 Dec) underperformed; hook v2 "Statue of Unity se bhi
# OONCHA… ye India ka DAM hai!" picked 6 Dec 2026. Parvati voice, all clips at 1.1x (atempo).
# Facts:
#   Tehri: CWC project record — Bhagirathi, Ganga basin, Tehri Garhwal, Uttarakhand; max height above foundation 260.5 m,
#     length 575 m. NRSC (ISRO): highest dam in India. Rock & earth-fill embankment; crest width 20 m, base width 1,128 m;
#     construction began 1978, completed 2006. Statue of Unity = 182 m (comparison: 260.5 > 182).
#   Hirakud: Mahanadi, Odisha (near Sambalpur — quiz answer, never said before the reveal); main dam 4.8 km between two
#     hills; with dykes 25.8 km; reservoir lake ~55 km long; one of independent India's first major multipurpose projects.
#   Left out (sources disagree): Tehri's world rank; "world's longest earthen dam".
# Quiz: Hirakud Dam kis shahar ke paas hai? A Cuttack B Sambalpur C Rourkela D Bhubaneswar → B.
PARLER = [
 'स्टैच्यू ऑफ़ यूनिटी से भी ऊँचा… ये इंडिया का डैम है!',   # 1 both (hook v2, 6 Dec 2026)
 'सबसे ऊँचा… टिहरी डैम! उत्तराखंड में, भागीरथी नदी पर।',   # 2 both
 'ऊँचाई, दो सौ साठ दशमलव पाँच मीटर… यानी स्टैच्यू ऑफ़ यूनिटी से, साढ़े अठहत्तर मीटर ज़्यादा!',   # 3 both
 'ऊपर से सिर्फ़ बीस मीटर चौड़ा… पर नीचे से, एक किलोमीटर से भी ज़्यादा!',   # 4 both
 'ये चट्टान और मिट्टी से बना डैम है… पत्थर भर कर बनी एक विशाल दीवार।',   # 5 long
 'इसे बनने में अट्ठाईस साल लगे… उन्नीस सौ अठहत्तर से दो हज़ार छह तक।',   # 6 both
 'सबसे लंबा… हीराकुड डैम! ओडिशा में, महानदी पर।',   # 7 both
 'मेन डैम चार दशमलव आठ किलोमीटर… और साइड की मिट्टी की दीवारें जोड़ें तो, पच्चीस दशमलव आठ किलोमीटर!',   # 8 both
 'इसके पीछे बनी झील… पचपन किलोमीटर लंबी!',   # 9 both
 'आज़ादी के बाद, भारत के पहले बड़े मल्टीपर्पज़ प्रोजेक्ट्स में से एक… सिंचाई, बिजली और बाढ़ से बचाव।',   # 10 long
 'एग्ज़ाम क्वेश्चन! हीराकुड डैम किस शहर के पास है? कटक, संबलपुर, राउरकेला, या भुवनेश्वर?',   # 11 long
 'एग्ज़ाम क्वेश्चन! हीराकुड डैम किस शहर के पास है?',   # 12 short
 'कमेंट योर आन्सर!',   # 13 short
 'सही जवाब, संबलपुर! महानदी पर, संबलपुर शहर के पास।',   # 14 long
 'सब्सक्राइब, द स्मार्ट स्टडी इंडिया!',   # 15 long
 'फ़ॉलो, द स्मार्ट स्टडी इंडिया!',   # 16 short
]
SCREEN = [
 'Statue of Unity se bhi OONCHA… ye India ka DAM hai!',
 'Sabse OONCHA: TEHRI DAM · Uttarakhand · Bhagirathi',
 '260.5 m · Statue of Unity (182 m) se 78.5 m zyada',
 'Upar se 20 m · neeche se 1,128 m chauda',
 'Rock & earth-fill dam',
 '28 saal: 1978 → 2006',
 'Sabse LAMBA: HIRAKUD DAM · Odisha · Mahanadi',
 'Main dam 4.8 km · dykes ke saath 25.8 km',
 'Peeche 55 km lambi jheel',
 'Azaadi ke baad ke pehle bade multipurpose projects mein se ek',
 'Exam Q: Hirakud Dam kis shahar ke paas? A Cuttack B Sambalpur C Rourkela D Bhubaneswar',
 'Exam Q: Hirakud Dam kis shahar ke paas? A Cuttack B Sambalpur C Rourkela D Bhubaneswar',
 'Comment your answer!',
 'Sahi jawab: B) SAMBALPUR',
 'Subscribe — The Smart Study India',
 'Follow @thesmartstudyindia',
]
assert len(SCREEN) == len(PARLER)
LINES = list(zip(SCREEN, PARLER))
GAPS = {1: 0.4, 6: 0.4, 9: 0.3, 10: 0.3, 11: 5.6, 14: 0.4}
GAPS_SHORT = {1: 0.4, 6: 0.4, 9: 0.3, 12: 0.3, 13: 0.6}
CUTS = {"short": [1, 2, 3, 4, 6, 7, 8, 9, 12, 13, 16],
        "long": [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 14, 15]}
