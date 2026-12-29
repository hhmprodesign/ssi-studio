import glob,json,soundfile as sf
from faster_whisper import WhisperModel
m=WhisperModel("large-v3",device="cpu",compute_type="int8"); o={}
for f in sorted(glob.glob("studio/episodes/zz-gk-*/voice/*.wav")):
    s=list(m.transcribe(f,language="hi",beam_size=5,condition_on_previous_text=False,word_timestamps=True)[0]); o[f[16:]]=[ "".join(x.text for x in s),[(w.word,round(w.probability,2),round(w.start,2),round(w.end,2)) for x in s for w in x.words]]
json.dump(o,open("studio/_h/o.json","w"),ensure_ascii=False,indent=0)
