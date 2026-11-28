"""Shared voice-over maker. Run from an episode folder that has script.py:
    python ../../make_vo.py                      # default preset (male_energetic)
    python ../../make_vo.py --voice female_energetic
    python ../../make_vo.py --engine parler       # use the Indic Parler-TTS clips made on GitHub (voice/)
Writes out/voiceover.wav and timing.json. Presets: see voices.py.
Script lines: Hindi in Devanagari; [[...]] = exact IPA for words the Hindi voice gets wrong.

Engines (21 Nov 2026): --engine auto (default) uses voice/NN.wav from Indic Parler-TTS when voice/manifest.json
matches script.PARLER exactly; otherwise it FALLS BACK to Kokoro (--voice preset, default male_deep for
fallbacks) and says why. --engine kokoro forces Kokoro; --engine parler fails instead of falling back."""
import os, re, sys, json, argparse
import numpy as np, soundfile as sf
STUDIO = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, STUDIO); sys.path.insert(0, os.getcwd())
import paths, voices
import script
from script import LINES

ap = argparse.ArgumentParser(); ap.add_argument("--voice", default=voices.DEFAULT, choices=sorted(voices.PRESETS))
ap.add_argument("--gap", type=float, default=0.25)
ap.add_argument("--engine", default="auto", choices=["auto", "parler", "kokoro"])
ap.add_argument("--speed", type=float, default=None, help="override the preset speed (e.g. 1.05 for name-heavy scripts)")
args = ap.parse_args()


def parler_clips():
    """Return (list of (audio, sr), speaker) if voice/ matches script.PARLER, else (None, reason)."""
    texts = getattr(script, "PARLER", None)
    if not texts:
        return None, "script.py has no PARLER list"
    if len(texts) != len(LINES):
        return None, f"PARLER has {len(texts)} lines but LINES has {len(LINES)}"
    if not os.path.exists("voice/manifest.json"):
        return None, "no voice/manifest.json yet (GitHub voice run not done or failed)"
    man = json.load(open("voice/manifest.json"))
    got = {x["i"]: x for x in man["lines"]}
    from parler_vo import text_hash
    clips = []
    for i, t in enumerate(texts, 1):
        x = got.get(i)
        if not x or x["hash"] != text_hash(t, man["speaker"], man["seed"]):
            return None, f"line {i} missing or out of date in voice/ (script changed after the GitHub run?)"
        a, sr = sf.read(os.path.join("voice", x["file"]), dtype="float32")
        clips.append((a, sr))
    return clips, man["speaker"][:40]


clips, why = (None, "forced kokoro") if args.engine == "kokoro" else parler_clips()
if clips is None and args.engine == "parler":
    sys.exit(f"Parler voice not usable: {why}")
if clips is not None:
    os.makedirs("out", exist_ok=True)
    sr = clips[0][1]
    t, parts, timing = 0.3, [np.zeros(int(0.3 * sr), np.float32)], []
    for i, ((a, _), (scr, _)) in enumerate(zip(clips, LINES)):
        timing.append({"i": i + 1, "start": round(t, 2), "end": round(t + len(a) / sr, 2), "screen": scr})
        gap = getattr(script, "GAPS", {}).get(i + 1, args.gap)     # optional per-line pause after line i+1
        parts += [a, np.zeros(int(gap * sr), np.float32)]
        t += len(a) / sr + gap
    sf.write("out/voiceover_raw.wav", np.concatenate(parts), sr)
    import subprocess
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", "out/voiceover_raw.wav", "-af", voices.GENTLE,
                    "out/voiceover.wav"], check=True)
    json.dump(timing, open("timing.json", "w"), ensure_ascii=False, indent=1)
    open("out/voice.txt", "w").write("parler: " + why + "\n")
    for x in timing:
        print(f'{x["i"]}. {x["start"]:5.1f}-{x["end"]:5.1f}s  {x["screen"]}')
    print("engine: indic-parler-tts |", why, "| total", round(t, 1), "s")
    sys.exit(0)

if args.engine == "auto":
    print(f"FALLBACK to Kokoro ({args.voice}): {why}")
from kokoro_onnx import Kokoro
k = Kokoro(paths.KOKORO_MODEL, paths.KOKORO_VOICES)
style = voices.style(k, args.voice); speed = args.speed or voices.PRESETS[args.voice]["speed"]


def hindi_ph(text):
    """Phonemize Hindi. Fixes (21 Nov 2026): "।" was dropped (no pause between sentences, or read as
    "purn viram" next to [[...]]) -> use "."; ड़/ढ़ came out as "r." / "r.ʰ" and the dot made the voice stop
    in the middle of the word -> retroflex flap ɽ."""
    ph = k.tokenizer.phonemize(text.replace("।", "."), "hi")
    return ph.replace("r.ʰ", "ɽʰ").replace("r.h", "ɽʰ").replace("r.", "ɽ").strip()


def speak(vo):
    parts = re.split(r"\[\[(.*?)\]\]", vo)
    ph = " ".join(p.strip() if i % 2 else hindi_ph(p) for i, p in enumerate(parts) if p.strip())
    ph = re.sub(r"\s+([.,!?])", r"\1", ph)
    return k.create(ph, voice=style, speed=speed, is_phonemes=True)


os.makedirs("out", exist_ok=True)
sr = 24000
t, parts, timing = 0.3, [np.zeros(int(0.3 * sr), np.float32)], []
for i, (scr, vo) in enumerate(LINES):
    s, sr = speak(vo)
    timing.append({"i": i + 1, "start": round(t, 2), "end": round(t + len(s) / sr, 2), "screen": scr})
    gap = getattr(script, "GAPS", {}).get(i + 1, args.gap)         # same per-line pauses as the Parler path
    parts += [s.astype(np.float32), np.zeros(int(gap * sr), np.float32)]
    t += len(s) / sr + gap
sf.write("out/voiceover_raw.wav", np.concatenate(parts), sr)
voices.postprocess("out/voiceover_raw.wav", "out/voiceover.wav", args.voice, sr)
json.dump(timing, open("timing.json", "w"), ensure_ascii=False, indent=1)
open("out/voice.txt", "w").write(args.voice + "\n")
for x in timing:
    print(f'{x["i"]}. {x["start"]:5.1f}-{x["end"]:5.1f}s  {x["screen"]}')
print("voice:", args.voice, "| total", round(t, 1), "s")
