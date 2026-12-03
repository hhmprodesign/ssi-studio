# Rivers Part 2: why Narmada and Tapi flow WEST while the Peninsular Plateau's big rivers flow east.
# Hook "India ki saari badi nadiyan poorab jaati hain… par ye do ULTI disha mein kyun?" + Parvati voice picked by
# Harsh 3 Dec 2026. Hook narrowed to the plateau's rivers (the Indus also flows west), with "Peninsular Plateau
# (Pathaar)" on screen (Harsh picked option 1). Short lines 1–12 approved 3 Dec 2026.
# Facts (NCERT Class 11 "India: Physical Environment", ch. Drainage System; Class 9 Contemporary India ch. Drainage):
#   Plateau tilts from west to east; Western Ghats = main water divide → most rivers flow east to the Bay of Bengal.
#   Narmada + Tapi flow through rift valleys (trough faults) — exceptions. During the Himalayan upheaval the
#     northern flank of the peninsular block subsided → trough faulting; the two rivers follow those cracks.
#   Narmada: rises on the western flank of the Amarkantak plateau (~1,057 m), flows between Vindhya (N) and
#     Satpura (S), marble rocks gorge + Dhuandhar falls near Jabalpur, 1,312 km, reaches the Arabian Sea south of
#     Bharuch; Sardar Sarovar project. Largest west-flowing river of the Peninsula.
#   Tapi: rises at Multai (Betul district, MP), 724 km, parallel to and south of the Narmada, mouth near Surat.
#   Both form estuaries, not deltas.
# Quiz: Tapi kahan se nikalti hai? → B Multai. Trap: A Amarkantak (shown in the video as Narmada's source).
PARLER = [
 'पेनिनसुलर भारत की सारी बड़ी नदियाँ… पूरब जाती हैं।',   # 1 both (Harsh: Peninsular instead of pathaar, 3 Dec 2026)
 'पर ये दो… उल्टी दिशा में क्यों?',   # 2 both
 'क्योंकि पठार पश्चिम में ऊँचा है… और पूरब की ओर झुका है।',   # 3 both
 'पश्चिमी घाट ही मुख्य जल-विभाजक है… इसलिए गोदावरी, कृष्णा, कावेरी, सब बंगाल की खाड़ी में गिरती हैं।',   # 4 long
 'पर नर्मदा और तापी ये ढलान नहीं मानतीं… ये बहती हैं रिफ़्ट वैली में!',   # 5 both
 'रिफ़्ट वैली यानी… ज़मीन में दरार पड़कर धँसी हुई लंबी घाटी।',   # 6 both
 'हिमालय बनने के समय पठार का उत्तरी हिस्सा धँसा… और नदियों को पश्चिम का रास्ता मिल गया।',   # 7 both
 'नर्मदा अमरकंटक से निकलकर… विंध्य और सतपुड़ा के बीच बहती है।',   # 8 both
 'जबलपुर के पास… संगमरमर की चट्टानें और धुआँधार जलप्रपात।',   # 9 both
 'तेरह सौ बारह किलोमीटर लंबी नर्मदा… प्रायद्वीप की सबसे लंबी पश्चिम-वाहिनी नदी है। इसी पर बना है सरदार सरोवर बांध।',   # 10 long
 'तापी, नर्मदा के समानांतर बहकर… सूरत के पास अरब सागर में मिलती है।',   # 11 both
 'और ये दोनों डेल्टा नहीं… एस्चुअरी बनाती हैं!',   # 12 both
 'यानी समुद्र से मिलने की जगह पर मिट्टी का त्रिकोण नहीं… बल्कि चौड़ा, खुला मुहाना।',   # 13 long
 'एग्ज़ाम क्वेश्चन! तापी नदी कहाँ से निकलती है? अमरकंटक, मुलताई, महाबलेश्वर, या नासिक?',   # 14 long
 'एग्ज़ाम क्वेश्चन! तापी नदी कहाँ से निकलती है?',   # 15 short
 'कमेंट योर आन्सर!',   # 16 short
 'सही जवाब, मुलताई! मध्य प्रदेश के बैतूल ज़िले में।',   # 17 long
 'सब्सक्राइब, द स्मार्ट स्टडी इंडिया!',   # 18 long
 'फ़ॉलो, द स्मार्ट स्टडी इंडिया!',   # 19 short
]
SCREEN = [
 'Peninsular India: Godavari · Krishna · Kaveri · Mahanadi → POORAB',
 'Narmada + Tapi → PASCHIM! ULTI disha kyun?',
 'Pathaar ka dhalaan → Bay of Bengal',
 'Western Ghats = mukhya jal-vibhajak',
 'RIFT VALLEY',
 'Rift Valley = darar + dhansi hui ghaati',
 'Himalaya bana → pathaar ka uttari hissa DHANSA',
 'Amarkantak · Vindhya ↑ · Satpura ↓',
 'Dhuandhar Falls · Bhedaghat, Jabalpur',
 'Narmada: 1,312 km · sabse lambi west-flowing · Sardar Sarovar',
 'Tapi: 724 km · Surat → Arabian Sea',
 'Delta NAHI → ESTUARY!',
 'Estuary = chauda, khula muhana',
 'Exam Q: Tapi kahan se nikalti hai? A Amarkantak B Multai C Mahabaleshwar D Nashik',
 'Exam Q: Tapi kahan se nikalti hai? A Amarkantak B Multai C Mahabaleshwar D Nashik',
 'Comment your answer!',
 'Sahi jawab: B) Multai (Betul, MP)',
 'Subscribe — The Smart Study India',
 'Follow @thesmartstudyindia',
]
assert len(SCREEN) == len(PARLER)
LINES = list(zip(SCREEN, PARLER))
GAPS = {1: 0.4, 2: 0.5, 7: 0.3, 12: 0.4, 14: 5.6, 17: 0.4}
GAPS_SHORT = {1: 0.4, 2: 0.5, 12: 0.3, 15: 0.3, 16: 0.6}
CUTS = {"short": [1, 2, 3, 5, 7, 8, 11, 12, 15, 16, 19],   # 6 + 9 cut for length (Harsh, 3 Dec 2026)
       
        "long": [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 17, 18]}
