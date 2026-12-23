"""AI pictures made on the GitHub machine itself (open model, no key, no cost)."""
import os, re, time
import cv2, numpy as np

W, H = 768, 432
MODEL = "SimianLuo/LCM_Dreamshaper_v7"
TOON_MODEL = "Lykon/dreamshaper-8"  # with the LCM speed-up: clean drawn pictures with Indian faces and places
PHOTO_MODEL = "SG161222/Realistic_Vision_V5.1_noVAE"  # blackfen from 22 Dec 2026: looks like real photographs
PHOTO_NEG = "nude, naked, topless, shirtless, bare chest, swimsuit, bikini, underwear, bare legs, cleavage, painting, illustration, drawing, cartoon, anime, 3d render, doll, text, watermark, extra fingers, extra limbs, deformed, blurry, lowres, nsfw, pretty, makeup, smiling, picture frame, border"
NEG = "photo, realistic, 3d render, text, watermark, signature, extra fingers, extra limbs, deformed, blurry, lowres, nsfw, two moons, border, picture frame, angry, woman with moustache, girl with beard"
TOON = PHOTO = False  # set by use()
_pipe = None


def use(c):
    """Every channel draws with its own model. Call before the first picture."""
    global TOON, PHOTO, _pipe
    if (TOON, PHOTO) != (bool(c.get("toon")), bool(c.get("photo"))):
        TOON, PHOTO, _pipe = bool(c.get("toon")), bool(c.get("photo")), None


def pipe():
    global _pipe
    if _pipe is None:
        import torch
        from diffusers import DiffusionPipeline
        torch.set_num_threads(os.cpu_count() or 4)
        _pipe = DiffusionPipeline.from_pretrained(TOON_MODEL if TOON else PHOTO_MODEL if PHOTO else MODEL, torch_dtype=torch.float32)
        if TOON or PHOTO:
            from diffusers import LCMScheduler
            _pipe.scheduler = LCMScheduler.from_config(_pipe.scheduler.config)
            _pipe.load_lora_weights("latent-consistency/lcm-lora-sdv1-5")
            _pipe.fuse_lora()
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
        kw = dict(num_inference_steps=max(steps, 7), guidance_scale=1.8, negative_prompt=NEG if TOON else PHOTO_NEG) if TOON or PHOTO else dict(num_inference_steps=steps, guidance_scale=8.0)
        res = pipe()(prompt=prompt, width=w, height=h, **kw,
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
    if c.get("toon") and s.get("person"):  # faces carry these films: come closer, and show the fear
        who = ("close shot, scared face, wide eyes, " if s["mood"] in ("dread", "shock") else "medium shot, ") + who
    if c.get("photo"):  # 23 Dec: people near water came out half dressed
        body = re.search(r"\b(woman|man|girl|boy|people|workers|nurse|child|children|lifeguard|guard)\b", s["pic"]) or s.get("person")
        return f"{'fully clothed, buttoned up, ' if body else ''}{cut(s['pic'], 24)}, {who}{c['art']}"
    if s.get("long"):  # people are described in the picture itself
        return f"{cut(s['pic'], 40)}, {c['art']}"
    return f"{cut(s['pic'], 20)}, {who}{c['art']}"


def all_scenes(c, p, work, seed0):
    use(c)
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
