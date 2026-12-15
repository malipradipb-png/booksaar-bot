"""Original sound track, synthesised from scratch: no samples, so no copyright claims."""
import numpy as np
from scipy.io import wavfile
from scipy.signal import butter, fftconvolve, sosfilt

SR = 44100
ROOT = dict(blackfen=41.2, haveli=49.0, gaon=43.65, highway=36.7, train=38.9)


def filt(x, lo=None, hi=None, order=2):
    if lo and hi:
        s = butter(order, [lo, hi], "band", fs=SR, output="sos")
    elif lo:
        s = butter(order, lo, "high", fs=SR, output="sos")
    else:
        s = butter(order, hi, "low", fs=SR, output="sos")
    return sosfilt(s, x).astype(np.float32)


def t(sec):
    return np.arange(int(sec * SR), dtype=np.float32) / SR


def slow(rng, n, every):
    """Smooth random curve 0..1, one new value about every `every` seconds."""
    k = max(4, int(n / SR / every) + 3)
    return np.interp(np.linspace(0, k - 1, n), np.arange(k), rng.random(k)).astype(np.float32)


def norm(x, peak=1.0):
    return (x / (np.abs(x).max() + 1e-9) * peak).astype(np.float32)


def env(n, a, r):
    e = np.ones(n, np.float32)
    a, r = min(int(a * SR), n // 2), min(int(r * SR), n // 2)
    e[:a] = np.linspace(0, 1, a) ** 2
    e[n - r:] = np.linspace(1, 0, r) ** 2
    return e


def fx(kind, rng):
    noise = lambda s: rng.standard_normal(int(s * SR)).astype(np.float32)
    if kind == "wind":
        x = filt(noise(7), 180, 700) * (0.2 + slow(rng, 7 * SR, 1.2)) ** 2
        return norm(x * env(len(x), 2, 2.5), .5)
    if kind == "rain":
        x = filt(noise(9), 900, 7000) * .5 + filt(noise(9), hi=300) * .6
        return norm(x * env(len(x), 2, 2.5), .4)
    if kind == "static":
        x = filt(noise(2.2), 1200, 6000) * (slow(rng, int(2.2 * SR), .06) > .35)
        return norm(x * env(len(x), .05, .6), .28)
    if kind == "whisper":
        x = filt(noise(3.2), 1500, 5200) * slow(rng, int(3.2 * SR), .13) ** 2
        return norm(x * env(len(x), .8, 1), .35)
    if kind == "crickets":
        q = t(7)
        x = np.sin(2 * np.pi * 4300 * q) * (np.sin(2 * np.pi * 27 * q) > 0) * (np.sin(2 * np.pi * 1.1 * q) > -.2)
        return norm(filt(x, 3000, 6000) * env(len(q), 1.5, 2), .13)
    if kind == "heartbeat":
        q, out = t(.32), np.zeros(int(6 * SR), np.float32)
        b = np.sin(2 * np.pi * (34 * q + 5 * (1 - np.exp(-q * 22)))) * np.exp(-q * 15)
        for k in range(6):
            for d, g in ((0, 1), (.3, .65)):
                a = int((k * .95 + d) * SR)
                out[a:a + len(b)] += b * g
        return norm(out, .8)
    if kind in ("knock", "footsteps"):
        gaps = [0, .42, .84] if kind == "knock" else list(np.cumsum([0] + [.62 + rng.uniform(-.05, .05) for _ in range(6)]))
        out = np.zeros(int((gaps[-1] + 1) * SR), np.float32)
        for k, g in enumerate(gaps):
            q = t(.28)
            f = 150 if kind == "knock" else 85
            h = np.sin(2 * np.pi * f * q) * np.exp(-q * 32) + filt(noise(.28), 200, 1800)[:len(q)] * np.exp(-q * 60) * .8
            a = int(g * SR)
            out[a:a + len(h)] += h * (1 if kind == "knock" else .4 + .1 * k)
        return norm(out, .7 if kind == "knock" else .45)
    if kind == "creak":
        n = int(2.4 * SR)
        f = 90 + 160 * slow(rng, n, .5)
        ph = np.cumsum(f) / SR
        x = ((ph % 1) < .06).astype(np.float32)
        x = filt(x, 500, 900) + filt(x, 1500, 2300) * .6
        return norm(x * slow(rng, n, .25) * env(n, .2, .6), .4)
    if kind == "bell":
        q = t(5)
        b = 392 * rng.choice([1, .944, 1.06])
        x = sum(np.sin(2 * np.pi * b * r * q) * np.exp(-q * d) * g for r, d, g in
                ((.5, .7, .5), (1, 1, 1), (1.19, 1.4, .7), (1.56, 1.9, .5), (2.0, 2.5, .6), (2.74, 3.6, .3), (4.1, 6, .2)))
        return norm(x, .42)
    if kind == "hum":
        q = t(7)
        x = sum(np.sin(2 * np.pi * 60 * k * q) / k for k in (1, 2, 3, 5)) * (.8 + .2 * slow(rng, len(q), .1))
        return norm(x * env(len(q), 1.5, 2), .22)
    if kind == "train":
        out = filt(noise(9), hi=170) * 1.1
        for k in range(int(9 / .9)):
            for d in (0, .17):
                q = t(.12)
                h = filt(noise(.12), 250, 2200)[:len(q)] * np.exp(-q * 40)
                a = int((k * .9 + d) * SR)
                out[a:a + len(h)] += h * 1.6
        return norm(out * env(len(out), 2, 2.5), .5)
    if kind == "horn":
        q = t(3.6)
        x = sum(np.tanh(2 * np.sin(2 * np.pi * f * q * (1 - .006 * q))) for f in (233, 277, 349))
        return norm(filt(x, 150, 1300) * env(len(q), .25, 1.8), .33)
    if kind == "thunder":
        x = filt(noise(5), hi=150) * np.exp(-t(5) * .9) * (.3 + slow(rng, 5 * SR, .18))
        return norm(x, .85)
    return None


def hit(rng):
    """Shock: short rising swell ends in a deep impact with a dissonant scrape."""
    up = t(1.1)
    rise = filt(rng.standard_normal(len(up)).astype(np.float32), 400, 5000) * (up / 1.1) ** 4 * .5
    q = t(4)
    boom = np.sin(2 * np.pi * (30 * q + 9 * (1 - np.exp(-q * 9)))) * np.exp(-q * 1.6)
    scr = sum(np.sin(2 * np.pi * f * q + 3 * np.sin(2 * np.pi * 5.3 * q)) for f in (622, 659, 698, 932, 988)) * np.exp(-q * 2.4) * .16
    burst = filt(rng.standard_normal(len(q)).astype(np.float32), 100, 3500) * np.exp(-q * 9) * .7
    return np.concatenate([rise, norm(boom + scr + burst, .95)]), 1.1


def build(key, scenes, total, out, seed):
    """scenes have start, end, mood, sound. Writes a stereo wav of exactly `total` seconds."""
    rng = np.random.default_rng(seed)
    n = int(total * SR)
    root = ROOT[key] * rng.choice([1, 1.06, .94])
    level = dict(quiet=.35, uneasy=.6, dread=1.0, shock=1.0, silence=.05)
    pts = [(0, 0.0)]
    for s in scenes:
        pts += [(s["start"] + 1.0, level[s["mood"]]), (s["end"], level[s["mood"]])]
    pts.append((total, 0))
    lev = np.interp(np.arange(0, n, 441) / SR, *zip(*pts))
    lev = np.interp(np.arange(n), np.arange(0, n, 441), lev).astype(np.float32)
    mix = []
    for ch in range(2):
        tri = np.zeros(n, np.float32)
        tt = np.arange(n, dtype=np.float64) / SR
        for r, g in ((1, 1), (1.003, .8), (2.0, .4), (3.0, .16)):
            tri += (np.sin(2 * np.pi * root * r * (1 + ch * .0008) * tt) * g).astype(np.float32) * (.5 + .5 * slow(rng, n, 6))
        dis = np.zeros(n, np.float32)  # clashing upper voices, only heard when dread is high
        for r, g in ((4.24, .30), (4.5, .22), (6.36, .16), (8.48, .10)):
            dis += (np.sin(2 * np.pi * root * r * tt + ch) * g).astype(np.float32) * slow(rng, n, 4) ** 2
        air = filt(rng.standard_normal(n).astype(np.float32), 120, 900) * slow(rng, n, 5) * .5
        mix.append(tri * .20 * (.25 + .75 * lev) + dis * .17 * lev ** 2 + air * .10 * (.4 + .6 * lev))
    wet = np.zeros((2, n + SR * 8), np.float32)
    prev = None
    for s in scenes:
        if s["mood"] == "shock":
            h, lead = hit(rng)
            a = max(0, int((s["start"] + s.get("black", 0) - lead) * SR))
            wet[:, a:a + len(h)] += h[: wet.shape[1] - a] * .85
        if s["sound"] != "none" and s["mood"] != "silence":
            x = fx(s["sound"], rng)
            a = int((s["start"] + (.6 if s["sound"] != prev else 1.5)) * SR)
            pan = rng.uniform(.3, .7)
            m = min(len(x), wet.shape[1] - a)
            wet[0, a:a + m] += x[:m] * (1 - pan) * 1.2
            wet[1, a:a + m] += x[:m] * pan * 1.2
            prev = s["sound"]
    q = t(2.6)
    res = []
    for ch in range(2):
        ir = filt(rng.standard_normal(len(q)).astype(np.float32) * np.exp(-q * 2.6), 150, 4500)
        ir /= np.sqrt((ir ** 2).sum())
        r = wet[ch] * .8 + fftconvolve(wet[ch], ir)[: wet.shape[1]].astype(np.float32) * .28
        res.append(mix[ch] + r[:n])
    bed = np.stack(res, 1)
    if any(v is not None for s in scenes for v in s.get("say", [])):
        import voice
        talk, duck = voice.track(scenes, total)
        room = fftconvolve(talk, ir[: int(SR * 1.1)])[:n].astype(np.float32) * .10  # the storyteller sits in the same dark room
        bed = bed * (1 - .62 * duck)[:, None] + (talk * 1.75 + room)[:, None]
    y = np.tanh(bed * 1.15)
    y[-SR * 2:] *= np.linspace(1, 0, SR * 2)[:, None]
    wavfile.write(out, SR, (y * 30000).astype(np.int16))
    return out
