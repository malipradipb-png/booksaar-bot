"""One-minute sample of the Midwest channel; nothing is uploaded. `python states/sample.py OUT [fake]`
Facts checked 30 Dec 2026: Solly's 1936 + Kroll's (WUWM, Wikipedia); kringle: Danish bakers late 1800s, ~36 layers, up to 3 days, state pastry 2013 over the
cream puff (WTTW, Bunk History); cannibal sandwich: Wisconsin DHS yearly warning, 8 outbreaks since 1986, 160 F (WFRV/AOL, NBC)."""
import os, subprocess, sys
os.environ.setdefault("VOICE", "en-US-AndrewNeural")
os.environ.setdefault("VOICE_RATE", "-4%")
os.environ.setdefault("VOICE_PITCH", "-2Hz")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import look, premium, tts

P = {"book": "Wisconsin foods", "author": "", "state": "Wisconsin", "top": "15 foods that are normal in", "bottom": "but nowhere else",
     "thumb": ["NORMAL IN", "15 foods nobody else gets", "RAW<br>BEEF?!"], "stamp_px": 50}
PARTS = [("Intro", "If you grew up in Wisconsin, you never thought any of this was strange. Then you moved away, asked for it at a restaurant, and the whole table stared at you.",
          [("a family eating supper around a wooden kitchen table, grandmother serving food, cozy farmhouse kitchen", ""), ("commons:Downtown Racine - 6th Street.jpg", "")]),
         ("15. The Butter Burger", "In nineteen thirty six, a man everyone called Solly opened a little coffee shop in Milwaukee, and he put real creamery butter on a hamburger. Not a little butter. "
          "The kind that runs down your wrist. Kroll's, up in Green Bay, started doing it around the same time. Ninety years later, people still line up for it.",
          [("close-up of a plain hamburger with grilled onions in a soft bun, a thick pat of melting butter on top, white diner plate, no cheese", "Since 1936"), ("commons:Greetings from Milwaukee, Wisconsin - Large Letter Postcard (14231599730).jpg", "")]),
         ("14. Kringle", "Danish bakers brought it to Racine in the late eighteen hundreds. About thirty six layers of dough and butter, and it can take three days to make one. "
          "In twenty thirteen it became the official state pastry. It beat the cream puff, and some folks still have not forgiven that.",
          [("commons:20201106 151249Almondkringle.jpg", "36 layers"), ("a baker in a white apron rolling out dough on a floured table in an old bakery", "")]),
         ("13. The Cannibal Sandwich", "Raw ground beef, raw onion, rye bread, salt and pepper. At Christmas. Its German cousin, called Mett, looks just like this. Every December the state health department begs people not to eat it, and they mean it, "
          "because it has made people sick. And every December, somebody's uncle brings the tray anyway.",
          [("commons:2018-07-28-Mettbrötchen-9869.jpg", "Please cook yours"), ("a butcher shop counter in the 1970s at Christmas, butcher in a white apron", "")])]


def pieces(text, limit=700):
    return [text]


def main(work, fake):
    os.makedirs(work, exist_ok=True)
    tts.pieces = pieces
    parts = [(t, x) for t, x, _ in PARTS]
    if fake:
        os.environ["FAKE_PICS"] = "1"
        words, chaps, t = [], [], 0.0
        for a, x in parts:
            chaps.append((t, a))
            for w in x.split():
                words.append((t, t + .28, w.strip(".,"))); t += .3 + (.3 if w[-1] in ".," else 0)
            t += .8
        audio = os.path.join(work, "v.wav")
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i", "anullsrc=r=44100:cl=mono", "-t", str(t), audio], check=True)
    else:
        audio, words, chaps = tts.narrate(parts, os.path.join(work, "audio"))
        words = look.mark(words, parts)
    total = tts.dur(audio)
    ends = [c[0] for c in chaps[1:]] + [total]
    sc = []
    for (a, _), b, (_, _, pics) in zip(chaps, ends, PARTS):
        for k, (pic, key) in enumerate(pics):
            sc.append(dict(a=a + (b - a) * k / len(pics), b=a + (b - a) * (k + 1) / len(pics), pic=pic, key=key))
    sc = premium.pictures(sc, work, 4100)
    premium.preview(sc, os.path.join(work, "preview.jpg"))
    out = os.path.join(work, "sample.mp4")
    premium.film(P, audio, words, work, out, total, sc, chaps, sc[0]["file"])
    look.thumb(P, sc[6]["file"], os.path.join(work, "thumb.png"), work)
    open(os.path.join(work, "credits.txt"), "w").write("\n".join(look.CREDITS))
    ts = [2.5, 9, chaps[1][0] + 1.8, chaps[1][0] + 6.5, chaps[1][0] + 15, chaps[2][0] + 1.8, chaps[2][0] + 6.5, chaps[3][0] + 1.8, total - 4]
    for i, x in enumerate(ts):
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-ss", f"{x:.2f}", "-i", out, "-frames:v", "1", "-vf", "scale=960:-1", f"{work}/st{i}.jpg"], check=True)
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", f"{work}/st%d.jpg", "-vf", "tile=3x3", "-frames:v", "1", f"{work}/stills.jpg"], check=True)


if __name__ == "__main__":
    main(sys.argv[1], len(sys.argv) > 2)
