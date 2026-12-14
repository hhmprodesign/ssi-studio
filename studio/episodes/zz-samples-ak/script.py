# Temporary pronunciation samples (delete before PR)
PARLER = [
 'ए के फ़ोर्टी सेवन की फ़ैमिली।',        # 1 AK-47 a
 'एके फ़ॉर्टी-सेवन की फ़ैमिली।',         # 2 AK-47 b
 'ए.के. सैंतालीस की फ़ैमिली।',            # 3 AK-47 c (Hindi number)
 'एके-सैंतालीस की फ़ैमिली।',              # 4 AK-47 d
 'ये है ए के टू ज़ीरो थ्री।',             # 5 AK-203 a
 'ये है एके टू-ओ-थ्री।',                  # 6 AK-203 b
 'ये है ए.के. दो सौ तीन।',                # 7 AK-203 c (Hindi number)
 'ये है एके टू हंड्रेड थ्री।',            # 8 AK-203 d
 'कलाश्निकोव फ़ैमिली।',                  # 9 Kalashnikov a
 'कलाशनिकोव फ़ैमिली।',                   # 10 Kalashnikov b
 'कलाश्निकॉफ़ फ़ैमिली।',                  # 11 Kalashnikov c
 'कंपनी, आई आर आर पी एल।',               # 12 IRRPL a
 'कंपनी, आई, आर, आर, पी, एल।',           # 13 IRRPL b
 'किस राइफ़ल की जगह लेगी? इंसास।',        # 14 INSAS a
 'किस राइफ़ल की जगह लेगी? इन्सास।',       # 15 INSAS b
 'अव्टोमैट कलाश्निकोवा।',                # 16 Avtomat a
 'अवतोमात कलाशनिकोवा।',                  # 17 Avtomat b
]
SCREEN = [str(i+1) for i in range(len(PARLER))]
LINES = list(zip(SCREEN, PARLER))
