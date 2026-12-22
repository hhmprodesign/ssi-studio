# G20 explained (rework of 2026-12-23-g20) — Harsh, 22 Dec 2026: first cut was "very basic"; add what the G20 is, why it
# was created and what happens there. Script approved 22 Dec 2026 (~60 s Short, ~3.5 min YouTube). Voice: parvati_excited.
# Sources: MEA G20 2026 brief (what / why 1999 / 2008 leaders / tracks / troika / no secretariat / 85 % GDP, >75 % trade,
#   ~2/3 population / 15 % minimum tax 2021 / 2023 theme + Global Biofuel Alliance); BDI (not binding under international law);
#   PIB 15 Dec 2026 (DEEP, FAIR, FAST — proposals); Doral Declaration (hosts 2027-30; Brazil did not endorse).
# Quiz: first G20 Leaders' Summit → B Washington DC (2008). "Washington" is never said or shown before the answer.
_L = [
 ("hook", 'नाम जी ट्वेंटी… पर मेंबर्स इक्कीस! कैसे?'),
 ("what_s", 'जी ट्वेंटी, बड़ी इकॉनमीज़ का ग्रुप है… दुनिया की लगभग पचासी प्रतिशत जीडीपी इन्हीं के पास है!'),
 ("why_s", 'ये बना उन्नीस सौ निन्यानवे में… एशियन फ़ाइनेंशियल क्राइसिस के बाद।'),
 ("crisis_s", 'फिर आई दो हज़ार आठ की मंदी… और अब लीडर्स खुद मिलने लगे!'),
 ("does_s", 'यहां टैक्स, ट्रेड, क्लाइमेट और एनर्जी पर… देश मिलकर रास्ता निकालते हैं।'),
 ("members_s", 'मेंबर्स? उन्नीस देश, यूरोपियन यूनियन… और अफ़्रीकन यूनियन!'),
 ("meaning", 'जी ट्वेंटी का मतलब है, ग्रुप ऑफ़ ट्वेंटी… इंटरनेशनल इकोनॉमिक कोऑपरेशन का सबसे बड़ा मंच।'),
 ("count19", 'पहले गिनती देखो… इसमें देश हैं सिर्फ़ उन्नीस!'),
 ("eu", 'बीसवां मेंबर कोई देश नहीं… यूरोपियन यूनियन है!'),
 ("au", 'और इक्कीसवां? अफ़्रीकन यूनियन!'),
 ("delhi", 'और ये एंट्री हुई… भारत में! नई दिल्ली समिट, दो हज़ार तेईस।'),
 ("trade", 'दुनिया का पचहत्तर प्रतिशत से ज़्यादा ट्रेड, और लगभग दो तिहाई आबादी… इन्हीं मेंबर्स की है।'),
 ("why", 'पर जी ट्वेंटी बना क्यों? उन्नीस सौ निन्यानवे में, कई देशों के इकोनॉमिक क्राइसिस के बाद।'),
 ("ministers", 'शुरुआत में यहां सिर्फ़ फ़ाइनेंस मिनिस्टर्स मिलते थे… लीडर्स की समिट बाद में शुरू हुई।'),
 ("crisis", 'दो हज़ार आठ में मंदी आई, बैंक डूबने लगे… तब इसे लीडर्स के लेवल पर लाया गया।'),
 ("tracks", 'अब सवाल, यहां होता क्या है? काम दो ट्रैक में चलता है: फ़ाइनेंस ट्रैक, और शेरपा ट्रैक।'),
 ("finance", 'फ़ाइनेंस ट्रैक में फ़ाइनेंस मिनिस्टर्स, और सेंट्रल बैंक गवर्नर्स।'),
 ("sherpa", 'शेरपा ट्रैक में लीडर्स के खास प्रतिनिधि, यानी शेरपा।'),
 ("year", 'साल भर मीटिंग्स होती हैं… और आखिर में समिट, और डिक्लेरेशन।'),
 ("binding", 'पर ध्यान रहे… इसके फ़ैसले कानूनी तौर पर बाइंडिंग नहीं होते।'),
 ("secretariat", 'और हैरानी की बात… इसका कोई परमानेंट सेक्रेटेरिएट ही नहीं है!'),
 ("troika", 'तो काम कैसे चलता है? ट्रोइका से! यानी पिछला, मौजूदा और अगला होस्ट… तीनों साथ।'),
 ("tax", 'इससे मिला क्या? दो हज़ार इक्कीस में, बड़ी मल्टीनेशनल कंपनियों पर, कम से कम पंद्रह प्रतिशत टैक्स को सपोर्ट।'),
 ("india23", 'दो हज़ार तेईस में भारत की थीम थी, वसुधैव कुटुंबकम… और लॉन्च हुआ ग्लोबल बायोफ़्यूल अलायंस!'),
 ("miami", 'दिसंबर दो हज़ार छब्बीस… मायामी में हुई इक्कीसवीं समिट!'),
 ("sa", 'पर इस बार… एक मेंबर को बुलाया ही नहीं गया! साउथ अफ़्रीका!'),
 ("sa_still", 'पर वो आज भी जी ट्वेंटी का मेंबर है।'),
 ("doral", 'मायामी समिट में जारी हुआ डोराल डिक्लेरेशन… पर ब्राज़ील ने इसे सपोर्ट नहीं किया।'),
 ("props", 'भारत ने यहां तीन बड़े प्रपोज़ल रखे।'),
 ("deep", 'पहला, डीप: देश अपने रिफ़ॉर्म्स के अनुभव, एक दूसरे से शेयर करेंगे।'),
 ("fair", 'दूसरा, फ़ेयर: इंटरनेशनल क्रेडिट रेटिंग ज़्यादा ट्रांसपेरेंट हो।'),
 ("fast", 'तीसरा, फ़ास्ट: विदेश से पैसे भेजना तेज़, सस्ता और सुरक्षित हो।'),
 ("only", 'याद रखना… ये अभी प्रपोज़ल हैं, लागू नहीं हुए।'),
 ("deal", 'भारत और अमेरिका की ट्रेड डील पर बातचीत लगभग पूरी हुई… पर साइन होना अभी बाकी है।'),
 ("hosts", 'अगले होस्ट कौन? यूनाइटेड किंगडम, फिर साउथ कोरिया, मेक्सिको, और सऊदी अरब!'),
 ("quiz", 'एग्ज़ाम क्वेश्चन! जी ट्वेंटी की पहली लीडर्स समिट कहां हुई थी? बर्लिन, वॉशिंगटन डीसी, लंदन, या पिट्सबर्ग?'),
 ("quiz_s", 'एग्ज़ाम क्वेश्चन! जी ट्वेंटी की पहली लीडर्स समिट कहां हुई थी?'),
 ("comment", 'कमेंट योर आन्सर!'),
 ("answer", 'सही जवाब, वॉशिंगटन डीसी, दो हज़ार आठ!'),
 ("card", 'टेक अ स्क्रीनशॉट, फ़ॉर एग्ज़ाम पॉइंटर्स!'),
 ("sub", 'सब्सक्राइब, द स्मार्ट स्टडी इंडिया!'),
 ("follow", 'फ़ॉलो, द स्मार्ट स्टडी इंडिया!'),
]
N = {k: i for i, (k, _) in enumerate(_L, 1)}          # line name → number
PARLER = [t for _, t in _L]
LINES = [(k, t) for k, t in _L]
EXAM_CARD = [
 ('G20 Summit 2025 host', 'South Africa'), ('G20 Summit 2026 host', 'United States'),
 ('2026 summit venue', 'Doral, Miami (Florida)'), ('2026 summit dates', '14–15 December 2026'),
 ("South Africa's status", 'Founding G20 member'), ('Next summit host (2027)', 'United Kingdom'),
]
BASICS_CARD = [
 ('Formed', '1999 (finance ministers)'), ("Leaders' summits since", '2008'),
 ('Members', '19 countries + EU + AU = 21'), ('Two tracks', 'Finance Track · Sherpa Track'),
 ('Troika', 'Previous + current + next host'), ('Permanent secretariat', 'None'),
]
_G = dict(hook=.5, count19=.3, eu=.3, au=.4, delhi=.4, meaning=.35, trade=.4, crisis=.45, year=.35, binding=.4, tax=.4, india23=.45,
          miami=.4, sa=.3, sa_still=.5, only=.4, hosts=.4, quiz=5.6, answer=.4, card=10.5)
GAPS = {N[k]: v for k, v in _G.items()}
GAPS_SHORT = {N[k]: v for k, v in dict(hook=.35, what_s=.25, why_s=.25, crisis_s=.25, does_s=.3, members_s=.25, delhi=.3, miami=.3, sa=.35,
                                       quiz_s=.3, comment=.5, card=3.3).items()}
CUTS = {"short": [N[k] for k in "hook what_s why_s crisis_s does_s members_s delhi miami sa quiz_s comment card follow".split()],
        "long": [N[k] for k in ("hook meaning count19 eu au delhi what_s trade why ministers crisis tracks finance sherpa year binding "
                                "secretariat troika tax india23 miami sa sa_still doral props deep fair fast only deal hosts quiz answer card sub").split()]}
