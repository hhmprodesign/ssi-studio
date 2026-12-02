# Bill → Kanoon: how a bill becomes law, told through the live Constitution (132nd Amendment) Bill, 2026.
# Hook "Lok Sabha ne bill PAAS kar diya… par abhi ye kanoon NAHI bana!" + Rudra voice picked by Harsh 2 Dec 2026.
# One story → Short (9:16) + YouTube (16:9). Process + numbers only: no parties, no politician names.
# Facts (checked 2 Dec 2026):
#   1 Dec 2026: Lok Sabha passed the Constitution (132nd Amendment) Bill by division, 363 ayes / 166 noes (AIR
#     newsonair; also PTI/Pioneer, Utkarsh). 2/3 of 529 voting = 352.67 → 353 needed (Pioneer: "at least 353").
#     Delimitation (Second) Bill + UT Laws (Amendment) Second Bill passed by voice vote (AIR).
#   Introduced 30 Nov 2026 (special sitting); Rajya Sabha takes it up from 2 Dec (delimitation.in, news reports).
#   April 2026: 131st Amendment Bill failed 17 Apr, 298 ayes / 230 noes (AIR, Wikipedia, Organiser).
#   Art. 368(2): special majority in EACH House (majority of total membership + 2/3 of present & voting);
#     proviso: changes to "representation of States in Parliament" need ratification by at least half the State
#     legislatures (Insights, Organiser, delimitation.in, TNPSC Thervupettagam). No joint sitting (Art. 108) for
#     amendment bills. President "shall give assent" — made obligatory by the 24th Amendment, 1971.
#   Readings: introduction = 1st reading; consideration + clause-by-clause = 2nd; passing = 3rd (Lok Sabha rules).
# Quiz: President's assent to a Constitution Amendment Bill made compulsory by? → B 24th (1971). Trap: A 42nd.
# Lines in story order so story.py can own them by number; Short variants sit next to their long twins.
PARLER = [
 'लोकसभा ने बिल पास कर दिया… पर अभी ये कानून नहीं बना!',   # 1 both
 'एक दिसंबर को लोकसभा ने संविधान का एक सौ बत्तीसवां संशोधन विधेयक पास किया।',   # 2 long
 'तीन सौ तिरसठ वोट पक्ष में… एक सौ छियासठ विपक्ष में।',   # 3 both
 'दो-तिहाई के लिए चाहिए थे तीन सौ तिरपन… यानी दस वोट ज़्यादा!',   # 4 both
 'जबकि अप्रैल में ऐसा ही बिल दो सौ अट्ठानवे वोट पर गिर गया था।',   # 5 long
 'साथ ही डिलिमिटेशन और यूनियन टेरिटरीज़ वाले दो बिल ध्वनि मत से पास हुए।',   # 6 long
 'तो एक बिल कानून कैसे बनता है? पूरा सफ़र देखिए।',   # 7 long
 'पहला कदम… बिल सदन में पेश होता है। इसे पहला वाचन कहते हैं।',   # 8 long
 'दूसरा कदम… बहस, फिर हर धारा पर अलग वोट और संशोधन।',   # 9 long
 'तीसरा कदम… पूरे बिल पर आख़िरी वोट।',   # 10 long
 'पेश होना… बहस… और वोटिंग। लोकसभा में तीनों कदम पूरे।',   # 11 short
 'आम बिल साधारण बहुमत से पास होता है… पर संविधान संशोधन को चाहिए विशेष बहुमत।',   # 12 long
 'यानी सदन की कुल सदस्यता का बहुमत… और वोट करने वालों का दो-तिहाई।',   # 13 long
 'अब बारी राज्यसभा की… वहां भी यही कदम, यही दो-तिहाई बहुमत।',   # 14 both
 'और संविधान संशोधन पर दोनों सदनों की संयुक्त बैठक नहीं हो सकती।',   # 15 long
 'फिर कम से कम आधे राज्यों की विधानसभाओं की मंज़ूरी… क्योंकि संसद में राज्यों का प्रतिनिधित्व बदल रहा है।',   # 16 long
 'फिर कम से कम आधे राज्यों की विधानसभाओं की मंज़ूरी।',   # 17 short
 'आख़िर में राष्ट्रपति की मंज़ूरी… और तब ये बनेगा कानून!',   # 18 both
 'संविधान संशोधन बिल पर राष्ट्रपति मना नहीं कर सकते… फिर ये गज़ट में छपता है।',   # 19 long
 'तो लोकसभा पार… पर राज्यसभा, राज्य और राष्ट्रपति अभी बाकी!',   # 20 both
 'एग्ज़ाम क्वेश्चन! संविधान संशोधन बिल पर राष्ट्रपति की मंज़ूरी किस संशोधन ने अनिवार्य की? बयालीसवां, चौबीसवां, चौवालीसवां, या छियासीवां?',   # 21 long
 'एग्ज़ाम क्वेश्चन! संविधान संशोधन बिल पर राष्ट्रपति की मंज़ूरी किस संशोधन ने अनिवार्य की?',   # 22 short
 'कमेंट योर आन्सर!',   # 23 short
 'सही जवाब, चौबीसवां संशोधन, उन्नीस सौ इकहत्तर!',   # 24 long
 'सब्सक्राइब, द स्मार्ट स्टडी इंडिया!',   # 25 long
 'फ़ॉलो, द स्मार्ट स्टडी इंडिया!',   # 26 short
]
SCREEN = [
 'Lok Sabha ne bill PAAS kar diya… par abhi ye KANOON NAHI bana!',
 '1 Dec 2026 · Constitution (132nd Amendment) Bill',
 '363 vs 166',
 '2/3 ke liye chahiye 353 → 363 PAAR!',
 'April 2026: 298 vs 230 → FAIL',
 'Delimitation (2nd) + UT Laws (Amdt.) 2nd Bill → Dhwani mat se PAAS',
 'Bill → Kanoon: poora safar',
 'Step 1: Bill PESH — First Reading (30 Nov)',
 'Step 2: Bahas + clause-by-clause — Second Reading',
 'Step 3: Final vote — Third Reading (1 Dec)',
 'Pesh → Bahas → Vote: Lok Sabha DONE!',
 'Aam bill: Simple majority | Samvidhan sanshodhan: SPECIAL majority',
 'Kul sadasyata ka bahumat + present & voting ka 2/3 (Art. 368)',
 'Step 4: Rajya Sabha — wahi steps, wahi 2/3',
 'Amendment Bill par Joint Sitting (Art. 108) NAHI',
 'Step 5: Kam se kam AADHE rajyon ki Vidhan Sabha',
 'Step 5: Kam se kam AADHE rajyon ki Vidhan Sabha',
 'Step 6: Rashtrapati ki manzoori → KANOON!',
 'Rashtrapati mana NAHI kar sakte → Gazette',
 'Lok Sabha DONE → Rajya Sabha · Rajya · Rashtrapati BAAKI',
 'Exam Q: Amendment Bill par President ki assent kis Amendment ne compulsory ki? A 42nd B 24th C 44th D 86th',
 'Exam Q: Amendment Bill par President ki assent kis Amendment ne compulsory ki? A 42nd B 24th C 44th D 86th',
 'Comment your answer!',
 'Sahi jawab: B) 24th Amendment (1971)',
 'Subscribe — The Smart Study India',
 'Follow @thesmartstudyindia',
]
assert len(SCREEN) == len(PARLER)
LINES = list(zip(SCREEN, PARLER))
GAPS = {1: 0.5, 4: 0.4, 7: 0.4, 10: 0.3, 13: 0.3, 19: 0.4, 20: 0.4, 21: 5.6, 24: 0.4}
GAPS_SHORT = {1: 0.4, 4: 0.3, 20: 0.3, 22: 0.3, 23: 0.6}
CUTS = {"short": [1, 3, 4, 11, 14, 17, 18, 20, 22, 23, 26],
        "long": [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 12, 13, 14, 15, 16, 18, 19, 20, 21, 24, 25]}
