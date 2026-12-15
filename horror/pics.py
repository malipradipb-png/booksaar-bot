"""AI pictures made on the GitHub machine itself (open model, no key, no cost)."""
import os, time
import cv2, numpy as np

W, H = 768, 432
MODEL = "SimianLuo/LCM_Dreamshaper_v7"
_pipe = None


def pipe():
    global _pipe
    if _pipe is None:
        import torch
        from diffusers import DiffusionPipeline
        torch.set_num_threads(os.cpu_count() or 4)
        _pipe = DiffusionPipeline.from_pretrained(MODEL, torch_dtype=torch.float32)
        _pipe.set_progress_bar_config(disable=True)
    return _pipe


def make(prompt, seed, out, w=W, h=H, steps=5):
    if os.environ.get("FAKE_PICS"):
        rng = np.random.default_rng(seed)
        im = cv2.resize(rng.integers(0, 150, (5, 9, 3), np.uint8), (w, h), interpolation=cv2.INTER_CUBIC)
        cv2.circle(im, (w // 2, h // 2), h // 4, (190, 190, 190), -1)
        cv2.imwrite(out, im)
        return out
    import torch
    for k in range(4):
        res = pipe()(prompt=prompt, num_inference_steps=steps, guidance_scale=8.0, width=w, height=h,
                     generator=torch.Generator().manual_seed(seed + 7919 * k))
        bad = getattr(res, "nsfw_content_detected", None)
        im = np.array(res.images[0])[:, :, ::-1]
        if (bad and bad[0]) or im.std() < 8:  # blocked or empty picture: try another seed
            continue
        cv2.imwrite(out, im, [cv2.IMWRITE_JPEG_QUALITY, 95])
        return out
    return None


def prompt(c, p, s):
    cut = lambda t, n: " ".join(str(t).split()[:n]).rstrip(".,")  # the picture model only reads about 55 words
    who = cut(p["look"], 10) + ", " if s.get("person") else ""
    return f"{cut(s['pic'], 20)}, {who}{c['art']}"


def all_scenes(c, p, work, seed0):
    os.makedirs(os.path.join(work, "pics"), exist_ok=True)
    t0, got, last = time.time(), 0, None
    for i, s in enumerate(p["scenes"]):
        out = os.path.join(work, "pics", f"{i:03d}.jpg")
        s["file"] = make(prompt(c, p, s), seed0 + i, out) or last
        got += bool(s["file"])
        last = s["file"] or last
        if i % 8 == 0:
            print(f"picture {i + 1}/{len(p['scenes'])} {time.time() - t0:.0f}s", flush=True)
    if got < len(p["scenes"]) * 0.8:
        raise RuntimeError("too few pictures")
    first = next(s["file"] for s in p["scenes"] if s["file"])
    for s in p["scenes"]:
        s["file"] = s["file"] or first
