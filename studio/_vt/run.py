import json, os, sys, glob
import numpy as np, soundfile as sf
mode = sys.argv[1]
CL = " The recording is very clear and close-up, with no background noise."
VO = {"X": "Rani speaks in a dramatic, thrilling and expressive tone, like a storyteller revealing a big secret, at a fast pace with strong emphasis." + CL,
      "Y": "Rani speaks in an excited, energetic and engaging tone, like a popular science presenter explaining something amazing, at a slightly fast pace with very clear pronunciation." + CL}
_L = [
 ('hook', 'इंडिया को छह टन का अंडरवॉटर रोबोट, क्यों चाहिए? वजह, समंदर के नीचे छुपी है!'),
 ('hookb', 'डीआरडीओ ने बनाया ऐसा रोबोट, जो पंद्रह दिन तक, पानी के नीचे निगरानी कर सके!'),
 ('subm', 'ख़तरा नंबर एक, दुश्मन की सबमरीन! पानी के नीचे, उसे रडार भी नहीं देख पाता।'),
 ('mine', 'ख़तरा नंबर दो, समुद्री माइन्स! एक धमाका, और पूरा जहाज़ ख़तरे में।'),
 ('guard', 'इसलिए डीआरडीओ ने बनाया, एच ई ए यू वी, समंदर का पहरेदार!'),
 ('full', 'एच ई ए यू वी का फ़ुल फ़ॉर्म? हाई एंड्योरेंस, ऑटोनॉमस अंडरवॉटर व्हीकल। ऑटोनॉमस मतलब, जो ख़ुद चले!'),
 ('sonar', 'ये साउंड भेजता है। साउंड टकराकर लौटती है, और छुपी चीज़ का पता चल जाता है। यही है सोनार!'),
 ('fast', 'और साउंड पानी में, हवा से चार गुना तेज़ चलती है!'),
 ('spec', 'डिज़ाइन ऐसा, कि पंद्रह दिन तक, पानी के नीचे निगरानी करे!'),
 ('depth', 'और गहराई? तीन सौ मीटर तक जाने के लिए, डिज़ाइन किया गया है!'),
 ('gps', 'पर पानी के अंदर जीपीएस काम नहीं करता! सैटेलाइट का सिग्नल, वहां पहुंचता ही नहीं।'),
 ('move', 'इसलिए ऐसी मशीनें, अपनी हर मूवमेंट ख़ुद नापती हैं।'),
 ('sens', 'कितना मुड़े, कितना आगे बढ़े, सब सेंसर नोट करते हैं। फिर साउंड नीचे भेजकर, सीबेड से अपनी स्पीड नापते हैं।'),
 ('trial', 'दिसंबर दो हज़ार छब्बीस में, अरेबियन सी के ट्राइल्स में, इसके सोनार ने टारगेट पकड़ लिए!'),
 ('map', 'इतना ही नहीं! इसने समंदर के तल का मैप भी बना दिया!'),
 ('speed', 'इसकी नॉर्मल स्पीड? लगभग साढ़े पांच किलोमीटर प्रति घंटा, यानी तेज़ पैदल चाल जितनी!'),
 ('hist', 'सफ़र शुरू हुआ मार्च दो हज़ार चौबीस में, कोच्चि से। फिर मार्च दो हज़ार पच्चीस में, लेक ट्राइल्स।'),
 ('next', 'अभी ये नेवी में शामिल नहीं हुआ है। आगे, और गहरे ट्राइल्स होंगे।'),
 ('exam_s', 'एग्ज़ाम क्वेश्चन! इसे बनाने वाली डीआरडीओ लैब, एन एस टी एल, किस शहर में है?'),
 ('comment', 'कमेंट यौर आन्सर!'),
 ('opts', 'कोच्चि, विशाखापट्टनम, मुंबई, या चेन्नई?'),
 ('answer', 'सही जवाब है, विशाखापट्टनम!'),
 ('card', 'टेक अ स्क्रीनशॉट, फ़ॉर एग्ज़ाम पॉइंटर्स!'),
 ('back', 'तो बताओ… अगला वीडियो किस मशीन पर चाहिए?'),
 ('sub', 'सब्सक्राइब, द स्मार्ट स्टडी इंडिया!'),
]
T = {k + v: q for v in VO for k, q in _L}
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
