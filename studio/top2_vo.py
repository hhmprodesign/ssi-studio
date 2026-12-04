"""Daily "Top 2 MCQ" Reel voice (ca-agent, since 4 Dec 2026): the night's 1–2 quiz questions in Parvati's voice.

ca-agent (private) sends only the question text (never the answer) via repository_dispatch "top2-voice";
.github/workflows/top2-voice.yml runs this, commits top2/<day>/q1.wav (q2.wav) to the `top2-voice` branch and
starts ca-agent's "Top 2 MCQ Reel" render. Hooks and end lines are recorded once and live in ca-agent.

    python studio/top2_vo.py --day 2026-12-05 --lines '["Question one. …", "Question two. …"]' --out top2/2026-12-05
"""
import argparse, json, os, shutil, sys, tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import parler_vo  # noqa: E402

SEED = 7


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--day", required=True)
    ap.add_argument("--lines", required=True, help="JSON list of 1–2 question lines")
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    lines = json.loads(a.lines)[:2]
    desc = parler_vo.SPEAKERS["parvati"]
    todo = [{"ep": f"top2-{a.day}", "text": t, "desc": desc, "seed": SEED, "hash": parler_vo.text_hash(t, desc, SEED)}
            for t in lines]
    tmp = tempfile.mkdtemp()
    parler_vo.make(todo, tmp)
    os.makedirs(a.out, exist_ok=True)
    made = []
    for i, x in enumerate(todo, 1):
        src = os.path.join(tmp, f"{x['hash']}.wav")
        if os.path.exists(src):
            shutil.copyfile(src, os.path.join(a.out, f"q{i}.wav"))
            made.append(i)
    json.dump({"day": a.day, "speaker": "parvati", "lines": lines, "made": made},
              open(os.path.join(a.out, "manifest.json"), "w"), ensure_ascii=False, indent=1)
    print(f"top2 {a.day}: {len(made)}/{len(lines)} lines voiced")
    if len(made) != len(lines):
        sys.exit(1)


if __name__ == "__main__":
    main()
