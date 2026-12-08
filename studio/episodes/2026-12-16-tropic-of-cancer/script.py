# Tropic of Cancer through India. Hook picked by Harsh 9 Dec 2026 (option 7, "har saal" -> "baar-baar"), Parvati voice.
# Facts:
#   NCERT Class 9 Contemporary India ch.1: Tropic of Cancer (23°30'N) divides India into almost two equal parts.
#   8 states, west -> east: Gujarat, Rajasthan, Madhya Pradesh, Chhattisgarh, Jharkhand, West Bengal, Tripura, Mizoram;
#     between West Bengal and Tripura the line crosses Bangladesh.
#   Exact latitude now ~23°26' N (axial tilt 23.436°, timeanddate Dec 2025); usually rounded to 23½°.
#   Line drifts south ~15 m per year (obliquity falling, 0.468"/yr).
#   Around 21 June (June solstice) the noon sun is directly overhead on the line -> almost no shadow.
#   IST meridian 82°30'E crosses the line in Chhattisgarh (long version).
#   Left out: town names on the line (exam sites copy "Jasdan, Gujarat" which is at ~22.0°N - wrong).
#   Never said before the reveal: Mahi (quiz answer).
# Quiz: Kaunsi nadi Tropic of Cancer ko 2 baar kaat-ti hai? A Narmada B Mahi C Sabarmati D Tapi -> B
#   (Sabarmati crosses once; Narmada and Tapi stay south of it).
PARLER = [
 'आठ स्टेट्स, एक लाइन… एग्ज़ाम में बार-बार पूछा जाता है!',   # 1 both
 'ये है ट्रॉपिक ऑफ़ कैंसर, यानी कर्क रेखा… भूमध्य रेखा से लगभग साढ़े तेईस डिग्री उत्तर।',   # 2 both
 'ये भारत को, लगभग दो बराबर हिस्सों में बाँटती है।',   # 3 both
 'पश्चिम से शुरू करें… गुजरात, राजस्थान, मध्य प्रदेश, छत्तीसगढ़…',   # 4 both
 'फिर झारखंड, पश्चिम बंगाल… बांग्लादेश पार करके… त्रिपुरा, और मिज़ोरम!',   # 5 both
 'इक्कीस जून के आसपास, दोपहर में सूरज ठीक इस लाइन के ऊपर होता है… परछाई लगभग गायब!',   # 6 both
 'और ये लाइन, हर साल लगभग पंद्रह मीटर, दक्षिण की ओर खिसक रही है!',   # 7 both
 'भारत का स्टैंडर्ड टाइम मेरिडियन, साढ़े बयासी डिग्री पूर्व… छत्तीसगढ़ में, इसी लाइन को काटता है।',   # 8 long
 'और दक्षिण में, इसकी जुड़वाँ लाइन है… ट्रॉपिक ऑफ़ कैप्रिकॉर्न, यानी मकर रेखा।',   # 9 long
 'एग्ज़ाम क्वेश्चन! कौन सी नदी, कर्क रेखा को दो बार काटती है? नर्मदा, माही, साबरमती, या ताप्ती?',   # 10 long
 'एग्ज़ाम क्वेश्चन! कौन सी नदी, कर्क रेखा को दो बार काटती है?',   # 11 short
 'कमेंट योर आन्सर!',   # 12 short
 'सही जवाब, माही! मध्य प्रदेश से उत्तर की ओर राजस्थान जाती है, और गुजरात की ओर लौटते हुए, इस लाइन को दोबारा पार करती है।',   # 13 long
 'सब्सक्राइब, द स्मार्ट स्टडी इंडिया!',   # 14 long
 'फ़ॉलो, द स्मार्ट स्टडी इंडिया!',   # 15 short
]
SCREEN = [
 '8 STATES, 1 LINE… Exam mein baar-baar poochha jaata hai!',
 'TROPIC OF CANCER (Karka Rekha) · 23°26′ N (~23½°)',
 'India ko lagbhag 2 BARABAR hisson mein baant-ti hai (NCERT)',
 'Gujarat · Rajasthan · Madhya Pradesh · Chhattisgarh',
 'Jharkhand · West Bengal · (Bangladesh) · Tripura · Mizoram',
 '~21 June: dopahar ka suraj THEEK UPAR · parchhai lagbhag GAAYAB',
 'Har saal ~15 m DAKSHIN ki taraf khisak rahi hai',
 'IST meridian 82°30′ E × Tropic of Cancer → Chhattisgarh',
 'Dakshin mein: TROPIC OF CAPRICORN (Makar Rekha) · 23°26′ S',
 'Exam Q: Kaunsi nadi Tropic of Cancer ko 2 BAAR kaat-ti hai? A Narmada B Mahi C Sabarmati D Tapi',
 'Exam Q: Kaunsi nadi Tropic of Cancer ko 2 BAAR kaat-ti hai? A Narmada B Mahi C Sabarmati D Tapi',
 'Comment your answer!',
 'Sahi jawab: B) MAHI',
 'Subscribe — The Smart Study India',
 'Follow @thesmartstudyindia',
]
assert len(SCREEN) == len(PARLER)
LINES = list(zip(SCREEN, PARLER))
GAPS = {1: 0.4, 2: 0.3, 3: 0.3, 5: 0.3, 6: 0.3, 7: 0.3, 9: 0.3, 10: 5.6, 13: 0.4}
GAPS_SHORT = {1: 0.4, 2: 0.3, 3: 0.3, 5: 0.3, 6: 0.3, 7: 0.3, 11: 0.3, 12: 0.6}
CUTS = {"short": [1, 2, 3, 4, 5, 6, 7, 11, 12, 15],
        "long": [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 13, 14]}
