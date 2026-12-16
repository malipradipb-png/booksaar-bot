"""How many films went up in the last 24 hours:  python3 horror/report.py [hours]"""
import datetime, json, os, subprocess, sys
import urllib.error, urllib.request
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from channels import CHANNELS, PRIVATE_ONLY

IST = datetime.timezone(datetime.timedelta(hours=5, minutes=30))
now = datetime.datetime.now(IST)
since = now - datetime.timedelta(hours=float(sys.argv[1]) if len(sys.argv) > 1 else 24)


def uploaded(x, path):
    t = x.get("up")
    if not t:  # older entries: the moment the bot saved them (needs full git history)
        t = subprocess.run(["git", "log", "--reverse", "--format=%cI", "-S" + x["id"], "--", path], cwd=os.path.dirname(HERE),
                           capture_output=True, text=True).stdout.split("\n")[0] or x["at"]
    return datetime.datetime.fromisoformat(t).astimezone(IST)


def seen(vid):
    """What a stranger gets: private films answer 401/403, deleted ones 404."""
    try:
        urllib.request.urlopen(f"https://www.youtube.com/oembed?format=json&url=https://youtu.be/{vid}", timeout=20)
        return "PUBLIC or unlisted!"
    except urllib.error.HTTPError as e:
        return {401: "private", 403: "private", 404: "NOT FOUND"}.get(e.code, f"unknown ({e.code})")
    except Exception:
        return "not checked (no access to youtube.com)"


done = 0
print(f"{since:%d %b %H:%M} to {now:%d %b %H:%M} IST | PRIVATE_ONLY = {PRIVATE_ONLY}")
for key, c in CHANNELS.items():
    path = os.path.join(HERE, "data", key + ".json")
    films = json.load(open(path, encoding="utf-8")) if os.path.exists(path) else []
    new = [(t, x) for x in films if (t := uploaded(x, path)) >= since]
    done += bool(new)
    print(f"{'OK     ' if new else 'MISSING'} {key:9} {c['name']} (total {len(films)})")
    for t, x in new:
        print(f"          {t:%d %b %H:%M}  {x['title']}  https://youtu.be/{x['id']}  {seen(x['id'])}")
print(f"CHANNELS WITH A NEW FILM: {done} of {len(CHANNELS)}")
