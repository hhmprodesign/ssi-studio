"""Indic Parler-TTS voice-over — runs ON GITHUB (workflow studio-voice.yml), never in the chat workspace
(it can't reach Hugging Face). Model: ai4bharat/indic-parler-tts (Apache-2.0, gated → repo secret HF_TOKEN).

For every episode folder that has voice_request.json, makes one WAV per line of script.PARLER into
<episode>/voice/NN.wav and writes voice/manifest.json (text + speaker + hash). Episodes whose manifest already
matches the script are skipped, so re-running is cheap.

Each line is checked: if the clip is far too short/long for its text (Parler sometimes cuts off or babbles),
it is retried with other seeds. A line that still fails is left out of the manifest, and make_vo.py then
falls back to Kokoro for the whole episode (see README → Voice engines)."""
import glob, hashlib, json, os, shutil, sys, tempfile, time
import numpy as np, soundfile as sf

ROOT = os.path.dirname(os.path.abspath(__file__))
# Our names for the approved voices (renamed 22 Nov 2026 at Harsh's request: aman → rudra, rani → parvati).
# The model picks a voice by the name INSIDE the description ("Aman speaks…", "Rani speaks…") — those are the
# model's own speaker names, so they must stay exactly as they are or the voice changes. Only the keys are ours.
SPEAKERS = {
    "rudra": "Aman speaks in a deep, calm and authoritative tone at a moderate pace, like a documentary narrator. The recording is very clear and close-up, with no background noise.",
    "parvati": "Rani speaks in a warm, clear and confident tone at a moderate pace. The recording is very clear and close-up, with no background noise.",
    # Harsh picked this as "3 excited option" on 17 Dec 2026 (Geminids) — same Rani voice, dramatic storyteller style.
    "parvati_excited": "Rani speaks in a dramatic, thrilling and expressive tone, like a storyteller revealing a big secret, at a fast pace with strong emphasis. The recording is very clear and close-up, with no background noise.",
}


def text_hash(text, desc, seed):
    return hashlib.sha1(f"{text}\n{desc}\n{seed}".encode()).hexdigest()[:12]


def plausible(sec, text):
    """Rough check: Hindi narration ≈ 11–24 characters per second."""
    n = len(text.replace(" ", ""))
    return n / 24 <= sec <= max(n / 9, 1.2) + 1.0


def episodes():
    for req in sorted(glob.glob(os.path.join(ROOT, "episodes", "*", "voice_request.json"))):
        yield os.path.dirname(req), json.load(open(req))


# ---- Parallel runs (26 Nov 2026) -------------------------------------------------------------------------------
# On a GitHub CPU runner Parler needs ~12 s of compute per 1 s of voice, and the cost grows with total length, so a
# 28-line YouTube script took ~25 min one line after another. The workflow now splits the NEW lines across parallel
# jobs ("shards"):  --plan → how many shards;  --shard K/N → make shard K's lines into a folder;  --merge DIR → put
# all made clips into the episodes + write manifests.  Running with no arguments does all three in one go.
CHARS_PER_SHARD = 500      # ≈ 6 min of compute per shard (~15 chars per second of voice × 12 s per second)
MAX_SHARDS = 6             # private repo: every shard also pays ~1–2 min setup out of the 2,000 free minutes


def load():
    """Every episode with a voice request: (ep, texts, desc, seed, manifest file, old clips by hash)."""
    todo = []
    for ep, req in episodes():
        sys.path.insert(0, ep)
        import importlib, script  # noqa
        importlib.reload(script); sys.path.pop(0)
        texts = getattr(script, "PARLER", None)
        if not texts:
            print(f"skip {ep}: script.py has no PARLER list"); continue
        desc = SPEAKERS.get(req["speaker"], req["speaker"]); seed = int(req.get("seed", 7))
        man_f = os.path.join(ep, "voice", "manifest.json")
        old = json.load(open(man_f)) if os.path.exists(man_f) else {"lines": []}
        old_h = {x["hash"]: x for x in old["lines"]}
        todo.append((ep, texts, desc, seed, man_f, old_h))
    return todo


def pending(todo):
    """Lines with no reusable clip yet, one entry per unique hash, in a fixed order (same on every job)."""
    out = {}
    for ep, texts, desc, seed, man_f, old_h in todo:
        for text in texts:
            h = text_hash(text, desc, seed)
            if h in old_h and os.path.exists(os.path.join(ep, "voice", old_h[h]["file"])):
                continue
            out.setdefault(h, {"hash": h, "text": text, "desc": desc, "seed": seed, "ep": os.path.basename(ep)})
    return sorted(out.values(), key=lambda x: (-len(x["text"]), x["hash"]))


def split(lines, n):
    """Longest line first into the least-loaded shard → shards finish at about the same time."""
    shards = [[] for _ in range(n)]; load_ = [0] * n
    for x in lines:
        k = load_.index(min(load_)); shards[k].append(x); load_[k] += len(x["text"])
    return shards


def output(**kv):
    if os.getenv("GITHUB_OUTPUT"):
        with open(os.environ["GITHUB_OUTPUT"], "a") as f:
            for k, v in kv.items():
                f.write(f"{k}={v}\n")


def make(lines, out_dir):
    """Generate each line into out_dir/<hash>.wav (+ <hash>.json with its length)."""
    import torch
    from parler_tts import ParlerTTSForConditionalGeneration
    from transformers import AutoTokenizer
    torch.set_num_threads(os.cpu_count() or 4)
    name = "ai4bharat/indic-parler-tts"
    model = ParlerTTSForConditionalGeneration.from_pretrained(name).eval()
    tok = AutoTokenizer.from_pretrained(name)
    dtok = AutoTokenizer.from_pretrained(model.config.text_encoder._name_or_path)
    sr = model.config.sampling_rate
    os.makedirs(out_dir, exist_ok=True)
    for x in lines:
        text, desc, seed, h = x["text"], x["desc"], x["seed"], x["hash"]
        for s in (seed, seed + 101, seed + 202):
            t0 = time.time(); torch.manual_seed(s)
            d = dtok(desc, return_tensors="pt"); p = tok(text, return_tensors="pt")
            with torch.no_grad():
                a = model.generate(input_ids=d.input_ids, attention_mask=d.attention_mask,
                                   prompt_input_ids=p.input_ids, prompt_attention_mask=p.attention_mask)
            a = a.cpu().numpy().squeeze().astype(np.float32); sec = len(a) / sr
            print(f"{x['ep']} {h} seed {s}: {sec:.1f}s ({time.time() - t0:.0f}s)", flush=True)
            if plausible(sec, text):
                sf.write(os.path.join(out_dir, f"{h}.wav"), a, sr)
                json.dump({"sec": round(sec, 2), "sr": sr}, open(os.path.join(out_dir, f"{h}.json"), "w"))
                break
        else:
            print(f"!! {x['ep']} {h} failed all seeds — make_vo.py will fall back to Kokoro", flush=True)


def merge(todo, made_dir):
    """Put reused + newly made clips in line order as NN.wav and write each manifest."""
    for ep, texts, desc, seed, man_f, old_h in todo:
        vdir = os.path.dirname(man_f)
        os.makedirs(vdir, exist_ok=True)
        # Park every reusable old clip under a unique name first, so a clip that moves to a new line number can
        # never be overwritten by (or overwrite) a freshly made clip with the same NN.wav name (bug 24 Nov 2026).
        for h, x in old_h.items():
            src = os.path.join(vdir, x["file"])
            if os.path.exists(src) and not x["file"].startswith("_old_"):
                os.replace(src, os.path.join(vdir, f"_old_{h}.wav")); x["file"] = f"_old_{h}.wav"
        lines, sr = [], None
        for i, text in enumerate(texts, 1):
            h = text_hash(text, desc, seed); f = f"{i:02d}.wav"
            if h in old_h and os.path.exists(os.path.join(vdir, old_h[h]["file"])):
                x = dict(old_h[h])
                move = os.replace if x["file"].startswith("_old_") else shutil.copyfile
                move(os.path.join(vdir, x["file"]), os.path.join(vdir, f))
                x["file"] = f; x["i"] = i                      # line number may have changed too
                old_h[h]["file"] = f                           # same line used twice → later copies reuse this one
                lines.append(x); continue
            new = os.path.join(made_dir, f"{h}.wav")
            if os.path.exists(new):
                info = json.load(open(os.path.join(made_dir, f"{h}.json"))); sr = info["sr"]
                shutil.copyfile(new, os.path.join(vdir, f))
                lines.append({"i": i, "file": f, "text": text, "hash": h, "sec": info["sec"]})
            else:
                print(f"!! {os.path.basename(ep)} {f}: no clip — make_vo.py will fall back to Kokoro", flush=True)
        for f in glob.glob(os.path.join(vdir, "_old_*.wav")):     # clips no line uses any more
            os.remove(f)
        if sr is None:
            sr = json.load(open(man_f)).get("sr", 44100) if os.path.exists(man_f) else 44100
        json.dump({"engine": "indic-parler-tts", "speaker": desc, "seed": seed, "sr": sr, "lines": lines},
                  open(man_f, "w"), ensure_ascii=False, indent=1)
        print(f"{os.path.basename(ep)}: {len(lines)}/{len(texts)} lines voiced")


def arg(flag):
    return sys.argv[sys.argv.index(flag) + 1] if flag in sys.argv else None


def main():
    todo = load(); todo_lines = pending(todo)
    if "--check" in sys.argv or "--plan" in sys.argv:      # cheap first job: skip the install when nothing changed
        chars = sum(len(x["text"]) for x in todo_lines)
        n = max(1, min(MAX_SHARDS, -(-chars // CHARS_PER_SHARD), len(todo_lines)))
        print(f"{len(todo_lines)} new lines to voice ({chars} chars) → {n} parallel job(s)" if todo_lines
              else "all voices up to date")
        output(needed="true" if todo_lines else "false", shards=json.dumps(list(range(n))))
        return
    if arg("--shard"):                                      # e.g. --shard 2/4 --out made/
        k, n = map(int, arg("--shard").split("/"))
        mine = split(todo_lines, n)[k]
        print(f"shard {k + 1}/{n}: {len(mine)} lines, {sum(len(x['text']) for x in mine)} chars", flush=True)
        if mine:
            make(mine, arg("--out") or "made")
        return
    if arg("--merge"):                                      # --merge made/
        merge(todo, arg("--merge")); return
    if not todo_lines:                                      # no arguments: everything in one process
        print("all voices up to date"); return
    with tempfile.TemporaryDirectory() as tmp:
        make(todo_lines, tmp); merge(todo, tmp)


if __name__ == "__main__":
    main()
