"""The storyteller. Every on-screen line is also spoken; the spoken length decides how long the line stays."""
import asyncio, os, re, subprocess, time
import numpy as np
from scipy.io import wavfile

SR = 44100
# warm, close, calm: rumble cut, a little body, clear consonants, gentle compression
POLISH = ("highpass=f=70,equalizer=f=150:t=q:w=1:g=2.5,equalizer=f=330:t=q:w=1.2:g=-2.5,equalizer=f=3600:t=q:w=1.4:g=2.5,"
          "equalizer=f=7200:t=q:w=2:g=-2.5,acompressor=threshold=-22dB:ratio=3:attack=6:release=160")


def speakable(text, lang):
    """Only for the voice: times and quotes are written the way they are said."""
    t = re.sub(r"[\"']", "", text) if lang == "hi" else text.replace('"', "")
    if lang == "hi":
        t = re.sub(r"(\d{1,2}):00", r"\1 बजे", t)
        t = re.sub(r"(\d{1,2}):0?(\d{1,2})", r"\1 बजकर \2 मिनट", t)
    return t.strip()


async def _tts(text, v, path):
    import edge_tts
    await edge_tts.Communicate(text, v[0], rate=v[1], pitch=v[2]).save(path)


def line(text, c, v, path):
    """One spoken line as mono float samples at 44.1 kHz, silence trimmed; None if the voice service fails."""
    say = speakable(text, c["lang"])
    if not re.search(r"[\wऀ-ॿ]", say):
        return None
    for k in range(5):
        try:
            asyncio.run(_tts(say, v, path + ".mp3"))
            subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", path + ".mp3", "-af", POLISH, "-ac", "1", "-ar", str(SR), path + ".wav"], check=True)
            y = wavfile.read(path + ".wav")[1].astype(np.float32) / 32768
            loud = np.flatnonzero(np.abs(y) > .012)
            if len(loud) > SR * .15:
                y = y[max(0, loud[0] - 900):loud[-1] + 4000]
                talk = y[np.abs(y) > .02]
                return y * (.11 / (np.sqrt((talk ** 2).mean()) + 1e-6))
        except Exception as e:
            print("voice retry:", str(e)[:120])
        time.sleep(3 + 4 * k)
    return None


def record(c, scenes, work, who=None):
    """Adds s['say'] (samples) and s['voice'] (seconds) for every line."""
    os.makedirs(work, exist_ok=True)
    v = c["voice"].get(str(who).lower()) or c["voice"][c["narrator"]]
    bad = n = 0
    for i, s in enumerate(scenes):
        s["say"] = [line(x, c, v, os.path.join(work, f"v{i:03d}_{k}")) for k, x in enumerate(s["lines"])]
        s["voice"] = [len(y) / SR if y is not None else 0 for y in s["say"]]
        n += len(s["say"]); bad += sum(y is None for y in s["say"])
    print(f"voice: {n - bad}/{n} lines")
    if bad > n * .1:
        raise RuntimeError("the voice service did not answer for too many lines")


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
