import json, os, sys, glob
import numpy as np, soundfile as sf
mode = sys.argv[1]
CL = " The recording is very clear and close-up, with no background noise."
VO = {"P": "Rani speaks in a dramatic, thrilling and expressive tone, like a storyteller revealing a big secret, at a fast pace with strong emphasis." + CL,
      "R": "Aman speaks in a very excited, dramatic and thrilling tone, like a storyteller revealing a big secret, at a fast pace with high energy and strong emphasis." + CL}
Q = {
 "i1": "डीआरडीओ ने बनाया ऐसा रोबोट, जिसके अंदर कोई इंसान नहीं! और काम? दुश्मन की सबमरीन ढूंढना!",
 "i2": "इंडिया ने समंदर में उतारा, अपना छह टन का रोबोट! अंदर कोई इंसान नहीं… तो इसे चलाता कौन है?",
 "i3": "दुश्मन की सबमरीन, अब छुपेगी कैसे? डीआरडीओ ने बनाया है, छह टन का अंडरवॉटर रोबोट!",
 "i4": "ना ड्राइवर, ना जीपीएस! फिर भी इंडिया का ये रोबोट, दुश्मन की सबमरीन ढूंढने के लिए बना है!",
}
T = {k + v: q for v in VO for k, q in Q.items()}
if mode == "make":
    k, n = map(int, sys.argv[2].split("/")); import torch
    from parler_tts import ParlerTTSForConditionalGeneration
    from transformers import AutoTokenizer
    torch.set_num_threads(os.cpu_count() or 4); nm = "ai4bharat/indic-parler-tts"; M = ParlerTTSForConditionalGeneration.from_pretrained(nm).eval(); tk = AutoTokenizer.from_pretrained(nm); dt = AutoTokenizer.from_pretrained(M.config.text_encoder._name_or_path); sr = M.config.sampling_rate
    J = [(t, s) for s in (7, 21, 108, 55) for t in T]; os.makedirs("made", exist_ok=True)
    for t, s in J[k::n]:
        torch.manual_seed(s); a, b = dt(VO[t[-1]], return_tensors="pt"), tk(T[t], return_tensors="pt")
        with torch.no_grad(): w = M.generate(input_ids=a.input_ids, attention_mask=a.attention_mask, prompt_input_ids=b.input_ids, prompt_attention_mask=b.attention_mask)
        w = w.cpu().numpy().squeeze().astype(np.float32); sf.write(f"made/{t}_{s}.wav", w, sr); print(t, s, round(len(w) / sr, 1), flush=True)
else:
    from faster_whisper import WhisperModel
    from scipy.signal import resample_poly
    m = WhisperModel("large-v3", device="cpu", compute_type="int8"); O = {}
    for f in sorted(glob.glob("made/*.wav")):
        a, sr = sf.read(f); a = a if a.ndim == 1 else a.mean(1); e = np.abs(a); ix = np.where(e > .03 * e.max())[0]; x = resample_poly(a, 160, sr // 100).astype(np.float32)
        s = list(m.transcribe(x, language="hi", beam_size=5, condition_on_previous_text=False, word_timestamps=True)[0]); W = [(w.word, round(w.probability, 2), round(w.start, 2), round(w.end, 2)) for q in s for w in q.words]
        O[os.path.basename(f)[:-4]] = {"text": "".join(q.text for q in s), "words": W, "sec": round(len(a) / sr, 2), "tail": round((len(a) - ix[-1]) / sr, 2)}
    json.dump(O, open(sys.argv[2], "w"), ensure_ascii=False, indent=0)
