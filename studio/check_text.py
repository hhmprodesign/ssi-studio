"""Prove that no words overlap: python3 check_text.py episodes/<ep> short|long
Runs every scene of a cut at 15 fps with the 3D pictures switched off, and compares the logged text boxes (story.TXT) with
each other, the logo, the source line, the quiz card and the screen edges. Needs a story whose text goes through tput()."""
import os, sys
ep, cut = os.path.abspath(sys.argv[1]), sys.argv[2]; os.environ["STUDIO_ASPECT"] = "9:16" if cut == "short" else "16:9"
sys.path[:0] = [os.path.dirname(os.path.abspath(__file__)), ep]
import numpy as np
from PIL import Image
import build, scenes as S, mapkit as mk
sc = build.load(ep + "/script.py", "script"); S.EP_DIR = ep; S.CUT = S.Cut(ep, sc, cut, ep + "/out/" + cut); st = build.load(ep + "/story.py", "story"); S.STORY = st; S.setup_map(ep + "/out"); S.plan_scenes(st)
W, H = S.W, S.H; blank = np.zeros((H, W, 3), np.uint8)
class Off:
    beach = blocks = space = lambda self, *a, **k: blank
st.sea = lambda: Off()
if hasattr(st, "NF"):                                          # photo / footage stories: skip the pictures, keep the text
    st.fit = st.moon = lambda *a, **k: None; st.live = st._photo = st.vframe = lambda *a, **k: None; st.satellite = lambda *a, **k: None; st.framed = st.hero = lambda *a, **k: None; st.blur_bg = lambda: Image.new("RGBA", (W, H))
if hasattr(st, "_bgd"):                                        # stories with a drone world: keep the still photos, skip the 3D
    import importlib
    st2 = build.load(ep + "/story.py", "story2"); st._photo = st2._photo; st._bgd = lambda n: blank
    class World:
        def world(self, *a, **k): return blank
    st.dr = lambda: World()
if hasattr(st, "_hl"): st._photo, st.vframe = (lambda m: (m._photo, m.vframe))(build.load(ep + "/story.py", "story3"))      # still photos are needed for the box positions
st.moon_disc = lambda f: Image.new("RGBA", (560, 560))
lx, ly = mk.LOGO_POS[:2]; fixed = [("LOGO", lx - 45, ly - 45, lx + 45, ly + 45, 1)]
inv = {v: k for k, v in sc.N.items()}; bad = {}; n = 0
own = sorted(s["line"] for s in st.SCENES if s["line"] in S.CUT.lines)
for s in st.SCENES:
    i = s["line"]
    if i not in S.CUT.lines:
        continue
    j = next((x for x in S.CUT.lines[S.CUT.lines.index(i) + 1:] if x in own), None); t0 = S.CUT.start[i] - (.15 if own[0] != i else S.CUT.start[i]); t1 = (S.CUT.start[j] + .05) if j else S.CUT.dur
    src = [("SOURCE",) + ((W / 2 - 420, 1772, W / 2 + 420, 1808) if not st.WIDE else (20, H - 42, 1000, H - 8)) + (1,)] if s.get("src") else []
    fn = getattr(st, {"spring": "spring_", "sky": "sky_", "floor": "floor_", "quiz": "quiz_bg", "open": "open_", "name": "name_", "two": "two_"}.get(inv[i], inv[i]), None)
    if fn is None:
        continue
    for t in np.arange(t0, t1, 1 / 15):
        st.TXT.clear(); img = Image.new("RGBA", (W, H)); fn(img, float(t), 0.0 if i == own[0] else S.CUT.start[i]); n += 1
        bx = [b for b in st.TXT if b[5] > .2] + fixed + src
        for a in range(len(bx)):
            p = bx[a]
            if p[0] != "SOURCE" and (p[1] < 14 or p[2] < 14 or p[3] > W - 14 or p[4] > H - 14):
                bad.setdefault((inv[i], p[0], "EDGE"), []).append(round(float(t), 2))
            for q in bx[a + 1:]:
                if min(p[3], q[3]) - max(p[1], q[1]) > 0 and min(p[4], q[4]) - max(p[2], q[2]) > 0:
                    bad.setdefault((inv[i], p[0], q[0]), []).append(round(float(t), 2))
print(cut, n, "frames checked;", "NO OVERLAPS" if not bad else "")
for k, v in bad.items():
    print("  ", k, f"{v[0]}–{v[-1]} ({len(v)} frames)")
sys.exit(bool(bad))
