# India's first fully electric hydrofoil boat — Candela P-12 trial in Maharashtra (Nov 2026). ~40 s.
# Hook (picked 22 Nov 2026): "Ye boat paani mein nahi… paani ke UPAR chalti hai!"
# Facts: trial announced 21 Nov 2026 by Maharashtra Ports Minister (no name/photo on screen). Computer-controlled
# underwater wings (hydrofoils) lift the hull ~1 m above the water once at speed; up to 80% less energy (Candela's claim —
# say "company ke mutabik"). 30 passengers, cruise 25 knots ≈ 46 km/h, zero exhaust. Same model became the world's
# first foiling electric ferry in public service in 2024. Mumbai operator JalVimana ordered 11; Gateway of India as hub,
# routes like Gateway → Alibaug/Mandwa planned — NO service date announced (say so).
# Quiz: Ye boat kis desh mein bani hai? A Norway B Sweden C Japan D Germany → B Sweden.
#   Video must NOT say Sweden or Stockholm.
#
# Voice: PARLER (Indic Parler-TTS, parvati) made on GitHub; LINES' Hindi = Kokoro fallback, [[...]] = IPA.
# Keep both lists the same length. If over 45 s, shorten line 6 first.
LINES = [
 ("Ye boat paani mein nahi… paani ke UPAR chalti hai!",
  "ये बोट पानी में नहीं… पानी के ऊपर चलती है!"),
 ("India ki PEHLI 100% electric hydrofoil boat — trial safal",
  "महाराष्ट्र में भारत की पहली पूरी तरह [[ilˈɛkʈɾɪk hˈaɪɖɾoːfɔɪl]] बोट का ट्रायल सफल रहा।"),
 ("Paani ke neeche WINGS → boat ~1 metre UPAR",
  "पानी के नीचे लगे [[ʋˈɪŋs]], रफ़्तार बढ़ते ही बोट को लगभग एक मीटर ऊपर उठा देते हैं।"),
 ("Ghisaav KAM → 80% tak kam energy*",
  "पानी से रगड़ कम, इसलिए कंपनी के मुताबिक़ अस्सी प्रतिशत तक कम ऊर्जा लगती है।"),
 ("30 yatri · 46 km/h · ZERO dhuan",
  "तीस यात्री, छियालीस किलोमीटर प्रति घंटा, और धुआँ बिल्कुल नहीं।"),
 ("2024: Duniya ki PEHLI public electric hydrofoil ferry — yahi model",
  "यही मॉडल दो हज़ार चौबीस में पब्लिक ट्रांसपोर्ट में चलने वाली दुनिया की पहली इलेक्ट्रिक हाइड्रोफ़ॉइल फ़ेरी बना।"),
 ("Mumbai: 11 boats ka order · Gateway of India → Alibaug · date abhi tay NAHI",
  "मुंबई के लिए ग्यारह बोट्स का ऑर्डर है, पर सर्विस की तारीख़ अभी तय नहीं।"),
 ("Exam Q: Ye boat kis desh mein bani hai? A Norway B Sweden C Japan D Germany · Comment your answer!",
  "[[ɛɡzˈam kwˈɛstʃən]], ये बोट किस देश में बनी है? [[kˈɒmɛnt jɔːɹ ˈɑːnsə.]]"),
 ("Follow @thesmartstudyindia",
  "[[fˈɒləʊ, ðə smˈɑːɹt stˈʌdi ˈɪndiə.]]"),
]

# Indic Parler-TTS reads plain Hindi well (no IPA). English words in Devanagari, numbers in words.
PARLER = [
 "ये बोट पानी में नहीं… पानी के ऊपर चलती है!",
 "महाराष्ट्र में भारत की पहली पूरी तरह इलेक्ट्रिक हाइड्रोफ़ॉइल बोट का ट्रायल सफल रहा।",
 "पानी के नीचे लगे विंग्स, रफ़्तार बढ़ते ही बोट को लगभग एक मीटर ऊपर उठा देते हैं।",
 "पानी से रगड़ कम, इसलिए कंपनी के मुताबिक़ अस्सी प्रतिशत तक कम ऊर्जा लगती है।",
 "तीस यात्री, छियालीस किलोमीटर प्रति घंटा, और धुआँ बिल्कुल नहीं।",
 "यही मॉडल दो हज़ार चौबीस में पब्लिक ट्रांसपोर्ट में चलने वाली दुनिया की पहली इलेक्ट्रिक हाइड्रोफ़ॉइल फ़ेरी बना।",
 "मुंबई के लिए ग्यारह बोट्स का ऑर्डर है, पर सर्विस की तारीख़ अभी तय नहीं।",
 "एग्ज़ाम क्वेश्चन, ये बोट किस देश में बनी है? कमेंट योर आन्सर!",
 "फ़ॉलो, द स्मार्ट स्टडी इंडिया!",
]
assert len(LINES) == len(PARLER)
