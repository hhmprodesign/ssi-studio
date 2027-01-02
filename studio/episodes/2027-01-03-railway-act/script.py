# Railways (Amendment) Act, 2026. Hook and Parvati voice picked by Harsh 2 Jan 2027; voice take not approved yet.
# Reel ends on a question: which other Act did it amend? A UAPA 1967 · B NIA Act 2008 · C RPF Act 1957 · D Disaster Management Act 2005 → B. Never answered in the Reel or its caption.
# Long version quiz: "Notified Railway" is in which section? A 2C · B 11 · C 145 · D 153 → A.
# Facts (checked 2 Jan 2027; full table in the project doc claude/studio-railway-act-facts.md):
#   - Linen: Railway Minister, Rajya Sabha, 28 Dec 2026: about 64 lakh face towels, 35 lakh bedsheets, 8 lakh blankets in 4 years. Bedroll items only, so the hook needs an on-screen "AC coach bedroll" label. Do not mix with the RTI count.
#   - Passed RS 28 Dec, LS 29 Dec; assent and commencement 31 Dec 2026; Act 30 of 2026.
#   - s.145(3)-(6), s.153(6)-(8), s.153(11)-(12): Bill text + PIB. Fixed penalty first; court only if unpaid. Never "straight to jail".
#   - Stove: penalty only when it creates probable danger.
#   - s.153(1) maximum 5 → 3 years; s.168 guardian bond age 12 → 18, fine Rs 50 → Rs 50,000; s.150(2) added to the NIA Act Schedule.
#   - Kept out: privatisation claims (contested), names of politicians.
_L = [
 ('hook', 'ट्रेन से सबसे ज़्यादा क्या चोरी होता है?'),
 ('guess', 'चादर? कंबल?'),
 ('reveal', 'नहीं… टॉवल!'),
 ('count', 'चार साल में चौंसठ लाख टॉवल, पैंतीस लाख चादर, और आठ लाख कंबल चोरी!'),
 ('law', 'लेकिन अब, नया रेलवे क़ानून लागू हो चुका है।'),
 ('linen', 'टॉवल या चादर घर ले गए, तो दो हज़ार रुपये की पेनल्टी!'),
 ('court', 'पेनल्टी नहीं भरी, तो मामला कोर्ट में। सज़ा? चौबीस घंटे की जेल, या दस हज़ार तक का फ़ाइन!'),
 ('seat', 'सीट या स्विच, जान-बूझकर तोड़ा? तीन हज़ार!'),
 ('stone', 'ट्रेन पर पत्थर फेंका, किसी को लगा भी नहीं… फिर भी तीन हज़ार!'),
 ('hurt', 'और किसी को चोट लगी, तो एक साल तक की जेल हो सकती है!'),
 ('stove', 'कोच में स्टोव जलाया, और ख़तरा बना? पेनल्टी दस हज़ार!'),
 ('exam_s', 'एग्ज़ाम क्वेश्चन! इस क़ानून ने रेलवेज़ एक्ट के साथ, और कौन सा एक्ट बदला?'),
 ('comment', 'कमेंट यौर आन्सर!'),
 ('wait', 'पर रुको… इस क़ानून में सिर्फ़ पेनल्टी नहीं है। एग्ज़ाम के असली पॉइंट्स, अब आते हैं!'),
 ('name', 'इसका नाम है, रेलवेज़ अमेंडमेंट एक्ट, दो हज़ार छब्बीस।'),
 ('pass', 'राज्यसभा ने इसे अट्ठाईस दिसंबर को पास किया, और लोकसभा ने उनतीस दिसंबर को।'),
 ('assent', 'इकतीस दिसंबर को राष्ट्रपति की मंज़ूरी मिली, और उसी दिन ये लागू भी हो गया!'),
 ('old', 'इसने उन्नीस सौ नवासी के, रेलवेज़ एक्ट को बदला है।'),
 ('sec', 'पहला बड़ा बदलाव, सेक्शन टू सी! एक नई कैटेगरी, नोटिफ़ाइड रेलवे!'),
 ('third', 'पहले दो कैटेगरी थीं, गवर्नमेंट, और नॉन गवर्नमेंट रेलवे। अब तीसरी भी है।'),
 ('bullet', 'इसमें बुलेट ट्रेन, मैगलेव, और हाइपरलूप जैसे सिस्टम आ सकते हैं।'),
 ('rules', 'सरकार इनके लिए, अलग रूल्स बना सकती है।'),
 ('rpf', 'दूसरा बदलाव! ट्रेन में सामान छीना गया? अब आर पी एफ़ ऑफ़िसर, ट्रेन में ही कंप्लेंट ले सकता है!'),
 ('snatch', 'सामान छीनने की सज़ा? तीन साल तक की जेल, या फ़ाइन, या दोनों।'),
 ('nia', 'तीसरा बदलाव! ट्रेन को जान-बूझकर पलटाने की कोशिश। ऐसे गंभीर केस की जांच, अब एन आई ए को दी जा सकती है!'),
 ('niaact', 'इसके लिए, एन आई ए एक्ट, दो हज़ार आठ भी बदला गया।'),
 ('trap', 'अब एग्ज़ाम का ट्रैप! क्या हर सज़ा बढ़ गई? नहीं!'),
 ('cut', 'सेक्शन एक सौ तिरेपन में, रेलवे सेफ़्टी को ख़तरे में डालने की मैक्सिमम सज़ा, पांच साल से घटकर, तीन साल हो गई!'),
 ('minor', 'और अगर ग़लती, अठारह साल से कम उम्र के बच्चे ने की?'),
 ('bond', 'तो पेरेंट्स को बॉन्ड भरना पड़ सकता है। पहले ये एज लिमिट, बारह साल थी।'),
 ('fifty', 'बॉन्ड नहीं भरा, तो फ़ाइन पचास हज़ार तक! पहले ये सिर्फ़ पचास रुपये था!'),
 ('quiz', 'एग्ज़ाम क्वेश्चन! नोटिफ़ाइड रेलवे, किस सेक्शन में है?'),
 ('answer', 'सही जवाब है, सेक्शन टू सी!'),
 ('card', 'टेक अ स्क्रीनशॉट, फ़ॉर एग्ज़ाम पॉइंटर्स!'),
 ('sub', 'सब्सक्राइब, द स्मार्ट स्टडी इंडिया!'),
]
N = {k: i for i, (k, _) in enumerate(_L, 1)}          # line name → number
PARLER = [t for _, t in _L]
LINES = [(k, t) for k, t in _L]
_R = "hook guess reveal count law linen court seat stone hurt stove exam_s comment".split()
_LONG = ("hook guess reveal count law linen court seat stone hurt stove wait name pass assent old sec third bullet rules "
         "rpf snatch nia niaact trap cut minor bond fifty quiz answer card sub").split()
CUTS = {"short": [N[k] for k in _R], "long": [N[k] for k in _LONG]}
GAPS = {N[k]: .30 for k in N}
GAPS.update({N["hook"]: .25, N["guess"]: .45, N["quiz"]: 4.6, N["answer"]: .6, N["card"]: 7.5})
GAPS_SHORT = {N[k]: .06 for k in _R}      # every clip already ends with ~0.12 s of silence
GAPS_SHORT.update({N["hook"]: .15, N["guess"]: .40, N["reveal"]: .15})
TAIL_SHORT = 1.5          # no end card: the Reel loops
