"""Puts the pictures in data/thumbs/VIDEOTITLE-START.png on the matching Book Saar videos (map.json: file -> words in the title)."""
import json, os, sys, requests
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import youtube
API = "https://www.googleapis.com/youtube/v3/"
youtube.use_connected()
h = {"Authorization": "Bearer " + youtube.access_token()}
c = requests.get(API + "channels", params=dict(part="snippet,contentDetails", mine="true"), headers=h, timeout=60).json()["items"][0]
print("channel:", c["snippet"]["title"])
it = requests.get(API + "playlistItems", params=dict(part="snippet", playlistId=c["contentDetails"]["relatedPlaylists"]["uploads"], maxResults=50), headers=h, timeout=60).json()["items"]
for f, words in json.load(open("data/thumbs/map.json")).items():
    v = [i["snippet"] for i in it if words in i["snippet"]["title"]]
    if len(v) != 1:
        print("::error::", words, "matches", len(v), "videos"); continue
    r = requests.post("https://www.googleapis.com/upload/youtube/v3/thumbnails/set", params={"videoId": v[0]["resourceId"]["videoId"]},
                      headers={**h, "Content-Type": "image/png"}, data=open("data/thumbs/" + f, "rb"), timeout=120)
    print("THUMBNAIL", r.status_code, v[0]["title"][:60], "" if r.ok else r.text[:300])
