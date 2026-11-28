# India's land borders — longest (Bangladesh) and shortest (Afghanistan). ~38 s (v2: spoken lines cut, numbers stay on screen).
# Hook (v3: split into 6 lines so each beat gets its own intonation + pause) (v2, Harsh 24 Nov 2026): question first — "Kya aap jaante hain… kiske saath? China? Pakistan? Nahi! … Bangladesh!"
# Facts (MHA Border Management-I; Lok/Rajya Sabha answers): land border 15,106.7 km with 7 countries —
#   Bangladesh 4,096.7 · China 3,488 · Pakistan 3,323 · Nepal 1,751 · Myanmar 1,643 · Bhutan 699 · Afghanistan 106 km.
#   Bangladesh border states: West Bengal 2,216.7 · Tripura 856 · Meghalaya 443 · Mizoram 318 · Assam 263 km.
#   Afghanistan: MHA — "106 km running along Union Territory of Ladakh". Harsh: follow MHA wording, no extra label.
# Map: India's official boundary only.
# Quiz: India ki kul zameeni seema kitni hai? A 7,516.6 km (coastline — trap) B 15,106.7 km C 12,000 km D 4,096.7 km → B.
#   The 15,106.7 total must NOT appear in the video.
#
# Voice: PARLER (Indic Parler-TTS, parvati) made on GitHub; LINES' Hindi = Kokoro fallback, [[...]] = IPA.
LINES = [
 ("Kya aap jaante hain?", "क्या आप जानते हैं?"),
 ("Bharat ka SABSE LAMBA border kiske saath hai?", "भारत का सबसे लंबा [[bˈɔːɾɖəɾ]] किसके साथ है?"),
 ("CHINA?", "चीन?"),
 ("PAKISTAN?", "पाकिस्तान?"),
 ("NAHI!", "नहीं!"),
 ("BANGLADESH!", "बांग्लादेश!"),
 ("4,096.7 km · 7 padosi deshon mein sabse lamba",
  "चार हज़ार छियानवे किलोमीटर! सात पड़ोसी देशों में सबसे लंबा।"),
 ("5 rajya: West Bengal 2,216.7 · Tripura 856 · Meghalaya 443 · Mizoram 318 · Assam 263",
  "ये पाँच राज्यों से गुज़रता है, और सबसे लंबा हिस्सा [[wˈɛst bəŋɡˈaːl]] का है।"),
 ("2nd China 3,488 km · 3rd Pakistan 3,323 km",
  "दूसरे नंबर पर चीन, और तीसरे पर पाकिस्तान।"),
 ("Sabse CHHOTA: Bhutan nahi… AFGHANISTAN! 106 km · Ladakh (MHA)",
  "और सबसे छोटा [[bˈɔːɾɖəɾ]]? भूटान नहीं, अफ़ग़ानिस्तान! [[ˈeːm ˈeːtʃ ˈeː]] के हिसाब से, लद्दाख में सिर्फ़ एक सौ छह किलोमीटर।"),
 ("Bhutan 699 km = 2nd sabse chhota",
  "भूटान, दूसरे नंबर पर है।"),
 ("Exam Q: India ki kul zameeni seema kitni hai? A 7,516.6 B 15,106.7 C 12,000 D 4,096.7 km · Comment your answer!",
  "[[ɛɡzˈam kwˈɛstʃən]], भारत की कुल ज़मीनी सीमा कितनी है? [[kˈɒmɛnt jɔːɹ ˈɑːnsə.]]"),
 ("Follow @thesmartstudyindia",
  "[[fˈɒləʊ, ðə smˈɑːɹt stˈʌdi ˈɪndiə.]]"),
]

# Indic Parler-TTS reads plain Hindi well (no IPA). English words in Devanagari, numbers in words.
PARLER = [
 "क्या आप जानते हैं?",
 "भारत का सबसे लंबा बॉर्डर किसके साथ है?",
 "चीन?",
 "पाकिस्तान?",
 "नहीं!",
 "बांग्लादेश!",
 "चार हज़ार छियानवे किलोमीटर! सात पड़ोसी देशों में सबसे लंबा।",
 "ये पाँच राज्यों से गुज़रता है, और सबसे लंबा हिस्सा वेस्ट बंगाल का है।",
 "दूसरे नंबर पर चीन, और तीसरे पर पाकिस्तान।",
 "और सबसे छोटा बॉर्डर? भूटान नहीं, अफ़ग़ानिस्तान! एम एच ए के हिसाब से, लद्दाख में सिर्फ़ एक सौ छह किलोमीटर।",
 "भूटान, दूसरे नंबर पर है।",
 "एग्ज़ाम क्वेश्चन, भारत की कुल ज़मीनी सीमा कितनी है? कमेंट योर आन्सर!",
 "फ़ॉलो, द स्मार्ट स्टडी इंडिया!",
]
assert len(LINES) == len(PARLER)

# Pause after each hook beat (seconds; default 0.25): question → China? → Pakistan? → NAHI! → suspense → reveal.
GAPS = {1: 0.2, 2: 0.4, 3: 0.35, 4: 0.35, 5: 0.75, 6: 0.35}
