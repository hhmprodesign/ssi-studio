# Bullet train under Thane Creek — India's first undersea rail tunnel. Hook A + Reel script approved 28 Dec 2026.
# Hook: "Bullet train samundar ke NEECHE se kyun jaayegi? Bridge kyun nahi banaya? Ek badi wajah… ye PAKSHI hai!"
# Reel ≈ 31 s, ends on an exam question: first underwater metro, under which river? Options on screen: Yamuna / Hooghly / Sabarmati / Godavari
# → B Hooghly (Kolkata Metro). Never answered in the Reel; the YouTube video answers it. YouTube ≈ 3.5 min. Voice: parvati_excited (1.1x baked in after the run).
# Facts (checked 28 Dec 2026):
#   - NHSRCL "Project Highlights": corridor passes through Thane Creek, a protected sanctuary for flamingo and mangroves, so the track
#     goes through an undersea tunnel. Say it as NHSRCL's reason. NOT "7 km under the sanctuary" (sanctuary = western bank).
#   - PIB 12 Jun 2026: 508 km, 12 stations, 320 kmph operating, ~1 h 58 min; tunnel 21 km (5 NATM + 16 TBM), ~7 km under the creek,
#     one 13.1 m tube with both tracks, cutter head 13.6 m (about a 4-floor building).
#   - TBM 2: ~3,200 t, 96 m long, Mixshield with bentonite slurry; started 18 Jul 2026 from Sawli shaft (39 m deep); TBM 1 5 Jul 2026.
#   - RTI: only ~1.8 km is under the sea bed itself, the rest under mangroves → say "creek ke neeche" for the 7 km.
#   - Mangroves are still lost along the whole line (Bombay HC, 9 Dec 2022: 21,997 may be cut; condition ~1.1 lakh saplings) → never say "no harm to nature".
#   - Thane Creek: Ramsar site since 2022. Kolkata Metro under the Hooghly (2024) = underwater (river); this = first undersea rail tunnel.
#   - First section Surat–Bilimora targeted Aug 2027; full line targeted end of 2029.
#   - Flamingos mostly from Kutch + Sambhar (weather.com/Guardian, thecheckup.in). Deepest point ~114 m below Parsik Hill (not under water). Lining joints: double EPDM gaskets.
#   - 7 km at 320 kmph = 79 s (our calculation); in the tunnel 320 max for a single train, 250 when two trains pass (Railway Minister, Jan 2025) → say 'agar'.
# Quiz (long): why are flamingos pink? → their food (carotenoids in algae / shrimp). Not hinted before.
_L = [
 # shared / Reel
 ("hook", 'बुलेट ट्रेन समुंदर के नीचे से क्यों जाएगी? ब्रिज क्यों नहीं बनाया? एक बड़ी वजह… ये पक्षी है!'),
 ("creek", 'मुंबई की ठाणे क्रीक। यहां हर साल हज़ारों फ़्लेमिंगो आते हैं।'),
 ("seven", 'ये फ़्लेमिंगो सैंक्चुअरी है। इसलिए सात किलोमीटर की टनल, क्रीक के नीचे से!'),
 ("machine", 'खोदने वाली मशीन? बत्तीस सौ टन! और मुंह, चार फ़्लोर की बिल्डिंग जितना!'),
 ("mud", 'ऊपर से पानी अंदर क्यों नहीं आता? मशीन के आगे कीचड़ का प्रेशर, उसे रोक देता है!'),
 ("speed", 'एक ही टनल… दो ट्रैक… और स्पीड, तीन सौ बीस!'),
 ("ask_s", 'एग्ज़ाम क्वेश्चन! इंडिया की पहली अंडरवॉटर मेट्रो, किस नदी के नीचे चलती है? कमेंट योर आन्सर!'),
 # YouTube: opening
 ("tease", 'पर समुंदर के नीचे टनल खोदते कैसे हैं? और पानी अंदर क्यों नहीं आता? चलो… नीचे जाकर देखते हैं।'),
 # 1 route
 ("route", 'ये है इंडिया की पहली बुलेट ट्रेन लाइन। मुंबई से अहमदाबाद, पांच सौ आठ किलोमीटर, और बारह स्टेशन।'),
 ("time", 'स्पीड तीन सौ बीस किलोमीटर पर आवर। यानी पूरा सफ़र, लगभग दो घंटे में!'),
 ("above", 'लगभग नब्बे परसेंट लाइन, ज़मीन के ऊपर पिलर्स पर है। पर मुंबई के पास… ट्रेन नीचे चली जाती है!'),
 # 2 why
 ("because", 'क्योंकि रास्ते में आती है, ठाणे क्रीक।'),
 ("ramsar", 'ये फ़्लेमिंगो सैंक्चुअरी है, और दो हज़ार बाईस से एक रामसर साइट भी।'),
 ("kutch", 'यहां के ज़्यादातर फ़्लेमिंगो, गुजरात के कच्छ और राजस्थान के सांभर से उड़कर आते हैं!'),
 ("official", 'इसलिए बुलेट ट्रेन कंपनी ने कहा, पक्षियों और मैंग्रोव्स को डिस्टर्ब ना करने के लिए, ट्रैक टनल से जाएगा।'),
 ("total", 'टनल टोटल इक्कीस किलोमीटर की है, और उसमें से सात किलोमीटर, क्रीक के नीचे!'),
 ("eighty", 'और अगर ट्रेन यहां तीन सौ बीस पर चली, तो ये सात किलोमीटर… सिर्फ़ अस्सी सेकंड में पार!'),
 ("deep", 'पर सबसे गहरा पॉइंट, पानी के नीचे नहीं है। वो एक पहाड़ के नीचे है… एक सौ चौदह मीटर!'),
 # 3 machine
 ("shaft", 'अब मशीन देखो। पहले उनतालीस मीटर गहरा गड्ढा खोदा, और मशीन को पार्ट्स में नीचे उतारा।'),
 ("tbm", 'नाम है टनल बोरिंग मशीन। वज़न बत्तीस सौ टन, और लंबाई छियानवे मीटर!'),
 ("cutter", 'आगे का गोल कटर घूमता है, और ज़मीन को काटता जाता है। ये चार फ़्लोर की बिल्डिंग जितना ऊंचा है!'),
 ("slurry", 'और पानी? मशीन आगे एक खास कीचड़ भरती है, प्रेशर के साथ। वही कीचड़, पानी को बाहर रोकता है!'),
 ("wall", 'और पीछे पीछे, मशीन खुद कॉन्क्रीट की गोल दीवार भी लगाती जाती है!'),
 ("seal", 'दीवार के हर जोड़ में रबर की डबल सील लगती है, ताकि पानी अंदर ना आए।'),
 ("tube", 'ज़्यादातर मेट्रो में दो अलग टनल होती हैं। पर यहां एक ही बड़ी टनल में, दोनों ट्रैक!'),
 ("natm", 'और पांच किलोमीटर का हिस्सा, इस मशीन से नहीं बना। वो बना है, न्यू ऑस्ट्रियन टनलिंग मेथड से। नाम याद रखना!'),
 # 4 trap
 ("trap", 'अब एग्ज़ाम का ट्रैप! कोलकाता मेट्रो भी तो पानी के नीचे चलती है?'),
 ("hooghly", 'हां! पर वो हुगली नदी के नीचे है, यानी अंडरवॉटर। और ये इंडिया की पहली अंडरसी रेल टनल है!'),
 # 5 status
 ("status", 'काम कहां तक पहुंचा? पांच किलोमीटर का हिस्सा खुद चुका है, और दो मशीनें अभी खोद रही हैं।'),
 ("open", 'सबसे पहले सूरत से बिलिमोरा वाला हिस्सा खुलेगा। टारगेट है, अगस्त दो हज़ार सत्ताईस।'),
 ("cost", 'पर एक सच ये भी है। इस प्रोजेक्ट के लिए, बॉम्बे हाई कोर्ट ने लगभग बाईस हज़ार मैंग्रोव्स काटने की परमिशन दी है।'),
 ("plant", 'शर्त ये है, कि बदले में एक लाख दस हज़ार नए पौधे लगाने होंगे।'),
 # ending
 ("quiz", 'एग्ज़ाम क्वेश्चन! फ़्लेमिंगो का पिंक रंग किस वजह से होता है? धूप, पानी, खाना, या उम्र?'),
 ("comment", 'कमेंट योर आन्सर!'),
 ("answer", 'सही जवाब, खाना! जो एल्गी और श्रिम्प ये खाते हैं, उसी से इनका रंग पिंक होता है।'),
 ("card", 'टेक अ स्क्रीनशॉट, फ़ॉर एग्ज़ाम पॉइंटर्स!'),
 ("back", 'तो सोचो… ऊपर फ़्लेमिंगो, और नीचे बुलेट ट्रेन! आप इसमें बैठोगे?'),
 ("sub", 'सब्सक्राइब, द स्मार्ट स्टडी इंडिया!'),
]
N = {k: i for i, (k, _) in enumerate(_L, 1)}          # line name → number
PARLER = [t for _, t in _L]
LINES = [(k, t) for k, t in _L]
EXAM_CARD = [
 ('Mumbai–Ahmedabad HSR', '508 km, 12 stations'), ('Operating speed', '320 kmph'),
 ("India's first undersea rail tunnel", 'Thane Creek (~7 km of 21 km)'), ('Underwater metro', 'Kolkata, Hooghly river'),
 ('Thane Creek', 'Ramsar site since 2022'), ('First section (target)', 'Surat–Bilimora, Aug 2027'),
]
_SEC = "tease above deep natm hooghly open plant".split()          # longer breath at the end of a part
GAPS = {N[k]: (.7 if k in _SEC else .38) for k in N}
GAPS.update({N["quiz"]: 5.6, N["answer"]: .5, N["card"]: 7.5, N["back"]: .4})
GAPS_SHORT = {N[k]: v for k, v in dict(hook=.3, creek=.25, seven=.3, machine=.25, mud=.25, speed=.25).items()}
_S = "hook creek seven machine mud ask_s".split()          # "speed" left out to make room for the question (28 Dec)
CUTS = {"short": [N[k] for k in _S], "long": [N["hook"]] + [i for k, i in N.items() if k not in _S + ["speed"]]}
TAIL_SHORT = 1.5          # no end card: the Reel loops
