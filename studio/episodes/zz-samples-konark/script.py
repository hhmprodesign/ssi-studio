# Temporary pronunciation samples for "Konark" (delete before the PR).
PARLER = [
 'दस रुपये… कोनार्क का सूर्य मंदिर, ओडिशा!',   # 1 dental न
 'दस रुपये… कोनारक का सूर्य मंदिर, ओडिशा!',   # 2 split vowel
 'दस रुपये… कोणारक का सूर्य मंदिर, ओडिशा!',   # 3 retroflex + split
 'दस रुपये… को-नार्क का सूर्य मंदिर, ओडिशा!',   # 4 hyphen pause
 'दस रुपये… Konark का सूर्य मंदिर, ओडिशा!',   # 5 English letters
]
SCREEN = [''] * len(PARLER)
LINES = list(zip(SCREEN, PARLER))
