# DRDO HEAUV underwater robot (High Endurance Autonomous Underwater Vehicle). v2 (31 Dec 2026): planned around one question, "why does India need it?"; hook, script and voice approved the same day.
# Reel ends on a question: which city is NSTL in? A Kochi · B Visakhapatnam · C Mumbai · D Chennai → B. Never answered in the Reel or its caption.
# Voice: parvati_excited (his pick: storyteller style, over the calm rudra of v1, which he found boring). "quiz" joins exam_s with the options of another take.
# "trials" is spelled ट्राइल्स: he picked it by ear (option 2, 31 Dec 2026).
# Facts (30 Dec 2026):
#   - PIB 25 Dec 2026 (PRID 2355199): three days of deep dive trials in the Arabian Sea, December 2026, by NSTL with NPOL, CAIR, Indian Navy, Cochin Shipyard; autonomous navigation, own autopilot; NPOL sonars detected targets and mapped the seabed; more trials planned at greater depths. No depth, distance or specifications given.
#   - Reported design figures (Naval News, Apr 2025): about 6 t, almost 10 m long, 1 m wide, 300 m depth, 15 days at 3 knots (5.6 km/h), 8 knots maximum. Always say "design"; never say the trials reached them.
#   - First surface run March 2024, Kochi; lake trials March 2025. Not in Navy service.
#   - Navigation: PIB does not name the sensors, so lines "move/sens" speak of "aisi machines" (inertial navigation + Doppler velocity log, NOAA Ocean Exploration). GPS works only at the surface.
#   - Purpose: MoD Annual Report 2024-25 (quoted by CNAWS) lists ISR, mine countermeasures, bathymetry/oceanography and anti-submarine warfare. Finding submarines is an intended role: never say it has found one. PIB says the sonar detected "targets", not what they were.
#   - Sound: about 1,500 m/s in sea water, 340 m/s in air. Radio waves (radar, GPS) are absorbed by sea water within a very short distance.
_L = [
 ('hook', 'इंडिया को छह टन का अंडरवॉटर रोबोट, क्यों चाहिए? वजह, समंदर के नीचे छुपी है!'),
 ('subm', 'ख़तरा नंबर एक, दुश्मन की सबमरीन! पानी के नीचे, उसे रडार भी नहीं देख पाता।'),
 ('mine', 'ख़तरा नंबर दो, समुद्री माइन्स! एक धमाका, और पूरा जहाज़ ख़तरे में।'),
 ('guard', 'इसलिए डीआरडीओ ने बनाया, एच ई ए यू वी, समंदर का पहरेदार!'),
 ('full', 'एच ई ए यू वी का फ़ुल फ़ॉर्म? हाई एंड्योरेंस, ऑटोनॉमस अंडरवॉटर व्हीकल। ऑटोनॉमस मतलब, जो ख़ुद चले!'),
 ('sonar', 'ये साउंड भेजता है। साउंड टकराकर लौटती है, और छुपी चीज़ का पता चल जाता है। यही है सोनार!'),
 ('fast', 'और साउंड पानी में, हवा से चार गुना तेज़ चलती है!'),
 ('spec', 'डिज़ाइन ऐसा, कि पंद्रह दिन तक, पानी के नीचे निगरानी करे!'),
 ('depth', 'और गहराई? तीन सौ मीटर तक जाने के लिए, डिज़ाइन किया गया है!'),
 ('gps', 'पर पानी के अंदर जीपीएस काम नहीं करता! सैटेलाइट का सिग्नल, वहां पहुंचता ही नहीं।'),
 ('move', 'इसलिए ऐसी मशीनें, अपनी हर मूवमेंट ख़ुद नापती हैं।'),
 ('sens', 'कितना मुड़े, कितना आगे बढ़े, सब सेंसर नोट करते हैं। फिर साउंड नीचे भेजकर, सीबेड से अपनी स्पीड नापते हैं।'),
 ('trial', 'दिसंबर दो हज़ार छब्बीस में, अरेबियन सी के ट्राइल्स में, इसके सोनार ने टारगेट पकड़ लिए!'),
 ('map', 'इतना ही नहीं! इसने समंदर के तल का मैप भी बना दिया!'),
 ('speed', 'इसकी नॉर्मल स्पीड? लगभग साढ़े पांच किलोमीटर प्रति घंटा, यानी तेज़ पैदल चाल जितनी!'),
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
_R = "hook subm mine guard sonar spec trial exam_s comment".split()
_LONG = "hook subm mine guard full sonar fast spec depth gps move sens trial map speed hist next quiz comment answer card back sub".split()
CUTS = {"short": [N[k] for k in _R], "long": [N[k] for k in _LONG]}
EXAM_CARD = [
 ('Full form', 'High Endurance Autonomous Underwater Vehicle'), ('Made by', 'NSTL (DRDO), with Cochin Shipyard'),
 ('NSTL is in', 'Visakhapatnam'), ('Sonar by', 'NPOL (DRDO), Kochi'),
 ('Deep dive trials', 'Arabian Sea, December 2026'), ('Built for', 'Surveillance, mines, submarines, sea-floor maps'),
 ('Design (reported)', '6 tonnes, 300 m, 15 days'), ('Underwater navigation', 'Motion sensors + sound, no GPS'),
]
GAPS = {N[k]: .30 for k in N}
GAPS.update({N["hook"]: .3, N["quiz"]: 4.6, N["answer"]: .6, N["card"]: 7.5, N["back"]: .4})
GAPS_SHORT = {N[k]: .06 for k in _R}      # every clip already ends with ~0.12 s of silence
GAPS_SHORT[N["hook"]] = .10
TAIL_SHORT = 1.5          # no end card: the Reel loops
