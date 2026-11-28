# Major Rivers of India — Part 1: Himalayan rivers (REMAKE, 24 Nov 2026). ~40 s, Parvati voice, more 3D.
# Script approved 25 Nov 2026. Facts: NCERT Class 9 & 11 (Drainage). Indus 2,880 km; Ganga 2,525 km (Gaumukh,
# Gangotri glacier); Satluj enters India via Shipki La; Brahmaputra = Tsangpo (Tibet) / Siang (Arunachal) / Brahmaputra
# (Assam); Ganga–Brahmaputra delta = world's largest. Quiz: A Rudraprayag B Devprayag C Karnaprayag D Vishnuprayag → B.
#   Video must NOT say Devprayag.
#
# Voice: PARLER (Indic Parler-TTS, parvati) made on GitHub; LINES' Hindi = Kokoro fallback, [[...]] = IPA.
# Keep both lists the same length.
LINES = [
 ("India ka naam jis nadi se pada… wo India mein shuru hi nahi hoti!",
  "भारत का नाम जिस नदी से पड़ा, वो भारत में शुरू ही नहीं होती!"),
 ("SINDHU → INDUS → INDIA · Mansarovar, Tibet",
  "सिंधु से इंडस, और इंडस से इंडिया। ये निकलती है तिब्बत में, मानसरोवर झील के पास।"),
 ("SINDHU · 2,880 km · Ladakh ➜ Arabian Sea",
  "लद्दाख से होते हुए, दो हज़ार आठ सौ अस्सी किलोमीटर बहकर अरब सागर तक।"),
 ("Isi ilaake se 2 aur: SATLUJ (Shipki La) · BRAHMAPUTRA",
  "इसी इलाक़े से दो और बड़ी नदियाँ निकलती हैं, सतलुज, जो शिप्की ला से भारत आती है, और ब्रह्मपुत्र।"),
 ("1 nadi, 3 naam: Tsangpo (Tibet) → Siang (Arunachal) → Brahmaputra (Assam)",
  "एक नदी, तीन नाम। तिब्बत में सांगपो, अरुणाचल में सियांग, असम में ब्रह्मपुत्र।"),
 ("Aur GANGA? Gaumukh (Gangotri) · 2,525 km · India mein hi shuru",
  "और गंगा? वो भारत में ही, गंगोत्री के गौमुख से निकलती है। पच्चीस सौ पच्चीस किलोमीटर।"),
 ("Ganga + Brahmaputra = Duniya ka SABSE BADA delta",
  "गंगा और ब्रह्मपुत्र मिलकर, दुनिया का सबसे बड़ा डेल्टा बनाती हैं!"),
 ("Exam Q: Bhagirathi + Alaknanda kahan milkar Ganga banti hain? A Rudraprayag B Devprayag C Karnaprayag D Vishnuprayag · Comment your answer!",
  "[[ɛɡzˈam kwˈɛstʃən]], भागीरथी और अलकनंदा, कहाँ मिलकर गंगा बनती हैं? [[kˈɒmɛnt jɔːɹ ˈɑːnsə.]]"),
 ("Follow @thesmartstudyindia",
  "[[fˈɒləʊ, ðə smˈɑːɹt stˈʌdi ˈɪndiə.]]"),
]

# Indic Parler-TTS reads plain Hindi well (no IPA). English words in Devanagari, numbers in words.
PARLER = [
 "भारत का नाम जिस नदी से पड़ा, वो भारत में शुरू ही नहीं होती!",
 "सिंधु से इंडस, और इंडस से इंडिया। ये निकलती है तिब्बत में, मानसरोवर झील के पास।",
 "लद्दाख से होते हुए, दो हज़ार आठ सौ अस्सी किलोमीटर बहकर अरब सागर तक।",
 "इसी इलाक़े से दो और बड़ी नदियाँ निकलती हैं: सतलुज, जो शिप्की ला से भारत आती है, और ब्रह्मपुत्र।",
 "एक नदी, तीन नाम: तिब्बत में सांगपो, अरुणाचल में सियांग, असम में ब्रह्मपुत्र।",
 "और गंगा? वो भारत में ही, गंगोत्री के गौमुख से निकलती है। पच्चीस सौ पच्चीस किलोमीटर।",
 "गंगा और ब्रह्मपुत्र मिलकर, दुनिया का सबसे बड़ा डेल्टा बनाती हैं!",
 "एग्ज़ाम क्वेश्चन: भागीरथी और अलकनंदा, कहाँ मिलकर गंगा बनती हैं? कमेंट योर आन्सर!",
 "फ़ॉलो, द स्मार्ट स्टडी इंडिया!",
]
assert len(LINES) == len(PARLER)
