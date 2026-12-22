"""Search words, descriptions, playlist and channel keywords. The phrases come from YouTube's own search suggestions (17 Dec 2026).
Nothing here may promise what the film is not: the stories are invented, so never write 'real story' or 'sachi ghatna'."""
import json, os, re
import requests
import story, yt, youtube

HERE = os.path.dirname(os.path.abspath(__file__))
VERSION = 4  # one higher = all films and the channel get the new words at the next check
SEO = dict(
    haveli=dict(end="Haveli Horror Story in Hindi", line="Haveli horror story in Hindi: पुरानी हवेली की डरावनी कहानी, bhoot ki kahani, हर रात एक नया राज़।",
                tags=["haveli horror story", "haveli horror story in hindi", "horror story in hindi", "bhoot ki kahani", "bhutiya haveli ki kahani", "darawni kahani", "haveli horror",
                      "हवेली की डरावनी कहानी", "भूतिया हवेली", "भूत की कहानी", "डरावनी कहानी", "hindi horror story", "animated horror story in hindi", "2d animation horror story"],
                hash=["havelihorrorstory", "horrorstoryinhindi", "bhootkikahani"],
                playlist=("Haveli Horror Stories in Hindi | भूतिया हवेली की कहानियाँ", "पुरानी हवेलियाँ, बंद कमरे और खानदानी राज़। Haveli horror stories in Hindi, हर रात एक नई कहानी।")),
    gaon=dict(end="Gaon Ki Horror Story in Hindi", line="Gaon ki horror story in Hindi: गाँव की डरावनी कहानी, bhoot ki kahani, दादी की चेतावनी वाले किस्से।",
              tags=["gaon ki horror story", "gaon ki horror story in hindi", "gaon ki horror kahani", "horror story in hindi", "bhoot ki kahani", "bhoot ki kahaniyan", "darawni kahani",
                    "गाँव की डरावनी कहानी", "भूत की कहानी", "डरावनी कहानी", "village horror story in hindi", "hindi horror story", "animated horror story in hindi", "2d animation horror story"],
              hash=["gaonkihorrorstory", "horrorstoryinhindi", "bhootkikahani"],
              playlist=("Gaon Ki Horror Story in Hindi | गाँव की डरावनी कहानियाँ", "पीपल, सूखा कुआँ, खेत और दादी की चेतावनी। Gaon ki horror kahaniya, हर रात एक नई कहानी।")),
    highway=dict(end="Highway Horror Story in Hindi", line="Highway horror story in Hindi: सुनसान हाईवे की डरावनी कहानी, truck driver aur taxi ke raat ke kisse।",
                 tags=["highway horror story", "highway horror stories in hindi", "highway horror", "horror story in hindi", "truck driver horror story", "taxi horror story in hindi", "bhoot ki kahani",
                       "हाईवे की डरावनी कहानी", "सुनसान हाईवे", "डरावनी कहानी", "darawni kahani", "hindi horror story", "animated horror story in hindi", "2d animation horror story"],
                 hash=["highwayhorrorstory", "horrorstoryinhindi", "bhootkikahani"],
                 playlist=("Highway Horror Stories in Hindi | सुनसान हाईवे की डरावनी कहानियाँ", "रात का हाईवे, ट्रक, टैक्सी, ढाबा और टोल। Highway horror stories in Hindi, हर रात एक नया सफ़र।")),
    train=dict(end="Train Horror Story in Hindi", line="Train horror story in Hindi: ट्रेन और रेलवे स्टेशन की डरावनी कहानी, bhootiya train ka safar।",
               tags=["train horror story", "train horror story in hindi", "railway station horror story", "horror story in hindi", "bhootiya train", "bhoot ki kahani", "darawni kahani",
                     "ट्रेन की डरावनी कहानी", "भूतिया ट्रेन", "भूतिया रेलवे स्टेशन", "डरावनी कहानी", "hindi horror story", "animated horror story in hindi", "2d animation horror story"],
               hash=["trainhorrorstory", "horrorstoryinhindi", "bhootkikahani"],
               playlist=("Train Horror Stories in Hindi | भूतिया ट्रेन की कहानियाँ", "आधी रात की ट्रेन और वे स्टेशन जो नक्शे में नहीं हैं। Train horror stories in Hindi, हर रात एक नया यात्री।")),
    blackfen=dict(end="Analog Horror", line="An analog horror / found footage story told through recovered VHS tapes. A new scary story every night from the town of Blackfen.",
                  tags=["analog horror", "analog horror vhs", "analog horror series", "found footage horror", "scary stories", "vhs horror", "horror stories", "creepy tapes", "scary stories for sleep",
                        "lost tapes horror", "horror story narration", "unsettling videos"],
                  hash=["analoghorror", "scarystories", "foundfootage"],
                  playlist=("Blackfen Tapes: Analog Horror Series (Full Stories)", "Recovered VHS tapes from a town that is not on the map. Every analog horror story from Blackfen, in order.")),
)


def title(key, p):
    """The story's own title first, then what people type into the search box."""
    own = p["title"] + (" 😱" if p["title"][0] > "\u0900" and p["title"][0] < "\u097f" else "")  # what the successful Hindi films do
    en = f" | {p['title_en']}" if p.get("title_en") else ""
    end = " | " + SEO[key]["end"]
    return next((x for x in (own + en + end, own + end, p["title"]) if len(x) <= 98), p["title"][:98])


def tags(key, p):
    return youtube.clean_tags(SEO[key]["tags"] + [p.get("title_en", ""), p["title"], p.get("thumb", "")])


def describe(key, c, p, marks, past=(), playlist=None):
    """marks = chapter lines. The first two lines are what people see in the search results."""
    hi = c["lang"] == "hi"
    more = [x for x in past if x.get("auto") and x.get("state") != "deleted" and "#hidden" not in str(x.get("file"))][-3:]  # older films are public before this one
    more = ("और कहानियाँ:" if hi else "More stories:") + "".join(f"\n{x['title']}: https://youtu.be/{x['id']}" for x in reversed(more)) if more else ""
    every = (("▶ सारी कहानियाँ एक साथ: " if hi else "▶ All stories in order: ") + f"https://www.youtube.com/playlist?list={playlist}") if playlist else ""
    tail = ("🎧 हेडफ़ोन के साथ सुनें और देखें।\n\nयह कहानी, पात्र और जगहें पूरी तरह काल्पनिक हैं। तस्वीरें और आवाज़ AI से बनी हैं। 13 साल से बड़े दर्शकों के लिए।" if hi else
            "🎧 Best with headphones.\n\nThis story, its people and places are entirely fictional. Pictures and voice are made with AI.")
    out = [p["hook"], SEO[key]["line"], every, "\n".join(marks), more, tail, " ".join("#" + t for t in SEO[key]["hash"])]
    return "\n\n".join(x for x in out if x).replace("<", "").replace(">", "")


def note(key):
    f = os.path.join(HERE, "data", f"seo-{key}.json")
    return f, json.load(open(f, encoding="utf-8")) if os.path.exists(f) else {}


def call(how, what, part, body):
    r = getattr(requests, how)(yt.API + what, params={"part": part}, json=body, timeout=60, headers={"Authorization": "Bearer " + youtube.access_token()})
    if not r.ok:
        raise RuntimeError(f"{what} {r.status_code} {r.text[:300]}".replace("\n", " "))
    return r.json()


def get(what, **q):
    r = requests.get(yt.API + what, params=q, timeout=60, headers={"Authorization": "Bearer " + youtube.access_token()})
    r.raise_for_status()
    return r.json().get("items", [])


def channel(key, c):
    """Once per VERSION: channel keywords and country, and the playlist that collects every film."""
    f, n = note(key)
    if n.get("version") != VERSION:
        b = get("channels", part="brandingSettings", mine="true")[0]
        ch = b["brandingSettings"]["channel"]
        ch["keywords"] = " ".join(f'"{t}"' for t in SEO[key]["tags"])[:480].rsplit('" ', 1)[0].rstrip('"') + '"'
        ch["description"] = ch.get("description", "").replace("स्याही और कोयले जैसी तस्वीरों में", "2D एनीमे तस्वीरों में")
        ch["country"] = "US" if c["lang"] == "en" else "IN"
        call("put", "channels", "brandingSettings", {"id": b["id"], "brandingSettings": {"channel": ch}})
        if not n.get("playlist"):
            t, d = SEO[key]["playlist"]
            n["playlist"] = call("post", "playlists", "snippet,status", {"snippet": {"title": t, "description": d, "defaultLanguage": c["lang"]},
                                                                         "status": {"privacyStatus": "public"}})["id"]
        n["version"] = VERSION
        json.dump(n, open(f, "w", encoding="utf-8"), indent=1)
        print(f"::notice::{c['handle']} channel words set, playlist {n['playlist']}")
    return n["playlist"]


def tune(key, c, past):
    """Films uploaded with older words get the present ones; every film goes into the playlist. The owner's own titles stay."""
    try:
        pl = channel(key, c)
    except Exception as e:
        print("::warning::channel words not set:", e)
        pl = note(key)[1].get("playlist")
    files = os.listdir(os.path.join(HERE, "stories"))
    done = 0
    if pl and any(not x.get("listed") for x in past):
        there = {i["snippet"]["resourceId"]["videoId"] for i in get("playlistItems", part="snippet", playlistId=pl, maxResults=50)}
        for x in past:
            if x["id"] in there:
                x["listed"] = True
    for i, x in enumerate(past):
        if x.get("state") == "deleted":
            continue
        if pl and not x.get("listed"):
            try:
                call("post", "playlistItems", "snippet", {"snippet": {"playlistId": pl, "resourceId": {"kind": "youtube#video", "videoId": x["id"]}}})
                x["listed"] = True
            except Exception as e:
                print("::warning::not added to the playlist:", x["id"], e)
        if x.get("seo") == VERSION or not x.get("file"):
            continue
        p = story.ready(c, key, [dict(file=f) for f in files if f != x["file"]])
        v = get("videos", part="snippet", id=x["id"]) if p else []
        if not v:
            continue
        sn = v[0]["snippet"]
        marks = re.findall(r"^\d+:\d\d .+$", sn.get("description", ""), re.M)
        names = [y["name"] for y in p["parts"]]
        if len(marks) == len(names):  # the names as the story file now has them
            marks = marks[:1] + [m.split(" ", 1)[0] + " " + n for m, n in zip(marks[1:], names[1:])]
        own = not sn["title"].startswith((p["title"], x["title"]))  # he changed it himself
        body = dict(title=sn["title"] if own else title(key, p), description=describe(key, c, p, marks, past[:i], pl), tags=tags(key, p),
                    categoryId=sn.get("categoryId", "24"), defaultLanguage=c["lang"], defaultAudioLanguage=c["lang"])
        try:
            call("put", "videos", "snippet", {"id": x["id"], "snippet": body})
            x["seo"] = VERSION
            if not own:
                x["title"] = p["title"]
            done += 1
        except Exception as e:
            print("::warning::search words not set:", x["id"], e)
    if done:
        print(f"::notice::{c['handle']} {done} films have new search words")
