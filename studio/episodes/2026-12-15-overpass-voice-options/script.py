# Temporary: pronunciation options for the overpass remake (Harsh, 7 Dec 2026: "yahan paanch" + "jaanwaron ko" wrong).
# Line 4 of the remake gets split into two lines (A + B); the picked texts reuse these clips (same text/speaker/seed).
PARLER = [
 "यहाँ पाँच ओवरपास हैं, हर एक पाँच सौ मीटर लंबा।",                                  # A1
 "यहां पांच ओवरपास हैं, हर एक पांच सौ मीटर लंबा।",                                   # A2
 "यहाँ कुल पाँच ओवरपास हैं, हर एक पाँच सौ मीटर लंबा।",                               # A3
 "ऊपर मिट्टी, घास और पेड़, ताकि जानवरों को लगे, ये जंगल ही है।",                       # B1
 "ऊपर मिट्टी, घास और पेड़, ताकि जानवरों को ऐसा लगे, कि ये जंगल ही है।",                 # B2
 "ऊपर मिट्टी, घास और पेड़, ताकि जानवर समझें, ये जंगल ही है।",                          # B3
]
SCREEN = ["A1", "A2", "A3", "B1", "B2", "B3"]
LINES = list(zip(SCREEN, PARLER))
CUTS = {}
