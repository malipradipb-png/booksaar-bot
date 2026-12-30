"""Looks for real, freely licensed photos on Wikimedia Commons and makes numbered contact sheets. python states/find.py QUERIES.txt OUT"""
import html, io, json, os, re, sys, time
import requests
from PIL import Image, ImageDraw
H = {"User-Agent": "MidwestFrontPorch/1.0 (https://github.com/malipradipb-png/booksaar-bot)"}
qs, out = [x.strip() for x in open(sys.argv[1]) if x.strip()], sys.argv[2]
os.makedirs(out, exist_ok=True)
res, seen = [], set()


def get(u, **k):   # Commons answers 429 when asked too quickly
    for w in (5, 15, 30, 60, 0):
        r = requests.get(u, headers=H, timeout=40, **k)
        if r.ok:
            return r
        print(r.status_code, "waiting", w, flush=True); time.sleep(w)
    r.raise_for_status()


for q in qs:
    # categories and Wikipedia articles do not use the search service, which is often "too busy" for GitHub's machines
    base = dict(action="query", format="json", prop="imageinfo", iiprop="url|size|extmetadata", iiurlwidth=330)
    url = "https://commons.wikimedia.org/w/api.php"
    if q.startswith("cat:"):
        base.update(generator="categorymembers", gcmtitle="Category:" + q[4:], gcmtype="file", gcmlimit=40)
    elif q.startswith("wiki:"):
        url = "https://en.wikipedia.org/w/api.php"
        base.update(generator="images", titles=q[5:], gimlimit=40, redirects=1)
    else:
        base.update(generator="search", gsrnamespace=6, gsrsearch=q + " filetype:bitmap", gsrlimit=14)
    try:
        r = get(url, params=base).json()
    except Exception as e:
        print(q, e); continue
    n = 0
    for p in sorted(r.get("query", {}).get("pages", {}).values(), key=lambda p: p.get("index", 99)):
        if "imageinfo" not in p:
            continue
        i = p["imageinfo"][0]
        lic = i["extmetadata"].get("LicenseShortName", {}).get("value", "")
        if p["title"] in seen or i["width"] < 1000 or not re.match(r"(CC0|CC BY(-SA)? \d|Public domain|No restrictions)", lic) or n >= 8 or not re.search(r"\\.(jpe?g|png|tiff?)$", p["title"], re.I):
            continue
        try:
            im = Image.open(io.BytesIO(get(i["thumburl"]).content)).convert("RGB")
        except Exception:
            continue
        seen.add(p["title"]); n += 1
        im.thumbnail((310, 210))
        d = html.unescape(re.sub(r"<[^>]+>", "", i["extmetadata"].get("ImageDescription", {}).get("value", ""))).strip()[:140]
        res.append(dict(n=len(res), q=q, file=p["title"][5:], w=i["width"], h=i["height"], lic=lic, d=" ".join(d.split()), im=im))
        time.sleep(1)
    print(q, n)
for s in range(0, len(res), 40):
    sheet = Image.new("RGB", (8 * 320, 5 * 235), "white")
    dr = ImageDraw.Draw(sheet)
    for k, x in enumerate(res[s:s + 40]):
        a, b = k % 8 * 320, k // 8 * 235
        sheet.paste(x["im"], (a + 5, b + 20)); dr.text((a + 6, b + 4), f'{x["n"]}  {x["q"][:42]}', fill="black")
    sheet.save(f"{out}/sheet{s // 40}.jpg", quality=80)
open(f"{out}/list.txt", "w").write("\n".join(f'{x["n"]} | {x["file"]} | {x["w"]}x{x["h"]} | {x["lic"]} | {x["d"]}' for x in res))
