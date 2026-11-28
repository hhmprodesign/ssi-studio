# Saryu-Kamala Express — REMAKE (25 Nov 2026). The first version (2026-12-01-saryu-kamala-express) did not perform:
# Harsh found the hook weak and the visuals not catchy. New hook (approved, option 21):
#   "India se Nepal… na flight, na bus… ab seedhi TRAIN!" — script made more exam-focused (approved 25 Nov 2026).
# v2 (25 Nov 2026, Harsh): weekly line and 'Ram ji / Sita ji' removed; lines 2 and 4 reworded by him.
# Facts: 604 km Ayodhya Cantt → Janakpur Dham, weekly (Monday), regular from 28 Nov 2026 (Indian Railways / PIB);
#   Jaynagar–Kurtha (34.9 km, 3 km in Bihar) = first broad-gauge passenger rail link India–Nepal, opened 2 Apr 2022;
#   first station in Nepal on it: Inarwa (border station); no visa for Indians — 1950 Treaty of Peace and Friendship.
# Quiz: Nepal ki seema India ke kitne rajyon se lagti hai? A 4 B 5 C 6 D 7 → B 5
#   (Uttarakhand, UP, Bihar, West Bengal, Sikkim — never named or shown before the quiz card).
#
# Voice: PARLER (Indic Parler-TTS, parvati) made on GitHub; LINES' Hindi = Kokoro fallback, [[...]] = IPA.
LINES = [
 ("INDIA → NEPAL · na flight, na bus · ab seedhi TRAIN!",
  "इंडिया से नेपाल… ना [[flˈaɪʈ]], ना बस… अब सीधी ट्रेन!"),
 ("SARYU-KAMALA EXPRESS · India ke Ayodhya → Nepal ke Janakpur Dham · 604 km · ~19 ghante",
  "इंडिया के अयोध्या से, नेपाल के जनकपुर धाम तक, छह सौ चार किलोमीटर, और लगभग उन्नीस घंटे का सफ़र!"),
 ("EXAM POINT · Jaynagar–Kurtha · 1st broad gauge passenger link India–Nepal · 2022",
  "[[ɛɡzˈam pˈɔɪnʈ]]! ये ट्रेन जयनगर कुर्था लाइन से नेपाल जाती है, इंडिया नेपाल का पहला ब्रॉड गेज पैसेंजर रेल लिंक!"),
 ("India ke Jaynagar → 3 km → BORDER → Inarwa (Nepal ka pehla station)",
  "इंडिया के जयनगर से सिर्फ़ तीन किलोमीटर पर बॉर्डर… और नेपाल का पहला स्टेशन, इनरवा!"),
 ("VISA ✗ · 1950 India–Nepal Treaty of Peace & Friendship",
  "और वीज़ा? ज़रूरत ही नहीं! उन्नीस सौ पचास की इंडिया नेपाल शांति और मैत्री संधि की वजह से।"),
 ("Exam Q: Nepal ki seema India ke kitne rajyon se lagti hai? A 4 B 5 C 6 D 7 · Comment your answer!",
  "[[ɛɡzˈam kwˈɛstʃən]], नेपाल की सीमा इंडिया के कितने राज्यों से लगती है? [[kˈɒmɛnt jɔːɹ ˈɑːnsə.]]"),
 ("Follow @thesmartstudyindia",
  "[[fˈɒləʊ, ðə smˈɑːɹt stˈʌdi ˈɪndiə.]]"),
]

PARLER = [
 "इंडिया से नेपाल… ना फ्लाइट, ना बस… अब सीधी ट्रेन!",
 "इंडिया के अयोध्या से, नेपाल के जनकपुर धाम तक, छह सौ चार किलोमीटर, और लगभग उन्नीस घंटे का सफ़र!",
 "एग्ज़ाम पॉइंट! ये ट्रेन जयनगर कुर्था लाइन से नेपाल जाती है, इंडिया नेपाल का पहला ब्रॉड गेज पैसेंजर रेल लिंक!",
 "इंडिया के जयनगर से सिर्फ़ तीन किलोमीटर पर बॉर्डर… और नेपाल का पहला स्टेशन, इनरवा!",
 "और वीज़ा? ज़रूरत ही नहीं! उन्नीस सौ पचास की इंडिया नेपाल शांति और मैत्री संधि की वजह से।",
 "एग्ज़ाम क्वेश्चन, नेपाल की सीमा इंडिया के कितने राज्यों से लगती है? कमेंट योर आन्सर!",
 "फ़ॉलो, द स्मार्ट स्टडी इंडिया!",
]
assert len(LINES) == len(PARLER)

GAPS = {1: 0.4}
