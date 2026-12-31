# DRDO HEAUV underwater robot (High Endurance Autonomous Underwater Vehicle). Hook + script approved 30 Dec 2026.
# Reel ends on a question: which city is NSTL in? A Kochi · B Visakhapatnam · C Mumbai · D Chennai → B. Never answered in the Reel or its caption.
# Voice: rudra, clearest of 4 takes per line (speech recognition). "quiz" joins the exam_s question with the options of another take.
# "trials" is spelled ट्राइल्स: he picked it by ear (option 2, 31 Dec 2026).
# Facts (30 Dec 2026):
#   - PIB 25 Dec 2026 (PRID 2355199): three days of deep dive trials in the Arabian Sea, December 2026, by NSTL with NPOL, CAIR, Indian Navy, Cochin Shipyard; autonomous navigation, own autopilot; NPOL sonars detected targets and mapped the seabed; more trials planned at greater depths. No depth, distance or specifications given.
#   - Reported design figures (Naval News, Apr 2025): about 6 t, almost 10 m long, 1 m wide, 300 m depth, 15 days at 3 knots (5.6 km/h), 8 knots maximum. Always say "design"; never say the trials reached them.
#   - First surface run March 2024, Kochi; lake trials March 2025. Not in Navy service.
#   - Navigation: PIB does not name the sensors, so lines "move/sens" speak of "aisi machines" (inertial navigation + Doppler velocity log, NOAA Ocean Exploration). GPS works only at the surface.
_L = [
 ('hook', 'समंदर के अंदर… ना जीपीएस, ना ड्राइवर! फिर ये छह टन का रोबोट, रास्ता कैसे ढूंढता है?'),
 ('meet', 'ये है डीआरडीओ का एच ई ए यू वी, लगभग दस मीटर लंबा अंडरवॉटर रोबोट!'),
 ('full', 'एच ई ए यू वी का फ़ुल फ़ॉर्म? हाई एंड्योरेंस, ऑटोनॉमस अंडरवॉटर व्हीकल। ऑटोनॉमस मतलब, जो ख़ुद चले!'),
 ('gps', 'पानी के अंदर जीपीएस काम नहीं करता, क्योंकि सैटेलाइट का सिग्नल वहां पहुंचता ही नहीं।'),
 ('move', 'इसलिए ऐसी मशीनें, अपनी हर मूवमेंट ख़ुद नापती हैं।'),
 ('sens', 'कितना मुड़े, कितना आगे बढ़े, सब सेंसर नोट करते हैं। फिर साउंड नीचे भेजकर, सीबेड से अपनी स्पीड नापते हैं।'),
 ('sonar', 'और साउंड से, समंदर को देखती हैं। इसी को कहते हैं, सोनार!'),
 ('echo', 'साउंड जाती है, टकराकर लौटती है, और कंप्यूटर को पता चल जाता है, कि सामने क्या है।'),
 ('trial', 'दिसंबर दो हज़ार छब्बीस में, अरेबियन सी में, इसके डीप डाइव ट्राइल्स सफल रहे।'),
 ('map', 'ट्राइल्स में इसके इंडियन सोनार ने टारगेट पकड़े, और समंदर के तल का मैप भी बनाया!'),
 ('spec', 'डिज़ाइन ऐसा, कि पंद्रह दिन तक काम करे, और तीन सौ मीटर गहराई तक जाए!'),
 ('speed', 'इसकी नॉर्मल स्पीड? लगभग साढ़े पांच किलोमीटर प्रति घंटा, यानी तेज़ पैदल चाल जितनी!'),
 ('role', 'इसका काम? सबमरीन ढूंढना, समुद्री माइन्स का पता लगाना, और निगरानी करना।'),
 ('hist', 'सफ़र शुरू हुआ मार्च दो हज़ार चौबीस में, कोच्चि से। फिर मार्च दो हज़ार पच्चीस में, लेक ट्राइल्स।'),
 ('next', 'अभी ये नेवी में शामिल नहीं हुआ है। आगे, और गहरे ट्राइल्स होंगे।'),
 ('exam_s', 'एग्ज़ाम क्वेश्चन! इसे बनाने वाली डीआरडीओ लैब, एन एस टी एल, किस शहर में है?'),
 ('comment', 'कमेंट यौर आन्सर!'),
 ('quiz', 'एग्ज़ाम क्वेश्चन! इसे बनाने वाली डीआरडीओ लैब, एन एस टी एल, किस शहर में है? कोच्चि, विशाखापट्टनम, मुंबई, या चेन्नई?'),
 ('answer', 'सही जवाब है, विशाखापट्टनम!'),
 ('card', 'टेक अ स्क्रीनशॉट, फ़ॉर एग्ज़ाम पॉइंटर्स!'),
 ('back', 'तो बताओ… अगला वीडियो किस मशीन पर चाहिए?'),
 ('sub', 'सब्सक्राइब, द स्मार्ट स्टडी इंडिया!'),
]
N = {k: i for i, (k, _) in enumerate(_L, 1)}          # line name → number
PARLER = [t for _, t in _L]
LINES = [(k, t) for k, t in _L]
_R = "hook meet gps move sonar trial spec exam_s comment".split()
_LONG = "hook meet full gps move sens sonar echo trial map spec speed role hist next quiz comment answer card back sub".split()
CUTS = {"short": [N[k] for k in _R], "long": [N[k] for k in _LONG]}
EXAM_CARD = [
 ('Full form', 'High Endurance Autonomous Underwater Vehicle'), ('Made by', 'NSTL (DRDO), with Cochin Shipyard'),
 ('NSTL is in', 'Visakhapatnam'), ('Sonar by', 'NPOL (DRDO), Kochi'),
 ('Deep dive trials', 'Arabian Sea, December 2026'), ('First surface run', 'Kochi, March 2024'),
 ('Design (reported)', '6 tonnes, 300 m, 15 days'), ('Underwater navigation', 'Motion sensors + sound, no GPS'),
]
GAPS = {N[k]: .38 for k in N}
GAPS.update({N["hook"]: .3, N["quiz"]: 4.6, N["answer"]: .6, N["card"]: 7.5, N["back"]: .4})
GAPS_SHORT = {N[k]: .12 for k in _R}      # every clip already ends with ~0.25 s of silence
GAPS_SHORT[N["hook"]] = .2
TAIL_SHORT = 1.5          # no end card: the Reel loops
