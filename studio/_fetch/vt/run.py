import json, os, sys, glob, subprocess
import numpy as np, soundfile as sf
mode = sys.argv[1]; D = os.path.dirname(os.path.abspath(__file__))
EX = "Rani speaks in a dramatic, thrilling and expressive tone, like a storyteller revealing a big secret, at a fast pace with strong emphasis. The recording is very clear and close-up, with no background noise."
CL = "Rani speaks in an expressive and energetic tone at a moderate pace, pronouncing every word clearly. The recording is very clear and close-up, with no background noise."
T = {
 "h1a": "ये अमेरिका नहीं है, ये इंडिया है!", "h1b": "ये अमरीका नहीं… ये तो भारत है!", "h1c": "रुकिए! ये अमेरिका नहीं, ये हमारा इंडिया है!",
 "h2a": "UPSC ने पूछा ये सवाल, क्या आप जानते हैं?", "h2b": "यूपीएससी ने ये सवाल पूछा था। क्या आप इसका जवाब जानते हैं?", "h2c": "यू पी एस सी एग्ज़ाम में ये सवाल पूछा गया। क्या आपको जवाब पता है?", "h2d": "यूपीएससी में पूछा गया ये सवाल, क्या आप जानते हैं?",
 "an1": "और सही जवाब है, पेन्नार नदी!", "an2": "और सही जवाब है, पेन्ना नदी!", "an3": "इसका सही जवाब है, पेन्नर नदी!", "an4": "सही उत्तर है, पेन्नार नदी।",
 "fi1": "सही जवाब है, कर्नाटक की नंदी हिल्स!", "fi2": "और सही जवाब है, नंदी हिल्स, जो कर्नाटक में है!",
}
if mode == "make":
    k, n = map(int, sys.argv[2].split("/")); import torch
    from parler_tts import ParlerTTSForConditionalGeneration
    from transformers import AutoTokenizer
    torch.set_num_threads(os.cpu_count() or 4); nm = "ai4bharat/indic-parler-tts"; M = ParlerTTSForConditionalGeneration.from_pretrained(nm).eval(); tk = AutoTokenizer.from_pretrained(nm); dt = AutoTokenizer.from_pretrained(M.config.text_encoder._name_or_path); sr = M.config.sampling_rate
    J = [(t, d, s) for t in T for d in ("ex", "cl") for s in (7, 21, 108)]; os.makedirs("made", exist_ok=True)
    for t, d, s in J[k::n]:
        torch.manual_seed(s); a, b = dt({"ex": EX, "cl": CL}[d], return_tensors="pt"), tk(T[t], return_tensors="pt")
        with torch.no_grad(): w = M.generate(input_ids=a.input_ids, attention_mask=a.attention_mask, prompt_input_ids=b.input_ids, prompt_attention_mask=b.attention_mask)
        w = w.cpu().numpy().squeeze().astype(np.float32); sf.write(f"made/{t}_{d}_{s}.wav", w, sr); print(t, d, s, round(len(w) / sr, 1), flush=True)
else:
    from faster_whisper import WhisperModel
    m = WhisperModel("large-v3", device="cpu", compute_type="int8"); O = {}
    for f in sorted(glob.glob(sys.argv[2] + "/*.wav")):
        a, sr = sf.read(f); a = a if a.ndim == 1 else a.mean(1); e = np.abs(a); ix = np.where(e > .03 * e.max())[0]; seg, _ = m.transcribe(f, language="hi", beam_size=5, condition_on_previous_text=False, word_timestamps=True); seg = list(seg); W = [(w.word, round(w.probability, 2)) for s in seg for w in s.words]
        O[os.path.basename(f)[:-4]] = {"text": "".join(s.text for s in seg), "lp": round(float(np.mean([s.avg_logprob for s in seg])) if seg else -9, 2), "words": W, "sec": round(len(a) / sr, 2), "tail": round((len(a) - ix[-1]) / sr, 2)}; print(os.path.basename(f), O[os.path.basename(f)[:-4]]["text"], flush=True)
    json.dump(O, open(sys.argv[3], "w"), ensure_ascii=False, indent=0)
