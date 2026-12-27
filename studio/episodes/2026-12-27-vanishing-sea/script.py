# The beach where the sea disappears — Chandipur, Odisha. Script approved 27 Dec 2026.
# Hook (Harsh, option A): "Yahan samundar roz GAAYAB ho jaata hai… UPSC ne poocha, ye jagah kaunsi hai?"
# Reel ≈ 27 s: never says or shows the answer (four options at the end). YouTube ≈ 4 min: answer in part 1, open loops, more facts.
# Voice: parvati_excited (1.1x, baked into voice/*.wav); line 7 ends with the clean clip of line 36.
# Facts (checked 27 Dec 2026):
#   - Up to 5 km, twice a day: Balasore district website; Odisha Tourism. A coastal study gives a ~4 km wide intertidal flat → say "tak".
#   - UPSC Prelims 2017 GS-1: Bhavnagar / Bheemunipatnam / Chandipur / Nagapattinam → Chandipur.
#   - NOAA: two tidal bulges; high → low 6 h 12.5 min; lunar day 24 h 50 min; spring tides at new / full moon, neap at quarter moon.
#   - Bay of Fundy ~16 m (Canadian Hydrographic Service: world's largest tidal range). Gulf of Khambhat: highest tides in India.
#   - Horseshoe crab: ~450 million years; blue blood → LAL test for vaccines / injections; both Indian species occur in Odisha;
#     Schedule II, Wild Life (Protection) Act since the 2022 amendment (older notes say Schedule IV). Blue = copper (haemocyanin).
#   - ITR: LC-III Chandipur + LC-IV Abdul Kalam Island (formerly Wheeler Island); Mission Shakti ASAT launched from there, 27 Mar 2019.
# Quiz (long): blue blood because of which metal? → B Copper. The reason is not given before the answer.
_L = [
 # shared / Reel
 ("hook", 'यहां समुंदर रोज़ गायब हो जाता है… यूपीएससी ने पूछा, ये जगह कौन सी है?'),
 ("sand", 'कुछ घंटे पहले यहां लहरें थीं… अब पांच किलोमीटर तक, सिर्फ़ रेत!'),
 ("where", 'पर इतना पानी, जाता कहां है?'),
 ("moon_s", 'चांद की ग्रैविटी से, समुंदर ऊपर नीचे होता है…'),
 ("flat_s", 'और यहां ज़मीन इतनी फ़्लैट है, कि पानी सीधा दूर भाग जाता है!'),
 ("twice", 'दिन में दो बार गायब… और दो बार वापस!'),
 ("ask_s", 'तो जवाब क्या है? कमेंट योर आन्सर!'),
 # YouTube: opening
 ("tease1", 'और इसी बीच पर मिलता है एक जानवर, जो डायनासोर से भी पुराना है… और जिसका खून नीला है!'),
 ("tease2", 'और पास में ही है वो जगह, जहां इंडिया अपनी मिसाइल्स टेस्ट करता है। पर पहले… ये समुंदर जाता कहां है?'),
 # 1 place
 ("place", 'ये है चांदीपुर! ओडिशा के बालासोर डिस्ट्रिक्ट में, बे ऑफ़ बंगाल के किनारे।'),
 ("floor", 'लो टाइड में, पानी पांच किलोमीटर तक पीछे चला जाता है। यानी आप समुंदर के फ़्लोर पर चल सकते हो!'),
 ("hide", 'इसलिए इसे कहते हैं, हाइड एंड सीक बीच!'),
 # 2 tides
 ("sky", 'तो पानी जाता कहां है? जवाब ज़मीन पर नहीं… आसमान में है। चांद!'),
 ("bulge", 'चांद की ग्रैविटी समुंदर को खींचती है, और अर्थ पर पानी के दो बल्ज बन जाते हैं।'),
 ("spin", 'अर्थ घूमती है। बल्ज में आए, तो हाई टाइड… बाहर निकले, तो लो टाइड।'),
 ("six", 'हाई से लो टाइड तक, लगभग छह घंटे बारह मिनट।'),
 ("late", 'पर टाइड का टाइम रोज़ बदलता है, लगभग पचास मिनट लेट! क्योंकि चांद भी आगे बढ़ जाता है।'),
 # 3 why here
 ("why", 'तो हर बीच पर ऐसा क्यों नहीं होता?'),
 ("glass", 'एक ग्लास और एक प्लेट सोचो। दोनों से थोड़ा पानी निकालो।'),
 ("plate", 'ग्लास में पानी बस नीचे जाता है। पर प्लेट में, किनारा दूर तक सूख जाता है!'),
 ("flat", 'चांदीपुर वही प्लेट है। ज़मीन इतनी फ़्लैट, कि पानी थोड़ा उतरता है… और समुंदर किलोमीटर दूर!'),
 # 4 spring / neap
 ("when", 'अब सबसे बड़ी टाइड कब आती है? पूर्णिमा और अमावस्या पर!'),
 ("spring", 'तब सन, अर्थ और मून एक लाइन में आते हैं। इसे कहते हैं, स्प्रिंग टाइड।'),
 ("trap", 'नाम स्प्रिंग है, पर स्प्रिंग सीज़न से कोई लेना देना नहीं। एग्ज़ाम का फ़ेवरेट ट्रैप!'),
 ("neap", 'और जब सन और मून नाइन्टी डिग्री पर हों, तो सबसे कमज़ोर टाइड… नीप टाइड।'),
 ("khambhat", 'इंडिया में सबसे ऊंची टाइड्स, गल्फ़ ऑफ़ खंभात में आती हैं।'),
 ("fundy", 'और दुनिया में, कनाडा की बे ऑफ़ फ़ंडी में… सोलह मीटर तक, यानी पांच फ़्लोर की बिल्डिंग!'),
 # 5 horseshoe crab
 ("crab", 'अब वो जानवर याद है? हॉर्सशू क्रैब!'),
 ("old", 'पैंतालीस करोड़ साल पुराना। डायनासोर आए, खत्म हो गए… ये आज भी ज़िंदा है!'),
 ("blood", 'इसका नीला खून, वैक्सीन्स और इंजेक्शन्स की सेफ़्टी टेस्ट करने में यूज़ होता है।'),
 ("species", 'इंडिया में इसकी दो स्पीशीज़ हैं, और दोनों ओडिशा में मिलती हैं। पर इनकी संख्या घट रही है।'),
 # 6 missiles
 ("itr", 'और चांदीपुर में ही है, डीआरडीओ की इंटीग्रेटेड टेस्ट रेंज!'),
 ("kalam", 'इसका दूसरा हिस्सा है अब्दुल कलाम आइलैंड, जिसका पुराना नाम था व्हीलर आइलैंड।'),
 ("shakti", 'दो हज़ार उन्नीस में, मिशन शक्ति की एंटी सैटेलाइट मिसाइल, इसी आइलैंड से लॉन्च हुई थी!'),
 # ending
 ("quiz", 'एग्ज़ाम क्वेश्चन! हॉर्सशू क्रैब का खून नीला, किस मेटल की वजह से होता है? आयरन, कॉपर, ज़िंक, या मैग्नीशियम?'),
 ("comment", 'कमेंट योर आन्सर!'),
 ("answer", 'सही जवाब, कॉपर!'),
 ("card", 'टेक अ स्क्रीनशॉट, फ़ॉर एग्ज़ाम पॉइंटर्स!'),
 ("back", 'और अगर कभी चांदीपुर जाओ, तो टाइड का टाइम ज़रूर पूछना। क्योंकि समुंदर… वापस आता है!'),
 ("sub", 'सब्सक्राइब, द स्मार्ट स्टडी इंडिया!'),
]
N = {k: i for i, (k, _) in enumerate(_L, 1)}          # line name → number
PARLER = [t for _, t in _L]
LINES = [(k, t) for k, t in _L]
EXAM_CARD = [
 ('Chandipur Beach', 'Balasore, Odisha'), ('Sea recedes', 'Up to 5 km, twice a day'),
 ('Spring tide / Neap tide', 'New + full moon / quarter moon'), ('Highest tides: India / World', 'Gulf of Khambhat / Bay of Fundy'),
 ('Horseshoe crab', 'Schedule II, Wild Life Act 1972'), ('Abdul Kalam Island', 'Formerly Wheeler Island'),
]
_SEC = "tease2 hide late flat fundy species shakti".split()          # longer breath at the end of a part
GAPS = {N[k]: (.7 if k in _SEC else .38) for k in N}
GAPS.update({N["quiz"]: 5.6, N["answer"]: .4, N["card"]: 7.5, N["back"]: .4})
GAPS_SHORT = {N[k]: v for k, v in dict(hook=.3, sand=.25, where=.3, moon_s=.15, flat_s=.25, twice=.25).items()}
_S = "hook sand where moon_s flat_s twice ask_s".split()
CUTS = {"short": [N[k] for k in _S],
        "long": [N["hook"], N["sand"]] + [i for k, i in N.items() if k not in _S]}
TAIL_SHORT = 1.7          # the Reel ends on the question and loops (no end card)
