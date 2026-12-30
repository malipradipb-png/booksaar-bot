"""Same Hindi lines in different voices, so the owner can choose (30 Dec 2026). Nothing goes to YouTube."""
import os, subprocess, sys
import tts
OUT = sys.argv[1]; os.makedirs(OUT, exist_ok=True)
TEXT = ("ज़रा सोचिए। महीने की पहली तारीख को सैलरी आती है, और बीस तारीख तक जेब खाली हो जाती है। "
        "आखिर पैसा जाता कहाँ है? सच यह है कि हम चीज़ें अपनी ज़रूरत के लिए कम, और दूसरों को दिखाने के लिए ज़्यादा खरीदते हैं। "
        "आज की किताब यही सिखाती है। अमीर दिखना और अमीर होना, दो बिल्कुल अलग बातें हैं। "
        "जो इंसान यह फ़र्क समझ गया, उसकी आधी चिंता उसी दिन खत्म हो जाती है।")
for name, voice, rate, pitch in (("1-abhi-wali-Madhur", "hi-IN-MadhurNeural", "+2%", "-2Hz"),
                                 ("2-Andrew-Hindi", "en-US-AndrewMultilingualNeural", "-4%", "+0Hz"),
                                 ("3-Brian-Hindi", "en-US-BrianMultilingualNeural", "-4%", "+0Hz")):
    tts.VOICE, tts.RATE, tts.PITCH = voice, rate, pitch
    audio, words, _ = tts.narrate([("x", TEXT)], f"/tmp/w{name}")
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", audio, "-b:a", "160k", f"{OUT}/{name}.mp3"], check=True)
    print(name, round(tts.dur(audio), 1), "s", len(words), "word timings of", len(TEXT.split()), [w[2] for w in words][:8])
