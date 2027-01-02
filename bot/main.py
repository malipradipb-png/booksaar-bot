"""One run = one finished video. GitHub Actions makes 10 a day: bot/batch.py gives each its book and time (POST_AT)."""
import datetime, json, os, re, sys, traceback

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import deliver, pick, render, script, shorts, tts, youtube

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
DONE = os.path.join(ROOT, "data", "done.json")
WORK = os.path.join(ROOT, "work")
IST = datetime.timezone(datetime.timedelta(hours=5, minutes=30))
# Best upload times for Indian viewers (IST): weekdays morning commute + 2-3 h before the ~8 PM peak;
# weekends later in the morning. POST_TIMES (e.g. "07:00,17:00") overrides every day.
WEEK_SLOTS = {0: ["07:00", "17:00"], 1: ["07:00", "17:00"], 2: ["07:00", "17:00"], 3: ["07:00", "17:00"],
              4: ["07:00", "17:00"], 5: ["10:00", "18:00"], 6: ["11:00", "16:00"]}
if os.environ.get("POST_TIMES"):
    WEEK_SLOTS = {d: os.environ["POST_TIMES"].split(",") for d in range(7)}


def mmss(t):
    t = int(t)
    return f"{t // 3600}:{t % 3600 // 60:02d}:{t % 60:02d}" if t >= 3600 else f"{t // 60}:{t % 60:02d}"


def slug(s):
    return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")[:40]


SHORT_SLOTS = os.environ.get("SHORT_TIMES", "09:30,13:30,20:30").split(",")  # 3 Shorts a day


def next_short_slot(now, taken=()):
    busy = {x.astimezone(IST).strftime("%Y-%m-%d %H:%M") for x in taken}
    for add in range(30):
        day = now + datetime.timedelta(days=add)
        for s in SHORT_SLOTS:
            hh, mm = map(int, s.split(":"))
            t = day.replace(hour=hh, minute=mm, second=0, microsecond=0)
            if t > now + datetime.timedelta(minutes=30) and t.strftime("%Y-%m-%d %H:%M") not in busy:
                return t
    return now + datetime.timedelta(hours=3)


def post_shorts(p, mp4, words, chaps, total, vid):
    """2 Shorts from the night video and 1 from the day video = 3 a day, each linking to the full video."""
    n = int(os.environ.get("SHORTS_PER_VIDEO") or (2 if datetime.datetime.now(IST).hour < 9 else 1))
    if n <= 0:
        return
    made = shorts.make(p, mp4, words, chaps, total, os.path.join(WORK, "shorts"), n)
    print(f"SHORTS made {len(made)} of {n}")
    taken = youtube.scheduled_times()
    for path, title in made:
        when = next_short_slot(datetime.datetime.now(IST), taken)
        st = f"{title} | {p['book']} Book Summary #shorts"
        if len(st) > 100:
            st = f"{title[:100 - len(p['book']) - 12]} | {p['book']} #shorts"
        desc = (f"{title} — {p['author']} की किताब \"{p['book']}\" ({p['book_hi']}) से एक सीख।\n\n"
                f"▶️ पूरी किताब का सार देखें: https://youtu.be/{vid}\n\n#shorts #BookSummary #BookSummaryInHindi")
        sid = youtube.upload(path, st[:100], desc, (p.get("tags") or [])[:10] + ["shorts"], when, None, playlist=False)
        taken.append(when)
        print(f"SHORT OK {sid} {when:%Y-%m-%d %H:%M} {title}")
        deliver.say(f"🎞️ Short तैयार: {title}\n{when:%d %b, %I:%M %p} पर पब्लिक होगा: https://youtu.be/{sid}")


def next_slot(now, taken=()):
    """The slot given by bot/batch.py (POST_AT) if it is still ahead; otherwise the first free posting slot at least 30 minutes from now. Slots already used by a scheduled
    YouTube video are skipped, so two videos never go public at the same time."""
    if os.environ.get("POST_AT"):
        t = datetime.datetime.fromisoformat(os.environ["POST_AT"])
        if t > now + datetime.timedelta(minutes=20):
            return t
    busy = {x.astimezone(IST).strftime("%Y-%m-%d %H:%M") for x in taken}
    for add in range(21):
        day = now + datetime.timedelta(days=add)
        for s in WEEK_SLOTS[day.weekday()]:
            hh, mm = map(int, s.split(":"))
            t = day.replace(hour=hh, minute=mm, second=0, microsecond=0)
            if t > now + datetime.timedelta(minutes=30) and t.strftime("%Y-%m-%d %H:%M") not in busy:
                return t
    return now + datetime.timedelta(hours=2)


def description(p, chapters):
    """Search-friendly description: keyword line first (shown in search results), lessons, chapters, related searches."""
    stamps = "\n".join(f"{mmss(t)} {title}" for t, title in chapters)
    first = p.get("desc_first_line") or f"{p['book']} Book Summary in Hindi | {p['book_hi']} का सार | {p['author']}"
    out = [first, p.get("angle", ""), "",
           f"इस वीडियो में {p['author']} की किताब \"{p['book']}\" ({p['book_hi']}) का पूरा सार आसान हिंदी में।"]
    if p.get("lessons"):
        out += ["", "📌 इस वीडियो में आप सीखेंगे:"] + [f"✅ {x}" for x in p["lessons"]]
    out += ["", "⏱️ Chapters", stamps]
    if p.get("author_line"):
        out += ["", f"✍️ लेखक: {p['author_line']}"]
    out += ["", "🔔 रोज़ एक नई किताब के लिए बुक सार हिंदी को सब्सक्राइब करें और बेल आइकन दबाएँ।"]
    terms = [t for t in p.get("search_terms", []) if t.lower() != p["book"].lower()][:8]
    if terms:
        out += ["", "🔎 Related: " + " | ".join(terms)]
    out += ["", "यह वीडियो किताब का स्वतंत्र सार और समीक्षा है, केवल शिक्षा के उद्देश्य से। मूल किताब ज़रूर पढ़ें।", "",
            " ".join(p.get("hashtags", [])[:3])]
    return "\n".join(out)


def run():
    os.makedirs(WORK, exist_ok=True)
    done = json.load(open(DONE, encoding="utf-8"))
    forced = os.environ.get("FORCE_BOOK", "").strip() or None
    now = datetime.datetime.now(IST)
    taken = []
    if youtube.enabled():
        youtube.use_connected()
        try:
            taken = youtube.scheduled_times()
        except Exception as e:
            print("could not read scheduled videos:", e)
    when = next_slot(now, taken)

    p = pick.plan(done, forced)
    try:
        p = pick.seo(p)
    except Exception as e:
        print("seo step skipped", e)
    deliver.say(f"🎬 आज की किताब: {p['book']} ({p['author']})\n{p.get('why', '')}\nवीडियो बन रहा है, लगभग 15-25 मिनट लगेंगे।")
    json.dump(p, open(os.path.join(WORK, "plan.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)

    chapters = script.outline(p)
    parts = script.write(p, chapters)
    full = "\n\n".join(f"[{t}]\n{x}" for t, x in parts)
    open(os.path.join(WORK, "script.txt"), "w", encoding="utf-8").write(full)
    words_n = sum(len(x.split()) for _, x in parts)

    audio, words, chaps = tts.narrate(parts, os.path.join(WORK, "audio"))
    name = f"{now:%Y-%m-%d}-{slug(p['book'])}"
    mp4 = os.path.join(WORK, name + ".mp4")
    p["_chaps"] = chaps
    _, scene_pic = render.video(p, audio, words, WORK, mp4)

    photo = deliver.pexels(p.get("person_query", "thinking indian man"), os.path.join(WORK, "person.jpg"))
    thumbs = render.thumbnails(p, WORK, photo, scene_pic)
    thumbs = thumbs[:1]  # only thumbnail A is used (owner's choice)

    desc = description(p, chaps)
    meta = os.path.join(WORK, name + ".txt")
    open(meta, "w", encoding="utf-8").write(f"TITLE:\n{p['title']}\n\nDESCRIPTION:\n{desc}\n\nTAGS:\n{', '.join(p['tags'])}\n")
    links = deliver.release(name, f"{p['book']} — {when:%d %b %I:%M %p}", [mp4] + thumbs + [meta] + [x for x in [os.path.join(WORK, "preview.jpg")] if os.path.exists(x)], body=p["title"])

    length = mmss(tts.dur(audio))
    deliver.say(f"✅ वीडियो तैयार: {p['book']}\nलंबाई: {length} | शब्द: {words_n}\n"
                f"पोस्ट करें: {when:%d %b, %I:%M %p}\n\n📥 वीडियो डाउनलोड:\n{links[os.path.basename(mp4)]}")
    for i, t in enumerate(thumbs):
        deliver.photo(t, f"थंबनेल {'AB'[i]}")
    deliver.say(f"TITLE:\n{p['title']}")
    deliver.say(f"DESCRIPTION:\n{desc}")
    deliver.say(f"TAGS:\n{', '.join(p['tags'])}")

    if youtube.enabled():
        try:
            try:
                taken = youtube.scheduled_times()
            except Exception as e:
                print("could not read scheduled videos:", e)
            when = next_slot(datetime.datetime.now(IST), taken)  # re-check: making the video takes time
            vid = youtube.upload(mp4, p["title"], desc, p["tags"], when, thumbs[0],
                                 en=(p.get("en_title"), p.get("en_desc")))
            deliver.say(f"📺 YouTube par upload ho gaya aur {when:%d %b, %I:%M %p} par apne aap public hoga:\nhttps://youtu.be/{vid}")
        except Exception as e:
            vid = None
            print("::error::NOT ON YOUTUBE:", " ".join(str(e).split())[:300], flush=True)
            deliver.say(f"⚠️ YouTube upload nahi hua ({str(e)[:300]}). Upar ke link se khud upload kar dein.")
        if vid and os.environ.get("SHORTS", "on") != "off":
            try:
                post_shorts(p, mp4, words, chaps, tts.dur(audio), vid)
            except Exception as e:
                print("SHORTS FAILED", repr(e)[:500])
                deliver.say(f"⚠️ Shorts nahi bane ({str(e)[:300]}).")

    done.append(p["book"])
    json.dump(done, open(DONE, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    open(os.path.join(WORK, "made.txt"), "w", encoding="utf-8").write(f"{forced or p['book']}\n{p['title']}\n{' / '.join(p['thumb_lines'])}\n")


if __name__ == "__main__":
    try:
        run()
    except Exception:
        err = traceback.format_exc()
        print(err)
        print("::error::" + err.strip().splitlines()[-1][:400])
        deliver.say("❌ आज का वीडियो नहीं बन पाया। अगली बार अपने आप फिर कोशिश होगी।\n\n" + err[-1500:])
        sys.exit(1)
