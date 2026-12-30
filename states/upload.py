"""Uploads a finished Midwest film (from its GitHub release) to Midwest Front Porch and schedules it. python states/upload.py DIR 2027-01-01T16:00:00Z"""
import datetime, json, os, sys, requests
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(HERE, "..", "bot"), os.path.join(HERE, "..", "horror")]
import connect, youtube
CHANNEL = "UCsN8ZrVU1r5TyToGuB0d3JA"
API = "https://www.googleapis.com/youtube/v3/"


def main(d, when):
    t = connect.load("midwest")
    if not t:
        sys.exit("::error::Midwest Front Porch has no permission yet (Horror connect channel).")
    print("::add-mask::" + t)
    os.environ["YT_REFRESH_TOKEN"] = t
    tok = youtube.access_token()
    print("::add-mask::" + tok)
    h = {"Authorization": "Bearer " + tok}
    c = requests.get(API + "channels", params=dict(part="snippet", mine="true"), headers=h, timeout=60).json()["items"][0]
    if c["id"] != CHANNEL:
        sys.exit("::error::the permission belongs to another channel: " + c["snippet"]["title"])
    at = datetime.datetime.fromisoformat(when.replace("Z", "+00:00"))
    if at < datetime.datetime.now(datetime.timezone.utc) + datetime.timedelta(minutes=20):
        sys.exit("::error::the publish time is in the past")
    m = json.load(open(os.path.join(d, "meta.json")))
    up = requests.get(API + "search", params=dict(part="snippet", forMine="true", type="video", maxResults=50), headers=h, timeout=60)
    if up.ok and any(x["snippet"]["title"] == m["title"] for x in up.json().get("items", [])):
        sys.exit("::error::this film is already on the channel")
    body = {"snippet": {"title": m["title"][:100], "description": m["description"], "tags": youtube.clean_tags(m["tags"]), "categoryId": "27",
                        "defaultLanguage": "en", "defaultAudioLanguage": "en-US"},
            "status": {"privacyStatus": "private", "publishAt": at.isoformat(), "selfDeclaredMadeForKids": False, "containsSyntheticMedia": True}}
    mp4 = os.path.join(d, "film.mp4")
    size = str(os.path.getsize(mp4))
    r = requests.post("https://www.googleapis.com/upload/youtube/v3/videos?uploadType=resumable&part=snippet,status", timeout=60, data=json.dumps(body),
                      headers={**h, "Content-Type": "application/json; charset=UTF-8", "X-Upload-Content-Type": "video/mp4", "X-Upload-Content-Length": size})
    if not r.ok:
        sys.exit(f"::error::{r.status_code} {r.text[:600]}")
    with open(mp4, "rb") as f:
        r = requests.put(r.headers["Location"], data=f, headers={**h, "Content-Type": "video/mp4", "Content-Length": size}, timeout=3600)
    r.raise_for_status()
    vid = r.json()["id"]
    print(f"::notice::UPLOADED https://youtu.be/{vid} public at {at.isoformat()}")
    with open(os.path.join(d, "thumb.png"), "rb") as f:
        r = requests.post(f"https://www.googleapis.com/upload/youtube/v3/thumbnails/set?videoId={vid}", headers={**h, "Content-Type": "image/png"}, data=f, timeout=120)
    print("thumbnail ok" if r.ok else f"::warning::thumbnail refused (is the phone number verified?): {r.text[:300]}")


if __name__ == "__main__":
    main(*sys.argv[1:3])
