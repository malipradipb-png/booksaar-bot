"""Makes one film of the Midwest channel. python states/make.py FILM OUT [fake]   (FILM = module in states/films). Nothing is uploaded here."""
import importlib, json, os, re, subprocess, sys
os.environ.setdefault("VOICE", "en-US-AndrewNeural")
os.environ.setdefault("VOICE_RATE", "-4%")
os.environ.setdefault("VOICE_PITCH", "-2Hz")
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, "films")]
import look, premium, tts


def pieces(text, limit=650):
    out, cur = [], ""
    for s in re.split(r"(?<=[a-z0-9,]{2}[.?!])\s+(?=[A-Z])", text):
        if cur and len(cur) + len(s) > limit:
            out.append(cur.strip()); cur = ""
        cur += " " + s
    return out + [cur.strip()]


def silent(parts, work):
    words, chaps, t = [], [], 0.0
    for a, x in parts:
        chaps.append((t, a))
        for w in x.split():
            words.append((t, t + .28, w.strip(".,?!"))); t += .33 + (.35 if w[-1] in ".,?" else 0)
        t += .8
    audio = os.path.join(work, "v.wav")
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i", "anullsrc=r=44100:cl=mono", "-t", str(t), audio], check=True)
    return audio, words, chaps


def describe(f, chaps):
    st = lambda t: f"{int(t) // 60}:{int(t) % 60:02d}"
    ch = "\n".join(st(t) + " " + re.sub(r"^([0-9]+)[.] ", r"#\1 ", n) for t, n in chaps)
    tail = ("\n\nSources we checked:\n" + "\n".join("- " + s for s in f.SOURCES) + "\n\nSome scenes are illustrations made with AI, and the narration is a computer voice. ")
    d = f"{f.INTRO_TEXT}\n\nWhich one do you miss the most, and what town are you from? Tell us in the comments.\n\n{ch}{tail}"
    d += "Photos of real places and food come from Wikimedia Commons, cropped or resized; each photographer is named on screen. With thanks to: " + ", ".join(look.CREDITS) + ". Other photos are in the public domain."
    return d if len(d.encode()) <= 4900 else None


def main(name, work, fake):
    f = importlib.import_module(name)
    os.makedirs(work, exist_ok=True)
    tts.pieces = pieces
    parts = [(t, " ".join(s[0] for s in seg)) for t, seg in f.FILM]
    if fake:
        os.environ["FAKE_PICS"] = "1"
    audio, words, chaps = silent(parts, work) if fake else tts.narrate(parts, os.path.join(work, "audio"))
    total = tts.dur(audio)
    ends = [c[0] for c in chaps[1:]] + [total]
    sc = []
    for (a, _), b, (t, segs) in zip(chaps, ends, f.FILM):
        ws = [w for w in words if a - .01 <= w[0] < b - .01]
        pos = look.align(ws, " ".join(s[0] for s in segs).split())
        n, starts = 0, []
        for s in segs:
            starts.append(next((w[0] for w, p in zip(ws, pos) if p >= n), None)); n += len(s[0].split())
        starts[0] = a
        if None in starts or sorted(starts) != starts:
            raise SystemExit(f"voice and text do not match in {t}: {starts}")
        for k, s in enumerate(segs):
            sc.append(dict(a=starts[k], b=starts[k + 1] if k + 1 < len(segs) else b, pic=re.sub(r"^c:", "commons:", s[1]), key=s[2]))
    spoken, wanted = len(words), sum(len(x.split()) for _, x in parts)
    print(f"{spoken} of {wanted} words spoken, {total / 60:.1f} minutes, {len(sc)} pictures", flush=True)
    if spoken < wanted * .97:
        raise SystemExit("the voice left something out")
    words = look.mark(words, parts)
    sc = premium.pictures(sc, work, 4100)
    premium.preview(sc, os.path.join(work, "preview.jpg"))
    P = {"book": name, "author": "", "state": f.STATE, "top": f.TOP, "bottom": f.BOTTOM, "thumb": f.THUMB["lines"] + [f.THUMB["stamp"]], "stamp_px": f.THUMB["stamp_px"]}
    look.thumb(P, look.draw(re.sub(r"^c:", "commons:", f.THUMB["pic"]), 1, os.path.join(work, "thumb_pic.jpg")), os.path.join(work, "thumb.png"), work)
    d = describe(f, chaps)
    if d is None:                              # YouTube allows 5000 characters
        raise SystemExit("credits do not fit into the description")
    json.dump(dict(title=f.TITLE, description=d, tags=f.TAGS), open(os.path.join(work, "meta.json"), "w"), indent=1, ensure_ascii=False)
    out = os.path.join(work, "film.mp4")
    premium.film(P, audio, words, work, out, total, sc, chaps, sc[0]["file"])
    ts = [2.5] + [c[0] + 1.8 for c in chaps[1:4]] + [(s["a"] + s["b"]) / 2 for s in sc[4::12]][:12]
    for i, x in enumerate(ts):
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-ss", f"{x:.2f}", "-i", out, "-frames:v", "1", "-vf", "scale=640:-1", f"{work}/st{i:02d}.jpg"], check=True)
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", f"{work}/st%02d.jpg", "-vf", "tile=4x4", "-frames:v", "1", f"{work}/stills.jpg"], check=True)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2], len(sys.argv) > 3)
