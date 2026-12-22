"""Compares picture models and the tape look on the same Blackfen scenes. Nothing goes to YouTube:  python horror/try_look.py <variant> <out folder>
variant: old (as the films are now) or a model name on Hugging Face"""
import os, sys, time
import cv2, numpy as np, torch
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import film, pics
from channels import CHANNELS
v, out = sys.argv[1:3]
os.makedirs(out, exist_ok=True)
torch.set_num_threads(os.cpu_count())
c = dict(CHANNELS["blackfen"])
OLD_ART = "1990s home video camcorder still, dim flash, night, grainy, washed out colors"
ART = "realistic 1980s color photograph, on-camera flash, plain old institutional room, eerie, unsettling, sharp focus, muted green and brown colors"
SCENES = [
    "pale lifeguard woman in a red swimsuit standing on the bottom of a dark green swimming pool, looking up, hair floating",
    "extremely tall thin crossing guard woman in an orange vest holding a stop sign on an empty foggy street, towering over a parked car",
    "nine year old boy standing alone in an old school hallway, pale face, blank stare, 1950s clothes",
    "middle aged man in a polo shirt sitting on a bench beside an outdoor pool, worried face",
    "row of pale workers with lunch pails standing in fog beside an old city bus at night",
    "woman with short red hair, grey sweatshirt, holding a flashlight in a dark pump room, frightened",
]
if v == "old":
    p = pics.pipe(); kw = dict(num_inference_steps=5, guidance_scale=8.0)
else:
    from diffusers import AutoPipelineForText2Image, LCMScheduler
    p = AutoPipelineForText2Image.from_pretrained(v, torch_dtype=torch.float32, safety_checker=None)
    p.scheduler = LCMScheduler.from_config(p.scheduler.config)
    p.load_lora_weights("latent-consistency/lcm-lora-sdv1-5"); p.fuse_lora()
    kw = dict(num_inference_steps=8, guidance_scale=1.8, negative_prompt="painting, illustration, drawing, cartoon, anime, 3d render, doll, text, watermark, extra fingers, extra limbs, deformed, blurry, lowres, nsfw, pretty, makeup, smiling")
    p.set_progress_bar_config(disable=True)
F = film.Film(c, {}, 60, 7)
rows = []
for i, s in enumerate(SCENES):
    t = time.time()
    im = p(prompt=f"{s}, {OLD_ART if v == 'old' else ART}", width=768, height=432, generator=torch.Generator().manual_seed(100 * i + 1), **kw).images[0]
    f = os.path.join(out, f"{i}.png"); cv2.imwrite(f, np.array(im)[:, :, ::-1])
    print(v, i, f"{time.time() - t:.0f}s", flush=True)
    sc = dict(mood="uneasy", lines=["She has been down there for five years."], when=[(0, 9)])
    fr = F.finish(F.camera(F.base(f), .5, 2, sc, 3.0), 90, 3.0); F.overlay(fr, 3.0); F.caption(fr, sc, i, 3.0)
    rows.append(np.vstack([cv2.resize(np.array(im)[:, :, ::-1], (640, 360)), cv2.resize(fr, (640, 360), interpolation=cv2.INTER_AREA)]))
cv2.imwrite(os.path.join(out, "sheet.jpg"), np.vstack([np.hstack(rows[:3]), np.hstack(rows[3:])]), [1, 88])
