"""Make the voice-over (Kokoro hm_omega) + timing.json from script.py. Run: python make_vo.py"""
import os, re, sys, json, numpy as np, soundfile as sf
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, "..", ".."))
import paths
from script import LINES
from kokoro_onnx import Kokoro
VOICE, SPEED, GAP = "hm_omega", 1.0, 0.25
os.makedirs(os.path.join(HERE, "out"), exist_ok=True)
k = Kokoro(paths.KOKORO_MODEL, paths.KOKORO_VOICES)
sr = 24000
t, parts, timing = 0.3, [np.zeros(int(0.3 * sr), np.float32)], []
def speak(vo):
    """Text in Devanagari; [[...]] = exact pronunciation (IPA) for words the Hindi voice gets wrong."""
    if "[[" not in vo:
        return k.create(vo, voice=VOICE, speed=SPEED, lang="hi")
    parts = re.split(r"\[\[(.*?)\]\]", vo)
    ph = " ".join(p.strip() if i % 2 else k.tokenizer.phonemize(p, "hi").strip() for i, p in enumerate(parts) if p.strip())
    return k.create(ph, voice=VOICE, speed=SPEED, is_phonemes=True)


for i, (scr, vo) in enumerate(LINES):
    s, sr = speak(vo)
    timing.append({"i": i + 1, "start": round(t, 2), "end": round(t + len(s) / sr, 2), "screen": scr})
    parts += [s.astype(np.float32), np.zeros(int(GAP * sr), np.float32)]
    t += len(s) / sr + GAP
audio = np.concatenate(parts)
sf.write(os.path.join(HERE, "out", "voiceover.wav"), audio, sr)
json.dump(timing, open(os.path.join(HERE, "timing.json"), "w"), ensure_ascii=False, indent=1)
for x in timing:
    print(f'{x["i"]}. {x["start"]:5.1f}-{x["end"]:5.1f}s  {x["screen"]}')
print("total", round(len(audio) / sr, 1), "s")
