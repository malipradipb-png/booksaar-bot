# Horror stories: how to write one

One file per film: `<channel>-NN.txt` (channels: haveli, gaon, highway, train, blackfen). The bot uses them in number order and records used ones in
`horror/data/<channel>.json` ("file"). If no unused file is left, a weaker free AI writes the film, so keep at least 4 unused files per channel.
World, narrator and tone of each channel: `horror/channels.py`. Read the newest two files of a channel before writing, and copy their level.

## Format
```
title: YouTube title, under 60 characters, in the story language
title_en: the same in Roman Hindi (empty for blackfen)
narrator: male or female (who says "I"; must match the Hindi grammar)
thumb: 2-3 words for the thumbnail
look: 8-10 English words: how the main person looks
thumb_pic: one English sentence, the scariest single picture
core: idea and twist in 1-2 English sentences
hook: 2 sentences for the description, no spoiler
## Part name          (exactly 4 parts, 10-13 scenes each, 42-52 scenes in all = a film of 10-12 minutes)
mood sound [P] | line 1 / line 2 | English picture description, max 18 words
```
- mood: quiet, uneasy, dread, shock, silence. At most one shock per part; a shock scene has ONE line of 2-7 words.
- sound: none wind rain static whisper crickets heartbeat knock footsteps creak bell hum train horn thunder
- P = the main person is in the picture. Pictures: places, objects, people from afar. No text, no hands in close-up, no names.
- Dialogue in single quotes with the speaker: '{old_man}...' ; add ~ for a whisper: '{woman~}...'. Speakers: man, woman, old_man, old_woman, child, male, female.
  An untagged quote is spoken by the narrator. No Roman letters in Hindi lines (GPS is fine).

## What makes it good
- One simple, original idea with a clear rule, strange details planted early, and an ending that explains them and makes the viewer look back.
- Something new happens in every scene: an action, a spoken sentence, a discovery. Plain natural spoken Hindi with correct gender. No mood-only lines.
- Different fear and twist every time. Already used twists: see the `core:` lines of all files in this folder. "The narrator was dead all along" is used up.
- Everything invented. No real people, places, accidents or crimes. No gore, sexual content, suicide or self-harm, no child being hurt,
  no caste or religion as the evil, no calling women witches.

Check before committing: `python horror/check_stories.py`

## Owner's rules and what keeps viewers (17 Dec 2026)
- Only long films on these channels. Never make or upload Shorts.
- The film opens with scene 1 in the first second; the title card comes after it. So scene 1 must hold the strangest fact of the whole story in
  its first line (under 12 words), understandable without any background. Never start with a name, a place or the weather.
- The title promises one concrete, strange thing from the story; the thumbnail words add to it and do not repeat it.
- From number 06 on every story is LONG (42-52 scenes). On 17 Dec 2026 the top search results for "haveli horror story in hindi" were films of 11-21 minutes,
  one only a month old with 2.2 million views; our first films are 6-7 minutes. Longer must mean more story, never more words: two or three extra turns,
  a second character with their own secret, a failed escape, a false explanation that breaks. If a scene can be removed without anyone missing it, remove it.
  Every 90 seconds (about every 7 scenes) something must happen that makes the viewer need the next scene, above all at the end of each part.
