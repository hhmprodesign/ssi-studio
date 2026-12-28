# India's first AI police station (being built): Panjagutta, Hyderabad. Hook + script approved 28 Dec 2026; fact fixes the same day.
# Hook: "AI ne galti se AAPKO chor bol diya… toh kya police pakad legi?"
# Reel ≈ 32 s, ends on an exam question: e-FIR must be signed within how many days? On screen: 1 / 3 / 7 / 15 → 3 (BNSS s.173(1)(ii)).
# Never answered in the Reel; the YouTube video explains it. Voice: parvati_excited (1.1x baked in after the run).
# Facts (checked 28 Dec 2026):
#   - Panjagutta PS "being developed" as India's first AI-powered station (officials' claim); pilot planned for the first week of Dec 2026;
#     NO report of an inauguration found by 28 Dec → always "ban raha hai", never "khul gaya". RE-CHECK before the final render.
#   - At the station: Setu kiosk (nearly 10 languages, AI translates to the local language), FIR, case diary, investigation report, chargesheet help (NewsMeter, GKToday, ANI).
#   - Deccan Chronicle: CCTV search, face recognition, crowd alerts are PROPOSED for Hyderabad City Police, tested first at the central command centre,
#     final decision with the commissioner → say "Hyderabad Police ka plan", not "is thane mein". Human verification mandatory before any action on a face match.
#   - Detroit: watches stolen from a shop in 2018; driver's licence photo wrongly matched; arrested outside his home in Jan 2020; $300,000 settlement June 2024;
#     no arrest based only on a face-recognition result (ABC, CBS, Univ. of Michigan). Never name him in the video.
#   - Maharashtra = first state to create a separate AI entity for law enforcement, MARVEL (2024). NOT "first AI system".
#   - BNSS s.173: e-information signed within 3 days; Zero FIR at any station; free copy to the informant or victim. Police = State List, entry 2 (MHA).
_L = [
 # shared / Reel
 ("hook", 'ए आई ने गलती से आपको चोर बोल दिया… तो क्या पुलिस पकड़ लेगी?'),
 ("first", 'हैदराबाद में बन रहा है, इंडिया का पहला ए आई थाना!'),
 ("kiosk_s", 'रिसेप्शन पर एक कियॉस्क। शिकायत करो, लगभग दस भाषाओं में!'),
 ("write_s", 'एफ़ आई आर और चार्जशीट बनाने में भी, ए आई मदद करेगा!'),
 ("face_s", 'और पुलिस का प्लान है, सी सी टी वी से चेहरा पहचानना! पर मैच गलत हुआ… तो?'),
 ("rule_s", 'रूल ये है। पहले इंसान चेक करेगा, फिर कोई एक्शन!'),
 ("ask_s", 'एग्ज़ाम क्वेश्चन! ऑनलाइन एफ़ आई आर को, कितने दिन में साइन करना होता है? कमेंट योर आन्सर!'),
 # YouTube: opening
 ("tease", 'ये डर, सच में एक आदमी के साथ हो चुका है! वो कहानी आगे है। पहले चलो, इस थाने के अंदर!'),
 # 1 inside the station
 ("place", 'ये है हैदराबाद का पंजागुट्टा पुलिस स्टेशन। अधिकारियों के मुताबिक, ये बन रहा है इंडिया का पहला ए आई थाना!'),
 ("kiosk", 'रिसेप्शन पर है, सेतु कियॉस्क। आप अपनी भाषा में शिकायत दो, और ए आई उसे लोकल भाषा में बदल देगा!'),
 ("langs", 'लगभग दस भाषाएं! यानी भाषा नहीं आती, तो भी आपकी बात पुलिस तक पहुंचेगी।'),
 ("write", 'फिर एफ़ आई आर, केस डायरी, और चार्जशीट। लिखने के इस काम में भी, ए आई मदद करेगा।'),
 # 2 the eyes
 ("eyes", 'पर असली कहानी अब शुरू होती है। हैदराबाद पुलिस, ए आई को आंखें भी देना चाहती है!'),
 ("cctv", 'पहला प्लान। घंटों की सी सी टी वी फ़ुटेज में से, ए आई काम का हिस्सा ढूंढ देगा।'),
 ("crowd", 'दूसरा। भीड़ ज़्यादा बढ़ी, तो ए आई अलर्ट देगा, ताकि भगदड़ ना हो।'),
 ("face", 'और तीसरा, सबसे पावरफ़ुल। चेहरा देखकर, वॉन्टेड आदमी को पहचानना!'),
 # 3 when AI was wrong
 ("but", 'पर अगर ए आई गलत निकला… तो?'),
 ("shop", 'अमेरिका का डेट्रॉइट शहर। एक दुकान से घड़ियां चोरी हुईं, और कैमरे में चोर दिखा।'),
 ("match", 'ए आई ने उस चेहरे को, एक बेकसूर आदमी के फ़ोटो से मैच कर दिया!'),
 ("arrest", 'दो हज़ार बीस में, पुलिस ने उसे घर के बाहर से गिरफ़्तार कर लिया। पर चोर, वो था ही नहीं!'),
 ("pay", 'बाद में शहर ने उसे तीन लाख डॉलर दिए। और नया रूल बना, सिर्फ़ ए आई के मैच पर गिरफ़्तारी नहीं होगी!'),
 ("human", 'इसीलिए हैदराबाद के प्लान में भी रूल है। पहले इंसान चेक करेगा, उसके बाद ही कोई एक्शन!'),
 # 4 exam
 ("trap", 'अब एग्ज़ाम का ट्रैप! पुलिस के लिए अलग ए आई कंपनी बनाने वाला पहला राज्य, तेलंगाना नहीं… महाराष्ट्र है! नाम है, मार्वल।'),
 ("efir", 'और ऑनलाइन एफ़ आई आर? बी एन एस एस का सेक्शन एक सौ तिहत्तर। तीन दिन के अंदर साइन करना ज़रूरी है!'),
 ("zero", 'ज़ीरो एफ़ आई आर, यानी क्राइम कहीं भी हुआ हो, आप किसी भी थाने में लिखवा सकते हो।'),
 ("free", 'और एफ़ आई आर की कॉपी? वो बिल्कुल फ़्री मिलती है!'),
 # ending
 ("quiz", 'एग्ज़ाम क्वेश्चन! संविधान में, पुलिस किस लिस्ट में आती है? यूनियन, स्टेट, कॉन्करेंट, या इनमें से कोई नहीं?'),
 ("comment", 'कमेंट योर आन्सर!'),
 ("answer", 'सही जवाब, स्टेट लिस्ट! यानी पुलिस, राज्य सरकार का विषय है।'),
 ("card", 'टेक अ स्क्रीनशॉट, फ़ॉर एग्ज़ाम पॉइंटर्स!'),
 ("back", 'तो बताओ… आप ए आई थाने पर, भरोसा करोगे?'),
 ("sub", 'सब्सक्राइब, द स्मार्ट स्टडी इंडिया!'),
]
N = {k: i for i, (k, _) in enumerate(_L, 1)}          # line name → number
PARLER = [t for _, t in _L]
LINES = [(k, t) for k, t in _L]
EXAM_CARD = [
 ('First AI police station (being built)', 'Panjagutta, Hyderabad'), ('First state AI company for police', 'MARVEL, Maharashtra'),
 ('Online FIR (e-FIR)', 'BNSS Sec 173, sign in 3 days'), ('Zero FIR', 'At any police station'),
 ('Copy of FIR', 'Free of cost'), ('Police in the Constitution', 'State List, Entry 2'),
]
_SEC = "tease write face human free".split()          # longer breath at the end of a part
GAPS = {N[k]: (.7 if k in _SEC else .38) for k in N}
GAPS.update({N["quiz"]: 5.6, N["answer"]: .5, N["card"]: 7.5, N["back"]: .4})
_S = "hook first kiosk_s write_s face_s rule_s ask_s".split()
GAPS_SHORT = {N[k]: .25 for k in _S}
CUTS = {"short": [N[k] for k in _S], "long": [N["hook"]] + [i for k, i in N.items() if k not in _S]}
TAIL_SHORT = 1.5          # no end card: the Reel loops
