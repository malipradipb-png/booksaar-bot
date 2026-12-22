"""The storyteller. Every on-screen line is also spoken; the spoken length decides how long the line stays."""
import re, subprocess
import numpy as np
from scipy.io import wavfile

SR = 44100
# warm, close, calm: rumble cut, a little body, clear consonants, gentle compression
POLISH = ("highpass=f=70,equalizer=f=150:t=q:w=1:g=2.5,equalizer=f=330:t=q:w=1.2:g=-2.5,equalizer=f=3600:t=q:w=1.4:g=2.5,"
          "equalizer=f=7200:t=q:w=2:g=-2.5,acompressor=threshold=-22dB:ratio=3:attack=6:release=160")


def speakable(text, lang):
    """Only for the voice: times, years and quotes are written the way they are said."""
    t = text.replace('"', "").strip(" '")
    if lang == "hi":
        t = t.replace("'", "")
        t = re.sub(r"(\d{1,2}):00", r"\1 बजे", t)
        t = re.sub(r"(\d{1,2}):0?(\d{1,2})", r"\1 बजकर \2 मिनट", t)
        t = re.sub(r"\b19(\d\d)\b", lambda m: "उन्नीस सौ " + str(int(m.group(1))), t)
    return t.strip(" ,")


# The cast. (engine, voice, pitch, pace). Pitch 0.9 = deeper, 1.1 = younger.
CAST = dict(
    hi=dict(male=("k", "hm_psi", .93, .95), deep=("k", "hm_omega", .86, .90), female=("k", "hf_alpha", .95, .95), old_man=("k", "hm_omega", .90, .82),
            old_woman=("k", "hf_beta", .86, .80), woman=("k", "hf_beta", .97, .92), child=("k", "hf_alpha", 1.17, .95), man=("k", "hm_omega", 1.0, .95),
            boy=("k", "hf_alpha", 1.10, 1.0), girl=("k", "hf_beta", 1.16, 1.0), small=("k", "hf_alpha", 1.27, .93), father=("k", "hm_psi", 1.02, 1.0), mother=("k", "hf_alpha", .99, .98)),
    en=dict(male=("k", "am_onyx", .96, .92), deep=("k", "am_onyx", .90, .88), female=("k", "af_nicole", .98, 1.0), old_man=("k", "am_fenrir", .88, .85),
            old_woman=("k", "af_bella", .88, .85), woman=("k", "af_bella", .97, .92), child=("k", "af_sky", 1.15, .95), man=("k", "am_michael", .97, .95),
            boy=("k", "af_sky", 1.08, 1.0), girl=("k", "af_bella", 1.14, 1.0), small=("k", "af_sky", 1.25, .95), father=("k", "am_michael", .95, .98), mother=("k", "af_bella", .99, .97)))
# Microsoft neural voices (the ones Book Saar uses), through edge-tts: (voice, pitch in Hz, rate in %)
EDGE = dict(
    hi=dict(male=("hi-IN-MadhurNeural", -2, 0), deep=("hi-IN-MadhurNeural", -8, -4), female=("hi-IN-SwaraNeural", 0, 0), old_man=("hi-IN-MadhurNeural", -12, -12),
            old_woman=("hi-IN-SwaraNeural", -10, -14), woman=("hi-IN-SwaraNeural", -3, -2), child=("hi-IN-SwaraNeural", 30, 2), man=("hi-IN-MadhurNeural", 3, 0),
            boy=("hi-IN-SwaraNeural", 18, 4), girl=("hi-IN-SwaraNeural", 28, 4), small=("hi-IN-SwaraNeural", 40, 0), father=("hi-IN-MadhurNeural", 4, 2), mother=("hi-IN-SwaraNeural", 2, 0)),
    en=dict(male=("en-US-ChristopherNeural", -2, -4), deep=("en-US-GuyNeural", -6, -6), female=("en-US-JennyNeural", 0, 0), old_man=("en-US-RogerNeural", -8, -10),
            old_woman=("en-US-MichelleNeural", -10, -12), woman=("en-US-MichelleNeural", 0, -2), child=("en-US-AnaNeural", 0, 0), man=("en-US-EricNeural", 0, 0),
            boy=("en-US-AnaNeural", -6, 2), girl=("en-US-AnaNeural", 4, 2), small=("en-US-AnaNeural", 10, 0), father=("en-US-SteffanNeural", 0, 0), mother=("en-US-AriaNeural", 0, 0)))
ENGINE = "kokoro"  # "edge" = Microsoft voices for every language; kokoro stays as the fallback
EDGE_LANGS = ("hi", "en")  # languages that use the Microsoft voices. English: the owner chose Jenny (female narrator) on 22 Dec 2026


def edge(text, lang, who, pace):
    import asyncio, edge_tts
    v, hz, r = EDGE[lang][who]
    rate = int(round((pace - 1) * 100 + r))
    async def go():
        await edge_tts.Communicate(text, v, rate=f"{rate:+d}%", pitch=f"{hz:+d}Hz").save("/tmp/_e.mp3")
    for _ in range(3):
        try:
            asyncio.run(go())
            subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", "/tmp/_e.mp3", "-af", f"aresample={SR}," + POLISH, "-ac", "1", "/tmp/_w.wav"], check=True)
            return wavfile.read("/tmp/_w.wav")[1].astype(np.float32) / 32768
        except Exception as e:
            err = e
    print("edge voice failed, kokoro speaks this line:", str(err)[:100])
    return None


PACE = dict(quiet=1.0, uneasy=.96, dread=.87, shock=.84, silence=.88)
REST = dict(quiet=.30, uneasy=.40, dread=.62, shock=.8, silence=.75)  # pause between two sentences
_pipes = {}


def synth(text, lang, who, pace):
    """One sentence by one member of the cast -> samples at 44.1 kHz."""
    eng, v, pitch, rate = CAST[lang][who]
    y = edge(text, lang, who, pace) if (ENGINE == "edge" or lang in EDGE_LANGS) else None
    if y is not None:
        return trim(y)
    from kokoro import KPipeline
    code = "h" if lang == "hi" else "a"
    if code not in _pipes:
        _pipes[code] = KPipeline(lang_code=code, repo_id="hexgrad/Kokoro-82M")
    y = np.concatenate([np.asarray(r.audio) for r in _pipes[code](text, voice=v, speed=max(.6, rate * pace / pitch))])
    wavfile.write("/tmp/_v.wav", 24000, (np.clip(y, -1, 1) * 32000).astype(np.int16))
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", "/tmp/_v.wav", "-af", f"aresample={SR},asetrate={int(SR * pitch)},aresample={SR}," + POLISH,
                    "-ac", "1", "/tmp/_w.wav"], check=True)
    return trim(wavfile.read("/tmp/_w.wav")[1].astype(np.float32) / 32768)


def trim(y):
    on = np.flatnonzero(np.convolve(np.abs(y), np.ones(900) / 900, "same") > .005)
    if not len(on):
        return None
    y = y[max(0, on[0] - 1200):on[-1] + 4500]
    y[-2000:] *= np.linspace(1, 0, 2000)
    talk = y[np.abs(y) > .02]
    return y * (.11 / (np.sqrt((talk ** 2).mean()) + 1e-6))


def whisper(y, rng):
    """Keeps the mouth, removes the vocal cords: the same words, breathed."""
    from scipy.ndimage import uniform_filter1d
    from scipy.signal import istft, stft
    f, _, Z = stft(y, SR, nperseg=1024, noverlap=768)
    m = uniform_filter1d(np.abs(Z), 9, axis=0) * np.clip(f / 1400, .05, 1.5)[:, None]
    w = istft(m * np.exp(2j * np.pi * rng.random(Z.shape)), SR, nperseg=1024, noverlap=768)[1][:len(y)].astype(np.float32)
    return w * (.085 / (np.sqrt((w[np.abs(w) > np.abs(w).max() * .08] ** 2).mean()) + 1e-6))


def perform(text, c, narrator, mood, rng, cast=()):
    """Acts one on-screen line: narrator and characters in their own voices, pauses between sentences, whispers where the text whispers."""
    out, n = [], 0
    cast, last = list(cast), narrator
    for k, seg in enumerate(re.split(r"(?:(?<=\s)|^)('.+?[।.?!,]?')(?=\s|$|[।,.])", text)):
        if not re.search(r"[\w\u0900-\u097F]", seg or ""):
            continue
        who, soft = narrator, False
        if k % 2 == 1:  # words inside quotation marks
            last = cast.pop(0) if cast else last
            who, soft = last.rstrip("~"), last.endswith("~")
        for sent in re.split(r"(?<=[।?!.])\s+", seg.strip()):
            t = speakable(sent, c["lang"])
            if not re.search(r"[\w\u0900-\u097F]", t):
                continue
            y = synth(t, c["lang"], who, PACE[mood] * (.93 if soft else 1))
            if y is None:
                continue
            if soft:
                y = y * .75 + whisper(y, rng) * .65
            if n:
                out.append(np.zeros(int(SR * REST[mood] * rng.uniform(.85, 1.2)), np.float32))
            out.append(y); n += 1
    return np.concatenate(out) if out else None


def record(c, scenes, work, who=None):
    """Adds s['say'] (samples) and s['voice'] (seconds) for every line."""
    narrator = str(who).lower() if str(who).lower() in ("male", "female") else c["narrator"]
    if narrator == "male" and c.get("deep"):
        narrator = "deep"
    rng = np.random.default_rng(4)
    bad = n = 0
    for s in scenes:
        s["say"] = []
        for k, x in enumerate(s["lines"]):
            try:
                s["say"].append(perform(x, c, narrator, s["mood"], rng, (s.get("who") or [[], []])[k]))
            except Exception as e:
                print("voice failed:", x[:50], str(e)[:150]); s["say"].append(None)
        s["voice"] = [len(y) / SR if y is not None else 0 for y in s["say"]]
        n += len(s["say"]); bad += sum(y is None for y in s["say"])
    print(f"voice: {n - bad}/{n} lines")
    if bad > n * .1:
        raise RuntimeError("the voice did not work for too many lines")


def track(scenes, total):
    """The whole narration on one timeline, plus a 0..1 curve that tells the background when to step back."""
    n = int(total * SR)
    y, duck = np.zeros(n, np.float32), np.zeros(n // 441 + 2, np.float32)
    for s in scenes:
        for v, (a, b) in zip(s.get("say", []), s["when"]):
            if v is None:
                continue
            p = int((a + .2) * SR)
            m = min(len(v), n - p)
            y[p:p + m] += v[:m]
            duck[max(0, int(a * 100) - 10):int((a + .2 + len(v) / SR) * 100) + 25] = 1
    k = np.hanning(45); k /= k.sum()
    duck = np.convolve(duck, k, "same")
    return y, np.interp(np.arange(n) / 441, np.arange(len(duck)), duck).astype(np.float32)
