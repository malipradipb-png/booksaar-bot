"""Upload to the right channel and schedule it. Uses the existing Google connection code of the book bot."""
import datetime, json, os, sys
from zoneinfo import ZoneInfo
import requests
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "bot"))
import youtube
from channels import PRIVATE_ONLY

API = "https://www.googleapis.com/youtube/v3/"


def connected(key):
    if not os.environ.get("YT_REFRESH_TOKEN", "").strip():
        import connect
        os.environ["YT_REFRESH_TOKEN"] = connect.load(key)
    return bool(os.environ["YT_REFRESH_TOKEN"])


def check(c):
    """Stop if the key belongs to another channel, so a film can never land on the wrong one."""
    r = requests.get(API + "channels", params={"part": "snippet", "mine": "true"}, timeout=60,
                     headers={"Authorization": "Bearer " + youtube.access_token()})
    r.raise_for_status()
    sn = (r.json().get("items") or [{}])[0].get("snippet", {})
    if sn.get("customUrl", "").lstrip("@").lower() != c["handle"].lower():
        raise RuntimeError(f"this key is for {sn.get('title')!r} ({sn.get('customUrl')}), not @{c['handle']}")


def slot(c, taken, now=None):
    """Today's slot in the viewers' time zone, or tomorrow's. None when both already have a film."""
    tz = ZoneInfo(c["tz"])
    now = (now or datetime.datetime.now(datetime.timezone.utc)).astimezone(tz)
    hh, mm = map(int, c["slot"].split(":"))
    for add in (0, 1):
        x = (now + datetime.timedelta(days=add)).replace(hour=hh, minute=mm, second=0, microsecond=0)
        if x > now + datetime.timedelta(minutes=20):
            if any(abs((x - y).total_seconds()) < 3600 * 6 for y in taken):
                return None
            return x
    return None


def waiting():
    """Films already waiting to go public. A brand-new channel has no upload list yet: YouTube answers 404, which means none."""
    try:
        return youtube.scheduled_times()
    except requests.HTTPError as e:
        if e.response is not None and e.response.status_code == 404:
            return []
        raise


def upload(c, p, mp4, desc, when, thumb):
    h = {"Authorization": "Bearer " + youtube.access_token()}
    body = {"snippet": {"title": p["yt_title"], "description": desc[:4900], "tags": youtube.clean_tags(c["tags"] + p.get("tags", [])),
                        "categoryId": "24", "defaultLanguage": c["lang"], "defaultAudioLanguage": "zxx"},
            "status": {"privacyStatus": "private", "selfDeclaredMadeForKids": False, "containsSyntheticMedia": True}}
    if not PRIVATE_ONLY:
        body["status"]["publishAt"] = when.astimezone(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    size = os.path.getsize(mp4)
    for k in range(2):
        r = requests.post("https://www.googleapis.com/upload/youtube/v3/videos?uploadType=resumable&part=snippet,status", timeout=60,
                          headers={**h, "Content-Type": "application/json; charset=UTF-8", "X-Upload-Content-Type": "video/mp4",
                                   "X-Upload-Content-Length": str(size)}, data=json.dumps(body))
        if r.ok:
            break
        print("upload refused", r.status_code, r.text[:600])
        body["snippet"].pop("defaultAudioLanguage", None)
        body["snippet"]["tags"] = []
    r.raise_for_status()
    with open(mp4, "rb") as f:
        v = requests.put(r.headers["Location"], data=f, timeout=3600, headers={**h, "Content-Type": "video/mp4", "Content-Length": str(size)})
    v.raise_for_status()
    vid = v.json()["id"]
    try:
        with open(thumb, "rb") as f:
            requests.post(f"https://www.googleapis.com/upload/youtube/v3/thumbnails/set?videoId={vid}", timeout=120,
                          headers={**h, "Content-Type": "image/jpeg"}, data=f).raise_for_status()
    except Exception as e:
        print("::warning::thumbnail not set (phone verification of the channel is needed):", e)
    return vid
