"""One-time channel work for Book Saar (2 Jan 2027, Pradip said yes): banner, watermark, keywords, trailer, topic playlists. Safe to run again."""
import json, os, sys, time, requests
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import youtube
A, U = "https://www.googleapis.com/youtube/v3/", "https://www.googleapis.com/upload/youtube/v3/"
KEYWORDS = ["book saar hindi", "book summary in hindi", "hindi audiobook", "किताबों का सार", "motivation hindi", "self improvement hindi", "success tips hindi",
            "money books in hindi", "paise ki kitab", "पैसे की किताब", "bachat kaise kare", "habits book in hindi", "अच्छी आदतें", "discipline hindi",
            "overthinking hindi", "mind power hindi", "book summary hindi", "hindi book review"]
youtube.use_connected()
h = {"Authorization": "Bearer " + youtube.access_token()}


def step(name, f):
    try:
        print("OK  ", name, f() or "")
    except requests.HTTPError as e:
        print("::error::", name, e.response.status_code, e.response.text[:500])


def req(m, url, **k):
    r = requests.request(m, url, timeout=120, **{**k, "headers": {**h, **k.get("headers", {})}})
    r.raise_for_status()
    return r.json() if r.content else {}


ch = req("GET", A + "channels", params=dict(part="snippet,contentDetails,brandingSettings", mine="true"))["items"][0]
if ch["id"] != "UCsgki05HJmyw7txmzV6bqog":
    sys.exit("::error::wrong channel " + ch["snippet"]["title"])
print("channel:", ch["snippet"]["title"]); print("before:", json.dumps(ch["brandingSettings"], ensure_ascii=False)[:1500])
vids, page = [], None
while True:
    r = req("GET", A + "playlistItems", params={**dict(part="snippet,status", playlistId=ch["contentDetails"]["relatedPlaylists"]["uploads"], maxResults=50), **({"pageToken": page} if page else {})})
    vids += [(i["snippet"]["resourceId"]["videoId"], i["snippet"]["title"]) for i in r["items"] if i["status"]["privacyStatus"] == "public"]
    page = r.get("nextPageToken")
    if not page:
        break
long = []
for k in range(0, len(vids), 50):
    for v in req("GET", A + "videos", params=dict(part="contentDetails,statistics", id=",".join(x[0] for x in vids[k:k + 50])))["items"]:
        if "M" in v["contentDetails"]["duration"] and int(v["contentDetails"]["duration"][2:].split("M")[0].split("H")[-1]) >= 4:
            long.append((v["id"], dict(vids)[v["id"]], int(v["statistics"].get("viewCount", 0))))
print(len(vids), "public,", len(long), "long")


def branding():
    b = ch["brandingSettings"]
    b["channel"]["keywords"] = " ".join(f'"{k}"' for k in KEYWORDS)
    b["channel"]["unsubscribedTrailer"] = next(v for v, t, _ in long if "The Art of Spending Money" in t)
    url = req("POST", U + "channelBanners/insert", headers={"Content-Type": "image/png"}, data=open("data/brand/banner.png", "rb"))["url"]
    b["image"] = {"bannerExternalUrl": url}
    b.pop("hints", None)
    r = req("PUT", A + "channels", params=dict(part="brandingSettings"), headers={"Content-Type": "application/json"}, data=json.dumps({"id": ch["id"], "brandingSettings": b}))
    return json.dumps(r.get("brandingSettings", {}).get("channel", {}), ensure_ascii=False)[:900]


def watermark():
    meta = json.dumps({"timing": {"type": "offsetFromStart", "offsetMs": "3000"}, "targetChannelId": ch["id"]})
    body = (b"--b0\r\nContent-Type: application/json; charset=UTF-8\r\n\r\n" + meta.encode() + b"\r\n--b0\r\nContent-Type: image/png\r\n\r\n" + open("data/brand/watermark.png", "rb").read() + b"\r\n--b0--")
    req("POST", U + "watermarks/set", params=dict(channelId=ch["id"], uploadType="multipart"), headers={"Content-Type": "multipart/related; boundary=b0"}, data=body)


def playlists():
    n = {}
    for name, (about, _) in youtube.TOPICS.items():      # a new playlist is only found after a while
        youtube.playlist_id(h, name, about)
        time.sleep(5)
    time.sleep(45)
    for name, (about, _) in youtube.TOPICS.items():
        mine = sorted((x for x in long if youtube.topic(x[1]) == name), key=lambda x: -x[2])      # most watched first
        seen, pid = set(), youtube.playlist_id(h, name, about)
        have = {i["snippet"]["resourceId"]["videoId"] for i in req("GET", A + "playlistItems", params=dict(part="snippet", playlistId=pid, maxResults=50))["items"]}
        pos = len(have)
        for v, t, _ in mine[:25]:
            if v not in have:
                for w in (3, 10, 0):
                    try:
                        youtube.put(h, pid, v, pos)
                        pos += 1
                        break
                    except requests.HTTPError as e:      # 409: YouTube is still busy with the last one
                        if e.response.status_code not in (404, 409, 500, 503) or not w:
                            raise
                        time.sleep(w)
        n[name] = pos
        for v, t, c in mine[:25]:
            print("   ", c, t[:90])
    return json.dumps(n, ensure_ascii=False)


if "all" in sys.argv:
    step("banner, keywords, trailer", branding)
    step("watermark", watermark)
step("playlists", playlists)
