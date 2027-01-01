import json, os, sys, glob
import numpy as np, soundfile as sf
mode = sys.argv[1]
CL = " The recording is very clear and close-up, with no background noise."
VO = {"X": "Rani speaks in a dramatic, thrilling and expressive tone, like a storyteller revealing a big secret, at a fast pace with strong emphasis." + CL}
_L = [
 ('hook', 'नाम श्री कृष्ण के चक्र पर… काम, मिसाइल को हवा में रोकना! क्या है ये मिशन?'),
 ('hookalt', 'श्री कृष्ण के चक्र पर नाम, और काम? मिसाइल को हवा में रोकना! क्या है ये मिशन?'),
 ('night', 'मई दो हज़ार पच्चीस, एक ही रात! इंडिया के पंद्रह सैनिक ठिकानों पर, ड्रोन्स और मिसाइल से हमले की कोशिश!'),
 ('stop', 'इंडिया के एयर डिफ़ेंस ने उन्हें रोक दिया। पर अगला कवच, हॉस्पिटल और रेलवे को भी बचाएगा!'),
 ('name', 'नाम है, मिशन सुदर्शन चक्र! श्री कृष्ण के चक्र की तरह सटीक निशाना, और दुश्मन को जवाब!'),
 ('radar', 'पहले, रडार ख़तरे को दूर से पकड़ेगा।'),
 ('cmd', 'फिर, कमांड सेंटर तय करेगा, कौन सा हथियार चलेगा?'),
 ('gone', 'और ख़तरा, हवा में ही ख़त्म!'),
 ('proof', 'डीआरडीओ इसकी झलक दिखा चुका है! दो तरह की मिसाइल, एक लेज़र, और तीन टारगेट, एक साथ ढेर!'),
 ('goal', 'टारगेट है, दो हज़ार पैंतीस! हॉस्पिटल, रेलवे, और ज़रूरी जगहों पर, सुरक्षा कवच।'),
 ('exam_s', 'यूपीएससी दो हज़ार छब्बीस में भी, इस पर सवाल आया! अब आप बताओ, इसका ऐलान कब हुआ?'),
 ('comment', 'कमेंट यौर आन्सर!'),
 ('fort', 'पंद्रह अगस्त, दो हज़ार पच्चीस। लाल क़िले से, प्रधानमंत्री ने इस मिशन का ऐलान किया।'),
 ('krishna', 'नाम महाभारत से आया! श्री कृष्ण का सुदर्शन चक्र, जो निशाना लगाकर, वापस लौट आता था।'),
 ('two', 'इसलिए इस मिशन के दो काम हैं। हमला रोकना, और सटीक जवाब देना!'),
 ('how', 'पर मिसाइल को, हवा में रोकते कैसे हैं?'),
 ('stepa', 'स्टेप वन! रडार आसमान पर नज़र रखता है, और ख़तरे को पकड़ता है।'),
 ('stepb', 'स्टेप टू! सारी जानकारी, कमांड सेंटर पहुंचती है।'),
 ('stepc', 'स्टेप थ्री! सही हथियार चुना जाता है, और ख़तरा हवा में ही ख़त्म!'),
 ('why', 'पर एक ही हथियार काफ़ी क्यों नहीं? क्योंकि छोटा ड्रोन, और तेज़ मिसाइल, दोनों अलग ख़तरे हैं।'),
 ('layer', 'इसलिए रक्षा मंत्री ने बताया, सुरक्षा तीन लेयर की होगी! एक से बचा, तो अगली लेयर तैयार!'),
 ('can', 'क्या इंडिया ये बना सकता है? ऐलान के सिर्फ़ आठ दिन बाद, डीआरडीओ ने, ओडिशा के तट पर एक टेस्ट किया।'),
 ('weap', 'क्यू आर सैम मिसाइल, वी शोरैड्स मिसाइल, और एक हाई पावर लेज़र! तीनों, एक ही कमांड सेंटर से जुड़े।'),
 ('hit', 'सामने थे दो तेज़ ड्रोन, और एक मल्टी कॉप्टर। तीनों, एक साथ ख़त्म!'),
 ('kusha', 'फिर जुलाई दो हज़ार छब्बीस! लंबी दूरी की मिसाइल, कुशा का, पहला सफल टेस्ट।'),
 ('strong', 'ऐसे ही हथियार, इस कवच को मज़बूत बना सकते हैं।'),
 ('make', 'रिसर्च, डेवलपमेंट, और मैन्युफ़ैक्चरिंग। सब इंडिया में करने का लक्ष्य है!'),
 ('still', 'पर याद रखिए, ये कवच अभी बन रहा है। टारगेट है, दो हज़ार पैंतीस!'),
 ('card', 'टेक अ स्क्रीनशॉट, फ़ॉर एग्ज़ाम पॉइंटर्स!'),
 ('opts', 'सात मई, पंद्रह अगस्त, तेईस अगस्त, या तेईस जुलाई?'),
 ('answer', 'सही जवाब है, पंद्रह अगस्त दो हज़ार पच्चीस!'),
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
