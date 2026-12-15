"""The five horror channels. Each one has its own world, picture style, film look, sounds and story shape."""
# True: every film is uploaded as PRIVATE and stays private until the owner makes it public himself.
# False: films go public by themselves at the channel's evening slot.
PRIVATE_ONLY = True

CHANNELS = {
    "blackfen": dict(
        voice=dict(male=("en-US-ChristopherNeural", "-10%", "-6Hz"), female=("en-US-AvaNeural", "-9%", "-5Hz")), narrator="female",
        name="Blackfen Tapes", handle="BlackfenTapes", lang="en", tz="America/New_York", slot="20:00",
        look="vhs", font="VT323-Regular.ttf", size=82, accent=(120, 255, 140),
        art="1990s home video camcorder still, dim flash, night, grainy, washed out colors",
        world="Blackfen, an invented marsh town in the American Midwest, 1987-1999. Every video is one recovered tape "
              "(home video, security camera, school project, weather station log, hunting trip).",
        shape="First person, told as short caption cards from whoever digitised or recorded the tape. Plain, matter-of-fact voice. "
              "Dread comes from small wrong details (a door that was not there, one person too many in the group). End on a quiet, terrible discovery.",
        sounds=["hum", "static", "footsteps", "knock", "creak", "wind", "whisper", "heartbeat"],
        tags=["horror stories", "found footage", "analog horror", "scary stories", "creepy tapes", "vhs horror", "short horror film"],
        about="Recovered tapes from a town that is not on the map.\n\nA new found-footage style horror story every night at 8 PM Eastern. "
              "Headphones on, lights off.\n\nAll stories, people and places are fictional. Pictures are made with AI."),
    "haveli": dict(
        voice=dict(male=("hi-IN-MadhurNeural", "-12%", "-12Hz"), female=("hi-IN-SwaraNeural", "-12%", "-12Hz")), narrator="male",
        name="Shaapit Haveli Kisse", handle="ShaapitHaveliKisse", lang="hi", tz="Asia/Kolkata", slot="20:30",
        look="haveli", font="RozhaOne-Regular.ttf", size=74, accent=(255, 190, 90),
        art="rajasthani haveli, rajput architecture, candle light, deep shadows, dramatic oil painting, amber and black",
        world="पुरानी वीरान हवेलियाँ, बंद कमरे, खानदानी राज़, पुराने आईने, तहखाने। हर वीडियो एक अलग काल्पनिक हवेली की कहानी।",
        shape="Third person, like an old family legend with a secret. Period mood (1920-1975). A family rule is broken, the house answers. "
              "The end reveals that someone we trusted belonged to the house all along, or a similar fresh twist.",
        sounds=["bell", "creak", "wind", "knock", "thunder", "whisper", "heartbeat"],
        tags=["horror story in hindi", "haveli horror story", "bhoot ki kahani", "darawni kahani", "भूतिया हवेली", "डरावनी कहानी"],
        about="हर हवेली का एक कमरा ऐसा होता है, जो कभी नहीं खोला जाता।\n\nरोज़ रात 8:30 बजे एक नई हवेली, एक नया राज़। "
              "हेडफ़ोन लगाइए, सुनिए और महसूस कीजिए।\n\nसभी कहानियाँ, पात्र और जगहें काल्पनिक हैं। तस्वीरें AI से बनी हैं।"),
    "gaon": dict(
        voice=dict(male=("hi-IN-MadhurNeural", "-9%", "+5Hz"), female=("hi-IN-SwaraNeural", "-13%", "-12Hz")), narrator="male",
        name="Bhootiya Gaon Kisse", handle="BhootiyaGaonKisse", lang="hi", tz="Asia/Kolkata", slot="21:00",
        look="gaon", font="Kalam-Bold.ttf", size=74, accent=(225, 60, 45),
        art="rural north india village, charcoal and ink drawing, night, moonlight, monochrome, high contrast",
        world="भारत के काल्पनिक गाँव: पीपल, सूखा कुआँ, खेत, पगडंडी, मेले के बाद की रात, दादी की चेतावनी।",
        shape="Told like a grandmother's night-time tale, simple warm words that slowly turn cold. One village warning ('रात को पीछे मुड़कर मत देखना') "
              "drives the whole story. Folk atmosphere, no caste or religion, no blaming of women as witches. End with the warning gaining a new meaning.",
        sounds=["crickets", "wind", "bell", "footsteps", "whisper", "knock", "heartbeat"],
        tags=["gaon ki horror story", "chudail ki kahani", "bhoot wali kahani", "horror story in hindi", "गाँव की डरावनी कहानी", "भूत की कहानी"],
        about="दादी कहती थीं, कुछ रास्तों पर रात को नाम लेकर कोई बुलाए तो जवाब मत देना।\n\nरोज़ रात 9 बजे गाँव का एक नया डरावना किस्सा, स्याही और कोयले की तस्वीरों में।"
              "\n\nसभी कहानियाँ, पात्र और जगहें काल्पनिक हैं। तस्वीरें AI से बनी हैं।"),
    "highway": dict(
        voice=dict(male=("hi-IN-MadhurNeural", "+0%", "-4Hz"), female=("hi-IN-SwaraNeural", "-2%", "-3Hz")), narrator="male",
        name="Sunsaan Highway Horror", handle="SunsaanHighwayHorror", lang="hi", tz="Asia/Kolkata", slot="21:45",
        look="highway", font="Khand-Bold.ttf", size=82, accent=(110, 190, 255),
        art="indian highway at night, headlights, rain, cinematic thriller photo, cold blue light",
        world="रात का सुनसान हाईवे: ट्रक ड्राइवर, टैक्सी, बंद ढाबा, टोल नाका, पुराना पुल, घाट का मोड़। हर वीडियो एक रात का एक सफ़र।",
        shape="Present tense, first person, happening in real time with clock times (रात 1:40). Modern thriller speed, short lines. "
              "The distance board or the same dhaba keeps coming back. End when the driver finally understands which trip this is.",
        sounds=["rain", "hum", "horn", "thunder", "static", "heartbeat", "knock", "footsteps"],
        tags=["highway horror story", "truck driver horror story", "horror story in hindi", "raat ka safar", "हाईवे की डरावनी कहानी", "डरावनी कहानी"],
        about="रात 2 बजे। हाईवे खाली है। पर पीछे वाली सीट खाली नहीं है।\n\nरोज़ रात 9:45 बजे एक नया सफ़र। "
              "हेडफ़ोन लगाइए, सुनिए और गाड़ी मत रोकिए।\n\nसभी कहानियाँ, पात्र और जगहें काल्पनिक हैं। तस्वीरें AI से बनी हैं।"),
    "train": dict(
        voice=dict(male=("hi-IN-MadhurNeural", "-8%", "-7Hz"), female=("hi-IN-SwaraNeural", "-6%", "-3Hz")), narrator="female",
        name="Aadhi Raat Ki Train", handle="AadhiRaatKiTrain", lang="hi", tz="Asia/Kolkata", slot="22:30",
        look="train", font="Mukta-ExtraBold.ttf", size=70, accent=(255, 176, 40),
        art="old indian railways train, night, cinematic film still, green fluorescent light, moody",
        world="आधी रात की एक काल्पनिक ट्रेन और उसके अनजान स्टेशन। हर वीडियो एक नया यात्री, एक नया डिब्बा, एक ऐसा स्टेशन जो नक्शे में नहीं है।",
        shape="Mystery first, fear second. Second person ('आप') or a passenger's diary. The four parts are four stations. "
              "Strange ticket checker, co-passengers who know too much. End at the last station with a clever, sad or chilling reveal.",
        sounds=["train", "horn", "hum", "footsteps", "whisper", "knock", "bell", "heartbeat"],
        tags=["train horror story", "railway station horror story", "horror story in hindi", "bhootiya train", "ट्रेन की डरावनी कहानी", "भूतिया स्टेशन"],
        about="यह ट्रेन किसी टाइमटेबल में नहीं है। फिर भी रोज़ आती है।\n\nरोज़ रात 10:30 बजे एक नया यात्री, एक नया स्टेशन, एक नया राज़।"
              "\n\nसभी कहानियाँ, पात्र और जगहें काल्पनिक हैं। तस्वीरें AI से बनी हैं।"),
}
