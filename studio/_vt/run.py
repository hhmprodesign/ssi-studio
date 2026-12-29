import json, os, sys, glob
import numpy as np, soundfile as sf
mode = sys.argv[1]
EX = "Rani speaks in a dramatic, thrilling and expressive tone, like a storyteller revealing a big secret, at a fast pace with strong emphasis. The recording is very clear and close-up, with no background noise."
T = {
 "hook": "यूपीएससी का ये सवाल, बिना मैप देखे बता सकते हो?",
 "ask": "इंडिया के ग्रेट निकोबार के सबसे पास, इन चारों में से कौन सा आइलैंड है?",
 "opts": "सुमात्रा, बोर्नियो, जावा, या श्रीलंका?",
 "sl": "श्रीलंका? नहीं! वो तो तेरह सौ किलोमीटर दूर है।",
 "ans": "सही जवाब है, सुमात्रा! सिर्फ़ दो सौ किलोमीटर!",
 "chen": "और चेन्नई? यहां से पूरे सोलह सौ किलोमीटर दूर!",
 "ip": "ग्रेट निकोबार में ही है इंदिरा पॉइंट, इंडिया का सबसे सदर्न पॉइंट।",
 "sink": "दो हज़ार चार के भूकंप में, इंदिरा पॉइंट चार मीटर से ज़्यादा नीचे धंस गया!",
 "exam_s": "एग्ज़ाम क्वेश्चन! अंडमान और निकोबार को, कौन सा चैनल अलग करता है? कमेंट योर आन्सर!",
 "tease": "जवाब सोच लो! अब मैप खोलते हैं, और चारों आइलैंड की दूरी नापते हैं।",
 "java": "सबसे पहले, जावा। लगभग उन्नीस सौ पचास किलोमीटर दूर!",
 "born": "अब बोर्नियो। लगभग अठारह सौ किलोमीटर दूर!",
 "trap": "अब एग्ज़ाम का ट्रैप! कई वेबसाइट सुमात्रा की दूरी, ग्यारह सौ बानवे किलोमीटर बताती हैं। मैप पर नापो, तो ये सिर्फ़ दो सौ किलोमीटर है!",
 "rondo": "और इंडोनेशिया का एक छोटा आइलैंड, रोंडो, तो सिर्फ़ एक सौ साठ किलोमीटर दूर है!",
 "light": "यहां के लाइटहाउस का नीचे का हिस्सा, समंदर के अंदर चला गया!",
 "six": "अब चैनल याद कर लो! ग्रेट निकोबार और सुमात्रा के बीच है, सिक्स डिग्री चैनल।",
 "nine": "लक्षद्वीप की तरफ़, मिनिकॉय के ऊपर नाइन डिग्री, और नीचे एट डिग्री चैनल।",
 "bird": "यहां एक अनोखा पक्षी रहता है, निकोबार मेगापोड। ये अंडों पर बैठता नहीं, उन्हें मिट्टी के ढेर में दबा देता है!",
 "port": "करंट अफ़ेयर्स! यहीं गलाथिया बे में, एक बड़ा पोर्ट बनाने का प्लान है। नया ख़र्च, एक लाख छह हज़ार करोड़ रुपए से ज़्यादा!",
 "port2": "प्लान है, कि जून दो हज़ार तैंतीस तक पोर्ट शुरू हो जाए।",
 "turtle": "पर इसी बे में, लेदरबैक कछुए अंडे देते हैं। इसलिए इस प्रोजेक्ट पर बहस भी चल रही है।",
 "quiz": "एग्ज़ाम क्वेश्चन! अंडमान और निकोबार को, कौन सा चैनल अलग करता है? सिक्स डिग्री, एट डिग्री, नाइन डिग्री, या टेन डिग्री?",
 "answer": "सही जवाब है, टेन डिग्री चैनल!",
}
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
