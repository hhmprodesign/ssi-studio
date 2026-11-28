# Saryu-Kamala Express — FULL YouTube version (16:9, ~2.5–3 min). Long cut of 2026-12-03-saryu-kamala-remake (Short).
# Script approved by Harsh 26 Nov 2026 (line 7 Ram/Sita kept, same quiz as the Short with the answer, voice Parvati).
# Facts:
#   Launch 23 Nov 2026 — India & Nepal PMs jointly, virtually (no names/photos of politicians on screen);
#   regular weekly service from 28 Nov 2026; 15596 Ayodhya Cantt Mon 5:50 PM → Janakpur Dham Tue 12:40 PM (Nepal time);
#   15595 back from Janakpur on Saturdays; ~604 km, ~19 h; 10 stops: Ayodhya Dham, Mankapur, Basti, Gorakhpur,
#   Narkatiaganj, Raxaul, Sitamarhi, Shisho, Madhubani, Jaynagar; 17-coach LHB rake (8 AC + 7 sleeper + 2 non-passenger
#   cars — sources describe those 2 differently, so only passenger coaches are counted on screen).
#   (Outlook Traveller, Open, The Statesman, Railmarket, Metro Rail News — 23–26 Nov 2026)
#   Jaynagar–Kurtha 34.9 km = first broad-gauge passenger rail link India–Nepal, opened 2 Apr 2022 (Railway Gazette, PIB);
#   it was earlier the narrow-gauge Nepal Janakpur Jaynagar Railway, gauge-converted;
#   Phase 2 Kurtha–Bijalpura 17.3 km opened 16 Jul 2023 (Embassy of India, Kathmandu);
#   whole project Jaynagar–Bijalpura–Bardibas 68.72 km, fully funded by Government of India (PIB); Bijalpura–Bardibas next.
#   Border ~3 km from Jaynagar; first station in Nepal: Inarwa. No visa for Indians (passport or voter ID) — 1950 treaty.
# Quiz: Nepal ki seema India ke kitne rajyon se lagti hai? A 4 B 5 C 6 D 7 → B 5
#   (Uttarakhand, UP, Bihar, West Bengal, Sikkim — named only in the answer line).
#
# Voice: PARLER (Indic Parler-TTS, parvati) made on GitHub; LINES' Hindi = Kokoro fallback.
PARLER = [
 "इंडिया से नेपाल… ना फ्लाइट, ना बस…",
 "अब सीधी ट्रेन!",
 "ये है सरयू कमला एक्सप्रेस! आज इसकी पूरी कहानी, और एग्ज़ाम के ज़रूरी पॉइंट्स।",
 "तेईस नवंबर, दो हज़ार छब्बीस को, भारत और नेपाल के प्रधानमंत्रियों ने मिलकर, वर्चुअली, इसे हरी झंडी दिखाई।",
 "अट्ठाईस नवंबर से नियमित सेवा शुरू। ट्रेन नंबर, एक पाँच पाँच नौ छह, और एक पाँच पाँच नौ पाँच।",
 "नाम दो नदियों से बना है, अयोध्या की सरयू, और जनकपुर की कमला।",
 "अयोध्या, श्री राम की जन्मभूमि, और जनकपुर, माता सीता की जन्मभूमि।",
 "अयोध्या कैंट से जनकपुर धाम तक, छह सौ चार किलोमीटर, और लगभग उन्नीस घंटे का सफ़र।",
 "पहले उत्तर प्रदेश, फिर बिहार, और फिर नेपाल। रास्ते में दस स्टॉप।",
 "अयोध्या धाम, मनकापुर, बस्ती, गोरखपुर, नरकटियागंज,",
 "रक्सौल, सीतामढ़ी, शिशो, मधुबनी, और जयनगर।",
 "भारत का आख़िरी स्टेशन, जयनगर, बिहार के मधुबनी ज़िले में।",
 "जयनगर से सिर्फ़ तीन किलोमीटर पर बॉर्डर… और नेपाल का पहला स्टेशन, इनरवा!",
 "और वीज़ा? ज़रूरत ही नहीं! पासपोर्ट या वोटर आईडी काफ़ी है। वजह, उन्नीस सौ पचास की भारत नेपाल शांति और मैत्री संधि।",
 "एग्ज़ाम पॉइंट! जयनगर कुर्था लाइन, चौंतीस दशमलव नौ किलोमीटर। ये भारत नेपाल का पहला ब्रॉड गेज पैसेंजर रेल लिंक है।",
 "ये लाइन, दो अप्रैल, दो हज़ार बाईस को शुरू हुई।",
 "पहले यहाँ नैरो गेज लाइन थी, जिसे अब ब्रॉड गेज में बदला गया।",
 "दूसरा फ़ेज़, कुर्था से बिजलपुरा, सत्रह दशमलव तीन किलोमीटर, जुलाई दो हज़ार तेईस में शुरू हुआ।",
 "पूरा प्रोजेक्ट, जयनगर बिजलपुरा बर्दीबास, अड़सठ दशमलव सात दो किलोमीटर। और इसका पूरा ख़र्च, भारत सरकार ने उठाया।",
 "अगला फ़ेज़, बिजलपुरा से बर्दीबास तक।",
 "ट्रेन में सत्रह एल एच बी कोच हैं, आठ एसी, और सात स्लीपर।",
 "हर सोमवार शाम पाँच बजकर पचास मिनट पर अयोध्या से, और मंगलवार दोपहर बारह बजकर चालीस मिनट पर जनकपुर, नेपाल के समय से। वापसी, हर शनिवार।",
 "याद रखिए, छह सौ चार किलोमीटर, जयनगर कुर्था लाइन दो हज़ार बाईस, नेपाल का पहला स्टेशन इनरवा, और उन्नीस सौ पचास की संधि।",
 "एग्ज़ाम क्वेश्चन! नेपाल की सीमा, इंडिया के कितने राज्यों से लगती है?",
 "सही जवाब, पाँच! उत्तराखंड, उत्तर प्रदेश, बिहार, वेस्ट बंगाल, और सिक्किम।",
 "सब्सक्राइब, द स्मार्ट स्टडी इंडिया!",
 "फ़ॉलो, द स्मार्ट स्टडी इंडिया!",                       # 27 — Short ending (same clip as the remake reel)
]

SCREEN = [
 "INDIA → NEPAL · na flight, na bus…",
 "ab seedhi TRAIN!",
 "SARYU-KAMALA EXPRESS · poori kahani + exam points",
 "Launch: 23 Nov 2026 · India–Nepal ke PMs ne milkar (virtually)",
 "Regular service: 28 Nov 2026 se · Train no. 15596 / 15595",
 "Naam = 2 nadiyan: SARYU (Ayodhya) + KAMALA (Janakpur)",
 "Ayodhya — Shri Ram ki janmabhoomi · Janakpur — Mata Sita ki janmabhoomi",
 "Ayodhya Cantt → Janakpur Dham · 604 km · ~19 ghante",
 "UP → Bihar → Nepal · 10 stops",
 "Ayodhya Dham · Mankapur · Basti · Gorakhpur · Narkatiaganj",
 "Raxaul · Sitamarhi · Shisho · Madhubani · Jaynagar",
 "India ka aakhri station: JAYNAGAR (Madhubani, Bihar)",
 "Jaynagar → 3 km → BORDER → INARWA (Nepal ka pehla station)",
 "VISA ✗ · Passport ya Voter ID kaafi · 1950 Treaty of Peace & Friendship",
 "EXAM POINT · Jaynagar–Kurtha · 34.9 km · India–Nepal ka 1st broad gauge passenger link",
 "Shuru: 2 April 2022",
 "Pehle yahan NARROW gauge line thi → ab BROAD gauge",
 "Phase 2: Kurtha → Bijalpura · 17.3 km · July 2023",
 "Poora project: Jaynagar–Bijalpura–Bardibas · 68.72 km · poora kharcha INDIA ka",
 "Agla phase: Bijalpura → BARDIBAS",
 "17 LHB coaches · 8 AC + 7 Sleeper",
 "Har MONDAY 5:50 PM Ayodhya se → Tuesday 12:40 PM Janakpur (Nepal time) · Wapsi: har SATURDAY",
 "YAAD RAKHO: 604 km · Jaynagar–Kurtha (2022) · Inarwa · 1950 Treaty",
 "Exam Q: Nepal ki seema India ke kitne rajyon se lagti hai? A 4 B 5 C 6 D 7",
 "Sahi jawab: B) 5 — Uttarakhand · UP · Bihar · West Bengal · Sikkim",
 "Subscribe — The Smart Study India",
 "Follow @thesmartstudyindia",
]
assert len(SCREEN) == len(PARLER)
LINES = list(zip(SCREEN, PARLER))   # Kokoro fallback reads the same Hindi

# Pause after a line (1-based; default 0.25). Hook beat, section breaks, 5.6 s timer after the exam question.
GAPS = {1: 0.3, 2: 0.6, 3: 0.5, 7: 0.5, 12: 0.4, 14: 0.5, 20: 0.5, 22: 0.5, 23: 0.4, 24: 5.6, 25: 0.4}
GAPS_SHORT = {24: 0.6, 15: 0.5, 8: 0.4}

# Both videos from one story (studio/build.py): the 9:16 Short uses these lines, the 16:9 YouTube video all of 1–26.
CUTS = {"short": [1, 2, 3, 8, 13, 15, 24, 27],
        "long": list(range(1, 27))}
