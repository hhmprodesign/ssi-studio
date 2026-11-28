"""Saved voice presets for studio videos (Kokoro, free, offline) — approved by Harsh on 20 Nov 2026.

  male_energetic    "M3": 70% hm_omega + 30% hm_psi, 15% faster, +3% pitch, punchy processing
  female_energetic  "F3": 50% hf_alpha + 50% hf_beta, 15% faster, +2% pitch, punchy processing
  male_deep         "deep male" (21 Nov 2026): 70% hm_psi + 30% hm_omega, 8% faster, NO pitch shift, gentle EQ/compression.
                    Clearer than M3/F3 (their asetrate pitch lift + fast compressor sounded shaky).
  male_calm         the original voice of the first videos (hm_omega, normal speed, no processing)

Pitch is raised without changing length, so timing.json stays correct after processing."""
import subprocess

PRESETS = {
    "male_energetic":   {"blend": {"hm_omega": 0.7, "hm_psi": 0.3}, "speed": 1.15, "pitch": 1.03, "punch": True},
    "female_energetic": {"blend": {"hf_alpha": 0.5, "hf_beta": 0.5}, "speed": 1.15, "pitch": 1.02, "punch": True},
    "male_hype": {"blend": {"hm_omega": 0.6, "hm_psi": 0.4}, "speed": 1.22, "pitch": 1.05, "punch": True},   # good-news / announcement energy
    "male_deep": {"blend": {"hm_psi": 0.7, "hm_omega": 0.3}, "speed": 1.08, "pitch": 1.0, "punch": False, "gentle": True},  # clear, no pitch shift (21 Nov 2026)
  "male_calm":        {"blend": {"hm_omega": 1.0}, "speed": 1.0, "pitch": 1.0, "punch": False},
}
DEFAULT = "male_deep"  # also the Kokoro fallback when Parler voices are missing (21 Nov 2026)

GENTLE = ("highpass=f=70,equalizer=f=2500:t=q:w=1.5:g=2.5,equalizer=f=180:t=q:w=1:g=1.5,"
          "acompressor=threshold=-18dB:ratio=2.5:attack=20:release=250:makeup=2,alimiter=limit=0.95")

PUNCH = ("highpass=f=80,equalizer=f=3000:t=q:w=1.2:g=4,equalizer=f=200:t=q:w=1:g=2,"
         "acompressor=threshold=-20dB:ratio=4:attack=5:release=60:makeup=4,alimiter=limit=0.95")


def style(kokoro, name):
    p = PRESETS[name]
    return sum(kokoro.get_voice_style(v) * w for v, w in p["blend"].items())


def postprocess(wav_in, wav_out, name, sr=24000):
    """Pitch lift (same length) + punchy EQ/compression, as approved."""
    p = PRESETS[name]
    chain = []
    if p["pitch"] != 1.0:
        chain.append(f"asetrate={sr}*{p['pitch']},aresample={sr},atempo=1/{p['pitch']}")
    if p["punch"]:
        chain.append(PUNCH)
    if p.get("gentle"):
        chain.append(GENTLE)
    if not chain:
        import shutil; shutil.copyfile(wav_in, wav_out); return
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", wav_in, "-af", ",".join(chain), wav_out], check=True)
