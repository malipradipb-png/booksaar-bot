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
_edge, miss = voice.edge, [0]
def counted(*a):
    y = _edge(*a); miss[0] += y is None
    return y
voice.edge = counted
for tag in ("a", "b", "c"):  # a = Kokoro, b = Microsoft, the story's narrator, c = Microsoft, a man tells it
    voice.ENGINE = "kokoro" if tag == "a" else "edge"
    voice.EDGE_LANGS = ()
    miss[0] = 0
    rng = np.random.default_rng(4)
    narr = str(p.get("narrator") or c["narrator"]).lower()
    if tag == "c":
        narr = "male"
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
    stats[tag] = dict(kokoro_fallback=miss[0], seconds=round(len(y) / voice.SR, 1), words=words, words_per_min=round(words / (len(y) / voice.SR) * 60))
json.dump(stats, open(f"{out}/stats.json", "w"), indent=1)
print(stats)
