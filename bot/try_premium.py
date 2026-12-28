"""One-minute sample of the premium look (nothing is uploaded). `python bot/try_premium.py OUTDIR [fake]`"""
import os, subprocess, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cv2, premium

P = {"book": "Don't Believe Everything You Think", "author": "Joseph Nguyen", "book_hi": "हर सोच पर यकीन मत करो",
     "angle": "आपकी बेचैनी की जड़ हालात नहीं, आपका सोचते रहना है", "thumb_hook": ["आपका दिमाग", "झूठ बोलता है!"],
     "thumb_lines": ["आपका दिमाग", "झूठा है!", "ऐसे पकड़ो"], "theme": {},
     "thumb_who": "Indian man, 32, short beard", "thumb_feel": "shock"}
PARTS = [("शुरुआत", "रात के दो बजे हैं। कमरा शांत है, पर आपका दिमाग शांत नहीं है। वही एक बात बार बार घूम रही है। अब ज़रा सोचिए, "
          "अगर मैं कहूँ कि आपको दुख उस बात ने नहीं, उस बात को सोचते रहने ने दिया है? जोसेफ न्यूयेन की किताब, डोंट बिलीव एवरीथिंग यू थिंक, यही कहती है।"),
         ("विचार और सोचना, दो अलग चीज़ें हैं", "विचार अपने आप आता है, जैसे सड़क पर कोई गाड़ी आती है। सोचना वह है जब आप उस गाड़ी के पीछे दौड़ने लगते हैं। "
          "लखनऊ के अमित को बॉस ने बस इतना लिखा, कल मिलो। विचार आया, शायद कोई काम होगा। फिर सोचना शुरू हुआ। नौकरी जाएगी, किस्त कैसे भरूँगा, घर पर क्या कहूँगा। "
          "अगले दिन पता चला, बॉस उसे नया प्रोजेक्ट देना चाहते थे।"),
         ("एक मिनट का अभ्यास", "आज से एक काम कीजिए। जब मन भागे, तो खुद से पूछिए, यह सच है, या मैं इसे सोच रहा हूँ? एक गहरी साँस लीजिए, और उस गाड़ी को जाने दीजिए।")]


def main(work, fake):
    os.makedirs(work, exist_ok=True)
    out = os.path.join(work, "sample.mp4")
    if fake:
        os.environ["FAKE_PICS"] = "1"
        words, chaps, t = [], [], 0.0
        for title, text in PARTS:
            chaps.append((t, title))
            for w in text.split():
                words.append((t, t + .36, w.strip("।,?")))
                t += .38 + (.4 if w[-1] in "।,?" else 0)
            t += .8
        audio = os.path.join(work, "v.wav")
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i", "anullsrc=r=44100:cl=mono", "-t", str(t), audio], check=True)
        total = t
    else:
        import tts
        audio, words, chaps = tts.narrate(PARTS, os.path.join(work, "audio"))
        total = tts.dur(audio)
    P["_chaps"] = chaps
    if fake:
        premium.scene_plan = lambda p, words, total, chaps: [dict(a=a, b=b, text="", pic="man", key=k) for a, b, k in
                                                              [(0, chaps[1][0], "सोचना ही दुख है"), (chaps[1][0], chaps[1][0] + 18, "गाड़ी के पीछे मत दौड़ो"),
                                                               (chaps[1][0] + 18, chaps[2][0], ""), (chaps[2][0], total, "यह सच है या सोच?")]]
        premium.PIC_SEC = 22
    _, art = premium.video(P, audio, words, work, out, total)
    premium.thumbnails(P, work, art)
    for feel in ("fear", "secret"):   # one of each, to see that the feelings work
        d = os.path.join(work, feel)
        os.makedirs(d, exist_ok=True)
        f = premium.face({**P, "thumb_feel": feel, "thumb_who": "Indian woman, 28, long hair"}, d, 1)
        os.replace(f, os.path.join(work, f"face_{feel}.jpg"))
    t = [2.5, 9, 14, chaps[1][0] + 1.8, chaps[1][0] + 7, chaps[1][0] + 14, chaps[1][0] + 25, chaps[2][0] + 6, total - 3]
    for i, x in enumerate(t):
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-ss", f"{x:.2f}", "-i", out, "-frames:v", "1", "-vf", "scale=960:-1", f"{work}/st{i}.jpg"], check=True)
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", f"{work}/st%d.jpg", "-vf", "tile=3x3", "-frames:v", "1", f"{work}/stills.jpg"], check=True)


if __name__ == "__main__":
    main(sys.argv[1], len(sys.argv) > 2)
