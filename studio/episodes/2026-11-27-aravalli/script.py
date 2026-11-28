# Aravalli — India's oldest fold mountains (pure geography, no court angle). ~40 s.
# Hook (picked 22 Nov 2026): "India ka sabse purana pahad kaunsa? Zyadatar log bolte hain Himalaya… GALAT!"
# Facts: oldest fold mountain range of India (Proterozoic; age given as "arabon saal" — sources range 1.7–2.5 bn yrs);
# Himalaya = young fold mountains (tens of millions of years). Length 692 km, Gujarat → Rajasthan → Haryana → Delhi
# (MoEFCC / PIB factsheet Dec 2025). Highest peak Guru Shikhar 1,722 m, Mount Abu (Sirohi district).
# Natural barrier against the eastward spread of the Thar desert (MoEFCC). Rivers rising in the Aravalli: Luni (→ Rann of
# Kachchh), Banas (→ Chambal), Sabarmati (→ Arabian Sea). Minerals: copper — Khetri belt (Jhunjhunu); lead-zinc — Zawar
# (Udaipur) (Indian Bureau of Mines, Rajasthan yearbook).
# Quiz: Guru Shikhar kis zile mein hai? A Udaipur B Sirohi C Ajmer D Alwar → B Sirohi (video says only "Mount Abu").
#
# Voice: PARLER (Indic Parler-TTS, rudra) made on GitHub; LINES' Hindi = Kokoro fallback (male_deep), [[...]] = IPA.
# Keep both lists the same length. If over 45 s, cut the minerals half of line 7 first.
LINES = [
 ("India ka sabse purana pahad? Himalaya? GALAT!",
  "भारत का सबसे पुराना पहाड़ कौन सा? ज़्यादातर लोग कहते हैं हिमालय… ग़लत!"),
 ("ARAVALLI — India ke sabse purane fold mountains",
  "जवाब है अरावली, भारत के सबसे पुराने [[fˈoːlɖ mˈaːʊnʈeːns]]"),
 ("Aravalli: ARABON saal · Himalaya: kuch CRORE saal",
  "अरावली अरबों साल पुरानी है, हिमालय सिर्फ़ कुछ करोड़ साल पुराना।"),
 ("692 km — Gujarat · Rajasthan · Haryana · Delhi",
  "छह सौ बानवे किलोमीटर लंबी, गुजरात से राजस्थान, हरियाणा होते हुए दिल्ली तक।"),
 ("Sabse oonchi choti: GURU SHIKHAR 1,722 m (Mount Abu)",
  "सबसे ऊँची चोटी गुरु शिखर, सत्रह सौ बाईस मीटर, माउंट आबू में।"),
 ("Thar ke registan ki DEEWAR",
  "यही पहाड़ थार के रेगिस्तान को पूरब की ओर बढ़ने से रोकते हैं।"),
 ("Luni · Banas · Sabarmati | Khetri: copper · Zawar: zinc",
  "लूनी, बनास और साबरमती यहीं से निकलती हैं, और खेतड़ी का ताँबा, ज़ावर का [[zˈɪŋk]] भी यहीं।"),
 ("Exam Q: Guru Shikhar kis zile mein hai? A Udaipur B Sirohi C Ajmer D Alwar · Comment your answer!",
  "[[ɛɡzˈam kwˈɛstʃən]], गुरु शिखर किस ज़िले में है? [[kˈɒmɛnt jɔːɹ ˈɑːnsə.]]"),
 ("Follow @thesmartstudyindia",
  "[[fˈɒləʊ, ðə smˈɑːɹt stˈʌdi ˈɪndiə.]]"),
]

# Indic Parler-TTS reads plain Hindi well (no IPA). English words in Devanagari, numbers in words.
PARLER = [
 "भारत का सबसे पुराना पहाड़ कौन सा? ज़्यादातर लोग कहते हैं हिमालय… ग़लत!",
 "जवाब है अरावली, भारत के सबसे पुराने फ़ोल्ड माउंटेन्स।",
 "अरावली अरबों साल पुरानी है, हिमालय सिर्फ़ कुछ करोड़ साल पुराना।",
 "छह सौ बानवे किलोमीटर लंबी, गुजरात से राजस्थान, हरियाणा होते हुए दिल्ली तक।",
 "सबसे ऊँची चोटी गुरु शिखर, सत्रह सौ बाईस मीटर, माउंट आबू में।",
 "यही पहाड़ थार के रेगिस्तान को पूरब की ओर बढ़ने से रोकते हैं।",
 "लूनी, बनास और साबरमती यहीं से निकलती हैं, और खेतड़ी का ताँबा, ज़ावर का ज़िंक भी यहीं।",
 "एग्ज़ाम क्वेश्चन, गुरु शिखर किस ज़िले में है? कमेंट योर आन्सर!",
 "फ़ॉलो, द स्मार्ट स्टडी इंडिया!",
]
assert len(LINES) == len(PARLER)
