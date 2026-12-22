"""One run = one finished horror film for one channel:  python horror/main.py <channel>"""
import datetime, hashlib, json, os, shutil, subprocess, sys, time, traceback
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, "..", "bot")]
import film, pics, sound, story, voice
from channels import ACTIVE, CHANNELS, DAILY, PRIVATE_ONLY, WAITING

LOOK = 4  # thumbnail design; one higher = the older thumbnails are drawn again


def chapters(c, p):
    marks = ["0:00 " + ("शुरुआत" if c["lang"] == "hi" else "Start")]
    seen = set()
    for s in p["scenes"]:
        if s["part"] not in seen:
            seen.add(s["part"])
            if s["start"] > 10:
                marks.append(f"{int(s['start']) // 60}:{int(s['start']) % 60:02d} {p['parts'][s['part']]['name']}")
    return marks


def save(book, past, note):
    json.dump(past, open(book, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    if os.environ.get("GITHUB_ACTIONS"):  # at once, so a later failure never makes the same film twice
        subprocess.run(["bash", os.path.join(HERE, "save.sh"), note], check=True)


def thumb_picture(p, c, seed, out):
    """The picture chosen by eye (horror/thumbs/<story>.jpg) if there is one, else a new one."""
    best = os.path.join(HERE, "thumbs", os.path.splitext(p.get("file") or "-")[0] + ".jpg")
    if os.path.exists(best):
        return best
    pics.use(c)
    return pics.make(f"{p['thumb_pic'].rstrip('.')}, {c['art']}, high contrast", seed, out, steps=8)


def missing_thumbs(key, c, past):
    """Draw again the thumbnails that were refused and not kept, and those in an older design."""
    import yt
    for x in past:
        out = os.path.join(yt.THUMBS, x["id"] + ".jpg")
        if x.get("file") and (x.get("look", 1) < LOOK or (x.get("thumb") is False and not os.path.exists(out))):
            p = story.ready(c, key, [y for y in past if y is not x and y.get("file") != x["file"]] + [
                dict(file=f) for f in os.listdir(os.path.join(HERE, "stories")) if f != x["file"]])
            if p:
                work = os.path.join(HERE, "..", "work", key + "-thumb")
                os.makedirs(work, exist_ok=True)
                os.makedirs(yt.THUMBS, exist_ok=True)
                tp = thumb_picture(p, c, 4242, os.path.join(work, "t.jpg"))
                film.thumbnail(c, p, tp, out)  # yt.arrange() puts it on YouTube
                x["look"] = LOOK


def run(key):
    import yt
    if key not in ACTIVE:
        print(f"::notice::{key} is paused (ACTIVE in channels.py), nothing made")
        return
    c = CHANNELS[key]
    test = os.environ.get("HORROR_TEST") == "1"
    book = os.path.join(HERE, "data", key + ".json")
    past = json.load(open(book, encoding="utf-8")) if os.path.exists(book) else []
    if test:
        if os.environ.get("HORROR_STORY"):  # a copy of one certain story
            past = [dict(file=f) for f in os.listdir(os.path.join(HERE, "stories")) if f != os.environ["HORROR_STORY"]]
        return one(key, c, past, None, book, True)
    if not yt.connected(key):
        print(f"::warning::{c['name']}: not connected to YouTube yet, nothing made")
        return
    if not yt.quota_left():
        return
    yt.check(c)
    try:
        missing_thumbs(key, c, past)
    except Exception as e:
        print("::warning::thumbnail not redrawn:", e)
    yt.arrange(c, past)
    import seo
    seo.tune(key, c, past)
    save(book, past, f"Horror schedule: {key}")
    begin = time.time()
    while time.time() - begin < 3.3 * 3600:
        taken = yt.waiting() + yt.times(past)
        now = datetime.datetime.now(datetime.timezone.utc)
        ahead = len({t.astimezone(datetime.timezone.utc) for t in taken if t > now})
        if ahead >= WAITING:
            print(f"{ahead} films are waiting, enough")
            break
        fresh = [x for x in past if x.get("up") and "#hidden" not in str(x.get("file")) and now - datetime.datetime.fromisoformat(x["up"]) < datetime.timedelta(hours=20)]
        if len(fresh) >= DAILY and ahead >= 2:
            print(f"{len(fresh)} new films in the last 20 hours, enough for today")
            break
        if ahead >= 1 and not story.ready(c, key, past):  # the AI writer is only for emergencies
            print("::warning::no hand-written story left, waiting for one")
            break
        one(key, c, past, taken, book, False)


def one(key, c, past, taken, book, test):
    import yt
    work = os.path.join(HERE, "..", "work", key)
    shutil.rmtree(work, ignore_errors=True)
    os.makedirs(work)
    seed = int(hashlib.sha1(f"{key}{len(past)}{datetime.datetime.now():%Y%m%d%H}".encode()).hexdigest()[:7], 16)

    p = story.write(c, past, key)
    voice.record(c, p["scenes"], os.path.join(work, "voice"), p.get("narrator"))
    total = film.timing(p["scenes"])
    import seo
    p["yt_title"] = seo.title(key, p)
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
    if not test:  # one small sheet with every picture of the newest film, for checking by eye
        import cv2, numpy as np
        g = [cv2.resize(cv2.imread(x["file"]), (320, 180)) for x in p["scenes"]]
        g += [np.zeros_like(g[0])] * (-len(g) % 6)
        os.makedirs(os.path.join(HERE, "data", "preview"), exist_ok=True)
        cv2.imwrite(os.path.join(HERE, "data", "preview", key + ".jpg"), np.vstack([np.hstack(g[i:i + 6]) for i in range(0, len(g), 6)]), [cv2.IMWRITE_JPEG_QUALITY, 75])
    tp = thumb_picture(p, c, seed + 500, os.path.join(work, "t.jpg")) or p["scenes"][-1]["file"]
    thumb = film.thumbnail(c, p, tp, os.path.join(work, "thumb.jpg"))
    wav = sound.build(key, p["scenes"], total, os.path.join(work, "sound.wav"), seed)
    mp4 = film.render(c, p, total, wav, os.path.join(work, key + ".mp4"), seed)
    desc = seo.describe(key, c, p, chapters(c, p), past, seo.note(key)[1].get("playlist"))
    open(os.path.join(work, "text.txt"), "w", encoding="utf-8").write(p["yt_title"] + "\n\n" + desc)
    print(f"DONE {total / 60:.1f} min, {os.path.getsize(mp4) / 1e6:.0f} MB")
    if test:
        return
    yt.quota_left()
    when = yt.slot(c, taken)  # chosen now, when the film is ready
    vid, thumb_ok = yt.upload(c, p, mp4, desc, when, thumb, seo.tags(key, p))
    state = "PRIVATE hai" if PRIVATE_ONLY else f"{when:%d %b, %H:%M} ({c['tz']}) par public hoga"
    print(f"UPLOADED https://youtu.be/{vid} {state}")
    past.append(dict(title=p["title"], core=p["core"], id=vid, at=when.isoformat(), file=p.get("file"), auto=not PRIVATE_ONLY, thumb=thumb_ok, look=LOOK, seo=seo.VERSION,
                     state="private" if PRIVATE_ONLY else "scheduled", up=datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds")))
    save(book, past, f"Horror story: {key}")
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
