"""Upload to the right channel and schedule it. Uses the existing Google connection code of the book bot."""
import datetime, json, os, shutil, sys, time
from zoneinfo import ZoneInfo
import requests
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "bot"))
import youtube
from channels import PRIVATE_ONLY, START

API = "https://www.googleapis.com/youtube/v3/"
THUMBS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "thumbs")


def quota_left(wait=True):
    """YouTube allows a fixed amount of requests a day, counted from midnight in Los Angeles. If it is used up, wait for the new day
    (at most 4 hours) instead of throwing a finished film away."""
    for k in range(3):
        r = requests.get(API + "channels", params={"part": "id", "mine": "true"}, timeout=60, headers={"Authorization": "Bearer " + youtube.access_token()})
        if r.ok or "quota" not in r.text.lower():
            return True
        la = datetime.datetime.now(ZoneInfo("America/Los_Angeles"))
        s = ((la + datetime.timedelta(days=1)).replace(hour=0, minute=4, second=0, microsecond=0) - la).total_seconds()
        print(f"::warning::YouTube's daily request limit is used up, new day in {s / 60:.0f} minutes")
        if not wait or s > 4 * 3600:
            return False
        time.sleep(s)
    return False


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


def slot(c, taken, now=None, lead=20):
    """The first evening slot (viewers' time zone) that has no film yet and is at least `lead` minutes away."""
    tz = ZoneInfo(c["tz"])
    now = (now or datetime.datetime.now(datetime.timezone.utc)).astimezone(tz)
    hh, mm = map(int, c["slot"].split(":"))
    for add in range(30):
        x = (now + datetime.timedelta(days=add)).replace(hour=hh, minute=mm, second=0, microsecond=0)
        if x >= datetime.datetime.fromisoformat(START) and x > now + datetime.timedelta(minutes=lead) and not any(abs((x - y).total_seconds()) < 3600 * 6 for y in taken):
            return x
    return None


def times(past):
    """Public times already given to films by the bot."""
    return [datetime.datetime.fromisoformat(x["at"]) for x in past if x.get("auto")]


def set_thumb(vid, path):
    with open(path, "rb") as f:
        requests.post(f"https://www.googleapis.com/upload/youtube/v3/thumbnails/set?videoId={vid}", timeout=120,
                      headers={"Authorization": "Bearer " + youtube.access_token(), "Content-Type": "image/jpeg"}, data=f).raise_for_status()


def close_gaps(c, films, found):
    """If an earlier evening has no film, the waiting films move up, oldest first. Times the owner chose himself stay."""
    now = datetime.datetime.now(datetime.timezone.utc)
    usual = lambda t: f"{t.astimezone(ZoneInfo(c['tz'])):%H:%M}" == c["slot"]
    at = lambda x: datetime.datetime.fromisoformat(x["at"])
    wait = sorted((x for x in films if found.get(x["id"], {}).get("publishAt") and at(x) > now and usual(at(x))), key=at)
    fixed = [at(x) for x in films if x.get("auto") and x not in wait]
    for x in wait:
        when = slot(c, fixed, lead=60)
        if when and when < at(x) - datetime.timedelta(hours=6):
            try:
                st = set_time(x["id"], found[x["id"]], when)
                x["at"], x["state"] = when.isoformat(), "private until " + st["publishAt"]
            except Exception as e:
                print("::warning::could not move", x["id"], e)
        fixed.append(at(x))


def status(vid):
    r = requests.get(API + "videos", params={"part": "status", "id": vid}, timeout=60, headers={"Authorization": "Bearer " + youtube.access_token()})
    r.raise_for_status()
    return r.json()["items"][0]["status"]


def set_time(vid, st, when, privacy="private"):
    """Private film: public at `when`, or (None) private for good. Returns the new status."""
    body = {k: st[k] for k in ("embeddable", "license", "publicStatsViewable") if k in st}
    body.update(privacyStatus=privacy, containsSyntheticMedia=True, selfDeclaredMadeForKids=False)
    if when:
        body["publishAt"] = when.astimezone(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    r = requests.put(API + "videos", params={"part": "status"}, json={"id": vid, "status": body}, timeout=60,
                     headers={"Authorization": "Bearer " + youtube.access_token()})
    if not r.ok:
        raise RuntimeError(f"{r.status_code} {r.text[:300]}".replace("\n", " "))
    return r.json()["status"]


def arrange(c, past):
    """Look at every film on YouTube, note its real state, give a public time to films that have none, put missing thumbnails."""
    h = {"Authorization": "Bearer " + youtube.access_token()}
    found = {}
    recent = past[-40:]
    if recent:
        r = requests.get(API + "videos", params={"part": "status,statistics", "id": ",".join(x["id"] for x in recent)}, headers=h, timeout=60)
        r.raise_for_status()
        found = {v["id"]: v["status"] for v in r.json().get("items", [])}
        stats = {v["id"]: v.get("statistics", {}) for v in r.json().get("items", [])}
        for x in recent:
            n = stats.get(x["id"], {})
            if found.get(x["id"], {}).get("privacyStatus") == "public":
                x["seen"] = dict(views=int(n.get("viewCount", 0)), likes=int(n.get("likeCount", 0)), comments=int(n.get("commentCount", 0)),
                                 when=datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="minutes"))
        try:
            s = requests.get(API + "channels", params={"part": "statistics", "mine": "true"}, headers=h, timeout=60).json()["items"][0]["statistics"]
            print(f"::notice::{c['handle']} channel: {s.get('subscriberCount')} subscribers, {s.get('viewCount')} views")
            json.dump(dict(subscribers=int(s.get("subscriberCount", 0)), views=int(s.get("viewCount", 0)),
                           when=datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="minutes")),
                      open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", f"channel-{c['handle']}.json"), "w"))
        except Exception as e:
            print("channel numbers not read:", e)
    for x in recent:
        st = found.get(x["id"])
        if st and not x.get("auto") and not PRIVATE_ONLY:
            if st["privacyStatus"] == "private" and not st.get("publishAt"):
                when = slot(c, waiting() + times(past), lead=60)
                try:
                    st = found[x["id"]] = set_time(x["id"], st, when)
                except Exception as e:
                    print("::warning::could not schedule", x["id"], e)
                    continue
            x["auto"] = True  # from here on the owner's own changes are never touched
        if st and st.get("publishAt"):  # YouTube's time is the true one
            x["at"] = datetime.datetime.fromisoformat(st["publishAt"].replace("Z", "+00:00")).astimezone(ZoneInfo(c["tz"])).isoformat()
        x["state"] = "deleted" if not st else st["privacyStatus"] + (" until " + st["publishAt"] if st.get("publishAt") else "")
        pic = os.path.join(THUMBS, x["id"] + ".jpg")
        if st and os.path.exists(pic):
            try:
                set_thumb(x["id"], pic)
                x["thumb"] = True
                os.remove(pic)
            except Exception as e:
                x["thumb"] = False
                print("::warning::thumbnail still not accepted (phone verification):", x["id"], e)
    close_gaps(c, recent, found)
    for x in past[-4:]:
        print(f"::notice::{c['handle']} {x['id']} {x.get('state')} thumb={x.get('thumb', True)} {x.get('seen', '')}")


def waiting():
    """Films already waiting to go public. A brand-new channel has no upload list yet: YouTube answers 404, which means none."""
    try:
        return youtube.scheduled_times()
    except requests.HTTPError as e:
        if e.response is not None and e.response.status_code == 404:
            return []
        raise


def upload(c, p, mp4, desc, when, thumb, tags):
    quota_left()
    h = {"Authorization": "Bearer " + youtube.access_token()}
    body = {"snippet": {"title": p["yt_title"], "description": desc[:4900], "tags": tags,
                        "categoryId": "24", "defaultLanguage": c["lang"], "defaultAudioLanguage": c["lang"]},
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
        set_thumb(vid, thumb)
        return vid, True
    except Exception as e:
        print("::warning::thumbnail not set (phone verification of the channel is needed):", e)
        os.makedirs(THUMBS, exist_ok=True)
        shutil.copy(thumb, os.path.join(THUMBS, vid + ".jpg"))  # arrange() tries again later
        return vid, False
