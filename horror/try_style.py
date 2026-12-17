"""Compares picture models and styles on the same scenes:  python horror/try_style.py <variant> <out folder>"""
import os, sys, time
import cv2, numpy as np, torch
from diffusers import AutoPipelineForText2Image, DiffusionPipeline, LCMScheduler
v, out = sys.argv[1:3]
os.makedirs(out, exist_ok=True)
torch.set_num_threads(os.cpu_count())
ANIME = "2d anime film still, hand painted background, clean line art, cel shading, expressive faces, night, moonlight, rich colors"
SCENES = [
    "indian family with two children sitting in an old sleeper train at night, frightened, pale ghost outside the window",
    "old indian woman in white saree telling a story to three children on a village rooftop at night, big dark shadow behind them",
    "indian truck driver behind the steering wheel at night, scared face, woman in red saree standing on the road ahead",
    "young indian postman with a lantern in front of a huge old haveli door, one shoe visible inside",
    "empty railway platform at midnight, old tea seller with a glowing lamp, fog, steam train",
    "close up of a frightened indian boy looking back over his shoulder, ghost with white eyes behind him",
]
NEG = "photo, realistic, 3d, text, watermark, extra fingers, deformed, blurry, lowres, nsfw"
if v == "dream":
    p = DiffusionPipeline.from_pretrained("SimianLuo/LCM_Dreamshaper_v7", torch_dtype=torch.float32)
    kw = dict(num_inference_steps=6, guidance_scale=8.0)
else:
    name = dict(aam="Lykon/AAM_AnyLora_AnimeMix", meina="Meina/MeinaMix_V11", ds8="Lykon/dreamshaper-8")[v]
    p = AutoPipelineForText2Image.from_pretrained(name, torch_dtype=torch.float32, safety_checker=None)
    p.scheduler = LCMScheduler.from_config(p.scheduler.config)
    p.load_lora_weights("latent-consistency/lcm-lora-sdv1-5"); p.fuse_lora()
    kw = dict(num_inference_steps=7, guidance_scale=1.8, negative_prompt=NEG)
p.set_progress_bar_config(disable=True)
rows = []
for i, s in enumerate(SCENES):
    row = []
    for k in (1, 2):
        t = time.time()
        im = p(prompt=f"{s}, {ANIME}", width=768, height=432, generator=torch.Generator().manual_seed(100 * i + k), **kw).images[0]
        print(v, i, k, f"{time.time() - t:.0f}s", flush=True)
        row.append(cv2.resize(np.array(im)[:, :, ::-1], (640, 360)))
    rows.append(np.hstack(row))
cv2.imwrite(os.path.join(out, f"style_{v}.jpg"), np.vstack([np.hstack(rows[i:i + 2]) for i in (0, 2, 4)]), [1, 88])
