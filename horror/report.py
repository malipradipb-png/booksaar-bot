"""What went public and what is waiting:  python3 horror/report.py [hours]"""
import datetime, json, os, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from channels import ACTIVE, CHANNELS, PRIVATE_ONLY, WAITING

IST = datetime.timezone(datetime.timedelta(hours=5, minutes=30))
now = datetime.datetime.now(IST)
since = now - datetime.timedelta(hours=float(sys.argv[1]) if len(sys.argv) > 1 else 24)


def uploaded(x, path):
    t = x.get("up")
    if not t:  # older entries: the moment the bot saved them (needs full git history)
        t = subprocess.run(["git", "log", "--reverse", "--format=%cI", "-S" + x["id"], "--", path], cwd=os.path.dirname(HERE),
                           capture_output=True, text=True).stdout.split("\n")[0] or x["at"]
    return datetime.datetime.fromisoformat(t).astimezone(IST)


print(f"{since:%d %b %H:%M} to {now:%d %b %H:%M} IST | PRIVATE_ONLY = {PRIVATE_ONLY} | state = what YouTube said at the bot's last check")
live = low = live_due = 0
for key, c in CHANNELS.items():
    path = os.path.join(HERE, "data", key + ".json")
    films = json.load(open(path, encoding="utf-8")) if os.path.exists(path) else []
    at = lambda x: datetime.datetime.fromisoformat(x["at"]).astimezone(IST)
    out = [x for x in films if x.get("auto") and since <= at(x) <= now]
    wait = [x for x in films if x.get("auto") and at(x) > now]
    live += key in ACTIVE and any(x.get("state") == "public" for x in out)
    few = key in ACTIVE and len(wait) < WAITING - 1
    low += few
    live_due = live_due + (key in ACTIVE)
    print(f"\n{key}: {c['name']} | all films {len(films)} | waiting {len(wait)}" + ("  <-- TOO FEW WAITING" if few else "" if key in ACTIVE else "  (PAUSED by the owner, no new films)"))
    for x in out:
        print(f"   PUBLIC TIME PASSED {at(x):%d %b %H:%M}  {x['title']}  https://youtu.be/{x['id']}  state: {x.get('state')}" + ("" if x.get("state") == "public" else "  <-- CHECK"))
    for x in films:
        if (t := uploaded(x, path)) >= since:
            print(f"   uploaded {t:%d %b %H:%M}  {x['title']}")
        if x.get("thumb") is False:
            print(f"   NO THUMBNAIL YET  {x['title']}  (phone verification of the channel)")
    for x in wait:
        print(f"   scheduled {at(x):%d %b %H:%M}  {x['title']}  state: {x.get('state')}")
print("\nVIEWS (all public films)")
for key, c in CHANNELS.items():
    path = os.path.join(HERE, "data", key + ".json")
    for x in json.load(open(path, encoding="utf-8")) if os.path.exists(path) else []:
        if n := x.get("seen"):
            print(f"   {key:9} {n['views']:>7} views {n['likes']:>4} likes {n['comments']:>3} comments  {x['title']}  (counted {datetime.datetime.fromisoformat(n['when']).astimezone(IST):%d %b %H:%M})")
t = json.load(open(os.path.join(HERE, "targets.json"), encoding="utf-8"))
views = subs = best = 0
per = {}
for key, c in CHANNELS.items():
    path = os.path.join(HERE, "data", key + ".json")
    films = json.load(open(path, encoding="utf-8")) if os.path.exists(path) else []
    v = [x["seen"]["views"] for x in films if x.get("seen")]
    per[key] = sum(v); views += sum(v); best = max([best] + v)
    cp = os.path.join(HERE, "data", f"channel-{c['handle']}.json")
    if os.path.exists(cp):
        subs += json.load(open(cp))["subscribers"]
g = t["goal"]
print(f"\nTARGET ({t['name']}, {t['from']} to {t['until']}):")
print(f"   views {views}/{g['views']} | subscribers {subs}/{g['subscribers']} | best film {best}/{g['best_video_views']} | channels with 50+ views {sum(x >= 50 for x in per.values())}/{g['channels_with_50_views']}")
print("   per channel: " + ", ".join(f"{k} {n}" for k, n in per.items()))
print(f"\nWENT PUBLIC: {live} of {live_due} | CHANNELS WITH TOO FEW WAITING: {low}")
