# The world's strangest border — Dahala Khagrabari and the India–Bangladesh enclaves. Script approved 25 Dec 2026.
# Hook (Harsh, option B): "India ke charon taraf Bangladesh… uske charon taraf India… aur phir Bangladesh!"
# Voice: parvati_excited (1.1x, baked into voice/*.wav).
# Facts (checked 25 Dec 2026):
#   - MEA Land Boundary Agreement booklet: 111 Indian enclaves (17,160.63 acres) → Bangladesh, 51 (7,110.02 acres) → India;
#     51,549 residents (joint count, July 2011); poor electricity / schools / health; exchange "notional"; LBA 16 May 1974;
#     Protocol 6 Sep 2011; Tin Bigha 178 x 85 m, leased in perpetuity; consent of WB, Assam, Meghalaya, Tripura.
#   - PTI / Tribune: exchange at midnight, 31 July 2015. Migration Policy Institute (from MEA): 989 people resettled to India.
#   - Daily Star + Wikipedia (no govt source): Dahala Khagrabari ~7,000 sq m, uninhabited, owner lived in Upanchowki Bhajni;
#     only third-order enclave in the world. Chess story = legend; link to old Cooch Behar–Mughal treaties = historians' view.
# Quiz: which Constitutional Amendment? A 99th B 100th C 101st D 119th -> B (trap: 119th was the bill's number).
#   The number is never said or shown before the answer.
_L = [
 ("hook", 'इंडिया के चारों तरफ़ बांग्लादेश… उसके चारों तरफ़ इंडिया… और फिर बांग्लादेश!'),
 ("name", 'ये था इंडिया का एक छोटा सा खेत, दहाला खगराबाड़ी… साइज़, बस एक फ़ुटबॉल फ़ील्ड जितना!'),
 ("enclave", 'ऐसी ज़मीन, जो दूसरे देश से पूरी घिरी हो… उसे कहते हैं एन्क्लेव।'),
 ("only", 'पर ये था एन्क्लेव के अंदर, एन्क्लेव के अंदर, एन्क्लेव… दुनिया में इकलौता!'),
 ("zoom", 'मैप को ज़ूम करो… सबसे बाहर बांग्लादेश, उसके अंदर इंडिया का गांव, उसके अंदर बांग्लादेश का गांव… और बीच में इंडिया का ये खेत!'),
 ("owner", 'इसका मालिक बांग्लादेश में रहता था… और उसका खेत इंडिया में था!'),
 ("legend", 'ये एन्क्लेव बने कैसे? कहानी है, कि दो राजा शतरंज में गांव दांव पर लगाते थे… पर इसका कोई पक्का सबूत नहीं।'),
 ("history", 'हिस्टोरियन्स इसे, कूच बिहार और मुग़लों के पुराने समझौते से जोड़ते हैं।'),
 ("partition", 'उन्नीस सौ सैंतालीस में बॉर्डर बना… और ये टुकड़े वहीं रह गए।'),
 ("people", 'ऐसे एन्क्लेव्स में, इक्यावन हज़ार से ज़्यादा लोग रहते थे… बिजली, स्कूल और हॉस्पिटल की कमी के साथ।'),
 ("lba", 'उन्नीस सौ चौहत्तर में, लैंड बाउंड्री एग्रीमेंट साइन हुआ… पर पूरा होने में इकतालीस साल लगे!'),
 ("why", 'क्योंकि इंडिया की ज़मीन देने के लिए, कॉन्स्टिट्यूशन बदलना ज़रूरी था।'),
 ("midnight", 'फिर इकतीस जुलाई दो हज़ार पंद्रह की आधी रात… एक सौ बासठ एन्क्लेव्स ने देश बदल लिया!'),
 ("count", 'एक सौ ग्यारह बांग्लादेश को मिले… और इक्यावन इंडिया को।'),
 ("choice", 'लोगों को चॉइस मिली: जहां हो वहीं रहो, या अपना देश चुनो। लगभग एक हज़ार लोग इंडिया आ गए।'),
 ("loss", 'तो क्या इंडिया ने ज़मीन खो दी? सरकार के हिसाब से, ये सिर्फ़ कागज़ पर था… वहां इंडिया की पहुंच थी ही नहीं।'),
 ("remains", 'पर एक एन्क्लेव आज भी बाकी है… दहग्राम अंगरपोता!'),
 ("tinbigha", 'वहां जाने का रास्ता है, तीन बीघा कॉरिडोर… इंडिया की ज़मीन, जो बांग्लादेश को हमेशा के लिए लीज़ पर दी गई है।'),
 ("quiz", 'एग्ज़ाम क्वेश्चन! ये एक्सचेंज, किस कॉन्स्टिट्यूशनल अमेंडमेंट से हुआ? निन्यानवे, सौ, एक सौ एक, या एक सौ उन्नीस?'),
 ("quiz_s", 'एग्ज़ाम क्वेश्चन! ये एक्सचेंज, किस कॉन्स्टिट्यूशनल अमेंडमेंट से हुआ?'),
 ("comment", 'कमेंट योर आन्सर!'),
 ("answer", 'सही जवाब, सौवां अमेंडमेंट, दो हज़ार पंद्रह!'),
 ("card", 'टेक अ स्क्रीनशॉट, फ़ॉर एग्ज़ाम पॉइंटर्स!'),
 ("sub", 'सब्सक्राइब, द स्मार्ट स्टडी इंडिया!'),
 ("follow", 'फ़ॉलो, द स्मार्ट स्टडी इंडिया!'),
]
N = {k: i for i, (k, _) in enumerate(_L, 1)}          # line name → number
PARLER = [t for _, t in _L]
LINES = [(k, t) for k, t in _L]
EXAM_CARD = [
 ('Land Boundary Agreement', '16 May 1974'), ('Enclaves exchanged', '31 July 2015 (midnight)'),
 ('To Bangladesh / to India', '111 / 51 enclaves'), ('Constitutional Amendment', '100th (2015)'),
 ('Tin Bigha Corridor', '178 × 85 m, on lease'), ('States involved', 'West Bengal, Assam, Meghalaya, Tripura'),
]
_G = dict(hook=.5, name=.3, enclave=.3, only=.4, zoom=.4, owner=.45, legend=.4, history=.3, partition=.45, people=.45, lba=.3, why=.45,
          midnight=.4, count=.4, choice=.4, loss=.45, remains=.3, tinbigha=.45, quiz=5.6, answer=.4, card=10.5)
GAPS = {N[k]: v for k, v in _G.items()}
GAPS_SHORT = {N[k]: v for k, v in dict(hook=.4, name=.25, enclave=.25, only=.35, owner=.3, people=.35, midnight=.3, count=.35,
                                       quiz_s=.3, comment=.6).items()}
CUTS = {"short": [N[k] for k in "hook name enclave only owner people midnight count quiz_s comment follow".split()],
        "long": [N[k] for k in ("hook name enclave only zoom owner legend history partition people lba why midnight count choice loss "
                                "remains tinbigha quiz answer card sub").split()]}
