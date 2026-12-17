"""Draws candidate pictures for the lines in horror/thumbs/ask.txt:  python horror/try_thumbs.py <channel> <out folder>"""
import os, sys
import cv2, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import pics
from channels import CHANNELS

key, out = sys.argv[1:3]
os.makedirs(out, exist_ok=True)
pics.use(CHANNELS[key])
for ln in open(os.path.join(HERE, "thumbs", "ask.txt"), encoding="utf-8"):
    if ln.startswith("#") or "|" not in ln or ln.split("-")[0].strip() != key:
        continue
    name, what = [x.strip() for x in ln.split("|", 1)]
    got = []
    for i in range(8):
        f = os.path.join(out, f"{name}_{i}.jpg")
        if pics.make(f"{what}, {CHANNELS[key]['art']}, horror movie poster, high contrast", 1000 + 131 * i, f, steps=8):
            im = cv2.resize(cv2.imread(f), (480, 270))
            cv2.putText(im, str(i), (12, 50), cv2.FONT_HERSHEY_SIMPLEX, 1.6, (255, 255, 255), 4)
            got.append(im)
    while len(got) % 4:
        got.append(np.zeros((270, 480, 3), np.uint8))
    if got:
        cv2.imwrite(os.path.join(out, f"{name}_sheet.jpg"), np.vstack([np.hstack(got[i:i + 4]) for i in range(0, len(got), 4)]))
