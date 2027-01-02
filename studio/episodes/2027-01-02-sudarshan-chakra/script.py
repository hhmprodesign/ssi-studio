# Mission Sudarshan Chakra. Script, hook 2 and voice approved 1 Jan 2027.
# Reel ends on a question: when was it announced? A 7 May 2025 · B 15 August 2025 · C 23 August 2025 · D 23 July 2026 → B. Never answered in the Reel or its caption.
# Voice: parvati_excited, seeds picked per line. "quiz" joins exam_s with the options of another take.
# Facts (checked 1 Jan 2027):
#   - PIB 8 May 2025 (MoD): on the night of 7–8 May 2025 drones and missiles were aimed at 15 military targets in northern and western India; neutralised by the Integrated Counter UAS Grid and air defence systems.
#   - PIB 15 Aug 2025 (PRID 2156749, speech): mission announced; name from the Sudarshan Chakra of the Mahabharata; stop attacks + precise counter action; hospitals, railways, centres of faith; by 2035; research, development, manufacturing in India.
#   - PIB 24 Aug 2025 (MoD): DRDO's IADWS tested 23 Aug 2025 off Odisha; QRSAM + VSHORADS missiles + high-power laser under one command centre; 2 fast fixed-wing UAVs and 1 multi-copter destroyed simultaneously. It does NOT say which weapon hit which target: never show a match.
#   - PIB 12 Jun 2026 (PRID 2272327): "multi-level missile defence system", three-layered protection. No official list of the layers: never name them.
#   - PIB 23 Jul 2026 (PRID 2288526): first flight-test of the Kusha long-range missile, successful. Its place in this mission is only reported, so the line says "bana sakte hain".
#   - Kept out: ranges; the December 2026 clearance (unnamed officials only); any approval or budget.
# The glowing dome is an illustration: the real thing is radars, missiles and lasers. Say so on screen.
_L = [
 ('hook', 'नाम श्री कृष्ण के चक्र पर… काम, मिसाइल को हवा में रोकना! क्या है ये मिशन?'),
 ('night', 'मई दो हज़ार पच्चीस, एक ही रात! इंडिया के पंद्रह सैनिक ठिकानों पर, ड्रोन्स और मिसाइल से हमले की कोशिश!'),
 ('stop', 'इंडिया के एयर डिफ़ेंस ने उन्हें रोक दिया। पर अगला कवच, हॉस्पिटल और रेलवे को भी बचाएगा!'),
 ('name', 'नाम है, मिशन सुदर्शन चक्र! श्री कृष्ण के चक्र की तरह सटीक निशाना, और दुश्मन को जवाब!'),
 ('radar', 'पहले, रडार ख़तरे को दूर से पकड़ेगा।'),
 ('cmd', 'फिर, कमांड सेंटर तय करेगा, कौन सा हथियार चलेगा?'),
 ('gone', 'और ख़तरा, हवा में ही ख़त्म!'),
 ('proof', 'डीआरडीओ इसकी झलक दिखा चुका है! दो तरह की मिसाइल, एक लेज़र, और तीन टारगेट, एक साथ ढेर!'),
 ('goal', 'टारगेट है, दो हज़ार पैंतीस! हॉस्पिटल, रेलवे, और ज़रूरी जगहों पर, सुरक्षा कवच।'),
 ('fort', 'पंद्रह अगस्त, दो हज़ार पच्चीस। लाल क़िले से, प्रधानमंत्री ने इस मिशन का ऐलान किया।'),
 ('krishna', 'नाम महाभारत से आया! श्री कृष्ण का सुदर्शन चक्र, जो निशाना लगाकर, वापस लौट आता था।'),
 ('two', 'इसलिए इस मिशन के दो काम हैं। हमला रोकना, और सटीक जवाब देना!'),
 ('how', 'पर मिसाइल को, हवा में रोकते कैसे हैं?'),
 ('stepa', 'स्टेप वन! रडार आसमान पर नज़र रखता है, और ख़तरे को पकड़ता है।'),
 ('stepb', 'स्टेप टू! सारी जानकारी, कमांड सेंटर पहुंचती है।'),
 ('stepc', 'स्टेप थ्री! सही हथियार चुना जाता है, और ख़तरा हवा में ही ख़त्म!'),
 ('why', 'पर एक ही हथियार काफ़ी क्यों नहीं? क्योंकि छोटा ड्रोन, और तेज़ मिसाइल, दोनों अलग ख़तरे हैं।'),
 ('layer', 'इसलिए रक्षा मंत्री ने बताया, सुरक्षा तीन लेयर की होगी! एक से बचा, तो अगली लेयर तैयार!'),
 ('can', 'क्या इंडिया ये बना सकता है? ऐलान के सिर्फ़ आठ दिन बाद, डीआरडीओ ने, ओडिशा के तट पर एक टेस्ट किया।'),
 ('weap', 'क्यू आर सैम मिसाइल, वी शोरैड्स मिसाइल, और एक हाई पावर लेज़र! तीनों, एक ही कमांड सेंटर से जुड़े।'),
 ('hit', 'सामने थे दो तेज़ ड्रोन, और एक मल्टी कॉप्टर। तीनों, एक साथ ख़त्म!'),
 ('kusha', 'फिर जुलाई दो हज़ार छब्बीस! लंबी दूरी की मिसाइल, कुशा का, पहला सफल टेस्ट।'),
 ('strong', 'ऐसे ही हथियार, इस कवच को मज़बूत बना सकते हैं।'),
 ('make', 'रिसर्च, डेवलपमेंट, और मैन्युफ़ैक्चरिंग। सब इंडिया में करने का लक्ष्य है!'),
 ('still', 'पर याद रखिए, ये कवच अभी बन रहा है। टारगेट है, दो हज़ार पैंतीस!'),
 ('card', 'टेक अ स्क्रीनशॉट, फ़ॉर एग्ज़ाम पॉइंटर्स!'),
 ('exam_s', 'यूपीएससी दो हज़ार छब्बीस में भी, इस पर सवाल आया! अब आप बताओ, इसका ऐलान कब हुआ?'),
 ('comment', 'कमेंट यौर आन्सर!'),
 ('quiz', 'यूपीएससी दो हज़ार छब्बीस में भी, इस पर सवाल आया! अब आप बताओ, इसका ऐलान कब हुआ? सात मई, पंद्रह अगस्त, तेईस अगस्त, या तेईस जुलाई?'),
 ('answer', 'सही जवाब है, पंद्रह अगस्त दो हज़ार पच्चीस!'),
 ('sub', 'सब्सक्राइब, द स्मार्ट स्टडी इंडिया!'),
]
N = {k: i for i, (k, _) in enumerate(_L, 1)}          # line name → number
PARLER = [t for _, t in _L]
LINES = [(k, t) for k, t in _L]
_R = "hook night stop name radar cmd gone proof goal exam_s comment".split()
_LONG = "hook night stop name fort krishna two how stepa stepb stepc why layer can weap hit kusha strong make still card quiz comment answer sub".split()
CUTS = {"short": [N[k] for k in _R], "long": [N[k] for k in _LONG]}
EXAM_CARD = [
 ('Announced', '15 August 2025, Red Fort'), ('Target year', '2035'),
 ('Aim', 'Stop attacks + precise counter action'), ('To protect', 'Hospitals, railways, key places'),
 ('Protection', 'Three layers'), ('IADWS first test', '23 August 2025, off Odisha'),
 ('IADWS has', 'QRSAM + VSHORADS + laser'), ('Kusha first test', '23 July 2026'),
]
GAPS = {N[k]: .30 for k in N}
GAPS.update({N["hook"]: .3, N["card"]: 7.5, N["quiz"]: 4.6, N["answer"]: .8})
GAPS_SHORT = {N[k]: .06 for k in _R}      # every clip already ends with ~0.12 s of silence
GAPS_SHORT[N["hook"]] = .12
TAIL_SHORT = 1.5          # no end card: the Reel loops
