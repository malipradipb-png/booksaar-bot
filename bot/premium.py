"""Premium look for Book Saar Hindi (owner, 28 Dec 2026: "video ko premium banao, thumbnail clickbait").

VIDEO      a new cinematic full-screen picture about every 11 seconds (two camera moves per picture, soft cross-fades),
           opening shot with the 3D book, gold chapter cards, big gold key phrases, clean captions, floating dust,
           a thin gold progress line and a very quiet music bed made from scratch (no copyright).
THUMBNAIL  one strong face, the 3D book and a 3-line Hindi hook that makes people curious but is true.
Pictures are drawn on the GitHub machine by the same free photo model the horror films use, then sharpened.
Everything falls back to arc.py if this fails."""
import html, math, os, re, subprocess, sys, time
import cv2, numpy as np
import arc, render
from render import CAP_FONT, FONTS, ts

W, H, FPS = 1920, 1080, 24
GOLD = "#F6C453"
PIC_SEC, FADE, INTRO, CARD = 18.0, 0.7, 6.5, 3.8
SAFE = "fully clothed, buttoned shirt or kurta"  # the word "modest" put a headscarf on everybody
ART = "cinematic film still, photorealistic, warm golden light, rich natural colours, shallow depth of field, 35mm, highly detailed"
NEG = ("nude, naked, topless, shirtless, bare chest, swimsuit, underwear, cleavage, painting, illustration, cartoon, anime, "
       "3d render, doll, text, letters, watermark, logo, extra fingers, extra limbs, deformed hands, deformed, blurry, lowres, nsfw, "
       "picture frame, border, collage, duplicate person")


# ---------------------------------------------------------------- pictures
_up = None


def upscaler():
    """Real-ESRGAN 'general x4' (small network): turns the 768 px picture into a crisp full-HD one."""
    global _up
    if _up is None:
        import requests, torch
        from torch import nn
        f = os.path.expanduser("~/.cache/huggingface/realesr-general-x4v3.pth")
        if not os.path.exists(f):
            os.makedirs(os.path.dirname(f), exist_ok=True)
            r = requests.get("https://github.com/xinntao/Real-ESRGAN/releases/download/v0.2.5.0/realesr-general-x4v3.pth", timeout=120)
            r.raise_for_status()
            open(f, "wb").write(r.content)
        body = [nn.Conv2d(3, 64, 3, 1, 1), nn.PReLU(64)]
        for _ in range(32):
            body += [nn.Conv2d(64, 64, 3, 1, 1), nn.PReLU(64)]
        body.append(nn.Conv2d(64, 48, 3, 1, 1))

        class Net(nn.Module):
            def __init__(self):
                super().__init__()
                self.body = nn.ModuleList(body)
                self.upsampler = nn.PixelShuffle(4)

            def forward(self, x):
                y = x
                for m in self.body:
                    y = m(y)
                return self.upsampler(y) + nn.functional.interpolate(x, scale_factor=4, mode="nearest")
        _up = Net()
        _up.load_state_dict(torch.load(f, map_location="cpu", weights_only=True)["params"])
        _up.eval()
    return _up


def sharpen(path):
    try:
        import torch
        im = cv2.imread(path)
        x = torch.from_numpy(im[:, :, ::-1].copy()).permute(2, 0, 1)[None].float() / 255
        with torch.no_grad():
            y = upscaler()(x)[0].clamp(0, 1).mul(255).byte().permute(1, 2, 0).numpy()[:, :, ::-1]
        cv2.imwrite(path, y, [cv2.IMWRITE_JPEG_QUALITY, 93])
    except Exception as e:
        print("sharpen skipped:", repr(e)[:200])


def draw(prompt, seed, out, w=768, h=432, steps=6):
    sys.path.insert(0, os.path.join(render.HERE, "..", "horror"))
    import pics
    pics.use({"photo": True})
    pics.PHOTO_NEG = NEG
    f = pics.make(prompt, seed, out, w, h, steps)
    if f and not os.environ.get("FAKE_PICS"):
        sharpen(f)
    return f


def cut(t, n):
    return " ".join(re.sub(r"[^\w ,'-]", " ", str(t)).split()[:n]).strip(" ,")


def scene_plan(p, words, total, chaps):
    """Timeline -> one picture idea about every 22 s, never running across a chapter start."""
    marks = [c[0] for c in chaps[1:]] + [total]
    out, i0, a = [], 0, 0.0
    for m in marks:
        n = max(1, round((m - a) / PIC_SEC))
        for k in range(n):
            s, e = a + (m - a) * k / n, a + (m - a) * (k + 1) / n
            out.append(dict(a=s, b=e, text=" ".join(w[2] for w in words if s <= w[0] < e)))
        a = m
    from llm import chat
    spare = ["an empty Indian street at dawn, soft fog, one glowing lamp", "an Indian man, 30, white shirt, thinks at a wooden desk by a window",
             "a small green plant in a clay pot on a sunny window sill", "an Indian woman, 35, blue kurta, walks through a park in the morning",
             "a long straight road through green fields under a dramatic sky", "an elderly Indian man, grey kurta, smiles on a bench at sunset",
             "a single burning oil lamp on a dark wooden table", "an Indian student, 20, checked shirt, looks out of a bus window in the rain"]
    todo = [out[i:i + 8] for i in range(0, len(out), 8)]
    tried = set()
    while todo:   # 29 Dec 2026: with 16 at once the answer was cut short and 13 pictures looked the same
        part = todo.pop(0)
        got = []
        try:
            d = chat("You are the picture director of a premium Hindi book-summary film. Reply with JSON only.",
                     f"""Book: "{p['book']}" by {p['author']}.
Below are {len(part)} pieces of the narration (Hindi). For EACH give:
"pic": one English sentence, 12-20 words, describing ONE realistic movie shot that shows what is being said. Set it in modern India.
 Prefer ONE person in a clear place with a clear feeling, or a strong symbol without people (an empty road at dawn, a candle, a locked door).
 If the piece tells about a man, show a man; a woman, a woman; and show what happens to them. Say age, clothes, place and light. Vary people, places and distance; never the same kind of shot twice in a row.
 Avoid: crowds, close-ups of hands, screens or paper with writing, books, famous people, religion, violence, bedrooms, water scenes.
"key": for about every third piece a striking phrase of 3-6 words copied WORD FOR WORD from that piece, complete and
 meaningful on its own like a slogan, else "".
Return {{"scenes": [{{"pic": "...", "key": "..."}}]}} with exactly {len(part)} items in order.

""" + "\n".join(f"{n}. {x['text'][:420]}" for n, x in enumerate(part, 1)), as_json=True, max_tokens=4500, temperature=0.7, side=True)
            got = d.get("scenes") or []
        except Exception as e:
            print("::warning::picture ideas failed:", repr(e)[:200])
        short = part[len(got):]
        if short and id(short[0]) not in tried:
            tried.add(id(short[0]))
            todo.append(short)
        for n, x in enumerate(part):
            g = got[n] if n < len(got) and isinstance(got[n], dict) else {}
            x["pic"] = str(g.get("pic") or spare[out.index(x) % len(spare)])
            key = re.sub(r"[^\u0900-\u097F ]", "", str(g.get("key") or "")).strip()
            said = re.sub(r"[^\u0900-\u097F ]", "", x["text"])
            x["key"] = key if 2 <= len(key.split()) <= 7 and key in said and len(key) <= 42 else ""
    return out


def picture_prompt(s):
    people = re.search(r"\b(man|woman|men|women|boy|girl|person|people|father|mother|student|worker|farmer|couple|friend|child|children|he|she|teacher|owner)\b", s, re.I)
    if people and "indian" not in s.lower():
        s = "Indian " + s
    return (f"{SAFE}, " if people else "") + cut(s, 26) + ", " + ART


def pictures(sc, work, seed):
    d = os.path.join(work, "prem")
    os.makedirs(d, exist_ok=True)
    t0, last, got = time.time(), None, 0
    for i, s in enumerate(sc):
        f = draw(picture_prompt(s["pic"]), seed + i, os.path.join(d, f"{i:03d}.jpg"))
        got += bool(f)
        s["file"] = f or last
        last = s["file"] or last
        if i % 5 == 0:
            print(f"picture {i + 1}/{len(sc)} {time.time() - t0:.0f}s", flush=True)
    if got < len(sc) * .8:
        raise RuntimeError("too few pictures")
    for s in sc:
        s["file"] = s["file"] or last
    return sc


def preview(sc, out):
    """All pictures on one sheet, so somebody can look at them before the video goes public."""
    t = []
    for i, s in enumerate(sc):
        x = cv2.resize(cv2.imread(s["file"]), (320, 180), interpolation=cv2.INTER_AREA)
        cv2.putText(x, str(i), (8, 24), 0, .8, (0, 255, 255), 2)
        t.append(x)
    while len(t) % 6:
        t.append(np.zeros_like(t[0]))
    cv2.imwrite(out, np.vstack([np.hstack(t[k:k + 6]) for k in range(0, len(t), 6)]))


# ---------------------------------------------------------------- overlays (drawn by the browser: correct Hindi shaping)
def shots(jobs, work):
    """jobs = [(html body, css, out)]: transparent full-HD pictures."""
    from playwright.sync_api import sync_playwright
    with sync_playwright() as pw:
        b = pw.chromium.launch(**({"executable_path": os.environ["CHROME"]} if os.environ.get("CHROME") else {}))
        pg = b.new_page(viewport={"width": W, "height": H})
        for body, css, out in jobs:
            src = out + ".html"
            open(src, "w", encoding="utf-8").write(
                f'<!doctype html><html><head><meta charset="utf-8"><style>{arc.fonts()}'
                f'html,body{{margin:0;width:{W}px;height:{H}px;overflow:hidden;background:transparent;font-family:Dev,sans-serif}}{css}</style></head>'
                f'<body>{body}{arc.FIT}</body></html>')
            pg.goto("file://" + os.path.abspath(src))
            pg.wait_for_timeout(350)
            pg.screenshot(path=out, omit_background=True)
        b.close()


GOLD_TEXT = "background:linear-gradient(180deg,#FFF1BF,#F6C453 55%,#C98A1B);-webkit-background-clip:text;background-clip:text;color:transparent"
BOOK_GOLD = arc.BOOK_CSS.replace("linear-gradient(180deg,#d8fff7 0%,#5fe0d0 55%,#2aa9a0 100%)", "linear-gradient(180deg,#FFF6D6 0%,#F6C453 60%,#D49A2A 100%)") \
    .replace("color:#5fe0d0", "color:#F6C453").replace("color:#e8f6f4", "color:#FFF3D0")
BOOK_GOLD += ".bk .t{width:100%}"  # long words must shrink, not run off the cover
BOOK_GOLD += ".bk .front{box-shadow:inset 0 0 0 calc(var(--w)*.012) rgba(246,196,83,.55)}"


def overlays(p, sc, chaps, art, work):
    d = os.path.join(work, "ov")
    os.makedirs(d, exist_ok=True)
    jobs = []
    f = lambda n: os.path.join(d, n + ".png")
    jobs.append((arc.book(p, art), BOOK_GOLD + ".bk{--w:470px;--h:705px;--d:66px;--ry:28deg;left:250px;top:120px}", f("book")))
    jobs.append((f'<div class="w"><div class="k">BOOK SUMMARY · हिंदी में</div><div class="t">{html.escape(p.get("book_hi") or p["book"])}</div>'
                 f'<div class="a">{html.escape(p["author"])}</div></div>',
                 ".w{position:absolute;left:880px;right:110px;top:270px}.k{font-size:38px;letter-spacing:5px;color:#fff;opacity:.9}"
                 f".t{{font-size:104px;line-height:1.3;margin:8px 0 14px;padding-top:12px;text-wrap:balance;{GOLD_TEXT};filter:drop-shadow(0 6px 14px rgba(0,0,0,.8))}}"
                 ".a{font-size:46px;color:#fff;border-left:6px solid #F6C453;padding-left:20px}", f("title")))
    jobs.append(('<div class="b"><i></i>बुक सार हिंदी</div>',
                 ".b{position:absolute;left:56px;top:40px;font-size:34px;color:#fff;opacity:.88;text-shadow:0 2px 8px #000;display:flex;align-items:center;gap:14px}"
                 ".b i{width:12px;height:34px;background:#F6C453;border-radius:3px}", f("brand")))
    n = 0
    for i, (_, t) in enumerate(chaps):
        if i == 0:
            continue
        special = {"हमारी राय": "किताब की अच्छी और कमज़ोर बातें", "आखिरी बात": "सबसे बड़ी सीख और अगला कदम"}.get(t)
        n += not special
        num = f'<div class="n">{n}</div>' if not special else ""
        lab = t if special else "अध्याय"
        jobs.append((f'<div class="c">{num}<div><div class="l">{html.escape(lab)}</div><div class="t">{html.escape(special or t)}</div></div></div>',
                     ".c{position:absolute;left:150px;right:150px;top:300px;height:380px;display:flex;align-items:center;justify-content:center;gap:56px}"
                     f".n{{font-family:Serif;font-size:360px;line-height:1;{GOLD_TEXT}}}.l{{font-size:46px;letter-spacing:4px;color:{GOLD}}}"
                     ".t{font-size:96px;line-height:1.2;color:#fff;max-width:1150px;text-wrap:balance;text-shadow:0 6px 24px #000}", f(f"card{i}")))
    for i, s in enumerate(sc):
        if s.get("key"):
            jobs.append((f'<div class="q"><i></i><span>{html.escape(s["key"])}</span></div>',
                         ".q{position:absolute;left:110px;top:330px;max-width:1150px;display:flex;gap:34px;align-items:stretch}"
                         ".q i{flex:none;width:12px;background:#F6C453;border-radius:6px;box-shadow:0 0 24px rgba(246,196,83,.8)}"
                         f".q span{{font-size:128px;line-height:1.32;padding:14px 10px 0 0;text-wrap:balance;{GOLD_TEXT};filter:drop-shadow(0 4px 3px rgba(0,0,0,.9)) drop-shadow(0 0 26px rgba(0,0,0,.8))}}", f(f"key{i}")))
    shots(jobs, work)
    return {os.path.basename(o)[:-4]: layer(o) for _, _, o in jobs}


def layer(path):
    """PNG -> cropped (x, y, colour already multiplied by alpha, alpha)."""
    im = cv2.imread(path, cv2.IMREAD_UNCHANGED)
    ys, xs = np.where(im[..., 3] > 2)
    if not len(ys):
        return None
    y0, y1, x0, x1 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
    im = im[y0:y1, x0:x1]
    a = cv2.merge([im[..., 3]] * 3)
    return x0, y0, cv2.multiply(im[..., :3], a, scale=1 / 255), a


def put(fr, L, o=1.0, dx=0, dy=0):
    if L is None or o <= 0.004:
        return
    x, y, c, a = L
    x, y = int(x + dx), int(y + dy)
    x0, y0, x1, y1 = max(x, 0), max(y, 0), min(x + c.shape[1], W), min(y + c.shape[0], H)
    if x1 <= x0 or y1 <= y0:
        return
    c, a = c[y0 - y:y1 - y, x0 - x:x1 - x], a[y0 - y:y1 - y, x0 - x:x1 - x]
    if o < 1:
        c, a = cv2.convertScaleAbs(c, alpha=o), cv2.convertScaleAbs(a, alpha=o)
    r = fr[y0:y1, x0:x1]
    fr[y0:y1, x0:x1] = cv2.add(cv2.multiply(r, cv2.bitwise_not(a), scale=1 / 255), c)


ease = lambda x: (lambda v: v * v * (3 - 2 * v))(min(1.0, max(0.0, x)))
inout = lambda t, a, b, f=.5: min(ease((t - a) / f), ease((b - t) / f))


# ---------------------------------------------------------------- captions, music, film
STICK = set("में से को का के की ने पर है हैं था थे थी हूँ हो ही भी तक तो और या लिए साथ".split())


def groups(words, limit=6, chars=34):
    """Caption lines: break where the voice pauses; never start a line with a small word like में / है."""
    out, cur = [], []
    for i, w in enumerate(words):
        cur.append(w)
        nx = words[i + 1] if i + 1 < len(words) else None
        pause = nx is None or nx[0] - w[1] > .16
        full = len(cur) >= limit or len(" ".join(x[2] for x in cur)) >= chars
        if pause and len(cur) > 1 or nx is None or full and (nx[2] not in STICK or len(cur) >= limit + 2):
            out.append(cur)
            cur = []
    return out


def captions(words, work, total):
    head = f"""[Script Info]
ScriptType: v4.00+
PlayResX: {W}
PlayResY: {H}
WrapStyle: 0
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Cap,{CAP_FONT},100,&H00FFFFFF,&H00FFFFFF,&H00101010,&H90000000,0,0,0,0,100,100,0,0,1,4,3,2,120,120,64,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    g, ev = groups(words), []
    for gi, x in enumerate(g):
        end_g = min(g[gi + 1][0][0] if gi + 1 < len(g) else total, x[-1][1] + 1.0)
        cl = [re.sub(r"[{}\\]", "", w[2]) for w in x]
        for wi, w in enumerate(x):
            e = x[wi + 1][0] if wi + 1 < len(x) else end_g
            if e > w[0]:
                ev.append(f"Dialogue: 0,{ts(w[0])},{ts(e)},Cap,,0,0,0,," + " ".join(
                    f"{{\\c&H0053C4F6&}}{c}{{\\c&H00FFFFFF&}}" if k == wi else c for k, c in enumerate(cl)))
    f = os.path.join(work, "cap_prem.ass")
    open(f, "w", encoding="utf-8").write(head + "\n".join(ev) + "\n")
    return f


def music(out, sr=44100):
    """32 s loop of soft pads and a few piano-like notes, made from sine waves: nothing sampled, no copyright."""
    from scipy.io import wavfile
    from scipy.signal import butter, sosfilt
    n, bar = 32 * sr, 8 * sr
    L, R = np.zeros(n, np.float32), np.zeros(n, np.float32)
    rng = np.random.default_rng(5)
    chords = [(110.0, 164.81, 220.0, 261.63, 329.63), (87.31, 130.81, 220.0, 261.63, 349.23),
              (130.81, 196.0, 261.63, 329.63, 392.0), (98.0, 146.83, 196.0, 246.94, 293.66)]
    ln = bar + 3 * sr
    q = np.arange(ln, dtype=np.float32) / sr
    e = np.minimum(1, np.minimum(q / 2.6, (ln / sr - q) / 3.0)).clip(0) ** 1.4
    idx = lambda k: (np.arange(k, k + ln) % n)
    for c, ch in enumerate(chords):
        a, b = np.zeros(ln, np.float32), np.zeros(ln, np.float32)
        for k, f in enumerate(ch):
            for det in (-.35, 0, .4):
                ph = rng.random() * 6.28
                v = sum(np.sin(2 * np.pi * (f + det) * h * q + ph) / h ** 2.2 for h in (1, 2, 3)) * (.9 if k == 0 else .5)
                pan = .5 + det * .8
                a += v * (1 - pan)
                b += v * pan
        L[idx(c * bar)] += a * e
        R[idx(c * bar)] += b * e
        for k, note in enumerate((ch[3] * 2, ch[4] * 2, ch[2] * 2)):
            v = np.sin(2 * np.pi * note * q) * np.exp(-q * 1.5) + .3 * np.sin(4 * np.pi * note * q) * np.exp(-q * 2.6)
            s = idx(c * bar + int((1 + k * 2.2) * sr))
            for g, dl in ((.8, 0), (.32, .37), (.16, .74)):
                s2 = (s + int(dl * sr)) % n
                L[s2] += v * g * (.7 if k % 2 else 1)
                R[s2] += v * g * (1 if k % 2 else .7)
    x = np.stack([L, R], 1)
    x = sosfilt(butter(2, 2600, "low", fs=sr, output="sos"), np.vstack([x, x]), axis=0)[n:]
    wavfile.write(out, sr, (x / np.abs(x).max() * .7 * 32767).astype(np.int16))
    return out


def dust_loop(seconds=16):
    """Soft floating gold dust, quarter size, seamless."""
    rng = np.random.default_rng(3)
    w, h, n = W // 4, H // 4, seconds * FPS
    p = [(rng.random() * w, rng.random() * h, rng.uniform(.6, 2.6), rng.integers(1, 3), rng.random() * 6.28, rng.uniform(40, 120)) for _ in range(38)]
    out = np.zeros((n, h, w), np.uint8)
    for i in range(n):
        f = i / n
        for x, y, r, k, ph, a in p:
            yy = (y - f * k * h) % h
            xx = x + 6 * math.sin(2 * math.pi * f + ph)
            v = a * (.55 + .45 * math.sin(2 * math.pi * f * 3 + ph))
            cv2.circle(out[i], (int(xx * 16), int(yy * 16)), int(r * 16), v, -1, cv2.LINE_AA, 4)
        out[i] = cv2.GaussianBlur(out[i], (0, 0), 1.1)
    return out


def grade(path):
    """Fill 16:9 a little larger than the screen, gentle film curve."""
    im = cv2.imread(path)
    s = max(W * 1.22 / im.shape[1], H * 1.22 / im.shape[0])
    im = cv2.resize(im, None, fx=s, fy=s, interpolation=cv2.INTER_AREA if s < 1 else cv2.INTER_CUBIC)
    x = np.arange(256) / 255
    c = x * x * (3 - 2 * x) * .45 + x * .55
    lut = np.stack([c * .93 + .012, c * .97 + .006, np.minimum(c * 1.03, 1)], 1)
    return cv2.LUT(im, (lut[None] * 255).clip(0, 255).astype(np.uint8))


def cam_at(im, u, k):
    """Slow camera: six different moves; every second one is a closer shot of the same picture."""
    h, w = im.shape[:2]
    fit = min(w / W, h / H)
    close = k % 2
    z0, z1 = [(1.0, .88), (.74, .64), (.88, 1.0), (.62, .72)][k % 4]
    z = (z0 + (z1 - z0) * u) * fit
    room_x, room_y = (w - W * z) / 2, (h - H * z) / 2
    dx = (u - .5) * [0, 1.1, 0, -1.1][k % 4]
    cx, cy = w / 2 + room_x * dx * .8, h / 2 - (room_y * .35 if close else 0)
    return z, cx, cy


def cam(im, z, cx, cy):
    M = np.float32([[z, 0, cx - z * W / 2], [0, z, cy - z * H / 2]])
    return cv2.warpAffine(im, M, (W, H), flags=cv2.INTER_LINEAR | cv2.WARP_INVERSE_MAP, borderMode=cv2.BORDER_REFLECT)


def film(p, audio, words, work, out, total, sc, chaps, art, span=None):
    L = overlays(p, sc, chaps, art, work)
    # two shots per picture
    sh = []
    for i, s in enumerate(sc):
        m = 2 if s["b"] - s["a"] > 13 else 1
        for k in range(m):
            sh.append((s["a"] + (s["b"] - s["a"]) * k / m, s["a"] + (s["b"] - s["a"]) * (k + 1) / m, i, len(sh) if m == 1 else 2 * i % 4 + k))
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    v = 1.04 - .5 * (((xx / W - .5) * 1.75) ** 2 + ((yy / H - .5) * 1.5) ** 2) ** 1.1
    v = v.clip(.25, 1) * (1 - .62 * np.clip((yy / H - .66) / .34, 0, 1) ** 1.3)
    vig = cv2.merge([(v * 255).astype(np.uint8)] * 3)
    left = 1 - .55 * np.clip(1 - xx / (W * .75), 0, 1)
    left = cv2.merge([(left * 255).astype(np.uint8)] * 3)
    dust, cache = dust_loop(), {}
    grain = [np.repeat(np.random.default_rng(n).integers(0, 7, (H, W, 1), np.uint8), 3, 2) for n in range(5)]
    cards = [(c[0], i) for i, c in enumerate(chaps) if i]

    def pic(i):
        if i not in cache:
            for k in [k for k in cache if k < i - 1]:
                del cache[k]
            g = grade(sc[i]["file"])
            b = cv2.resize(cv2.GaussianBlur(cv2.resize(g, (W // 8, H // 8), interpolation=cv2.INTER_AREA).astype(np.float32), (0, 0), 7), (W, H), interpolation=cv2.INTER_CUBIC)
            b = b * .42 + np.random.default_rng(1).uniform(0, 1, (H, W, 1)).astype(np.float32)   # dither: no blocky dark areas
            cache[i] = g, b.clip(0, 255).astype(np.uint8)
        return cache[i]

    def frame(t):
        j = next((k for k in range(frame.j, len(sh)) if sh[k][1] > t), len(sh) - 1)
        frame.j = j
        a, b, i, k = sh[j]
        at = lambda q, tt: cam_at(pic(q[2])[0], (tt - q[0] + FADE) / (q[1] - q[0] + FADE), q[3])
        base = lambda q, tt: cam(pic(q[2])[0], *at(q, tt))
        if j and sh[j - 1][2] == i and t - a < 1.4:   # same picture: glide to the closer shot
            e = ease((t - a) / 1.4)
            fr = cam(pic(i)[0], *[x * (1 - e) + y * e for x, y in zip(at(sh[j - 1], t), at(sh[j], t))])
        else:
            fr = base(sh[j], t)
        if j and sh[j - 1][2] != i and t - a < FADE:
            fr = cv2.addWeighted(base(sh[j - 1], t), 1 - ease((t - a) / FADE), fr, ease((t - a) / FADE), 0)
        fr = cv2.multiply(fr, vig, scale=1 / 255)
        c = next(((s, n) for s, n in cards if s <= t < s + CARD), None)
        dark = ease((INTRO - t) / .8) if t < INTRO else inout(t, c[0], c[0] + CARD, .45) if c else 0
        if dark > 0:
            fr = cv2.addWeighted(fr, 1 - dark, pic(i)[1], dark, 0)
        g = cv2.resize(dust[int(t * FPS) % len(dust)], (W, H), interpolation=cv2.INTER_LINEAR)
        fr = cv2.add(fr, cv2.merge([cv2.convertScaleAbs(g, alpha=.22), cv2.convertScaleAbs(g, alpha=.45), cv2.convertScaleAbs(g, alpha=.65)]))
        fr = cv2.add(fr, grain[int(t * FPS) % 5])
        if t < INTRO:
            o = ease((INTRO - t) / .8)
            e = ease(t / 1.1)
            put(fr, L["book"], o * ease(t / .6 + .25), dx=-90 * (1 - e) + t * 3)
            put(fr, L["title"], o * ease((t - .5) / .8), dx=50 * (1 - ease((t - .5) / 1.0)))
        elif c:
            put(fr, L[f"card{c[1]}"], dark, dy=28 * (1 - ease((t - c[0]) / .7)))
        else:
            s = sc[i]
            if s.get("key") and f"key{i}" in L:
                ka = max(s["a"] + 2.0, max([x[0] + CARD + .4 for x in cards if x[0] <= s["a"] + .1] or [0]), INTRO + .4)
                kb = min(ka + 5.5, s["b"] - .4)
                if ka < t < kb:
                    o = inout(t, ka, kb, .5)
                    fr = cv2.addWeighted(fr, 1 - o, cv2.multiply(fr, left, scale=1 / 255), o, 0)
                    put(fr, L[f"key{i}"], o, dx=-46 * (1 - ease((t - ka) / .8)))
            put(fr, L["brand"], ease((t - INTRO) / .6))
            if f"cr{i}" in L:      # photographer's name (Midwest channel)
                put(fr, L[f"cr{i}"], .85)
        cv2.rectangle(fr, (0, H - 7), (int(W * t / total), H), (83, 196, 246), -1)
        return fr
    frame.j = 0
    if span == "stills":
        return frame
    ass = captions(words, work, total).replace("\\", "/").replace(":", "\\:")
    mus = music(os.path.join(work, "bed.wav"))
    fdir = FONTS.replace(":", "\\:")
    pr = subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                           "-i", audio, "-stream_loop", "-1", "-i", mus, "-filter_complex",
                           f"[0:v]ass='{ass}':fontsdir='{fdir}',format=yuv420p[v];[2:a]volume=-25dB,afade=t=in:d=3[m];"
                           f"[1:a]aformat=sample_rates=44100:channel_layouts=stereo[a];[a][m]amix=inputs=2:duration=first:normalize=0[o]",
                           "-map", "[v]", "-map", "[o]", "-t", f"{total:.2f}", "-c:v", "libx264", "-preset", "veryfast", "-crf", "22",
                           "-maxrate", "6000k", "-bufsize", "12000k", "-c:a", "aac", "-b:a", "160k", "-movflags", "+faststart", out], stdin=subprocess.PIPE)
    n, t0 = int(total * FPS), time.time()
    for q in range(n):
        pr.stdin.write(frame(q / FPS).tobytes())
        if q % 2400 == 0:
            print(f"film {q}/{n} {time.time() - t0:.0f}s", flush=True)
    pr.stdin.close()
    if pr.wait():
        raise RuntimeError("ffmpeg failed")
    return out


def video(p, audio, words, work, out, total):
    seed = sum(ord(c) * (i + 1) for i, c in enumerate(p["book"])) % 90000
    chaps = [c for c in (p.get("_chaps") or [(0, "")]) if c[0] < total - 5]
    sc = pictures(scene_plan(p, words, total, chaps), work, seed)
    art = sc[min(1, len(sc) - 1)]["file"]
    preview(sc, os.path.join(work, "preview.jpg"))
    film(p, audio, words, work, out, total, sc, chaps, art)
    return out, art


# ---------------------------------------------------------------- thumbnail
BACK = ["dark red", "deep blue", "dark purple", "dark green", "orange"]
FEEL = {  # the feeling has to come first and be said twice, or the model draws a passport photo
    "shock": "shocked amazed {w} gasping, mouth wide open, eyebrows raised high, huge wide open eyes, exaggerated surprised expression",
    "fear": "terrified {w}, screaming in fear, mouth open, huge wide eyes, sweating, exaggerated scared expression",
    "anger": "furious angry {w} shouting, mouth open, clenched teeth, frowning, exaggerated angry expression",
    "sad": "crying heartbroken {w}, tears on the cheeks, sad eyebrows, exaggerated sad expression",
    "secret": "{w} with a finger on the lips, sly knowing smile, one eyebrow raised, exaggerated secretive expression"}


def face(p, work, tries=4):
    # 29 Dec 2026: two films in a row had the same face; the book decides who is on the picture
    # 30 Dec 2026: beards and moustaches hid the open mouth and every face looked calm, so clean-shaven only
    cast = ["young Indian woman, 26, long black hair", "clean shaven Indian man, 40, short hair, glasses", "clean shaven Indian boy, 19, curly hair",
            "Indian woman, 38, hair tied back, red bindi", "clean shaven Indian man, 28, short hair", "Indian woman, 30, short bob hair, glasses",
            "clean shaven Indian man, 55, grey hair", "Indian woman, 22, ponytail"]
    try:
        import json
        n = len(json.load(open(os.path.join(render.HERE, "..", "data", "done.json"))))
    except Exception:
        n = sum(map(ord, p["book"]))
    n += int(os.environ.get("WAIT") or 0)   # films of one batch run side by side: each gets its own person (2 Jan 2027: three times the same girl)
    n = p.get("face_n", n)
    who = cast[n % len(cast)]
    feel = str(p.get("thumb_feel"))
    feel = FEEL[feel if feel in ("anger", "sad") else "fear"].format(w=who)   # the "fear" words gave the strongest face in the tests
    try:
        cas = cv2.CascadeClassifier(cv2.data.haarcascades + "haarcascade_frontalface_default.xml")
    except Exception:
        cas = None
    best, seed = None, sum(map(ord, p["book"])) * 7 % 90000
    for k in range(tries):
        f = draw(f"{feel}, close-up photo, collared shirt, looking at camera, bright face, studio light, {BACK[n % len(BACK)]} background, sharp eyes",
                 seed + k, os.path.join(work, f"face{k}.jpg"), 576, 640, 8)
        if not f:
            continue
        g = cv2.resize(cv2.cvtColor(cv2.imread(f), cv2.COLOR_BGR2GRAY), (576, 640))
        b = cas.detectMultiScale(g, 1.08, 6, minSize=(130, 130)) if cas and not cas.empty() else []
        score = (1000 if len(b) == 1 else 0) + (min(b[0][2], 330) - abs(b[0][0] + b[0][2] / 2 - 288) if len(b) else 0)
        if best is None or score > best[0]:
            best = score, f
    return best and best[1]


def thumb(p, art, person, out, work):
    e = html.escape
    l = [str(x).strip() for x in p.get("thumb_lines") or p["thumb_hook"]][:3]
    while len(l) < 3:
        l.append("")
    page = f"""<!doctype html><html><head><meta charset="utf-8"><style>{arc.fonts()}
html,body{{margin:0;width:1280px;height:720px;overflow:hidden;background:#07080d}}
.g{{position:absolute;inset:0;background:radial-gradient(60% 90% at 78% 45%,rgba(255,120,20,.55),rgba(120,20,10,.35) 45%,transparent 75%),linear-gradient(100deg,#05060a 30%,#1c0a08)}}
.p{{position:absolute;right:-10px;top:0;width:648px;height:720px;background:url('file://{os.path.abspath(person) if person else ""}') 50% 20%/cover;
 -webkit-mask-image:linear-gradient(90deg,transparent 0,#000 34%);filter:contrast(1.08) saturate(1.15) brightness(1.1)}}
.d{{position:absolute;inset:0;background:linear-gradient(90deg,rgba(5,6,10,.9) 30%,rgba(5,6,10,.35) 58%,transparent 72%),linear-gradient(0deg,rgba(0,0,0,.6),transparent 30%)}}
{BOOK_GOLD}
.bk{{--w:196px;--h:294px;--d:34px;--ry:26deg;left:60px;top:404px}}
.x{{position:absolute;left:44px;top:20px;width:800px;font-family:Thumb,Dev;font-weight:800;line-height:1.1;white-space:nowrap}}
.x div{{width:fit-content;transform-origin:0 50%}}
.l1{{font-size:112px;color:#fff;text-shadow:0 5px 0 #000,0 0 22px #000}}
.l2{{font-size:172px;color:#FFE21A;-webkit-text-stroke:10px #000;paint-order:stroke fill;filter:drop-shadow(0 8px 10px rgba(0,0,0,.8));margin-top:-4px}}
.l3{{position:absolute;left:300px;top:478px;font-family:Thumb,Dev;font-weight:800;font-size:104px;line-height:1.16;color:#fff;background:#E30613;padding:2px 30px 8px;border-radius:12px;
 transform:rotate(-2.5deg);transform-origin:0 50%;white-space:nowrap;box-shadow:0 12px 26px rgba(0,0,0,.65),0 0 0 5px #fff}}
.br{{position:absolute;left:306px;top:640px;font-family:Thumb,Dev;font-weight:700;font-size:36px;color:#fff;text-shadow:0 3px 8px #000}}
</style></head><body><div class="g"></div><div class="p"></div><div class="d"></div>{arc.book(p, art)}
<div class="x"><div class="l1 f" data-m="760">{e(l[0])}</div><div class="l2 f" data-m="800">{e(l[1])}</div></div>
{f'<div class="l3 f" data-m="640">{e(l[2])}</div>' if l[2] else ''}<div class="br">Book Summary · हिंदी में</div>
{arc.FIT}<script>document.fonts.ready.then(function(){{document.querySelectorAll('.f').forEach(function(t){{var s=parseFloat(getComputedStyle(t).fontSize);
while(t.offsetWidth>+t.dataset.m&&s>40){{s-=2;t.style.fontSize=s+'px'}}}})}})</script></body></html>"""
    render.shot(page, out, 1280, 720, work)
    return out


def thumbnails(p, work, art):
    return [thumb(p, art, face(p, work), os.path.join(work, "thumb_A.png"), work)]
