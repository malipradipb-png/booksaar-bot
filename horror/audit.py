"""Light check without making a film:  python horror/audit.py <channel>
Notes the real YouTube state of each film, schedules films that have no public time, puts missing thumbnails."""
import json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, "..", "bot")]
import seo, yt
from channels import CHANNELS

key = sys.argv[1]
book = os.path.join(HERE, "data", key + ".json")
past = json.load(open(book, encoding="utf-8")) if os.path.exists(book) else []
if not yt.connected(key):
    sys.exit(f"{key} is not connected")
yt.check(CHANNELS[key])
yt.arrange(CHANNELS[key], past)
seo.tune(key, CHANNELS[key], past)
json.dump(past, open(book, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
