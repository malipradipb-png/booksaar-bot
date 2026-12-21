"""Voice test: the first scenes of one story, spoken in the current way (a) and in a livelier way (b). Nothing goes to YouTube.
python horror/try_voice.py <channel> <story file> <out dir>"""
import json, os, sys, copy
import numpy as np
from scipy.io import wavfile
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE]
import story, voice
from channels import CHANNELS

key, name, out = sys.argv[1:4]
c = CHANNELS[key]
p = story.ready(c, key, [dict(file=f) for f in os.listdir(os.path.join(HERE, "stories")) if f != name])
scenes = p["scenes"][2:10] if str(p.get("teaser", "")).isdigit() else p["scenes"][:8]  # skip the teaser copies
os.makedirs(out, exist_ok=True)
stats = {}
for tag in ("a", "b"):
    if tag == "b":  # livelier: quicker, shorter pauses, less slowing when afraid, characters a bit less pitch-shifted
        voice.PACE.update(quiet=1.08, uneasy=1.05, dread=.97, shock=.95, silence=.95)
        voice.REST.update(quiet=.18, uneasy=.24, dread=.40, shock=.55, silence=.5)
        for lang in voice.CAST.values():
            for k, (e, v, pi, ra) in list(lang.items()):
                lang[k] = (e, v, 1 + (pi - 1) * .6, ra)
    rng = np.random.default_rng(4)
    narr = str(p.get("narrator") or c["narrator"]).lower()
    if narr == "male" and c.get("deep"):
        narr = "deep"
    parts, words = [], 0
    for s in scenes:
        for k, x in enumerate(s["lines"]):
            y = voice.perform(x, c, narr, s["mood"], rng, (s.get("who") or [[], []])[k])
            if y is not None:
                parts += [y, np.zeros(int(voice.SR * .35), np.float32)]
                words += len(x.split())
    y = np.concatenate(parts)
    wavfile.write(f"{out}/{tag}.wav", voice.SR, (np.clip(y, -1, 1) * 32000).astype(np.int16))
    stats[tag] = dict(seconds=round(len(y) / voice.SR, 1), words=words, words_per_min=round(words / (len(y) / voice.SR) * 60))
json.dump(stats, open(f"{out}/stats.json", "w"), indent=1)
print(stats)
