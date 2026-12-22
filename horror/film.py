"""Turns the pictures, lines and sound into the finished film. Every channel has its own camera and film look."""
import math, os, subprocess
import cv2, numpy as np
from PIL import Image, ImageDraw, ImageFont

W, H, FPS = 1920, 1080, 24
PART = 2.5
TITLE = 1.8  # seconds (21 Dec: viewers of the 2D films left within 3-20 s; keep the cards short)
HERE = os.path.dirname(os.path.abspath(__file__))
FONTS = os.environ.get("HORROR_FONTS", os.path.join(HERE, "..", "fonts"))


def font(name, size):
    return ImageFont.truetype(os.path.join(FONTS, name), size)


def timing(scenes):
    """Reading time decides the length of every line. Adds start/end and per-line times."""
    at = 0.0  # the story starts in the first second; the title card comes after the teaser (or the first scene)
    first = max(1, sum(1 for s in scenes if s.get("tz")))
    for i, s in enumerate(scenes):
        if i and s["part"] != scenes[i - 1]["part"]:
            at += PART  # part card
        elif i == first:
            at += TITLE
        s["start"] = at
        s["black"] = 1.3 if s["mood"] == "shock" else 0
        q = at + (.7 if i else .1) + s["black"]
        s["when"] = []
        for k, ln in enumerate(s["lines"]):
            spoken = (s.get("voice") or [0, 0])[k]
            d = max(2.0, spoken + .75) if spoken else max(3.0, 1.5 + .40 * len(ln.split()))
            s["when"].append((q, q + d))
            q += d + (.25 if not spoken else dict(quiet=.2, uneasy=.35, dread=.7, shock=1.1, silence=.8)[s["mood"]])
        s["end"] = at = q + .55
    return at + 9.0  # end card


def wrap(text, f, width):
    out, cur = [], ""
    for w in text.split():
        if cur and f.getlength(cur + " " + w) > width:
            out.append(cur); cur = w
        else:
            cur = (cur + " " + w).strip()
    return out + [cur]


def text_layer(text, fnt, color, width, align="center", glow=None, spacing=1.35):
    """Text with soft shadow -> (bgr uint8, alpha uint8)."""
    ls = wrap(text, fnt, width)
    a, d = fnt.getmetrics()
    lh = int((a + d) * (spacing - .25))
    pad = 40
    w, h = int(max(fnt.getlength(x) for x in ls)) + pad * 2, lh * len(ls) + pad * 2
    m = Image.new("L", (w, h), 0)
    dr = ImageDraw.Draw(m)
    for i, x in enumerate(ls):
        px = pad if align == "left" else (w - fnt.getlength(x)) / 2
        dr.text((px, pad + i * lh), x, font=fnt, fill=255)
    m = np.array(m)
    sh = cv2.GaussianBlur(cv2.dilate(m, np.ones((7, 7), np.uint8)), (0, 0), 9)
    sh = cv2.convertScaleAbs(sh, alpha=1.15)
    alpha = np.maximum(m, (sh * .85).astype(np.uint8))
    k = m.astype(np.float32)[..., None] / 255
    under = np.array(glow[::-1] if glow else (0, 0, 0), np.float32) * .0
    bgr = (np.array(color[::-1], np.float32) * k + under * (1 - k)).astype(np.uint8)
    return bgr, alpha


def put(img, layer, x, y, o):
    """Alpha-blend a layer onto the frame, touching only its own area."""
    if o <= 0:
        return
    bgr, al = layer
    x, y = int(x), int(y)
    x0, y0, x1, y1 = max(x, 0), max(y, 0), min(x + bgr.shape[1], W), min(y + bgr.shape[0], H)
    if x1 <= x0 or y1 <= y0:
        return
    r = img[y0:y1, x0:x1]
    sl = np.s_[y0 - y:y1 - y, x0 - x:x1 - x]
    a = cv2.cvtColor(cv2.convertScaleAbs(al[sl], alpha=min(o, 1)), cv2.COLOR_GRAY2BGR)
    r[:] = cv2.add(cv2.multiply(r, 255 - a, scale=1 / 255), cv2.multiply(np.ascontiguousarray(bgr[sl]), a, scale=1 / 255))


def curve(gain, gamma, lift=0):
    x = np.arange(256) / 255
    return np.clip((lift + gain * x ** gamma) * 255, 0, 255).astype(np.uint8)


# colour grade per look: B, G, R curves, saturation
GRADE = dict(vhs=((.90, 1.04, .03), (1.0, 1.0, .03), (.95, 1.06, .03), .72), haveli=((.55, 1.45, 0), (.80, 1.25, 0), (1.05, 1.1, .01), .75),
             gaon=((.86, 1.3, .02), (.86, 1.3, .02), (.90, 1.28, .02), .12), highway=((1.05, 1.1, .02), (.78, 1.25, .01), (.60, 1.4, 0), .7),
             train=((.72, 1.3, .01), (.95, 1.15, .015), (.72, 1.35, 0), .65))


class Film:
    def __init__(self, c, p, total, seed):
        self.c, self.p, self.total = c, p, total
        self.look, self.rng = c["look"], np.random.default_rng(seed)
        self.f = font(c["font"], c["size"])
        self.small = font(c["font"], int(c["size"] * .6))
        self.ui = font("VT323-Regular.ttf", 46)
        self.toon = bool(c.get("toon"))  # drawn pictures keep their own colours: light grade, little grain, no bars
        g = ((1, 1, 0), (1, 1, 0), (1, 1, 0), 1.1) if self.toon else GRADE[self.look]
        self.lut = np.dstack([curve(*g[0]), curve(*g[1]), curve(*g[2])])
        self.sat = g[3]
        yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
        d = np.sqrt(((xx - W / 2) / (W * .62)) ** 2 + ((yy - H / 2) / (H * .66)) ** 2)
        v = np.clip(1.12 - d ** 2.4 * (.4 if self.toon else dict(haveli=.95, gaon=.8, vhs=.5).get(self.look, .7)), .04, 1)
        v *= 1 - .45 * np.clip((yy - H * .66) / (H * .34), 0, 1)  # darker floor for the captions
        if self.look == "vhs":
            v[::3] *= .93
        self.vig = cv2.merge([(v * 255).astype(np.uint8)] * 3)
        n = self.rng.normal(0, 1, (H + 64, W + 64)).astype(np.float32)
        n = cv2.GaussianBlur(n, (0, 0), .8)
        amt = dict(vhs=9, gaon=14, haveli=8, highway=8, train=10)[self.look] * (.3 if self.toon else 1)
        n = np.clip(n / n.std() * amt, -90, 90)
        self.gp, self.gm = [cv2.merge([np.clip(s * n, 0, 255).astype(np.uint8)] * 3) for s in (1, -1)]
        fog = np.zeros((270, 960), np.float32)
        for k in (3, 6, 12, 24):
            r = self.rng.random((k, k * 3)).astype(np.float32)
            r = np.hstack([r, r[:, :1]])
            fog += cv2.resize(r, (960, 270), interpolation=cv2.INTER_CUBIC) / k ** .8
        fog = (fog - fog.min()) / (fog.max() - fog.min())
        fog = np.clip(fog - .42, 0, 1) * np.linspace(.35, 1.25, 270)[:, None]
        tint = dict(vhs=(40, 46, 42), haveli=(18, 34, 58), gaon=(90, 90, 90), highway=(74, 56, 40), train=(44, 62, 46))[self.look]
        self.fog = np.clip(np.hstack([fog, fog])[..., None] * np.array(tint, np.float32) * (.6 if self.toon else .6 if self.look == "vhs" else 1.5), 0, 255).astype(np.uint8)
        self.dust = self.rng.random((70, 5))
        self.layers = {}

    def layer(self, key, *a, **k):
        if key not in self.layers:
            self.layers[key] = text_layer(*a, **k)
        return self.layers[key]

    def base(self, path):
        im = cv2.imread(path)
        lo, hi = np.percentile(im[::4, ::4], (1, 99.2))  # even out pictures that came out too dark or flat
        k = np.clip(235 / max(hi - lo, 40), 1, 2.1)
        im = cv2.convertScaleAbs(cv2.subtract(im, (lo * .8,) * 3), alpha=k)
        mean = im.mean()
        if mean < 74:
            im = cv2.LUT(im, curve(1, max(.62, (mean / 74) ** .55)))
        s = max(W * 1.18 / im.shape[1], H * 1.18 / im.shape[0])
        im = cv2.resize(im, None, fx=s, fy=s, interpolation=cv2.INTER_LANCZOS4)
        im = cv2.addWeighted(im, 1.45, cv2.GaussianBlur(im, (0, 0), 2.6), -.45, 0)
        gray = cv2.cvtColor(cv2.cvtColor(im, cv2.COLOR_BGR2GRAY), cv2.COLOR_GRAY2BGR)
        im = cv2.addWeighted(im, self.sat, gray, 1 - self.sat, 0)
        return cv2.LUT(im, self.lut)

    def camera(self, im, u, i, s, tt):
        """Slow move; the direction changes with the scene. Dread scenes push in, shocks jump."""
        h, w = im.shape[:2]
        if s["mood"] == "shock":
            z = 1.16 + .10 * math.exp(-u * 14) + .05 * u
        elif s["mood"] == "dread":
            z = 1.0 + .15 * u
        else:
            z = [1.02 + .08 * u, 1.11 - .08 * u, 1.08, 1.08][i % 4]
        ux = [0, 0, u - .5, .5 - u][i % 4] * .07
        sh = dict(vhs=3.2, highway=2.2, train=2.6, gaon=1.0, haveli=.6)[self.look]
        jx = sh * (math.sin(tt * 2.1) + .6 * math.sin(tt * 5.3 + 1)) + ux * W
        jy = sh * (math.sin(tt * 1.7 + 2) + .6 * math.sin(tt * 4.1))
        if self.look == "train":
            jy += 2.5 * max(0, math.sin(tt * 2 * math.pi / .9)) ** 8
        M = np.float32([[z, 0, W / 2 - z * w / 2 + jx], [0, z, H / 2 - z * h / 2 + jy]])
        return cv2.warpAffine(im, M, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)

    def finish(self, fr, n, tt, dim=1.0):
        """Light, fog, vignette, grain and the channel's own film fingerprint."""
        x = int(tt * 14) % 960
        fr = cv2.add(fr, cv2.resize(self.fog[:, x:x + 960], (W, H), interpolation=cv2.INTER_LINEAR))
        L = self.look
        fl = dim
        if L == "haveli":
            fl *= .93 + .07 * math.sin(tt * 7.3) * math.sin(tt * 3.1 + 1)
        elif L == "train":
            fl *= .55 if (int(tt * 12) * 7919) % 97 < 3 else 1
        elif L == "highway":
            ph = (tt % 11) / 2.2
            if ph < 1:  # headlights of a passing vehicle
                cx = int(W * (1.2 - 1.4 * ph))
                b = np.zeros((54, 96), np.uint8)
                cv2.ellipse(b, (cx // 20, 30), (14, 26), 0, 0, 360, int(80 * math.sin(math.pi * ph)), -1)
                b = cv2.resize(cv2.GaussianBlur(b, (0, 0), 9), (W, H))
                fr = cv2.add(fr, cv2.merge([b, b, cv2.convertScaleAbs(b, alpha=.8)]))
        fr = cv2.multiply(fr, self.vig, scale=fl / 255)
        if L == "haveli" or L == "gaon":
            for a, b, r, v, f in self.dust[: 70 if L == "haveli" else 30]:
                px = (a * W + 40 * math.sin(tt * .3 + f * 9)) % W
                py = (b * H - tt * (6 + 14 * v)) % H
                k = int(60 + 90 * abs(math.sin(tt * .7 + f * 6)))
                col = (k * .35, k * .65, k) if L == "haveli" else (k * .5, k * .5, k * .55)
                cv2.circle(fr, (int(px), int(py)), 1 + int(r * 2.4), col, -1, cv2.LINE_AA)
        if L == "highway":
            rr = np.random.default_rng(n)
            ov = np.zeros((H // 2, W // 2), np.uint8)
            for a, b, l in rr.random((55, 3)):
                q = (int(a * W / 2), int(b * H / 2))
                cv2.line(ov, q, (q[0] - 5, q[1] + 22 + int(l * 26)), 46, 1, cv2.LINE_AA)
            fr = cv2.add(fr, cv2.cvtColor(cv2.resize(ov, (W, H)), cv2.COLOR_GRAY2BGR))
        if L == "vhs":
            b, g, r = cv2.split(fr)
            fr = cv2.merge([np.roll(b, -5, 1), g, np.roll(r, 5, 1)])
            k = (int(tt * 5) * 104729) % 131
            if k < 7:  # tracking error
                y = (k * 157 + int(tt * 300)) % (H - 90)
                fr[y:y + 60] = np.roll(fr[y:y + 60], 40 + k * 9, 1)
                fr[y:y + 4] = 190
        gx, gy = (n * 37) % 64, (n * 23) % 64
        fr = cv2.subtract(cv2.add(fr, self.gp[gy:gy + H, gx:gx + W]), self.gm[gy:gy + H, gx:gx + W])
        if L == "train" and not self.toon:
            fr[:118] = 0; fr[-118:] = 0
        return fr

    def overlay(self, fr, tt):
        L = self.look
        if L == "vhs":
            sec = int(tt)
            put(fr, self.layer("play", "PLAY >", self.ui, (235, 235, 235), 900, "left"), 60, 30, .9)
            put(fr, self.layer(f"vt{sec}", f"SP {sec // 3600}:{sec // 60 % 60:02d}:{sec % 60:02d}", self.ui, (235, 235, 235), 900, "left"), W - 400, 30, .9)
            self.layers.pop(f"vt{sec - 1}", None)
        elif L == "highway" and not self.toon:
            sec = int(tt)
            put(fr, self.layer("hud", "CAM 1   REC", self.ui, (200, 225, 255), 1200, "left"), 40, 20, .7)
            if sec % 2 == 0:
                cv2.circle(fr, (W - 80, 84), 11, (40, 40, 220), -1, cv2.LINE_AA)

    def caption(self, fr, s, i, tt):
        for k, (ln, (a, b)) in enumerate(zip(s["lines"], s["when"])):
            if not a - .05 <= tt <= b + .35:
                continue
            o = min(1, max(0, (tt - a) / .45)) * min(1, max(0, (b + .3 - tt) / .3))
            shock = s["mood"] == "shock"
            left = self.look in ("vhs", "highway")
            f = font(self.c["font"], int(self.c["size"] * 1.7)) if shock and (i, k) not in self.layers else self.f
            col = self.c["accent"] if shock else (245, 242, 235)
            ly = self.layer((i, k), ln, f, col, 1500, "left" if left and not shock else "center")
            h, w = ly[0].shape[:2]
            x = 90 if left and not shock else (W - w) / 2
            y = (H - h) / 2 if shock else H - h - (130 if self.look == "train" and not self.toon else 62)
            put(fr, ly, x, y + (1 - min(1, o)) * 10, o)

    def card(self, big, small, u, tt, n, bg=None):
        fr = cv2.convertScaleAbs(bg, alpha=.30) if bg is not None else np.zeros((H, W, 3), np.uint8)
        fr = self.finish(fr, n, tt)
        o = min(1, u * 4) * min(1, (1 - u) * 5)
        A = self.layer(("c", big), big, font(self.c["font"], int(self.c["size"] * 1.75)), self.c["accent"], 1640)
        put(fr, A, (W - A[0].shape[1]) / 2, H / 2 - A[0].shape[0] / 2 - 40, o)
        if small:
            B = self.layer(("s", small), small, self.small, (230, 226, 218), 1500)
            put(fr, B, (W - B[0].shape[1]) / 2, H / 2 + A[0].shape[0] / 2 - 60, o)
        return fr


CARD = dict(hi=dict(sub="हेडफ़ोन लगाइए। बत्ती बुझाइए।", part=["पहला भाग", "दूसरा भाग", "तीसरा भाग", "आख़िरी भाग"], end="रोज़ रात नई कहानी के लिए सब्सक्राइब करें।",
                    end2="आप होते तो क्या करते? कमेंट में लिखिए।", fic="यह कहानी काल्पनिक है।"),
            en=dict(sub="Headphones on. Lights off.", part=["TAPE 1", "TAPE 2", "TAPE 3", "LAST TAPE"], end="Subscribe. A new tape plays every night.",
                    end2="What would you have done? Tell us below.", fic="This story is fiction."))


def render(c, p, total, wav, out, seed, only=None):
    """only = list of seconds: returns just those frames (for checking) instead of encoding the film."""
    F = Film(c, p, total, seed)
    sc, T = p["scenes"], CARD[c["lang"]]
    if c["look"] == "train":
        T = dict(T, part=["पहला स्टेशन", "दूसरा स्टेशन", "तीसरा स्टेशन", "आख़िरी स्टेशन"])
    proc = None
    if only is None:
        proc = subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                                 "-i", wav, "-c:v", "libx264", "-preset", "veryfast", "-crf", "25", "-maxrate", "6M", "-bufsize", "12M",
                                 "-pix_fmt", "yuv420p", "-af", "loudnorm=I=-17:TP=-2:LRA=14", "-ar", "44100", "-c:a", "aac", "-b:a", "160k",
                                 "-movflags", "+faststart", "-shortest", out], stdin=subprocess.PIPE)
    frames, idx, cur, img = [], 0, None, None
    last_end = sc[-1]["end"]
    for n in (range(int(total * FPS)) if only is None else [int(x * FPS) for x in only]):
        tt = n / FPS
        if only is not None:
            idx = 0
        while idx < len(sc) - 1 and tt >= sc[idx]["end"]:
            idx += 1
        s = sc[idx]
        if cur != idx:
            img, cur = F.base(s["file"]), idx
            F.layers = {k: v for k, v in F.layers.items() if not (isinstance(k, tuple) and isinstance(k[0], int) and k[0] < idx)}
        if tt < s["start"] and idx == max(1, sum(1 for x in sc if x.get("tz"))) and s["part"] == sc[0]["part"]:
            u = (tt - (s["start"] - TITLE)) / TITLE
            fr = F.card(p["title"], T["sub"], u, tt, n, F.camera(img, u, 0, s, tt))
        elif tt < s["start"]:
            u = (tt - (s["start"] - PART)) / PART
            fr = F.card(p["parts"][s["part"]]["name"], T["part"][s["part"]], u, tt, n)
        elif tt >= last_end:
            u = (tt - last_end) / (total - last_end)
            fr = F.card(T["end"], T["end2"] + "  " + T["fic"], u, tt, n)
        else:
            q = tt - s["start"]
            if q < s["black"]:
                fr = np.zeros((H, W, 3), np.uint8)
            else:
                d = s["end"] - s["start"] - s["black"]
                u = (q - s["black"]) / d
                dim = min(1, (q - s["black"]) / (.04 if s["mood"] == "shock" else .5) + .02) * min(1, (s["end"] - tt) / .4 + .02)
                fr = F.finish(F.camera(img, u, idx, s, tt), n, tt, dim)
            F.overlay(fr, tt)
            F.caption(fr, s, idx, tt)
        if proc:
            proc.stdin.write(fr.tobytes())
            if n % 2400 == 0:
                print(f"film {tt:.0f}/{total:.0f}s", flush=True)
        else:
            frames.append(fr.copy())
    if proc:
        proc.stdin.close()
        if proc.wait():
            raise RuntimeError("ffmpeg failed")
        return out
    return frames


def thumbnail(c, p, pic, out):
    """Big words in the upper left, the picture's subject moved to the right. The lower right corner stays free for YouTube's clock."""
    F = Film(c, p, 60, 5)
    im = cv2.convertScaleAbs(F.base(pic), alpha=1.15 if F.toon else 1.4, beta=8)
    h, w = im.shape[:2]
    M = np.float32([[1, 0, (W - w) / 2 + W * .15], [0, 1, (H - h) / 2]])
    im = cv2.warpAffine(im, M, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
    im = cv2.multiply(im, cv2.max(F.vig, 90), scale=1 / 255)
    x = np.linspace(0, 1, W, dtype=np.float32)
    dark = (255 * (1 - .78 * np.clip(1.25 - x * 2.1, 0, 1))).astype(np.uint8)  # left side darker, so the words stand out
    im = cv2.multiply(im, np.repeat(np.repeat(dark[None, :, None], H, 0), 3, 2), scale=1 / 255)
    best = None
    for room in (920, 1080, 1240):
        for size in range(380, 150, -10):
            f = font(c["font"], size)
            ls = wrap(p["thumb"], f, room)
            a, d = f.getmetrics()
            if len(ls) <= 3 and max(f.getlength(t) for t in ls) <= room and int((a + d) * .76) * len(ls) + 60 <= H * .86:
                if best is None or size > best[0] * 1.25:
                    best = (size, room)
                break
    size, room = best or (160, 1240)
    f = font(c["font"], size)
    ls = wrap(p["thumb"], f, room)
    a, d = f.getmetrics()
    lh = int((a + d) * .76)
    pop = tuple(int(255 * (v / max(c["accent"])) ** 1.5) for v in c["accent"])  # the channel colour, stronger
    m = [Image.new("L", (W, H), 0) for _ in ls]
    y = max(10, (H * .92 - lh * len(ls) - a * .2) / 2)
    for k, t in enumerate(ls):
        ImageDraw.Draw(m[k]).text((62, y + k * lh), t, font=f, fill=255)
    m = [np.array(x) for x in m]
    whole = np.maximum.reduce(m)
    edge = cv2.GaussianBlur(cv2.dilate(whole, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (25, 25))), (0, 0), 1.5)  # thick black outline
    soft = cv2.convertScaleAbs(cv2.GaussianBlur(edge, (0, 0), 28), alpha=.9)
    for mask, col in [(soft, (0, 0, 0)), (edge, (0, 0, 0))] + [(x, (255, 255, 255) if k < len(ls) - 1 else pop[::-1]) for k, x in enumerate(m)]:
        al = cv2.cvtColor(mask, cv2.COLOR_GRAY2BGR)
        im = cv2.add(cv2.multiply(im, 255 - al, scale=1 / 255), cv2.multiply(np.full_like(im, col), al, scale=1 / 255))
    cv2.imwrite(out, cv2.resize(im, (1280, 720), interpolation=cv2.INTER_AREA), [cv2.IMWRITE_JPEG_QUALITY, 90])
    return out
