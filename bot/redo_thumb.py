"""New thumbnail (own face) and title for a Book Saar film: one entry of data/thumbs/redo.json. python bot/redo_thumb.py N"""
import json, os, sys, requests
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pick, premium, youtube
x = json.load(open("data/thumbs/redo.json", encoding="utf-8"))[int(sys.argv[1])]
work = os.path.abspath("work"); os.makedirs(work, exist_ok=True)
p = pick.fix({"book": x["book"], "author": x["author"], "title": x["title"], "thumb_lines": x["lines"], "thumb_feel": x["feel"]})
p["face_n"] = x["face_n"]; p["thumb_lines"] = x["lines"]
art = premium.draw(x["art"] + ", " + premium.ART, 77, os.path.join(work, "art.jpg"))
png = premium.thumbnails(p, work, art)[0]
youtube.use_connected()
API = "https://www.googleapis.com/youtube/v3/"
h = {"Authorization": "Bearer " + youtube.access_token()}
c = requests.get(API + "channels", params=dict(part="contentDetails", mine="true"), headers=h, timeout=60).json()["items"][0]
it = requests.get(API + "playlistItems", params=dict(part="snippet", playlistId=c["contentDetails"]["relatedPlaylists"]["uploads"], maxResults=50), headers=h, timeout=60).json()["items"]
ids = [i["snippet"]["resourceId"]["videoId"] for i in it if x["find"] in i["snippet"]["title"]]
assert len(ids) == 1, f"{x['find']} matches {len(ids)} videos"
r = requests.post("https://www.googleapis.com/upload/youtube/v3/thumbnails/set", params={"videoId": ids[0]}, headers={**h, "Content-Type": "image/png"}, data=open(png, "rb"), timeout=120)
print("THUMBNAIL", r.status_code, ids[0], "" if r.ok else r.text[:300])
v = requests.get(API + "videos", params=dict(part="snippet,status,contentDetails", id=ids[0]), headers=h, timeout=60).json()["items"][0]
s = v["snippet"]
keep = {k: s[k] for k in ("description", "tags", "categoryId", "defaultLanguage", "defaultAudioLanguage") if k in s}
keep["description"] = keep["description"].replace(x["old"], x["new"])
r = requests.put(API + "videos", params={"part": "snippet"}, headers=h, json={"id": ids[0], "snippet": {**keep, "title": x["title"]}}, timeout=60)
print("TITLE", r.status_code, r.json().get("snippet", {}).get("title") if r.ok else r.text[:300])
print("STATUS", v["status"].get("privacyStatus"), v["status"].get("publishAt"), v["contentDetails"]["duration"])
