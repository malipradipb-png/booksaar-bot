"""Midwest channel (Pradip, 30 Dec 2026): how the films and pictures look. Reuses the film engine of bot/premium.py."""
import html, json, math, os, re, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "bot"))
import premium, render

NAME = "Midwest Front Porch"
CREAM, RED, INK, MUST = "#FFF1D6", "#B3261E", "#2A1B14", "#F2B03D"
FD = os.path.abspath(os.path.join(HERE, "..", "fonts"))
FONT = (f'@font-face{{font-family:Slab;src:url("file://{FD}/AlfaSlabOne-Regular.ttf")}}'
        f'@font-face{{font-family:Sans;src:url("file://{FD}/Archivo.ttf");font-weight:100 900;font-stretch:62% 125%}}')


def shape(state, w=600, pad=14):
    """Outline of a state as an SVG path, from the public-domain Census map."""
    g = next(f["geometry"] for f in json.load(open(os.path.join(HERE, "us-states.json")))["features"] if f["properties"]["name"] == state)
    polys = [p[0] for p in (g["coordinates"] if g["type"] == "MultiPolygon" else [g["coordinates"]])]
    lat = math.radians(sum(y for p in polys for _, y in p) / sum(len(p) for p in polys))
    pts = [[(x * math.cos(lat), -y) for x, y in p] for p in polys]
    xs, ys = [x for p in pts for x, _ in p], [y for p in pts for _, y in p]
    k = (w - 2 * pad) / max(max(xs) - min(xs), max(ys) - min(ys))
    ww, hh = (max(xs) - min(xs)) * k + 2 * pad, (max(ys) - min(ys)) * k + 2 * pad
    d = "".join("M" + "L".join(f"{(x - min(xs)) * k + pad:.1f} {(y - min(ys)) * k + pad:.1f}" for x, y in p) + "Z" for p in pts)
    return d, ww, hh


def badge(state, w, fill=RED, edge=CREAM):
    d, ww, hh = shape(state, w)
    return (f'<svg width="{ww:.0f}" height="{hh:.0f}" style="filter:drop-shadow(0 14px 18px rgba(0,0,0,.55))"><path d="{d}" fill="{fill}" stroke="{edge}" '
            f'stroke-width="{max(5, w / 60):.0f}" stroke-linejoin="round"/></svg>')


def overlays(p, sc, chaps, art, work):
    d = os.path.join(work, "ov")
    os.makedirs(d, exist_ok=True)
    f, e, jobs = lambda n: os.path.join(d, n + ".png"), html.escape, []
    base = FONT + "body{font-family:Sans}"
    jobs.append((f'<div class="m">{badge(p["state"], 640)}</div>', base + ".m{position:absolute;left:150px;top:110px;width:720px;display:flex;justify-content:center}", f("book")))
    jobs.append((f'<div class="w"><div class="a">{e(p["top"])}</div><div class="b">{e(p["state"])}</div><div class="c">{e(p["bottom"])}</div></div>',
                 base + f".w{{position:absolute;left:900px;right:90px;top:230px;text-shadow:0 5px 18px rgba(0,0,0,.8)}}.a{{font:800 62px/1.15 Sans;color:{CREAM}}}"
                 f".b{{font:400 {min(150, int(1650 / len(p['state'])))}px/1.15 Slab;color:{MUST};margin:10px 0 22px}}.c{{display:inline-block;font:800 56px/1.1 Sans;color:#fff;background:{RED};padding:14px 28px;border-radius:10px;transform:rotate(-1.5deg)}}", f("title")))
    jobs.append((f'<div class="b">{NAME}</div>', base + f".b{{position:absolute;left:56px;top:42px;font:400 32px/1 Slab;color:{CREAM};opacity:.9;text-shadow:0 2px 8px #000}}", f("brand")))
    for i, (_, t) in enumerate(chaps):
        if i:
            m = re.match(r"(\d+)\. (.*)", t)
            num, t = (m.group(1), m.group(2)) if m else ("", t)
            jobs.append((f'<div class="c">{f"<div class=n><span>{num}</span></div>" if num else ""}<div class="t">{e(t)}</div></div>',
                         base + ".c{position:absolute;left:130px;right:130px;top:290px;height:400px;display:flex;align-items:center;justify-content:center;gap:70px}"
                         f".n{{flex:none;width:340px;height:340px;border-radius:50%;background:{RED};border:12px solid {CREAM};display:flex;align-items:center;justify-content:center;font:400 190px/1 Slab;color:{CREAM};box-shadow:0 18px 40px rgba(0,0,0,.6)}}"
                         f".t{{font:400 128px/1.12 Slab;color:{CREAM};max-width:1150px;text-wrap:balance;text-shadow:0 8px 26px #000}}", f(f"card{i}")))
    for i, s in enumerate(sc):
        if s.get("key"):
            jobs.append((f'<div class="q">{e(s["key"])}</div>', base + f".q{{position:absolute;left:100px;top:150px;font:400 84px/1.1 Slab;color:{INK};background:{MUST};padding:20px 38px 24px;border-radius:12px;"
                         "transform:rotate(-2deg);transform-origin:0 0;box-shadow:0 14px 34px rgba(0,0,0,.55)}", f(f"key{i}")))
    for i, s in enumerate(sc):
        c = CREDIT_OF.get(os.path.abspath(s["file"]))
        if c:
            jobs.append((f'<div class="r">{e(c)}</div>', base + f".r{{position:absolute;right:44px;top:40px;font:600 23px/1.2 Sans;color:{CREAM};text-shadow:0 1px 5px #000,0 0 3px #000}}", f(f"cr{i}")))
    premium.shots(jobs, work)
    return {os.path.basename(o)[:-4]: premium.layer(o) for _, _, o in jobs}


CREDITS, CREDIT_OF = [], {}


def commons(name, out):
    """A real photo from Wikimedia Commons (free licences only); its credit line goes into the video description.
    30 Dec 2026: the picture model draws regional food wrong and people from the state notice at once, so real food = real photo."""
    import requests, time

    def get(u, **k):
        for w in (5, 15, 30, 60, 0):
            r = requests.get(u, headers=h, timeout=90, **k)
            if r.ok:
                return r
            time.sleep(w)
        r.raise_for_status()
    h = {"User-Agent": "MidwestFrontPorch/1.0 (https://github.com/malipradipb-png/booksaar-bot)"}
    r = get("https://commons.wikimedia.org/w/api.php", params=dict(action="query", format="json", titles="File:" + name,
                     prop="imageinfo", iiprop="url|extmetadata|user", iiurlwidth=2560)).json()
    i = next(iter(r["query"]["pages"].values()))["imageinfo"][0]
    m = lambda k: html.unescape(re.sub(r"<[^>]+>", "", i["extmetadata"].get(k, {}).get("value", ""))).strip()
    lic = m("LicenseShortName")
    if not re.match(r"(CC0|CC BY(-SA)? \d|Public domain|No restrictions)", lic):
        raise RuntimeError(f"licence not free: {name} {lic}")
    import cv2
    import numpy as np
    im = cv2.imdecode(np.frombuffer(get(i.get("thumburl") or i["url"]).content, np.uint8), cv2.IMREAD_COLOR)
    hsv = cv2.cvtColor(im, cv2.COLOR_BGR2HSV).astype(np.float32)
    if hsv[..., 1].mean() > 135:          # some old uploads are painfully colourful
        hsv[..., 1] *= .62
        im = cv2.cvtColor(hsv.clip(0, 255).astype(np.uint8), cv2.COLOR_HSV2BGR)
    h0, w0 = im.shape[:2]
    if w0 / h0 < 1.3:                      # upright photo: whole photo on a soft blurred copy of itself
        bg = cv2.resize(im, (1920, int(1920 * h0 / w0)))
        y = (bg.shape[0] - 1080) // 2
        bg = cv2.GaussianBlur(cv2.resize(bg[y:y + 1080], (240, 135)), (0, 0), 6)
        bg = (cv2.resize(bg, (1920, 1080), interpolation=cv2.INTER_CUBIC) * .55).astype(np.uint8)
        k = 1000 / h0
        fg = cv2.resize(im, (int(w0 * k), 1000), interpolation=cv2.INTER_AREA)
        x = (1920 - fg.shape[1]) // 2
        bg[34:1046, x - 6:x + fg.shape[1] + 6] = (214, 241, 255)
        bg[40:1040, x:x + fg.shape[1]] = fg
        im = bg
    cv2.imwrite(out, im, [cv2.IMWRITE_JPEG_QUALITY, 93])
    who = re.sub(r"\s+", " ", re.sub(r"^(Photo by|User:|c[.] ?1\d+:?)", "", m("Artist"))).strip()[:48] or "unknown"
    for p in (r"original uploader was (.+?) at ", r"^(?:Photo )?made by (.+?) and uploaded", r"^(.+?) from [A-Z]", r"^(.+?) at English"):
        g = re.search(p, m("Artist"))
        if g:
            who = g.group(1).strip()[:48]
            break
    if not who or who == "unknown" or "copyright holder" in who:
        who = i.get("user", "unknown")
    pd = not lic.startswith("CC BY")
    CREDIT_OF[os.path.abspath(out)] = "Photo: Wikimedia Commons" if pd else f"Photo: {who} / {lic}"
    if not pd and f"{who} ({lic})" not in CREDITS:
        CREDITS.append(f"{who} ({lic})")
    print("photo", name[:70], "|", who, "|", lic, flush=True)
    return out


_draw = premium.draw


def draw(prompt, seed, out, *a, **k):
    if prompt.startswith("commons:") and not os.environ.get("FAKE_PICS"):
        return commons(prompt[8:], out)
    return _draw(prompt, seed, out, *a, **k)


premium.draw = draw


def align(words, tokens):
    """Source position of every spoken word (the voice service leaves out punctuation)."""
    key, j, out = lambda t: re.sub(r"[^a-z0-9]", "", t.lower()), 0, []
    for _, _, w in words:
        for k in range(j, min(j + 8, len(tokens))):
            if key(tokens[k]) == key(w):
                j = k + 1
                break
        out.append(max(0, j - 1))
    return out


def mark(words, parts):
    """The voice service gives words without commas and full stops; put them back so the captions break where the sentence does."""
    src = re.findall(r"\S+", " ".join(x for _, x in parts))
    key, j, out = lambda t: re.sub(r"[^a-z0-9]", "", t.lower()), 0, []
    for a, b, w in words:
        for k in range(j, min(j + 6, len(src))):
            if key(src[k]) == key(w):
                w, j = src[k], k + 1
                break
        out.append((a, b, w))
    return out


def groups(words, limit=6, chars=32):
    out, cur = [], []
    for w in words:
        cur.append(w)
        if re.search(r"[.?!]$", w[2]) or (w[2].endswith(",") and len(cur) > 2) or len(cur) >= limit or len(" ".join(x[2] for x in cur)) >= chars:
            out.append(cur)
            cur = []
    if cur:
        out.append(cur)
    return out


premium.groups = groups


def picture_prompt(s):
    if s.startswith("commons:"):
        return s
    people = re.search(r"\b(man|woman|men|women|boy|girl|people|father|mother|family|grandmother|grandfather|cook|baker|waitress|farmer|couple|children|butcher)\b", s, re.I)
    return ("American, fully clothed, 1970s sweaters and shirts, " if people else "") + premium.cut(s, 30) + ", 1970s color photograph, warm nostalgic light, natural film colors, sharp focus, highly detailed"


def thumb(p, pic, out, work):
    e = html.escape
    n = len(p["state"])
    page = f"""<!doctype html><html><head><meta charset="utf-8"><style>{FONT}
html,body{{margin:0;width:1280px;height:720px;overflow:hidden;background:{INK}}}
  .p{{position:absolute;right:0;top:0;width:640px;height:720px;background:url('file://{os.path.abspath(pic)}') 50% 50%/cover;filter:saturate(1.25) contrast(1.05) brightness(1.08)}}
.l{{position:absolute;inset:0;background:linear-gradient(100deg,{RED} 57%,transparent 57.2%)}}
.k{{position:absolute;inset:0;background:linear-gradient(100deg,transparent 57%,{CREAM} 57.1%,{CREAM} 58.3%,transparent 58.4%)}}
.m{{position:absolute;left:190px;top:16px;width:330px;height:330px}}
.a{{position:absolute;left:44px;bottom:206px;font:400 84px/1 Slab;color:{CREAM};text-shadow:0 5px 0 rgba(0,0,0,.45)}}
.b{{position:absolute;left:44px;bottom:112px;font:400 {min(98, int(870 / n))}px/1 Slab;color:{MUST};text-shadow:0 5px 0 rgba(0,0,0,.5)}}
.c{{position:absolute;left:44px;bottom:36px;font:900 44px/1 Sans;color:#fff}}
.s{{position:absolute;right:34px;top:34px;width:230px;height:230px;border-radius:50%;background:{MUST};color:{INK};border:9px solid {CREAM};display:flex;align-items:center;justify-content:center;text-align:center;font:400 {p.get('stamp_px', 52)}px/1.02 Slab;transform:rotate(9deg);box-shadow:0 12px 26px rgba(0,0,0,.5)}}
</style></head><body><div class="p"></div><div class="l"></div><div class="k"></div><div class="m">{badge(p["state"], 310, CREAM, INK)}</div>
<div class="a">{e(p["thumb"][0])}</div><div class="b">{e(p["state"].upper())}</div><div class="c">{e(p["thumb"][1])}</div><div class="s">{p["thumb"][2]}</div></body></html>"""
    render.shot(page, out, 1280, 720, work)
    return out


premium.overlays = overlays
premium.picture_prompt = picture_prompt
