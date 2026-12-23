"""Makes a face in a thumbnail picture wrong: bigger eyes, a mouth far too wide. python horror/uncanny.py in.jpg out.jpg shift ex1,ey1 ex2,ey2 mx,my eye_r mouth_w mouth_h (parts of width/height)"""
import sys
import cv2, numpy as np
def run(src, out, shift, e1, e2, m, er, mw, mh, eye=.45, wide=.5):
    im = cv2.imread(src); h, w = im.shape[:2]
    y, x = np.mgrid[0:h, 0:w].astype(np.float32)
    mx, my = x.copy(), y.copy()
    for ex, ey in (e1, e2):  # eyes: magnify
        dx, dy = x - ex * w, y - ey * h
        r = np.sqrt(dx ** 2 + dy ** 2) / (er * w)
        k = np.where(r < 1, eye * (1 - r) ** 2 * (1 + 2 * r), 0)
        mx -= dx * k; my -= dy * k
    dx, dy = x - m[0] * w, y - m[1] * h  # mouth: stretch sideways, corners up
    r = np.sqrt((dx / (mw * w)) ** 2 + (dy / (mh * h)) ** 2)
    k = np.where(r < 1, (1 - r ** 2) ** 2, 0)
    mx -= dx * k * wide; my -= dy * k * wide * .35
    my += k * (dx / (mw * w)) ** 2 * .3 * h
    im = cv2.remap(im, mx.astype(np.float32), my.astype(np.float32), cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)
    s = int(shift * w)
    if s:  # face to the right, words stand on the left
        im = cv2.warpAffine(im, np.float32([[1, 0, s], [0, 1, 0]]), (w, h), borderMode=cv2.BORDER_REFLECT)
        fade = np.clip((np.arange(w) - s * .3) / (s * 1.2), .05, 1)[None, :, None]
        im = (im * fade).astype(np.uint8)
    cv2.imwrite(out, im, [1, 95])
if __name__ == "__main__":
    a = sys.argv; p = lambda t: tuple(map(float, t.split(",")))
    run(a[1], a[2], float(a[3]), p(a[4]), p(a[5]), p(a[6]), float(a[7]), float(a[8]), float(a[9]))
