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

## What is working on YouTube right now (looked up 17 Dec 2026; look again every week and keep this list fresh)
Hindi: nearly every horror film that took off in the last month is drawn (2D anime / cartoon), 9-21 minutes long, with ordinary families in it.
- "1994 की वो डरावनी ट्रेन, आखिरी डिब्बे में कौन था?": 3.7 million views in 6 days on a channel with only FOUR videos. Its other three films got 4-17 thousand:
  one strong idea makes the channel, so every film must be a real attempt, not filler.
- "रात 12 बजे ट्रेन में कौन आता था?" 3.8 m in 10 days. A 20-year-old train ticket 3 m. A ghostly tea seller at a station at 1 AM 1.5 m. A haunted dhaba 1 m. A new postman in an old village 3 m.
  Ghost wedding procession in the village 5 m. A mysterious roti count 0.9 m. Haveli film of 21 minutes 2.2 m.
- What they share: the 1990s, summer holidays at nani's house, power cuts, sleeping on the roof, night buses and sleeper trains; a family or a group of brothers and sisters
  who are afraid together; a title with an exact year, time or number and a question ("कौन था?"); thumbnails with two or three frightened faces and the thing behind the window.
US (blackfen): invented "recovered files" with one extreme, clear premise ("They tested every gas on one man", "2011 Jupiter incident, full recovered tape") got 300-600 thousand in weeks.

So, for new stories (06 on):
- Hindi channels: mostly the years 1988-1999, seen through a family, cousins or friends (children may be scared, never hurt; they are the ones who notice). Warm first, then wrong.
  Humour and love between the characters make the fear work. Each channel keeps its own place: haveli, village, road (truck, night bus, taxi, dhaba), train and station.
- Title: exact year, time or number + the strange fact, as a question or a warning. Under 55 letters.
- Pictures are drawn in 2D anime style: describe people with age, clothes and expression, the place, and where the strange thing is. One clear action per picture.
  At least half of the pictures show a person's face. Never write names of film studios, other channels or their characters, and never copy another channel's plot: only the kind of subject.
- thumb_pic: one or two frightened faces close up on the right, the strange thing visible behind a window, door or in the dark.
- blackfen: one extreme premise that fits in a single sentence, told as an official tape, log or file, with rules that stop working.
- blackfen titles: copy the manner of INSTITUTE 19 (AI made, 28 thousand subscribers, 8-9 minute films; "Secret Soviet Experiment: The Boy Who Never Stops Growing" had 511 thousand views
  in 5 days): the whole impossible fact in one or two short plain sentences. Good: "22 Kids Were in the School Play. The Tape Shows 23". Weak: "The School Play Had One Extra Child".

## The family-drama form: use it for EVERY Hindi story from 06 on. Model to copy in craft: `train-04b.txt`
The film with 3.7 million views was taken apart on 17 Dec 2026. How it is built (copy the craft, never the plot):
- Almost no narrator. The characters talk all the time, in very short everyday sentences a ten-year-old understands. At least 60% of our lines must be spoken words
  ('{boy}...', '{girl}...', '{small}...', '{father}...', '{mother}...', '{old_man}...', '{old_woman}...', '{man}...', '{woman}...'); the checker counts them.
  The narrator only says what cannot be heard or seen.
- The first ten seconds are the most frightening moment of the middle, then the story begins calmly. Header line `teaser: <number of that scene>`.
- A new picture about every 8-10 seconds: 45-58 scenes, two short lines each. Ordinary, loving family first (tickets, tea, window seat), the wrong thing after one minute, then one strange thing after the other.
- The ghost is not evil. It wants something simple (a child, a way home). The children help, the ending is warm and sad, and the last line leaves one thing unexplained.
- The same people look the same in every picture: header lines `look_boy: indian boy age 11 in red shirt`, and in the pictures write [boy]. Only ONE described person in a picture (with two, the drawing model mixes them: a girl got her father's moustache); others only as 'people behind him',
  each description under 9 words, always with one fixed colour of clothes.
- The pictures there are still drawings with a slow zoom, exactly like ours: the story, the voices and the familiar faces make the difference, not the technique.
- blackfen keeps its own form (first-person tapes) and always has `teaser:` (19 Dec: viewers left the school-play tape after 29 s; the first tape with a strong start kept them 1:57).
- Small things that carry the story (a cup, a ticket, footprints) need their own picture that begins with "close up of ...", otherwise the model draws only the train or the house.
- `python3 horror/check_stories.py` finds pictures with two described people.

- Never make a scheduled film unlisted to show it to Pradip (horror/now.txt "show"). The four films unlisted on 17 Dec got 0 impressions after going public on 19 Dec, while the films before them got 100-450 in the same hours. Send a copy from horror/copy.txt instead.

- 22 Dec, Blackfen: the 3 films with a counting title (4 of us / 22 kids, 23 on tape / 10 rules, 11 tonight) got 460-2,100 impressions; the 3 without a number got 0-3. Every Blackfen title states a count and the one extra.

## Daily settings and SEO check (Pradip asked for it on 22 Dec 2026; goal: monetized by 31 Jan 2027)
Every morning, only for blackfen, after `horror/check.txt` has run:
1. Read the "health" annotations of the check run (upload, HD, age limit, blocked countries, made for kids, language, thumbnail, tags, description, chapters, category, comments, private links; channel country,
   keywords, banner, about). Tags and descriptions are repaired by the check itself; anything else: find the cause and repair it in horror/.
2. A film public for 24-48 hours with (nearly) no views: give it a better title of the counting kind and a stronger thumbnail (story file, horror/thumbs/<story>.jpg, `seo` of that film to 0). Change one film a day at most,
   each film once, never one that is getting views, and never a title Pradip wrote. Note the date and the old numbers here, so the effect can be compared after two days.
3. In the report add one line: "Settings aur SEO: sab theek" or what was wrong and what was repaired, and one line with subscribers / 1,000 and the distance to the milestones:
   31 Dec 10 subscribers and 300 views on one film, 10 Jan 50 and 1,000, 20 Jan 250 and 5,000, 31 Jan 1,000 subscribers and 4,000 watch hours. Watch hours and impressions are only in YouTube Studio: say so, do not guess.

## Trend looked up on YouTube and the web, 22 Dec 2026 (blackfen: use this first)
- INSTITUTE 19 (AI made, 32 thousand subscribers, about 22 films in the last six weeks, 8-10 minutes). Views: Boy Who Never Stops Growing 781k; They Tested Every Gas On One Man. He Is Still Standing 465k; Our Doctor Has Six Hands 377k;
  Stay Behind The Yellow Line 285k; Our Nanny Has A Long Neck 229k; They Dug The Whole Metro With One Man. He Is Still Digging 167k; Spine With A Spring 165k. Weak ones (24-52k): "The ... Incident", "If ..." warnings, workers in general.
  So: ONE person with a familiar job (doctor, nanny, lifeguard, crossing guard) with ONE impossible thing, and "is still ...". The picture shows the whole strange figure in a plain official room. Copy the manner, never their plots, names or pictures.
- The "2011 Jupiter Incident" (began on TikTok 21 Nov 2026; explainers and copies 1-8 million) is already four weeks old, uses real streamers' voices and its creatures' name comes from a self-harm phrase: do NOT make one.
- Next blackfen stories, in this order (files sort by name: 09a, 09b, 09c come before 10):
  09a Our Lifeguard Went Under in 1988. She Is Still on Duty (written)
  09b Our Crossing Guard Was 6 Feet Tall in 1958. Now She Is 9 (written 23 Dec)
  09c This Boy Has Been 9 Years Old for 41 Years (written 23 Dec)
  then: 10-13 (written earlier), 14 The Ward Has 8 Beds. Our Night Nurse Checks 9 (written 24 Dec), 15 I Babysat 2 Kids. The Rules Were Written for 3 (written 24 Dec)
  later idea: They Built the Bridge With One Man. He Is Still Holding It (needs a count title; "someone still holding it back" is used by 09b and 09c, find another twist)
- 23 Dec morning run: choose the thumbnail for blackfen-09a (sheet blackfen-09a_sheet.jpg on branch horror-thumbs-blackfen) if horror/thumbs/blackfen-09a.jpg is missing, and write 09b and 09c with thumbnails before the film run at 22:11 IST.

## 3 films a day, 1 public a day (Pradip, 22 Dec 2026) and the new pictures
- The bot makes up to 3 films in 20 hours until 8 are waiting (WAITING, DAILY in channels.py); each is private with its own date and one goes public a day. So write 3 blackfen stories with thumbnails every morning
  until 10 unused files are there, then 1-2 a day. If three GOOD ones are not possible, write fewer: a weak film is worse than none. Without a hand-written story nothing is made as long as one film is waiting.
- Blackfen pictures now come from a photo-like model (pics.py PHOTO_MODEL). Write pictures like photographs: ONE clear subject, whole figure or face, plain place (hallway, pool, street, clinic), daylight or flash, not "dark" or "murky".
  The strange thing must be plainly visible. Women and men in ordinary work clothes, never swimsuits. The snowman film (25 Dec, old model) looked like a Christmas card: cosy pictures kill the fear.
- When a film public for a day does clearly better than the rest, put stories of its kind first (file names sort: 09b, 09c ... come before 10).

## SEO changes (compare after two days)
- 23 Dec 2026: blackfen-06 was public 25 hours with 1 view (0 the day before). Title "He Stayed Awake 40 Days. On Day 31, His Shadow Fell Asleep" -> "3 Shadows Sleep in the Clinic Basement. Tonight There Are 4" (seo 0); new thumbnail asked in thumbs/ask.txt.

- 26 Dec 2026: blackfen-09 (snowman) public 25 hours with 1 view (0 the day before). Title "Every Snowman in Town Turned to Face One House" -> "140 Snowmen Faced One Old Man's House. He Built Number 141" (seo 0); thumbnail kept (changed 24 Dec). Same morning 09g written (store, 4th register) and its thumbnail chosen (sheet #6, man in green parka with staring eyes, uncanny.py, face moved right).

- 27 Dec 2026: blackfen-09d (neighbor) public 26 hours with 0 views (0 the day before). Title "If Your Neighbor Waves at You at 3 AM... CLOSE THE CURTAIN" -> "I Live Alone. Every Night at 3 AM, She Waves at 2 of Us" (seo 0); thumbnail kept (already one huge wrong face). Same morning 09h written (brother speaks as grandpa at nine under the 1961 ice). Note: the whole channel got 0 new views from 26 to 27 Dec (248 both days); retitles of 06, 07 and 09 brought no views so far.

- 28 Dec 2026: 2 new views in 24 hours (250 by film). 09b (crossing guard) public 25 hours with 0 views, left alone: its title already counts, its thumbnail was changed on 24 Dec, and the retitles of 06, 07, 09, 09d brought nothing. Same morning 09i written (smoke alarm in the wall; landlord's lie "I'm awake"; the mother searching every bed) and its thumbnail chosen (sheet #6, pale staring woman, uncanny.py eyes .55 / mouth 1.0, face moved right). All 8 pictures were plain pretty faces without smoke: next time ask for an older, soot-covered face.

- 29 Dec 2026: 3 new channel views in 24 hours (251). 09a (lifeguard) went public on time. 09c (boy, 9 for 41 years) public 25 hours with 0 views, left alone (its title counts already; retitles brought nothing). 09j written (Christmas tree back from the curb with a 41st ornament; mother's wish tag; neighbor's son in a glass ball since 1996) and its thumbnail chosen (sheet #1, the only one with tree lights; uncanny.py eyes .55, face moved right). Again the model drew plain faces without frost or branches.

- 30 Dec 2026: 1 new channel view in 24 hours (252 by film). 09e (school photo) went public on time. 09a (lifeguard) public 25 hours with 0 views, left alone (retitles of 06, 07, 09, 09d brought nothing). 09k written (a used fitness watch still recording a 2009 race; the mother's 'don't stop' on the phone; the old finish line under your bed; you run the course awake) and its thumbnail chosen (sheet #1, the most staring face; again no fog in any picture; uncanny.py eyes .55, face moved right).

- 31 Dec 2026: 2 new views in 24 hours (254 by film, channel 252, 1 subscriber). 09f (dog) went public on time. 09e (school photo) public 25 hours with 1 view, left alone (retitles brought nothing). 09l written (grandma's piano plays an 89th key through a wire into the marsh; each answer costs the house one sound; the voice it lent at birth is taken back) and its thumbnail chosen (sheet #6, the greyest staring face; again no reeds or wet hair in any picture; uncanny.py eyes .55 / mouth 1.0, face moved right).

- 1 Jan 2027: 2 new views in 24 hours (256 by film, channel 255, 1 subscriber). 09g (store) went public on time. 09f (dog) public 25 hours with 0 views, left alone (retitles brought nothing). 09m written (sleepwalking mother counts to 100 at 3 AM; a second voice says 101; she never called her sister in from hide and seek in 1979; the 101 was June warning them; the mother, awake, calls her in; now June is it).  Its thumbnail chosen (sheet #6, the widest staring eyes; again a plain young face, no wall or nightgown; uncanny.py eyes .55 / mouth 1.0, face moved right).

- 2 Jan 2027: 1 new channel view in 24 hours (257 by film and channel, 1 subscriber). 09h (brother) went public on time. 09g (store) public 25 hours with 0 views, left alone (retitles brought nothing). 09n written (the welcome card adds a 4th siren signal, porch light on; the town has fed one lit newcomer house at 14 Birch Court to a counting civil defense warden since a 1962 shelter count came out one too many; the girl lights every porch and the neighbor who typed the card gives her own name). Fresh turn: the whole town in on it; no marsh creature, no dead relative. Thumbnail chosen: sheet #1, the only one with glowing green eyes (the model drew a green space helmet, not a civil defense one, in all 8), uncanny.py eyes .55 / mouth .35, face moved right.

- 24 Dec 2026: blackfen-07 public 25 hours with 0 views. Title "The 1971 Team Photo Shows 3 Bowlers. Tonight the Score Screen Shows 4" (too long, cut off in search) -> "The 1971 Team Had 3 Bowlers. Tonight Lane 7 Has 4" (seo 0); new thumbnail pictures asked (old one: a pretty girl's face, weak). Thumbnail chosen the same morning (sheet #2, old man in green bowling shirt, uncanny.py), look 3, retry pushed.

## Look at the pictures of every new film (rule from 23 Dec 2026)
- horror/data/preview/blackfen.jpg holds the pictures of the newest film; older ones: `git log -- horror/data/preview/blackfen.jpg`, `git show <commit>:horror/data/preview/blackfen.jpg`. Every morning open the sheet of EVERY film
  that is still waiting. Undressed or half dressed people, or a child in swimwear: hide the film at once (now.txt `hide`, "#hidden" in the data), correct the picture lines, make it again.
- No swimming, bathing or sleeping people in picture lines; always name the clothes (coat, uniform, jacket and trousers). The narrator (P) is drawn in too, so do not use P in scenes that show the strange one.

## What the click numbers say (Studio, 23 Dec 2026)
- 22 Kids: 2,100 impressions, 1.7% clicks, 47% still there at 0:30, 23% watched on average; YouTube stopped showing it. Training Tape (thumbnail: one huge grinning face): 1,200 impressions, 2.7% and rising to 6%, still growing.
- So every thumbnail = one huge face, eyes to the camera, a grin or stare that is wrong. `horror/uncanny.py` enlarges the eyes and pulls the mouth wider: use it on the chosen picture (look at the result). No pretty girls, no far away scenes.
- 24 Dec morning run: blackfen-09 (public 25 Dec) still has a weak doll-like thumbnail. New pictures for 09 and 09b are asked for: choose, save as horror/thumbs/<story>.jpg, and for a film already on YouTube set its `look` to 3
  in horror/data/blackfen.json, then push retry.txt with blackfen; the bot draws and sends the new thumbnail.
- Openings: 53% leave in the first 30 seconds. The first line must be the impossible thing itself, the second line makes it worse, no weather, no job description before 0:30.
- 24 Dec 2026 morning: new thumbnails chosen for 09 (snowman: hooded thing with green glowing eyes and jagged grin, sheet #7, cropped) and 09b (crossing guard: sheet #3, cropped, uncanny.py eyes .5 / mouth wide 1.0); `look` 3 set, retry pushed.

## NEW STYLE for blackfen from 29 Dec 2026 (Pradip said yes on 24 Dec 2026). This goes before all older style rules.
Looked up on YouTube on 24 Dec: Final Sight (60k subscribers, every long film of the last weeks 81k to 1.1M views, 11-15 minutes, one every 1-3 days), INSTITUTE 19 (33k subscribers, 8-10 minutes, one every 2-3 days).
Straight copies of a Final Sight film got 1 to 930 views: take the manner, never a title, premise or picture of theirs.
- The story is told to the viewer: "you", present tense, in a place everybody knows (home, bedroom window, school, pet, neighbor, parents, bus, shop). No depots, canneries or old town records.
- Title: "If [person or thing you trust] [does one wrong thing]... [COMMAND IN CAPITALS]", up to 62 letters. Thumbnail: 1-2 words of command (CLOSE IT, HIDE NOW) and ONE huge wrong face.
- 52-58 scenes (12-14 minutes). First line = the wrong thing itself. A rule early, the rule works, then it breaks, then the reason. The last line gives the title a new meaning.
- Every film needs its own idea, own place and own turn (YouTube refuses money to channels that look made from one template). No child is hurt.
- Files 09d, 09e, 09f, 09g, 09h (29 Dec to 2 Jan) are in this style; 09d (neighbor), 09e (school photo) and 09f (dog / father from later, written 25 Dec) are written; write one a day with thumbnail.
  Ideas not used yet: the shop that closes with you inside every Tuesday. Doubles and impostors (15, 09e) and "someone takes the place / keeps watch" (09b, 09c, 09d, 14) are used up: find other turns. The older files 10-15 wait until the comparison on 3 Jan (views, clicks, 30-second retention against the films of 24-28 Dec).
- One film a day is made (DAILY = 1). No Shorts: Pradip said no again on 24 Dec 2026.

- 25 Dec 2026 morning: no new view on any blackfen film in 24 hours (240 in all, the same as 24 Dec); snowman film public, 4 films waiting (26-29 Dec). Thumbnail for 09e chosen (sheet #6, uncanny.py eyes .55 / mouth 1.0, face moved right); 09f written, thumbnail chosen (sheet #7, old man with pale staring eyes, uncanny.py eyes .5, face moved right).
  Night Bus (08, public 25 hours, 1 view) left alone: its title already counts and its thumbnail was changed on 23 Dec.

## Book Saar Hindi is on again (Pradip, 28 Dec 2026: two videos a day)
The workflow "Daily book video" (.github/workflows/video.yml) was switched on again on 28 Dec at Pradip's word: long book summaries, no Shorts. **Since 2 Jan 2027 at his word: 10 a day** (two batches of 5; bot/batch.py picks the times, topics and books and checks that each book exists). The older line "Book Saar is off, do not switch it on" no longer holds; leave it on.
Every morning also look at its last two runs (GitHub API, workflow video.yml): if one failed, read the ::error:: annotation and say in the report which book video is missing and why. One line in the report: which books went up yesterday.

## Book Saar: premium look (Pradip, 28 Dec 2026: "video ko premium banao", "thumbnail click bait hona")
bot/premium.py makes the film and the thumbnail (VIDEO_STYLE: premium in video.yml; "arc" = old look). Length and voice stay as they were.
Every morning: download preview.jpg and thumb_A.png of the newest two releases and look at them (people dressed, Indian faces, no broken hands or
bodies, the hook true and spelled right) before the film goes public; if something is wrong, say it in the report and repair the cause.
Uploads use the "booksaar" permission in horror/data/connect.json (connected again by Pradip on 29 Dec 2026; the old one in the secrets is dead).
"::error::NOT ON YOUTUBE" in a "Daily book video" run means it stopped working: run "YouTube catch-up" once after repairing, it uploads what is missing.
Book Saar numbers, 30 Dec 2026 13:40 IST (Studio, channel UCsgki05HJmyw7txmzV6bqog; switch at youtube.com/channel_switcher and back to Blackfen after):
28 days: 683 views on films, 485 on Shorts, 14,300 impressions, 1.5% click rate, 3:39 watched. New look: The Art of Spending Money 331 impressions,
2.1%, 8 views, 7:08 watched in its first day; Four Thousand Weeks 61 impressions, 2 views. Full comparison of old and new look promised for 12 January.
- 31 Dec 2026 (evening): Pradip said ok to more money books on Book Saar: the 5 PM film is a money book until 10 January (bot/pick.py). Compare 5 PM (money) with 7 AM (other topics) in the 12 January report. Blackfen: films are scheduled up to 4 January, his decision on 3 January is still open.
- 2 Jan 2027: Pradip: "1 ko band kr do" = Blackfen Tapes is stopped. No new stories, films, thumbnails or daily report. Channel, films and permissions stay. Films already scheduled (2 to 5 January, 20:00 New York) go public by themselves. Do not start it again without his word. To restart: ACTIVE in horror/channels.py, the schedules in horror.yml / horror-check.yml, and the daily task.
- 2 Jan 2027: Book Saar got a new banner, watermark, 18 keywords, trailer (The Art of Spending Money) and a playlist per topic (bot/youtube.py TOPICS, bot/channel_setup.py); thumbnail words are checked (bot/pick.py hook()).
