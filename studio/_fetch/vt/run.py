import json, os, sys, glob, subprocess
import numpy as np, soundfile as sf
mode = sys.argv[1]; D = os.path.dirname(os.path.abspath(__file__))
EX = "Rani speaks in a dramatic, thrilling and expressive tone, like a storyteller revealing a big secret, at a fast pace with strong emphasis. The recording is very clear and close-up, with no background noise."
CL = "Rani speaks in an expressive and energetic tone at a moderate pace, pronouncing every word clearly. The recording is very clear and close-up, with no background noise."
T = {
 "ask_a": "इस कैनियन को किस नदी ने बनाया? कावेरी, मंजीरा, पेन्नार, या तुंगभद्रा?", "ask_b": "इस कैनियन को किस नदी ने बनाया? कावेरी? मंजीरा? पेन्नार? या फिर, तुंगभद्रा?",
 "clue_a": "मंजीरा, गोदावरी में मिलती है। और तुंगभद्रा, कृष्णा नदी में!", "clue_b": "मंजीरा नदी, गोदावरी में मिलती है। और तुंगभद्रा नदी, कृष्णा में मिलती है!",
 "place_a": "ये है गंडिकोटा, आंध्र प्रदेश। इंडिया का ग्रैंड कैनियन!", "place_b": "ये है आंध्र प्रदेश का गंडीकोटा। यानी, इंडिया का ग्रैंड कैनियन!",
 "carve_a": "पेन्नार नदी ने लाखों साल तक, इस सख़्त चट्टान को काटा!", "carve_b": "और पेन्नार नदी ने, लाखों साल तक इस मज़बूत चट्टान को काटा!",
 "name_a": "तेलुगु में गंडी मतलब गहरी खाई, और कोटा मतलब किला। और यहां सच में एक किला है!", "name_b": "तेलुगु भाषा में, गंडी यानी खाई, और कोटा यानी किला। और खाई के किनारे, सच में किला है!",
 "ask_s_a": "एग्ज़ाम क्वेश्चन! पेन्नार नदी कहां से निकलती है? कमेंट योर आन्सर!", "ask_s_b": "एग्ज़ाम क्वेश्चन! बताओ, ये पेन्नार नदी कहां से निकलती है? कमेंट योर आन्सर!",
 "tease_a": "जवाब सोच लो! पहले इन चारों नदियों को मैप पर पहचानते हैं। एक भी मिस मत करना!",
 "kav_a": "पहली, कावेरी। ये निकलती है कर्नाटक के तलकावेरी से, ब्रह्मगिरि की पहाड़ियों में।", "kav_b": "पहली नदी, कावेरी। ये कर्नाटक के तला कावेरी से निकलती है, ब्रह्मगिरि की पहाड़ियों में।",
 "manj_a": "दूसरी, मंजीरा। महाराष्ट्र की बालाघाट रेंज से निकलकर, ये गोदावरी में मिल जाती है।",
 "tung_a": "तीसरी, तुंगभद्रा। तुंगा और भद्रा नदियां मिलकर इसे बनाती हैं। हम्पी शहर इसी के किनारे है, और ये कृष्णा नदी में मिलती है।", "tung_b": "तीसरी नदी, तुंगभद्रा। ये तुंगा और भद्रा के मिलने से बनती है। मशहूर हंपी, इसी के किनारे है। और ये कृष्णा नदी में मिलती है।",
 "penn_a": "और चौथी, पेन्नार नदी। कर्नाटक की नंदी हिल्स से निकलकर, लगभग छह सौ किलोमीटर चलती है, और बंगाल की खाड़ी में गिरती है!", "penn_b": "और चौथी, पेन्नार। ये कर्नाटक की नंदी हिल्स से निकलती है, लगभग छह सौ किलोमीटर चलती है, और सीधे बंगाल की खाड़ी में गिरती है!",
 "dry_a": "पर कमाल देखो! इस नदी के इलाके में बारिश बहुत कम होती है। मानसून में तेज़ धार, और गर्मी में बहुत कम पानी!",
 "how_a": "फिर इसने पहाड़ कैसे काट दिया? जवाब है, टाइम! पानी, रेत और पत्थर, लाखों साल तक चट्टान को घिसते रहे।", "how_b": "तो फिर, इस नदी ने पहाड़ कैसे काट दिया? जवाब है, समय! पानी, रेत और पत्थर, लाखों साल तक चट्टान को घिसते रहे।",
 "trap_a": "अब एग्ज़ाम का ट्रैप! कई वेबसाइट इस चट्टान को ग्रेनाइट बताती हैं। पर रिसर्च कहती है, ये क्वार्टज़ाइट है!", "trap_b": "अब एग्ज़ाम का ट्रैप! कई वेबसाइट इस चट्टान को ग्रेनाइट बताती हैं। पर रिसर्च कहती है, ये क्वार्ट्ज़ाइट चट्टान है!",
 "fort_a": "और ये किला? इसकी दीवार, लगभग आठ किलोमीटर लंबी है!", "inside_a": "अंदर दो मंदिर हैं, एक मस्जिद है, और एक मिनी चारमीनार भी!",
 "money_a": "करंट अफ़ेयर्स! सास्की स्कीम से, गंडिकोटा के टूरिज़्म पर, लगभग अठहत्तर करोड़ रुपए लग रहे हैं।",
 "quiz_a": "एग्ज़ाम क्वेश्चन! पेन्नार नदी कहां से निकलती है? नंदी हिल्स, ब्रह्मगिरि, बालाघाट रेंज, या महाबलेश्वर?",
 "comment_a": "कमेंट योर आन्सर!", "card_a": "टेक अ स्क्रीनशॉट, फ़ॉर एग्ज़ाम पॉइंटर्स!", "back_a": "तो बताओ… यूपीएससी का अगला कौन सा सवाल समझना है?", "sub_a": "सब्सक्राइब, द स्मार्ट स्टडी इंडिया!",
}
if mode == "make":
    k, n = map(int, sys.argv[2].split("/")); import torch
    from parler_tts import ParlerTTSForConditionalGeneration
    from transformers import AutoTokenizer
    torch.set_num_threads(os.cpu_count() or 4); nm = "ai4bharat/indic-parler-tts"; M = ParlerTTSForConditionalGeneration.from_pretrained(nm).eval(); tk = AutoTokenizer.from_pretrained(nm); dt = AutoTokenizer.from_pretrained(M.config.text_encoder._name_or_path); sr = M.config.sampling_rate
    J = [(t, d, s) for t in T for d in ("ex",) for s in (7, 21, 108, 55)]; os.makedirs("made", exist_ok=True)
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
