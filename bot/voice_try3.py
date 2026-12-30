"""Third round (30 Dec 2026): the owner wants a voice made for Hindi, Indian. python bot/voice_try3.py veena|svara|parler|chatter OUT"""
import os, re, subprocess, sys, time
import numpy as np, soundfile as sf
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from tts import POLISH
kind, OUT = sys.argv[1:3]; os.makedirs(OUT, exist_ok=True)
S = ["ज़रा सोचिए। महीने की पहली तारीख को सैलरी आती है, और बीस तारीख तक जेब खाली हो जाती है।", "आखिर पैसा जाता कहाँ है?",
     "सच यह है कि हम चीज़ें अपनी ज़रूरत के लिए कम, और दूसरों को दिखाने के लिए ज़्यादा खरीदते हैं।",
     "अमीर दिखना और अमीर होना, दो बिल्कुल अलग बातें हैं।", "जो इंसान यह फ़र्क समझ गया, उसकी आधी चिंता उसी दिन खत्म हो जाती है।"]


def save(name, parts, sr, t):
    x = np.concatenate([y for p in parts for y in (np.asarray(p, np.float32).reshape(-1), np.zeros(int(sr * .35), np.float32))])
    sf.write("/tmp/x.wav", x, sr)
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", "/tmp/x.wav", "-af", POLISH, "-ar", "44100", "-b:a", "160k", f"{OUT}/{name}.mp3"], check=True)
    print("DONE", name, round(time.time() - t), "s for", round(len(x) / sr), "s of speech", flush=True)


def gguf(words):
    from huggingface_hub import HfApi, hf_hub_download
    api = HfApi()
    for q in words:
        for m in api.list_models(search=q, limit=40):
            if "gguf" in m.id.lower():
                fs = [f for f in api.list_repo_files(m.id) if f.lower().endswith(".gguf")]
                for want in ("q4_k_m", "q5_k_m", "q4", "q8"):
                    f = next((f for f in fs if want in f.lower()), None)
                    if f:
                        try:
                            p = hf_hub_download(m.id, f); print("MODEL", m.id, f, flush=True); return p
                        except Exception as e:
                            print(m.id, type(e).__name__, flush=True); break
    raise SystemExit("no open file of the model found")


if kind in ("veena", "svara"):
    import torch
    from llama_cpp import Llama
    from snac import SNAC
    llm = Llama(gguf(["veena gguf", "maya-research veena"] if kind == "veena" else ["svara-tts gguf", "svara tts"]), n_ctx=4096, n_threads=4, verbose=False)
    snac = SNAC.from_pretrained("hubertsiuzdak/snac_24khz").eval()

    def say(text, voice):
        if kind == "veena":
            ids = [128259] + llm.tokenize(f"<spk_{voice}> {text}".encode(), add_bos=False, special=True) + [128260, 128261, 128257]
        else:
            ids = [128259] + llm.tokenize(f"{voice}: {text}".encode(), add_bos=True, special=True) + [128009, 128260, 128261, 128257]
        toks = []
        for t in llm.generate(ids, temp=.4 if kind == "veena" else .6, top_p=.9, repeat_penalty=1.05 if kind == "veena" else 1.1):
            if t == 128258 or len(toks) > 1500:
                break
            if 128266 <= t < 128266 + 7 * 4096:
                toks.append(t - 128266)
        a, b, c = [], [], []
        for i in range(0, len(toks) // 7 * 7, 7):
            f = [toks[i + k] % 4096 for k in range(7)]
            a.append(f[0]); b += [f[1], f[4]]; c += [f[2], f[3], f[5], f[6]]
        with torch.inference_mode():
            return snac.decode([torch.tensor(z).unsqueeze(0) for z in (a, b, c)]).squeeze().numpy()
    for n, v in (("A-Agastya", "agastya"), ("B-Vinaya", "vinaya")) if kind == "veena" else (("C-Hindi-Male", "Hindi (Male)"), ("D-Hindi-Female", "Hindi (Female)")):
        t = time.time(); save(n, [say(s, v) for s in S], 24000, t)
elif kind == "parler":
    import torch
    from parler_tts import ParlerTTSForConditionalGeneration
    from transformers import AutoTokenizer
    M = "ai4bharat/indic-parler-tts"
    m = ParlerTTSForConditionalGeneration.from_pretrained(M); tk = AutoTokenizer.from_pretrained(M); dt = AutoTokenizer.from_pretrained(m.config.text_encoder._name_or_path)
    d = dt("Rohit speaks in a warm, deep, expressive voice at a moderate pace, like a storyteller. The recording is very high quality, very clear, with no background noise.", return_tensors="pt")
    t = time.time(); out = []; torch.manual_seed(3)
    for s in S:
        p = tk(s, return_tensors="pt")
        out.append(m.generate(input_ids=d.input_ids, attention_mask=d.attention_mask, prompt_input_ids=p.input_ids, prompt_attention_mask=p.attention_mask).cpu().numpy().squeeze())
    save("E-Rohit", out, m.config.sampling_rate, t)
else:
    import torch
    from chatterbox.mtl_tts import ChatterboxMultilingualTTS
    m = ChatterboxMultilingualTTS.from_pretrained(device="cpu")
    t = time.time(); torch.manual_seed(7)
    save("F-Chatterbox", [m.generate(s, language_id="hi", exaggeration=.6, cfg_weight=.4).squeeze().numpy() for s in S], m.sr, t)
# torch 2.7.1: newer ones dropped torch.jit.script
