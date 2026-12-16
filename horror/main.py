"""One run = one finished horror film for one channel:  python horror/main.py <channel>"""
import datetime, hashlib, json, os, sys, traceback
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, "..", "bot")]
import film, pics, sound, story, voice
from channels import CHANNELS, PRIVATE_ONLY


def describe(c, p):
    marks = ["0:00 " + ("शुरुआत" if c["lang"] == "hi" else "Start")]
    seen = set()
    for s in p["scenes"]:
        if s["part"] not in seen:
            seen.add(s["part"])
            if s["start"] > 10:
                marks.append(f"{int(s['start']) // 60}:{int(s['start']) % 60:02d} {p['parts'][s['part']]['name']}")
    tail = ("🎧 हेडफ़ोन के साथ सुनें और देखें।\n\n"
            "यह कहानी, पात्र और जगहें पूरी तरह काल्पनिक हैं। तस्वीरें और आवाज़ AI से बनी हैं।" if c["lang"] == "hi" else
            "🎧 Best with headphones.\n\n"
            "This story, its people and places are entirely fictional. Pictures and voice are made with AI.")
    return "\n\n".join([p["hook"], "\n".join(marks), tail, " ".join("#" + t.replace(" ", "") for t in c["tags"][:3])]).replace("<", "").replace(">", "")


def run(key):
    import yt
    c = CHANNELS[key]
    test = os.environ.get("HORROR_TEST") == "1"
    book = os.path.join(HERE, "data", key + ".json")
    past = json.load(open(book, encoding="utf-8")) if os.path.exists(book) else []
    when = None
    if not test:
        if not yt.connected(key):
            print(f"::warning::{c['name']}: not connected to YouTube yet, nothing made")
            return
        yt.check(c)
        when = yt.slot(c, yt.waiting() + [datetime.datetime.fromisoformat(x["at"]) for x in past])
        if not when and os.environ.get("HORROR_EXTRA") == "1":  # make-up film for a day that was missed
            when = datetime.datetime.now(datetime.timezone.utc).replace(microsecond=0)
        if not when:
            print("the next slot already has a film")
            return
    work = os.path.join(HERE, "..", "work", key)
    os.makedirs(work, exist_ok=True)
    seed = int(hashlib.sha1(f"{key}{datetime.datetime.now():%Y%m%d%H}".encode()).hexdigest()[:7], 16)

    p = story.write(c, past, key)
    voice.record(c, p["scenes"], os.path.join(work, "voice"), p.get("narrator"))
    total = film.timing(p["scenes"])
    extra = f" | {p['title_en']}" if c["lang"] == "hi" and p.get("title_en") else ""
    end = " | Horror Story in Hindi" if c["lang"] == "hi" else " | Analog Horror Story"
    p["yt_title"] = next((x for x in (p["title"] + extra + end, p["title"] + end, p["title"] + extra, p["title"]) if len(x) <= 98), p["title"][:98])
    json.dump({**p, "scenes": [{k: v for k, v in s.items() if k != "say"} for s in p["scenes"]]}, open(os.path.join(work, "story.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    if os.environ.get("HORROR_QUICK"):  # test: story and a few pictures only
        p["scenes"] = p["scenes"][::6]
        pics.all_scenes(c, p, work, seed)
        total = film.timing(p["scenes"])
        import cv2, numpy as np
        fr = film.render(c, p, total, None, None, seed, only=[s["when"][0][0] + 1.5 for s in p["scenes"]])
        cv2.imwrite(os.path.join(work, "frames.jpg"), np.vstack([np.hstack([cv2.resize(x, (800, 450)) for x in fr[i:i + 4]]) for i in (0, 4)]))
        tp = pics.make(f"{p['thumb_pic'].rstrip('.')}, {c['art']}, high contrast", seed + 500, os.path.join(work, "t.jpg"), steps=8)
        film.thumbnail(c, p, tp, os.path.join(work, "thumb.jpg"))
        return
    pics.all_scenes(c, p, work, seed)
    tp = pics.make(f"{p['thumb_pic'].rstrip('.')}, {c['art']}, high contrast", seed + 500, os.path.join(work, "t.jpg"), steps=8) or p["scenes"][-1]["file"]
    thumb = film.thumbnail(c, p, tp, os.path.join(work, "thumb.jpg"))
    wav = sound.build(key, p["scenes"], total, os.path.join(work, "sound.wav"), seed)
    mp4 = film.render(c, p, total, wav, os.path.join(work, key + ".mp4"), seed)
    desc = describe(c, p)
    open(os.path.join(work, "text.txt"), "w", encoding="utf-8").write(p["yt_title"] + "\n\n" + desc)
    print(f"DONE {total / 60:.1f} min, {os.path.getsize(mp4) / 1e6:.0f} MB")
    if test:
        return
    vid = yt.upload(c, p, mp4, desc, when, thumb)
    state = "PRIVATE hai, public aap karenge" if PRIVATE_ONLY else f"{when:%d %b, %H:%M} ({c['tz']}) par public hoga"
    print(f"UPLOADED https://youtu.be/{vid} {state}")
    past.append(dict(title=p["title"], core=p["core"], id=vid, at=when.isoformat(), file=p.get("file"),
                     up=datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds")))
    json.dump(past, open(book, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    try:
        import deliver
        deliver.say(f"👻 {c['name']}: {p['title']}\n{state}\nhttps://youtu.be/{vid}")
    except Exception as e:
        print("telegram skipped", e)


if __name__ == "__main__":
    try:
        run(sys.argv[1])
    except Exception:
        traceback.print_exc()
        if os.environ.get("HORROR_TEST") != "1":
            try:
                import deliver
                deliver.say(f"❌ Horror video nahi bana: {sys.argv[1]}\n" + traceback.format_exc()[-600:])
            except Exception:
                pass
        sys.exit(1)
