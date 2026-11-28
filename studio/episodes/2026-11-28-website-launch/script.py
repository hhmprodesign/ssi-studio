# Website launch reel — shows thesmartstudyindia.com features on a phone (Instagram Reel, 9:16 only).
# Script v2 (more English, Hinglish mix) approved by Harsh 27 Nov 2026: hook "Reel dekh li… now where to PRACTICE?", line 2 "Launching… The Smart Study India website!", line 5b.
# Every feature named is live on the site: daily MCQs with source,
# one-at-a-time quiz, timed mock test, progress/streak, wrong-answer revision, Important Days, Who is Who, no login, free.
PARLER = [
 "रील देख ली… नाउ व्हेयर टू प्रैक्टिस?",
 "लॉन्चिंग… द स्मार्ट स्टडी इंडिया वेबसाइट!",
 "डेली करंट अफ़ेयर्स एम सी क्यूज़… हर क्वेश्चन के साथ उसका सोर्स।",
 "प्रैक्टिस वन बाय वन… या टेक अ टाइम्ड मॉक टेस्ट।",
 "रॉन्ग आन्सर्स का रिवीज़न… प्लस योर डेली स्ट्रीक।",
 "प्लस, इम्पॉर्टेंट डेज़, और हू इज़ हू भी।",
 "नो लॉगिन, नो फ़ीस, बिल्कुल फ़्री!",
 "वेबसाइट अभी न्यू है… व्हाट शुड वी ऐड? कमेंट योर सजेशन!",
 "लिंक इन बायो। फ़ॉलो, द स्मार्ट स्टडी इंडिया!",
]
SCREEN = [
 "Reel dekh li… now where to PRACTICE?",
 "Launching… The Smart Study India website!",
 "Daily current affairs MCQs… har question ke saath uska source",
 "Practice one by one… ya take a timed mock test",
 "Wrong answers ka revision… plus your daily streak",
 "Plus Important Days aur Who is Who bhi",
 "No login, no fees — bilkul FREE",
 "Website abhi new hai… what should we add? Comment your suggestion",
 "Link in bio · Follow @thesmartstudyindia",
]
assert len(SCREEN) == len(PARLER)
LINES = list(zip(SCREEN, PARLER))
GAPS = {1: 0.4, 2: 0.4, 7: 0.4, 8: 0.4}
CUTS = {"short": list(range(1, 10))}
