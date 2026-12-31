import json, os, sys, glob
import numpy as np, soundfile as sf
mode = sys.argv[1]
EX = "Aman speaks in a deep, calm and authoritative tone at a moderate pace, like a documentary narrator. The recording is very clear and close-up, with no background noise."
W = {"A": "ट्रायल", "B": "ट्राइल्स", "C": "ट्राइअल्स", "D": "trials", "E": "टेस्ट"}
Q = {
 "trial": "दिसंबर दो हज़ार छब्बीस में, अरेबियन सी में, इसके डीप डाइव @ सफल रहे।",
 "map": "@ में इसके इंडियन सोनार ने टारगेट पकड़े, और समंदर के तल का मैप भी बनाया!",
 "hist": "सफ़र शुरू हुआ मार्च दो हज़ार चौबीस में, कोच्चि से। फिर मार्च दो हज़ार पच्चीस में, लेक @।",
 "next": "अभी ये नेवी में शामिल नहीं हुआ है। आगे, और गहरे @ होंगे।",
}
T = {k + w: q.replace("@", x) for w, x in W.items() for k, q in Q.items()}
if mode == "make":
    k, n = map(int, sys.argv[2].split("/")); import torch
    from parler_tts import ParlerTTSForConditionalGeneration
    from transformers import AutoTokenizer
    torch.set_num_threads(os.cpu_count() or 4); nm = "ai4bharat/indic-parler-tts"; M = ParlerTTSForConditionalGeneration.from_pretrained(nm).eval(); tk = AutoTokenizer.from_pretrained(nm); dt = AutoTokenizer.from_pretrained(M.config.text_encoder._name_or_path); sr = M.config.sampling_rate
    J = [(t, s) for s in (7, 21, 108, 55) for t in T]; os.makedirs("made", exist_ok=True)
    for t, s in J[k::n]:
        torch.manual_seed(s); a, b = dt(EX, return_tensors="pt"), tk(T[t], return_tensors="pt")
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
