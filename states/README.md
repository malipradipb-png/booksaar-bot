# Midwest Front Porch (US channel, asked for by Pradip on 30 Dec 2026)
Channel UCsN8ZrVU1r5TyToGuB0d3JA, @MidwestFrontPorch, made 30 Dec 2026 on his Gmail. Uploads start 1 January 2027 (his words: "Videos 2 din bad 1 Jan se upload honge").
Idea: one Midwest state per film (Wisconsin, Minnesota, Iowa, Missouri, Illinois, Michigan, Ohio, Indiana): foods, sayings, closed companies, Christmas.
Plan told to him: first 8 films = foods, one per state; about 4 films a week; after 12 films look at the numbers and decide.
Rules: every fact checked against a real source before it is spoken; real regional food = real photo with a free licence from Wikimedia Commons
(credit in the description), never an AI picture of it; own words, own titles order, nothing copied from other channels; look at preview.jpg before a film goes public.
Upload permission: key "midwest" in horror/data/connect.json, given by him through "Horror connect channel".

## How a film is made
1. `states/films/NAME.py`: script (text, picture, key words per scene), facts checked, SOURCES. Photos: `states/films/queries.txt` -> "Midwest photo search" -> branch midwest-find (use `cat:` and `wiki:` lines; plain search is often too busy).
2. Write NAME into `states/make.txt` and push -> "Midwest film" -> release `midwest-NAME`. Look at preview.jpg and stills.jpg. If something is wrong, fix it and change make.txt again.
3. `states/upload.txt` = `NAME 2027-01-01T16:00:00Z` and push -> "Midwest upload" (needs Pradip's permission, key "midwest"; thumbnails and films over 15 minutes need the phone number verified, only he can do that).
Film 1 = wisconsin_foods, public 1 January 2027 16:00 UTC (9:30 PM India).
