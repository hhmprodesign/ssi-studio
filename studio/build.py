"""Build one cut of a studio episode from its story (26 Nov 2026).

    python build.py EPISODE --cut short|long                  → out/<cut>/<episode>-<cut>.mp4
    python build.py EPISODE --cut long preview 3 41.5 90      → out/<cut>/prev/p_*.jpg
    python build.py EPISODE --cut short --sheet               → out/<cut>/sheet.jpg (one frame per scene, for review)
    python build.py EPISODE --cut long --part 1/3              → out/long/part01.mp4 (one slice, video only)
    python build.py EPISODE --cut long --join                  → joins the parts + voice into the final MP4
    python build.py EPISODE --plan                            → JSON: Blender shots each cut needs that are missing

short = 9:16 (Reels / Shorts), long = 16:9 (YouTube). EPISODE = folder name under episodes/ (or a path).
The episode needs script.py (PARLER, GAPS, CUTS) + story.py (SCENES …) + Parler clips in voice/.
Blender train shots are shared assets in assets/b3d/<9x16|16x9>/<shot>.mp4 (+ sprites/) — see README."""
import os, sys, json, glob, subprocess, importlib.util

HERE = os.path.dirname(os.path.abspath(__file__))
ASPECT_OF = {"short": "9:16", "long": "16:9"}
FRAMES = {"hook": 52, "name": 177, "dates": 180, "border": 174}     # frames per Blender shot (blender_train.SHOTS)
CHUNK = 45


def tag(aspect):
    return aspect.replace(":", "x")


def load(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
    return m


def shots_of(story_path):
    """Blender shots used by a story (read without importing the scene library)."""
    import re
    txt = open(story_path).read()
    return sorted(set(re.findall(r'\(\s*"blender"\s*,\s*"([^"]+)"', txt)))


def shots_for_cut(story_path, lines):
    """Blender shots a cut needs: a scene ("blender", shot, LINE, …) is used only if LINE is in that cut."""
    import re
    txt = open(story_path).read()
    out = set()
    for sh, ln in re.findall(r'\(\s*"blender"\s*,\s*"([^"]+)"\s*,\s*(\d+|None)', txt):
        if ln == "None" or int(ln) in lines:
            out.add(sh)
    return sorted(out)


def main():
    a = sys.argv[1:]
    ep = a[0]
    ep = ep if os.path.isdir(ep) else os.path.join(HERE, "episodes", ep)
    ep = os.path.abspath(ep)
    if "--plan" in a:
        script = load(os.path.join(ep, "script.py"), "script")
        need = []
        for cut in script.CUTS:
            asp = ASPECT_OF[cut]
            for sh in shots_for_cut(os.path.join(ep, "story.py"), set(script.CUTS[cut])):
                if not os.path.exists(os.path.join(HERE, "assets", "b3d", tag(asp), sh + ".mp4")):
                    need.append({"shot": sh, "aspect": asp})
        if not os.path.exists(os.path.join(HERE, "assets", "b3d", "sprites", "coach_47.png")):
            need.append({"shot": "sprites", "aspect": "9:16"})
        uniq = sorted({(d["shot"], d["aspect"]) for d in need})
        # an episode can bring its own Blender scene: episodes/<ep>/blender.json {"script": "...py", "frames": {shot: n}}
        bj = os.path.join(ep, "blender.json")
        own = json.load(open(bj)) if os.path.exists(bj) else {"frames": {}}
        own_script = os.path.relpath(os.path.join(ep, own.get("script", "")), os.path.dirname(HERE)) if own["frames"] else None
        jobs = []                                   # split every missing shot into frame chunks for parallel runners
        for sh, asp in uniq:
            if sh == "sprites":
                jobs += [{"id": f"sprites-{y0}", "shot": "sprites", "aspect": asp, "args": f"sprites --yaw {y0} {y0 + 15}"}
                         for y0 in (0, 16, 32)]
                continue
            if sh in own["frames"]:
                n = own["frames"][sh]
                q = own.get("quality", {})                  # optional {"pct": 100, "samples": 16, "chunk": 10}
                ck = int(q.get("chunk", CHUNK))
                qa = "".join(f" --{k} {q[k]}" for k in ("pct", "samples") if k in q)   # first --pct wins in the scripts
                for f0 in range(1, n + 1, ck):
                    jobs.append({"id": f"{sh}-{tag(asp)}-{f0:03d}", "shot": sh, "aspect": asp, "script": own_script,
                                 "args": f"{sh} --aspect {asp} --frames {f0} {min(n, f0 + ck - 1)}{qa}"})
                continue
            base, _, pillar = sh.partition("-")
            n = FRAMES[base]
            for f0 in range(1, n + 1, CHUNK):
                extra = f" --pillar {pillar}" if pillar else ""
                jobs.append({"id": f"{sh}-{tag(asp)}-{f0:03d}", "shot": sh, "aspect": asp,
                             "args": f"{base} --aspect {asp} --frames {f0} {min(n, f0 + CHUNK - 1)}{extra}"})
        print(json.dumps(jobs))
        return
    cut = a[a.index("--cut") + 1]
    os.environ["STUDIO_ASPECT"] = ASPECT_OF[cut]
    if "--join" in a:
        sys.path.insert(0, HERE)
        import scenes as S
        S.Cut(ep, load(os.path.join(ep, "script.py"), "script"), cut, os.path.join(ep, "out", cut))
        join(ep, cut)
        return
    sys.path.insert(0, HERE)
    import scenes as S
    import mapkit as mk
    script = load(os.path.join(ep, "script.py"), "script")
    out = os.path.join(ep, "out", cut)
    S.EP_DIR = ep
    S.CUT = S.Cut(ep, script, cut, out)
    sys.path.insert(0, ep)
    story = load(os.path.join(ep, "story.py"), "story")
    S.STORY = story
    # Blender shots: asset clip → frames (once per cut)
    S.B3D_FRAMES = os.path.join(out, "b3d")
    for sh in shots_of(os.path.join(ep, "story.py")):
        clip = os.path.join(HERE, "assets", "b3d", tag(ASPECT_OF[cut]), sh + ".mp4")
        d = os.path.join(S.B3D_FRAMES, sh)
        if os.path.exists(clip) and not glob.glob(os.path.join(d, "*.jpg")):
            os.makedirs(d, exist_ok=True)
            subprocess.run(["ffmpeg", "-v", "error", "-i", clip, "-q:v", "2", os.path.join(d, "%04d.jpg")], check=True)
        elif not os.path.exists(clip):
            print(f"WARNING: missing Blender shot {sh} ({ASPECT_OF[cut]}) — run the studio-render workflow first")
    if any(sc["bg"] == "map" for sc in story.SCENES):
        S.setup_map(os.path.join(ep, "out"))
    S.plan_scenes(story)
    print(f"{cut}: {len(S.CUT.lines)} lines, {len(S.SCENES)} scenes, {S.CUT.dur:.1f} s")
    if "preview" in a:
        os.makedirs(os.path.join(out, "prev"), exist_ok=True)
        for t in map(float, a[a.index("preview") + 1:]):
            S.frame(t).save(os.path.join(out, "prev", f"p_{t:06.2f}.jpg"), quality=86)
        return
    if "--sheet" in a:
        from PIL import Image
        ts = [min(max(s0, 0) + 0.65 * (min(s1, S.CUT.dur) - max(s0, 0)), S.CUT.dur - 0.5) for _, s0, s1 in S.SCENES]
        ts.append(S.CUT.dur - 1.0)
        tw = 480 if cut == "long" else 270
        th = int(tw * mk.H / mk.W)
        cols = 4 if cut == "long" else 6
        sheet = Image.new("RGB", (tw * cols, th * ((len(ts) + cols - 1) // cols)), (0, 0, 0))
        for i, t in enumerate(ts):
            sheet.paste(S.frame(t).resize((tw, th)), ((i % cols) * tw, (i // cols) * th))
        sheet.save(os.path.join(out, "sheet.jpg"), quality=80)
        print("sheet:", os.path.join(out, "sheet.jpg"))
        return
    if "--part" in a:                                   # k/n: frames of one slice → video-only segment (parallel runners)
        k, n = map(int, a[a.index("--part") + 1].split("/"))
        nf = int(S.CUT.dur * mk.FPS)
        f0, f1 = nf * k // n, nf * (k + 1) // n
        seg = os.path.join(out, f"part{k:02d}.mp4")
        encode_range(S.frame, f0, f1, seg, mk)
        print("done", seg, f0, f1)
        return
    mp4 = os.path.join(out, f"{os.path.basename(ep)}-{cut}.mp4")
    mk.encode(S.frame, S.CUT.dur, S.CUT.audio, mp4)
    print("done", mp4)


_FN = None


def _one(i):
    import mapkit as mk
    return _FN(i / mk.FPS).tobytes()


def encode_range(frame_fn, f0, f1, seg, mk):
    global _FN
    _FN = frame_fn
    from multiprocessing import Pool
    p = subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{mk.W}x{mk.H}",
                          "-r", str(mk.FPS), "-i", "-", "-c:v", "libx264", "-preset", "veryfast", "-crf", "19",
                          "-pix_fmt", "yuv420p", seg], stdin=subprocess.PIPE)
    with Pool(os.cpu_count() or 2) as pool:
        for j, b in enumerate(pool.imap(_one, range(f0, f1), chunksize=6)):
            p.stdin.write(b)
            if j % 300 == 0:
                print("frame", f0 + j, "/", f1, flush=True)
    p.stdin.close(); p.wait()


def join(ep, cut):
    """Segments part00…partNN + the cut's voice → final MP4 (no re-encode of the video)."""
    out = os.path.join(ep, "out", cut)
    segs = sorted(glob.glob(os.path.join(out, "part*.mp4")))
    lst = os.path.join(out, "parts.txt")
    open(lst, "w").write("".join(f"file '{os.path.basename(x)}'\n" for x in segs))
    mp4 = os.path.join(out, f"{os.path.basename(ep)}-{cut}.mp4")
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", lst, "-i", os.path.join(out, "voice.wav"),
                    "-c:v", "copy", "-c:a", "aac", "-b:a", "160k", "-shortest", "-movflags", "+faststart", mp4], check=True)
    print("done", mp4)


if __name__ == "__main__":
    main()
