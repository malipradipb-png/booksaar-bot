"""Light check without making a film:  python horror/audit.py <channel>
Notes the real YouTube state of each film, schedules films that have no public time, puts missing thumbnails."""
import json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, "..", "bot")]
import seo, yt
from channels import ACTIVE, CHANNELS

key = sys.argv[1]
book = os.path.join(HERE, "data", key + ".json")
past = json.load(open(book, encoding="utf-8")) if os.path.exists(book) else []
if not yt.connected(key):
    sys.exit(f"{key} is not connected")
if not yt.quota_left(wait=False):
    sys.exit(0)
yt.check(CHANNELS[key])
yt.arrange(CHANNELS[key], past)
if key in ACTIVE:
    seo.tune(key, CHANNELS[key], past)
json.dump(past, open(book, "w", encoding="utf-8"), ensure_ascii=False, indent=1)

# Health: anything that would keep viewers away
bad = []
hidden = [x["id"] for x in past if "#hidden" in str(x.get("file"))]
ids = [x["id"] for x in past if x.get("state") != "deleted" and x["id"] not in hidden][-50:]
redo = set()
for v in seo.get("videos", part="snippet,status,contentDetails,processingDetails,statistics", id=",".join(ids)) if ids else []:
    sn, st, cd = v["snippet"], v["status"], v["contentDetails"]
    w = []
    if st.get("uploadStatus") != "processed": w.append("upload " + str(st.get("uploadStatus")) + " " + str(st.get("rejectionReason") or st.get("failureReason") or ""))
    if cd.get("definition") != "hd": w.append("not HD")
    if cd.get("contentRating"): w.append("age limit " + str(cd["contentRating"]))
    if cd.get("regionRestriction"): w.append("blocked in countries " + str(cd["regionRestriction"])[:80])
    if st.get("madeForKids"): w.append("marked for kids")
    if not st.get("embeddable", True): w.append("embedding off")
    if sn.get("defaultAudioLanguage") != CHANNELS[key]["lang"]: w.append("language " + str(sn.get("defaultAudioLanguage")))
    if "maxres" not in sn.get("thumbnails", {}): w.append("no large thumbnail")
    d = sn.get("description", "")
    if any(h in d for h in hidden): w.append("description links to a private film"); redo.add(v["id"])
    if len(sn.get("tags", [])) < 8: w.append("few tags"); redo.add(v["id"])
    if d.count("\n0:00") + d.startswith("0:00") < 1: w.append("no chapters")
    if len(d) < 300: w.append("short description"); redo.add(v["id"])
    if sn.get("categoryId") != "24": w.append("category " + str(sn.get("categoryId")))
    if st["privacyStatus"] == "public" and "commentCount" not in v.get("statistics", {}): w.append("comments off")
    bad += [f"{v['id']}: {', '.join(w)}"] if w else []
    print(v["id"], cd["duration"], cd.get("caption"), len(sn.get("tags", [])), "tags", sn["title"])
b = seo.get("channels", part="snippet,brandingSettings,status,contentDetails", mine="true")[0]
ch = b["brandingSettings"]["channel"]
print(f"::notice::health {key}: {len(ids)} films, {len(bad)} with a problem. channel: country {ch.get('country')}, keywords {len(ch.get('keywords', ''))} letters, "
      f"banner {'yes' if b['brandingSettings'].get('image', {}).get('bannerExternalUrl') else 'NO'}, about {len(ch.get('description', ''))} letters, long uploads {b['status'].get('longUploadsStatus')}")
for x in bad:
    print("::warning::health", key, x)
if redo and key in ACTIVE:  # put right at once
    for x in past:
        if x["id"] in redo:
            x["seo"] = 0
    seo.tune(key, CHANNELS[key], past)
    json.dump(past, open(book, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(f"::notice::{key}: search words and description written again for {', '.join(sorted(redo))}")
