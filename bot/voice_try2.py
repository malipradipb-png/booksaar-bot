"""Second round of Hindi voices for the owner (30 Dec 2026): 1-3 were not good enough. python bot/voice_try2.py edge|kokoro|chatter OUT"""
import os, subprocess, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import tts
from tts import POLISH
kind, OUT = sys.argv[1:3]; os.makedirs(OUT, exist_ok=True)
S = ["ज़रा सोचिए।", "महीने की पहली तारीख को सैलरी आती है, और बीस तारीख तक जेब खाली हो जाती है।", "आखिर पैसा जाता कहाँ है?",
     "सच यह है कि हम चीज़ें अपनी ज़रूरत के लिए कम, और दूसरों को दिखाने के लिए ज़्यादा खरीदते हैं।", "आज की किताब यही सिखाती है।",
     "अमीर दिखना और अमीर होना, दो बिल्कुल अलग बातें हैं।", "जो इंसान यह फ़र्क समझ गया, उसकी आधी चिंता उसी दिन खत्म हो जाती है।"]


def finish(src, name):
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", src, "-af", POLISH, "-ar", "44100", "-b:a", "160k", f"{OUT}/{name}.mp3"], check=True)


if kind == "edge":
    for name, v, r, p in (("4-Remy", "fr-FR-RemyMultilingualNeural", "-2%", "+0Hz"), ("5-Florian", "de-DE-FlorianMultilingualNeural", "-2%", "+0Hz"),
                          ("6-William", "en-AU-WilliamMultilingualNeural", "-2%", "+0Hz"), ("7-Giuseppe", "it-IT-GiuseppeMultilingualNeural", "-2%", "+0Hz"),
                          ("8-Ava-female", "en-US-AvaMultilingualNeural", "-2%", "+0Hz"), ("9-Swara-female", "hi-IN-SwaraNeural", "-2%", "+0Hz")):
        try:
            tts.VOICE, tts.RATE, tts.PITCH = v, r, p
            a, w, _ = tts.narrate([("x", " ".join(S))], "/tmp/" + name)
            subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", a, "-b:a", "160k", f"{OUT}/{name}.mp3"], check=True)
            print(name, "ok", len(w))
        except Exception as e:
            print(name, "failed", str(e)[:150])
else:
    import numpy as np, soundfile as sf
    if kind == "kokoro":
        from kokoro import KPipeline
        pipe = KPipeline(lang_code="h")
        for n, v in (("10-Omega", "hm_omega"), ("11-Psi", "hm_psi")):
            t = time.time(); out = []
            for s in S:
                for _, _, au in pipe(s, voice=v, speed=0.95):
                    out += [np.asarray(au), np.zeros(int(24000 * .3), np.float32)]
            sf.write("/tmp/k.wav", np.concatenate(out), 24000); finish("/tmp/k.wav", n); print(n, "ok", round(time.time() - t), "s")
    else:
        import torch
        from chatterbox.mtl_tts import ChatterboxMultilingualTTS
        m = ChatterboxMultilingualTTS.from_pretrained(device="cpu")
        for n, ex in (("12-Chatterbox", .5), ("13-Chatterbox-expressive", .75)):
            t = time.time(); out = []; torch.manual_seed(7)
            for s in S:
                out += [m.generate(s, language_id="hi", exaggeration=ex, cfg_weight=.4).squeeze().numpy(), np.zeros(int(m.sr * .3), np.float32)]
            x = np.concatenate(out); sf.write("/tmp/c.wav", x, m.sr); finish("/tmp/c.wav", n); print(n, "ok", round(time.time() - t), "s for", round(len(x) / m.sr), "s of speech")
