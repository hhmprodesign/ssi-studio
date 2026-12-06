# Cheetahs in India after Kuno. Hook picked by Harsh 6 Dec 2026 (option 1), Parvati voice.
# Facts:
#   Env Minister / AIR, 4 Dec 2026: KOMG 2 (Botswana) gave birth to 4 cubs at Kuno -> India's cheetahs = 66, 47 India-born.
#   PIB Backgrounder 26 Nov 2026: target 60-70 cheetahs by 2032 (Kuno-Gandhi Sagar landscape); officially extinct 1952,
#     last 3 wild cheetahs killed Dec 1947; Namibia 8 on 17 Sep 2022 (Kuno); South Africa 12, Feb 2023;
#     Botswana 9 (6F, 3M) on 28 Feb 2026; KOMG 3 (Botswana) 4 cubs on 20 Nov 2026 = first Botswana female to give birth
#     in India, 2nd recorded wild birth; sites: Kuno NP (Sheopur), Gandhi Sagar WLS (Apr 2025),
#     Veerangana Durgavati Tiger Reserve (Sagar district, Oct 2026).
#   PIB (12 Dec 2025 backgrounder): Project Cheetah launched 17 Sep 2022, MoEFCC, run by NTCA; world's first
#     inter-continental translocation of a large carnivore.
#   Never said before the reveal: "4 December" / "International Cheetah Day" (quiz answer).
#   Left out: death counts (sources disagree, not in PIB).
# Quiz: International Cheetah Day kab? A 17 Sep B 4 Dec C 29 Jul D 3 Mar -> B (trap: 17 Sep, shown in video).
PARLER = [
 'दो हज़ार बत्तीस का टारगेट… दो हज़ार छब्बीस में ही पूरा! इंडिया के चीते, छियासठ हो गए!',   # 1 both
 'उन्नीस सौ बावन में, चीता भारत से विलुप्त घोषित हुआ… आखिरी तीन जंगली चीते, उन्नीस सौ सैंतालीस में मारे गए थे।',   # 2 both
 'फिर, सत्रह सितंबर दो हज़ार बाईस को शुरू हुआ… प्रोजेक्ट चीता! दुनिया में पहली बार, किसी बड़े शिकारी जानवर को, एक महाद्वीप से दूसरे महाद्वीप लाया गया।',   # 3 both
 'नामीबिया से आठ चीते, मध्य प्रदेश के कूनो नेशनल पार्क पहुँचे।',   # 4 both
 'ये प्रोजेक्ट, एन टी सी ए, यानी नेशनल टाइगर कंज़र्वेशन अथॉरिटी चलाती है।',   # 5 long
 'उसके बाद, साउथ अफ्रीका से बारह… और इस साल, बोत्सवाना से नौ।',   # 6 both
 'और अब… छियासठ में से सैंतालीस चीते, भारत में ही पैदा हुए हैं!',   # 7 both
 'पिछले महीने, बोत्सवाना की एक मादा चीता ने, खुले जंगल में चार शावकों को जन्म दिया।',   # 8 both
 'अब चीतों के तीन घर हैं… कूनो, गांधी सागर, और वीरांगना दुर्गावती टाइगर रिज़र्व।',   # 9 both
 'टारगेट था, दो हज़ार बत्तीस तक साठ से सत्तर चीते… और गिनती, अभी ही छियासठ!',   # 10 long
 'एग्ज़ाम क्वेश्चन! इंटरनेशनल चीता डे कब मनाया जाता है? सत्रह सितंबर, चार दिसंबर, उनतीस जुलाई, या तीन मार्च?',   # 11 long
 'एग्ज़ाम क्वेश्चन! इंटरनेशनल चीता डे कब मनाया जाता है?',   # 12 short
 'कमेंट योर आन्सर!',   # 13 short
 'सही जवाब, चार दिसंबर! और इसी दिन, कूनो में चार नए शावक पैदा हुए।',   # 14 long
 'सब्सक्राइब, द स्मार्ट स्टडी इंडिया!',   # 15 long
 'फ़ॉलो, द स्मार्ट स्टडी इंडिया!',   # 16 short
 'उन्नीस सौ बावन में, चीता भारत से विलुप्त घोषित हुआ।',   # 17 short (short version of line 2)
]
SCREEN = [
 '2032 ka target… 2026 mein hi POORA! India ke cheetah 66!',
 '1952: India mein cheetah EXTINCT ghoshit · aakhri 3 jungli cheetah 1947 mein maare gaye',
 '17 Sep 2022: PROJECT CHEETAH · duniya ka pehla intercontinental large carnivore translocation',
 'Namibia se 8 cheetah → Kuno National Park, MP',
 'Project Cheetah: NTCA (MoEFCC) chalati hai',
 'Feb 2023: South Africa se 12 · Feb 2026: Botswana se 9',
 '66 mein se 47 INDIA mein paida (~70%)',
 '20 Nov 2026: Botswana cheetah ke 4 cubs · khule jungle mein',
 '3 ghar: Kuno NP · Gandhi Sagar WLS · Veerangana Durgavati TR',
 'Target: 2032 tak 60–70 · abhi 66',
 'Exam Q: International Cheetah Day kab? A 17 Sep B 4 Dec C 29 Jul D 3 Mar',
 'Exam Q: International Cheetah Day kab? A 17 Sep B 4 Dec C 29 Jul D 3 Mar',
 'Comment your answer!',
 'Sahi jawab: B) 4 DECEMBER',
 'Subscribe — The Smart Study India',
 'Follow @thesmartstudyindia',
 '1952: India mein cheetah EXTINCT ghoshit',
]
assert len(SCREEN) == len(PARLER)
LINES = list(zip(SCREEN, PARLER))
GAPS = {1: 0.4, 2: 0.3, 3: 0.3, 7: 0.3, 9: 0.3, 10: 0.3, 11: 5.6, 14: 0.4}
GAPS_SHORT = {1: 0.4, 17: 0.3, 3: 0.3, 7: 0.3, 9: 0.3, 12: 0.3, 13: 0.6}
CUTS = {"short": [1, 17, 3, 4, 6, 7, 9, 12, 13, 16],
        "long": [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 14, 15]}
