# BRICS explained (same format as 2026-12-24-g20-explained) — Harsh, 24 Dec 2026. Hook 12 picked by him. Voice: parvati_excited.
# Sources: Goldman Sachs 2001 (Jim O'Neill, "BRIC"); PIB (2006 forum, three pillars, 49.5 % population, 40 % GDP, 26 % trade);
#   MEA (first summit 16 Jun 2009 Yekaterinburg; Jul 2025: de-dollarisation not on the agenda); brics2026.gov.in (11 members,
#   10 partners, India chaired 2012/16/21/26); ndb.int (Fortaleza 2014, HQ Shanghai); New Delhi Declaration 12 Sep 2026 (China 2027).
# Saudi Arabia: on the official list, has not itself confirmed. Dollar line is India's stated position, not all members'.
# Quiz: New Development Bank HQ → B Shanghai. "Shanghai" is never said or shown before the answer.
_L = [
 ("hook", 'क्या ब्रिक्स, डॉलर को खत्म करना चाहता है? सच सुनो!'),
 ("bric", "दो हज़ार एक में जिम ओ'नील ने लिखा, ब्रिक… ब्राज़ील, रशिया, इंडिया, चाइना!"),
 ("what", 'आज ये उभरती इकॉनमीज़ का ग्रुप है… जिसमें दुनिया की लगभग आधी आबादी रहती है!'),
 ("why", 'क्यों बना? ताकि दुनिया के बड़े फ़ैसलों में… इन देशों की भी आवाज़ हो।'),
 ("sa", 'फिर साउथ अफ़्रीका आया… और ब्रिक बन गया ब्रिक्स!'),
 ("bank", 'इसने अपना बैंक भी बनाया, न्यू डेवलपमेंट बैंक… जो इंफ़्रास्ट्रक्चर के लिए लोन देता है।'),
 ("eleven", 'और आज ऑफ़िशियल लिस्ट में मेंबर्स हैं… पूरे ग्यारह!'),
 ("delhi", 'दो हज़ार छब्बीस में अठारहवीं समिट हुई… भारत में, नई दिल्ली!'),
 ("truth", 'तो डॉलर का सच? भारत कहता है, डॉलर हटाना एजेंडा में नहीं… बस लोकल करेंसी में ट्रेड बढ़ाना है!'),
 ("first", 'दो हज़ार छह में ये एक ऑफ़िशियल ग्रुप बना… और दो हज़ार नौ में रशिया में हुई पहली समिट।'),
 ("trade", 'दुनिया की चालीस प्रतिशत जीडीपी, और छब्बीस प्रतिशत ट्रेड… इन्हीं देशों का है।'),
 ("pillars", 'काम तीन पिलर्स पर चलता है: पॉलिटिक्स और सिक्योरिटी, इकॉनमी और फ़ाइनेंस, और लोगों के बीच रिश्ते।'),
 ("reserve", 'मुश्किल वक़्त के लिए, सौ अरब डॉलर का इमरजेंसी रिज़र्व भी है।'),
 ("list", 'ब्राज़ील, रशिया, इंडिया, चाइना, साउथ अफ़्रीका, इजिप्ट, इथियोपिया, ईरान, यूएई, इंडोनेशिया… और सऊदी अरब।'),
 ("saudi", 'पर एक ट्विस्ट है… सऊदी अरब लिस्ट में है, पर उसने खुद मेंबरशिप कन्फ़र्म नहीं की।'),
 ("partners", 'इनके अलावा, दस पार्टनर देश भी हैं।'),
 ("chair", 'भारत चौथी बार चेयर बना: दो हज़ार बारह, सोलह, इक्कीस और छब्बीस।'),
 ("decl", 'समिट में पास हुआ, न्यू दिल्ली डिक्लेरेशन… यूएन सिक्योरिटी काउंसिल में रिफ़ॉर्म की मांग।'),
 ("nocur", 'ब्रिक्स की कोई कॉमन करेंसी भी नहीं है।'),
 ("china", 'और दो हज़ार सत्ताईस में बारी है… चाइना की!'),
 ("quiz", 'एग्ज़ाम क्वेश्चन! न्यू डेवलपमेंट बैंक का हेडक्वार्टर कहां है? नई दिल्ली, शंघाई, जोहान्सबर्ग, या मॉस्को?'),
 ("quiz_s", 'एग्ज़ाम क्वेश्चन! न्यू डेवलपमेंट बैंक का हेडक्वार्टर कहां है?'),
 ("comment", 'कमेंट योर आन्सर!'),
 ("answer", 'सही जवाब, शंघाई, चाइना!'),
 ("card", 'टेक अ स्क्रीनशॉट, फ़ॉर एग्ज़ाम पॉइंटर्स!'),
 ("sub", 'सब्सक्राइब, द स्मार्ट स्टडी इंडिया!'),
 ("follow", 'फ़ॉलो, द स्मार्ट स्टडी इंडिया!'),
]
N = {k: i for i, (k, _) in enumerate(_L, 1)}          # line name → number
PARLER = [t for _, t in _L]
LINES = [(k, t) for k, t in _L]
BASICS_CARD = [
 ('Term "BRIC" coined', "2001 · Jim O'Neill"), ('First summit', '2009 · Yekaterinburg, Russia'),
 ('South Africa joined', '2010 (BRIC → BRICS)'), ('Members (official list)', '11'),
 ('Partner countries', '10'), ('New Development Bank HQ', 'Shanghai, China'),
]
EXAM_CARD = [
 ('18th BRICS Summit', 'New Delhi, India'), ('Dates', '12–13 September 2026'), ('Venue', 'Bharat Mandapam'),
 ('Theme 2026', 'Building for Resilience, Innovation, Cooperation and Sustainability'),
 ('India chaired', '2012 · 2016 · 2021 · 2026'), ('Chair in 2027', 'China'),
]
_G = dict(hook=.5, bric=.4, what=.4, trade=.4, why=.4, sa=.4, bank=.4, eleven=.3, list=.4, saudi=.45, delhi=.4, decl=.45, truth=.35,
          nocur=.35, china=.4, quiz=5.6, answer=.4, card=10.5)
GAPS = {N[k]: v for k, v in _G.items()}
GAPS_SHORT = {N[k]: v for k, v in dict(hook=.35, bric=.25, what=.25, why=.25, sa=.25, bank=.25, eleven=.3, delhi=.3, truth=.35,
                                       quiz_s=.3, comment=.5, card=3.3).items()}
CUTS = {"short": [N[k] for k in "hook bric what why sa bank eleven delhi truth quiz_s comment card follow".split()],
        "long": [N[k] for k in ("hook bric first what trade why pillars sa bank reserve eleven list saudi partners delhi chair decl "
                                "truth nocur china quiz answer card sub").split()]}
