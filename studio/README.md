# Studio — hand-made explainer videos

Geography / map explainer Reels and Shorts made one by one in a Claude chat (not automated).
Rendered on GitHub Actions by `.github/workflows/studio-voice.yml` and `studio-render.yml` (studio-* branches).

## Setup (once per machine or new chat)

```bash
bash studio/setup.sh      # Python packages + free data into studio/.cache (git-ignored); needs ffmpeg
```

Downloads: Natural Earth borders with India's official point of view, rivers and lakes (public domain),
Montserrat and Cinzel fonts (SIL Open Font License), the Kokoro voice model (free, offline).
NASA Blue Marble / shaded relief images come with the `basemap-data` pip package (public domain).
Logos are read from `assets/`.

## One folder per video

```
studio/episodes/YYYY-MM-DD-topic/
  script.py     # LINES = [(on-screen text, voice-over in Devanagari), ...]
  make_vo.py    # voice-over (Kokoro hm_omega) -> out/voiceover.wav + timing.json
  render.py     # map, animations, captions, quiz card, end card -> out/<name>.mp4
  timing.json   # when each line is spoken (made by make_vo.py, used by render.py)
  captions.md   # Instagram + YouTube captions, 2–3 A/B title options, tags, pinned answer, credits (ready to copy)
  thumbnails/   # thumb_A.jpg + thumb_B.jpg (1280×720) for YouTube A/B testing
```

Voices (saved presets in `voices.py`, approved 20 Nov 2026):
- `male_energetic` (default, "M3"): blend of two male voices, 15% faster, brighter, punchy
- `female_energetic` ("F3"): blend of two female voices, 15% faster, brighter, punchy
- `male_calm`: the original calm voice of the first videos

Make the voice-over from an episode folder: `python ../../make_vo.py --voice female_energetic`
(the copies of make_vo.py inside older episode folders keep their old voice).

Make a video:

```bash
cd studio/episodes/2026-11-19-hormuz
python make_vo.py                 # voice + timings
python render.py preview 3 10 20  # check single frames -> out/prev/
python render.py                  # full video -> out/
```

`out/` is git-ignored: videos, audio and map caches are not committed.

New episodes import `studio/mapkit.py`. Copy the latest episode folder as a starting point.

### 16:9 YouTube videos (long versions, 2–4 min)
Set `os.environ["STUDIO_ASPECT"] = "16:9"` at the top of render.py **before** `import mapkit` → W, H = 1920×1080,
wider safe area, logo top-left (`LOGO_POS`), `mk.end_card_wide()` (SUBSCRIBE) and a side-by-side quiz layout.
Example: `episodes/2026-12-04-india-borders-yt/` (map on the left, leaderboard panel on the right).
Note: `mk.screen_pts()` takes (lon, **Mercator Y**) — convert latitude with `mk.merc(lat)` first (see `spts()` there);
raw latitudes drift north-south of the map at higher latitudes.

What mapkit has:
- Maps: map levels (world → region → close-up), country highlights, river traces, pins, glowing lines, map camera.
- Drawn scenes (`world_to_screen`, `keycam`): a 2D camera that pans, tilts, zooms and follows things;
  `draw_layer` for parallax layers, `sky`, `ridge_layer` (mountains), `cloud` / `put_cloud`.
- Train side view with spinning wheels, headlight and speed lines (`train_side`, `put_train_at`).
- Counters that count up (`count_pill`), pill labels, captions with safe-area fit, quiz card, end card.
- Scene switching with whip-pan transitions (`scene_frame`, `whip`).
- Voice-only audio mix and multi-core encoding.
See `episodes/2026-11-21-chenab-bridge/render.py` for drawn scenes + map in one video.

## Voice engines (21 Nov 2026)

1. **Indic Parler-TTS (main voice)** — `ai4bharat/indic-parler-tts`, Apache-2.0, natural Hindi, reads English words.
   The chat workspace can't reach Hugging Face, so it runs on GitHub:
   - In `script.py` add `PARLER = [...]` — one plain-Hindi line per `LINES` entry (English words in Devanagari,
     numbers in words, no IPA).
   - Add `voice_request.json`, e.g. `{"speaker": "rudra", "seed": 7}` — approved voices: **rudra** (male, deep) and **parvati** (female, warm); see `SPEAKERS` in `parler_vo.py` (the "Aman/Rani speaks…" text inside is the model's own speaker name and must not be changed).
   - Push the `studio-*` branch. Workflow **Studio voice (Parler)** (`.github/workflows/studio-voice.yml`) makes
     `voice/NN.wav` + `voice/manifest.json` and commits them back (~12 s of CPU per 1 s of voice; new lines are split
     across up to 6 parallel jobs, so a 28-line script takes ~8–10 min). Only studio uses Parler — weekly/MCQ stay on Kokoro. Pull, then
     `python ../../make_vo.py` uses them. Only changed lines are re-made.
   - Needs repo secret `HF_TOKEN` (Hugging Face read token; terms accepted on the model page).
2. **Kokoro (fallback, offline)** — if the Parler clips are missing, failed, or don't match the current `PARLER` text,
   `make_vo.py` (default `--engine auto`) prints `FALLBACK to Kokoro` and uses `male_deep` from `LINES`
   (IPA in `[[...]]`). So a video can always be finished in chat even if GitHub, Hugging Face or the token breaks.
   `--engine kokoro` forces it; `--engine parler` refuses to fall back.

If Parler stops working: check the workflow log — token expired → make a new read token and update `HF_TOKEN`;
model gated again → re-accept terms; install broken → pin versions in the workflow. Meanwhile use Kokoro.

## Realistic 3D (Blender, 24 Nov 2026)

For realistic 3D objects (trains etc.) render with Blender's Python module instead of drawn polygons:
`python3 -m venv ~/bvenv && ~/bvenv/bin/pip install bpy` (bpy 5.x, Cycles on CPU), then e.g.
`~/bvenv/bin/python blender_train.py name --pct 50 --samples 12` inside the Saryu-Kamala episode.
Frames go to `out/b3d/` (git-ignored) and `render.py` composites them. ~15 s per half-res frame on 2 cores.

## Rules

- On-screen text: Hinglish in English letters. Voice-over: Hindi in Devanagari, English words respelled in Devanagari so the voice reads them right.
- Every number from an official source (IMD, PIB, NCERT, Survey of India, NTCA, EIA, IMF PortWatch…), with a short source line on screen.
- India's border always from the official Indian boundary (`_ind` files).
- Disputes and conflicts: facts only, no sides.
- Quiz answers must be unambiguous; answer goes in the comments the next day.
- Pronunciation: in script.py write `[[...]]` with exact IPA for words the Hindi voice gets wrong (approved: exam question `[[ɛɡzˈam kwˈɛstʃən]]`, closing quiz line "Comment your answer" `[[kˈɒmɛnt jɔːɹ ˈɑːnsə.]]`, last line "Follow, The Smart Study India" `[[fˈɒləʊ, ðə smˈɑːɹt stˈʌdi ˈɪndiə.]]`; no "karo"). Never put । right next to `[[...]]`: it is read aloud as "purn viram".
- Safe area: tall phones crop ~100 px off each side; keep text inside the middle 860 px (`mapkit.fit`, `mapkit.SAFE_W`); logo at top centre (`mapkit.LOGO_POS`).
- Length: 30–45 seconds.
- Captions: every finished episode gets a `captions.md` (Instagram caption, YouTube title + description, tags, next-day pinned answer, photo credits), each in its own code block for one-tap copying. Add it in the same PR as the episode.
- YouTube A/B testing (Harsh, 29 Nov 2026 — every studio video and every compilation): `captions.md` also lists 2–3 title options, and the episode gets 2 thumbnails in `thumbnails/` (`thumb_A.jpg`, `thumb_B.jpg`, 1280×720, each a different angle — e.g. the 3D hero shot vs a real photo). Render thumbnail backgrounds as full-HD stills, not frames from the 50 % shot clips.
- Real photos: only government (PIB, ministries) or public-domain / CC BY sources; credit on screen with the year; say "during construction" etc. when true. Small photos: AI-upscale 4x with `python studio/upscale.py`, then use full-screen with camera moves (`photo_full_scene` in the Chenab episode).
- Audio: voice-over only — no sound effects. Music is added in the Instagram / YouTube app.
- Brand: navy + orange, accents yellow / cyan / red, TSSI logo in the corner, white end card with the full logo.

## Episodes

| Date | Topic | Notes |
|---|---|---|
| 2026-11-19 | Strait of Hormuz | trial reel, 44 s, ships + ruler + counter + quiz (own code, before mapkit) |
| 2026-11-22 | National Parks (floating park hook) | 40 s, F3 voice, drawn lake + phumdis, cross-section, Sangai, park tour; quiz answer A Hailey NP |
| 2026-11-21 | Chenab Bridge | 35 s, height comparison (Eiffel/Qutub), side-view arch + train, USBRL route; facts PIB; quiz answer B Cable-stayed |
| 2026-12-02 | Major Rivers 1 REMAKE (map + 3D) | 53 s, Parvati voice; clear map first (India highlighted), camera holds still while each river draws, then zoom + tilt into real 3D (`terrain3d.py`: NOAA ETOPO1 + NASA Blue Marble) at Mansarovar, Gaumukh, delta. v1 (3D chase cam) rejected: map not visible, camera shook. Quiz answer B Devprayag |
| 2026-11-20 | Major Rivers 1: Himalayan rivers | 50 s, rivers traced source→sea, pins, delta glow; facts NCERT; quiz answer B Devprayag |

## One story → both videos (26 Nov 2026)
Since Saryu-Kamala, every new episode is made ONCE and built twice: the 9:16 Short and the 16:9 YouTube video.
- `script.py`: `PARLER` (voice lines for both cuts, incl. "Follow" and "Subscribe" endings), `GAPS` (+ `GAPS_SHORT`),
  `CUTS = {"short": [line numbers], "long": [line numbers]}`.
- `story.py`: `from scenes import *`, then `ROUTE` / `HIGHLIGHT` / `BORDERS` / `ZOOMS` and `SCENES` — each scene is a
  background (`"map"`, `("blender", shot, anchor, sec)`, `("photo", file)`, `("color",)`) plus timed items
  (`big`, `pill`, `stamp`, `count`, `date`, `tag`, `photo_item`, `panel`, `recap`, `quiz`, map items `route`, `train`,
  `line`, `dot`, `fill`, `stops`, and `custom(fn)` for one-off drawings). Times are line refs: `3`, `(3, 2)` = 3rd word
  group of line 3, `("end", 3)`, a list = first one in the cut. Positions are slots (`"top"`, `"left"`, `"rightpanel"` …)
  or `{"w": (x, y), "t": (x, y)}`. Camera views `V(lon, lat, span, pitch, yaw)` fit either aspect.
  Example: `episodes/2026-12-05-saryu-kamala-yt/story.py`.
- Build locally: `python build.py EPISODE --cut short|long [--sheet | preview t1 t2 …]`.
- Build on GitHub (normal way): add `render_request.json` (`{"cuts": ["short", "long"]}`) to the episode on a
  `studio-*` branch → workflow **Studio render** → download the two MP4s + review sheets from the run page.
- Blender train shots (hook, name, dates, border-<PILLAR>) and map-train sprites are shared assets in
  `assets/b3d/<9x16|16x9>/` — rendered once by the workflow when missing (private repo: saves Actions minutes).
