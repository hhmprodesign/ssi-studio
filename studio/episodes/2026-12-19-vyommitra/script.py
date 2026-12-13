# Vyommitra — ISRO's half-humanoid robot for Gaganyaan G1. Hook 1 "Insaan se PEHLE… ek ROBOT jaayega space mein!",
# voice Rudra (1.1×), approved 12 Dec 2026.
# Short v2 (13 Dec): v1 Reel kept people only ~3 s (the hook line), so the new Short opens on the legless robot
#   bending + an open question ("insaan se pehle robot kyun?") that line 6 answers.
# Facts: Vyoma (space) + Mitra (friend); half-humanoid: head, torso, arms, no legs, can bend forward and sideways;
#   speaks Hindi + English, recognises humans, answers questions, operates switch panels, monitors life support.
#   G1 = first uncrewed Gaganyaan flight: HLVM3 from Sriharikota, crew module re-entry, parachutes, splashdown in the
#   Bay of Bengal, Indian Navy recovery. Date: no firm date (was Dec 2026; reports say Feb 2027 or later).
# Accuracy: Indians HAVE been to space (Rakesh Sharma 1984, Shubhanshu Shukla 2025) — the claim is only about
#   India's OWN spacecraft. Left out: orbit numbers (408 vs 430 km), which lab built it.
# Never said before the reveal: Bay of Bengal (quiz). Quiz: G1 crew module splashdown? A Arabian Sea
#   B Bay of Bengal C Pacific Ocean D Chilika Lake -> B
PARLER = [
 'इंसान से पहले… एक रोबोट जाएगा स्पेस में!',   # 1 both
 'नाम है व्योममित्र… व्योम यानी स्पेस, मित्र यानी दोस्त!',   # 2 both
 'हाफ ह्यूमनॉइड… सिर, धड़ और हाथ हैं… पर पैर नहीं! फिर भी आगे और साइड में झुक सकती है।',   # 3 both
 'हिंदी और इंग्लिश बोलती है… इंसानों को पहचानती है, और सवालों के जवाब देती है।',   # 4 both
 'स्विच पैनल चलाती है… और लाइफ सपोर्ट सिस्टम पर नज़र रखती है।',   # 5 both
 'गगनयान की पहली बिना क्रू वाली उड़ान, जी वन में, यही जाएगी… ताकि एस्ट्रोनॉट्स के लिए सब कुछ पहले टेस्ट हो जाए।',   # 6 both
 'एच एल वी एम थ्री रॉकेट, श्रीहरिकोटा से लॉन्च… फिर क्रू मॉड्यूल पैराशूट से समुंदर में उतरेगा, और नेवी उसे निकालेगी।',   # 7 long
 'लॉन्च जल्द… पर तारीख अभी तय नहीं।',   # 8 both
 'एग्ज़ाम क्वेश्चन! जी वन का क्रू मॉड्यूल कहाँ स्प्लैशडाउन करेगा? अरब सागर, बंगाल की खाड़ी, प्रशांत महासागर, या चिल्का झील?',   # 9 long
 'एग्ज़ाम क्वेश्चन! जी वन का क्रू मॉड्यूल कहाँ स्प्लैशडाउन करेगा?',   # 10 short
 'कमेंट योर आन्सर!',   # 11 short
 'सही जवाब, बंगाल की खाड़ी!',   # 12 long
 'सब्सक्राइब, द स्मार्ट स्टडी इंडिया!',   # 13 long
 'फ़ॉलो, द स्मार्ट स्टडी इंडिया!',   # 14 short
 'इसरो पहले एक रोबोट को स्पेस भेज रहा है… और इसके पैर ही नहीं हैं!',   # 15 short v2 hook
 'नाम है व्योममित्र… पर इंसान से पहले रोबोट क्यों?',   # 16 short v2 open loop (answered in 6)
]
SCREEN = [
 'Insaan se PEHLE… ek ROBOT jaayega SPACE mein!',
 'VYOMMITRA · Vyom = space · Mitra = dost',
 'HALF-HUMANOID · sir + dhad + haath · pair NAHI',
 'Hindi + English bolti hai · insaano ko pehchaanti hai',
 'Switch panel · life-support par nazar',
 'Gaganyaan G1 · pehli bina-crew udaan',
 'HLVM3 · Sriharikota → parachute → samundar → Navy recovery',
 'Launch jald · date abhi tay nahi',
 'Exam Q: G1 crew module kahan splashdown karega? A Arabian Sea B Bay of Bengal C Pacific Ocean D Chilika Lake',
 'Exam Q: G1 crew module kahan splashdown karega? A Arabian Sea B Bay of Bengal C Pacific Ocean D Chilika Lake',
 'Comment your answer!',
 'Sahi jawab: B) BAY OF BENGAL',
 'Subscribe — The Smart Study India',
 'Follow @thesmartstudyindia',
 'ISRO pehle ROBOT bhej raha hai… aur iske PAIR hi nahi!',
 'VYOMMITRA · par insaan se pehle ROBOT kyun?',
]
assert len(SCREEN) == len(PARLER)
LINES = list(zip(SCREEN, PARLER))
GAPS = {1: 0.4, 2: 0.3, 3: 0.3, 4: 0.25, 5: 0.25, 6: 0.3, 7: 0.3, 8: 0.4, 9: 5.6, 12: 0.4}
GAPS_SHORT = {15: 0.3, 16: 0.3, 1: 0.4, 2: 0.3, 3: 0.3, 4: 0.25, 5: 0.25, 6: 0.3, 8: 0.4, 10: 0.3, 11: 0.6}
CUTS = {"short": [15, 16, 4, 5, 6, 8, 10, 11, 14],          # v2 re-cut (v1 was [1,2,3,4,5,6,8,10,11,14])
        "long": [1, 2, 3, 4, 5, 6, 7, 8, 9, 12, 13]}
