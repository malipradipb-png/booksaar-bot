"""Logo (800x800) and banner (2560x1440) for every channel."""
import os, sys
import cv2, numpy as np
import film, pics
from channels import CHANNELS

ART = dict(
    blackfen=("a single old crt television glowing in a dark empty room, static on the screen, centred", "foggy marsh at night, dead trees, small wooden house with one lit window, wide shot"),
    haveli=("huge old carved wooden haveli door slightly open, warm light through the gap, centred, symmetrical", "abandoned rajasthani haveli courtyard at night, carved arches, candles, wide shot"),
    gaon=("huge old banyan tree with hanging roots, one small lantern below, centred, pale moon behind", "foggy village path at night between mud houses, banyan tree, full moon, wide shot"),
    highway=("two headlights of a truck in fog on an empty road, front view, centred, dark", "empty wet highway at night vanishing into fog, distant red tail lights, wide shot"),
    train=("front of an old train engine with one bright headlamp in steam, at night, centred, symmetrical", "empty railway platform at night, old train with lit windows, steam, wide shot"))


def make(key, out):
    c = CHANNELS[key]
    os.makedirs(out, exist_ok=True)
    F = film.Film(c, {}, 60, 3)
    a = pics.make(f"{ART[key][0]}, {c['art']}", 11, f"{out}/{key}_a.png", 512, 512, 8)
    b = pics.make(f"{ART[key][1]}, {c['art']}", 12, f"{out}/{key}_b.png", 768, 432, 8)
    im = cv2.LUT(cv2.resize(cv2.imread(a), (800, 800), interpolation=cv2.INTER_LANCZOS4), F.lut)
    im = cv2.convertScaleAbs(im, alpha=1.3)
    yy, xx = np.mgrid[0:800, 0:800]
    m = np.clip(1.25 - (np.hypot(xx - 400, yy - 400) / 400) ** 3, .05, 1)
    im = (im * m[..., None]).astype(np.uint8)
    cv2.circle(im, (400, 400), 384, tuple(int(x) for x in c["accent"][::-1]), 10, cv2.LINE_AA)
    cv2.imwrite(f"{out}/{key}_logo.png", im)
    bg = F.base(b)
    bg = cv2.resize(bg, (2560, max(1440, round(bg.shape[0] * 2560 / bg.shape[1]))), interpolation=cv2.INTER_LANCZOS4)
    y = (bg.shape[0] - 1440) // 2
    bg = cv2.convertScaleAbs(bg[y:y + 1440], alpha=.8)
    film_w, film_h = film.W, film.H
    film.W, film.H = 2560, 1440
    T = film.text_layer(c["name"], film.font(c["font"], 150), c["accent"], 1480)
    film.put(bg, T, (2560 - T[0].shape[1]) / 2, 720 - T[0].shape[0] / 2 - 40, 1)
    sub = {"en": "A new horror story every night", "hi": "हर रात एक नई डरावनी कहानी"}[c["lang"]]
    S = film.text_layer(sub, film.font(c["font"], 64), (235, 230, 222), 1480)
    film.put(bg, S, (2560 - S[0].shape[1]) / 2, 720 + T[0].shape[0] / 2 - 90, 1)
    film.W, film.H = film_w, film_h
    cv2.imwrite(f"{out}/{key}_banner.jpg", bg, [cv2.IMWRITE_JPEG_QUALITY, 90])


if __name__ == "__main__":
    for k in (sys.argv[1:] or CHANNELS):
        make(k, os.environ.get("BRAND_OUT", "brand_out"))
