"""Writes one new story: idea -> four parts of scenes. No narrator: the viewer reads short on-screen lines."""
import glob, json, os, re
from writer import chat

MOODS = ["quiet", "uneasy", "dread", "shock", "silence"]
SOUNDS = "none wind rain static whisper crickets heartbeat knock footsteps creak bell hum train horn thunder".split()
PARTS = 4
PER_PART = int(os.environ.get("SCENES_PER_PART", "12"))

RULES = """You are an award-winning horror short-film writer. A narrator speaks the story; the same short lines are shown on screen.
- Everything is invented: no real people, real towns, real crimes, real accidents or real tragedies.
- Fear comes from mystery and one strong, simple idea. No gore, no torture, no sexual content, no suicide or self-harm, no child being hurt,
  no caste, religion or community as the evil, no instructions for anything dangerous.
- Tell it the way a good storyteller tells a true incident to a friend: who did what, what was said, what was found. Plain verbs, names, objects, numbers, times.
- Something NEW happens in every scene: an action, a spoken sentence, a discovery. Pure mood is forbidden: at most two lines in the whole film may be about
  light flickering, fog, shadows, cold wind, silence or a heartbeat. No abstract words (void, destiny, truth, emptiness), no rhetorical questions, no comparisons with 'like'.
- Cause and effect must be clear: the viewer always knows who, where and what just happened, and the ending explains the strange details seen earlier."""

GOOD = dict(hi="""Copy the level of this example (not its content). Natural, correct, spoken Hindi:
"सुरेश ने टिफ़िन खोला। रोटियाँ चार थीं, पर माँ हमेशा तीन ही रखती थी।"
"उसने माँ को फ़ोन किया। माँ बोली, 'बेटा, मैंने तो आज टिफ़िन भेजा ही नहीं।'"
"बगल की सीट पर बैठे बूढ़े ने बिना देखे कहा, 'चौथी मेरी है।'" """, en="""Copy the level of this example (not its content):
"Dad counted four plates on the table. There were three of us."
"The fourth plate had already been eaten from."
"Mom said, without turning around, 'She was hungry.'" """)


def lang(c):
    if c["lang"] == "hi":
        return ("Language: simple spoken Hindi in Devanagari script with correct spelling and grammar (gender agreement!). "
                "Common English words may be written in Devanagari. No Roman letters in the lines.")
    return "Language: natural American English."


def tidy(t):
    """Only characters that every channel font can draw."""
    t = re.sub(r"[\u2010-\u2012\u00ad]", "-", str(t)).replace("\u00a0", " ").replace("\u202f", " ").replace("\u200b", "")
    t = t.translate(str.maketrans({"\u2018": "'", "\u2019": "'", "\u201c": '"', "\u201d": '"', "\u2014": ",", "\u2013": "-", "\u2026": "..."}))
    return re.sub(r"\s+", " ", re.sub(r"[*_#`{}\[\]]", "", t)).replace(" ,", ",").strip()


def has_roman(t):
    return len(re.findall(r"[A-Za-z]", t)) > 2


def idea(c, past):
    old = "\n".join(f"- {x['title']}: {x.get('core', '')}" for x in past[-40:]) or "(none yet)"
    p = chat(RULES, f"""Channel: {c['name']}. World: {c['world']}
How this channel tells stories: {c['shape']}
{lang(c)}

Stories already used (do not reuse their idea, place, object or twist):
{old}

First think of three very different ideas, then keep only the most original and scariest one. Return JSON:
{{"core": "the idea and the twist in 2 English sentences",
"lead": "the main person: name, age, job, what they want",
"place": "where it happens",
"narrator": "male or female: the gender of the person who tells the story (first person: the main person)",
"look": "8-12 English words describing how the main person looks in pictures, e.g. 'thin man, 40, grey shawl, seen from behind'",
"parts": [{{"name": "2-4 word part name in the story language", "beats": "3-4 English sentences: what happens in this part"}}] exactly {PARTS} parts: calm with one wrong detail / the wrongness grows / trapped, the worst moment / the reveal and last image,
"title": "YouTube title in the story language, under 60 characters, curiosity without lying, no emoji",
"title_en": "the same title in Roman script (for Hindi: Hinglish), under 45 characters",
"thumb": "2-3 very short punchy words in the story language for the thumbnail",
"thumb_pic": "one English sentence: the single scariest picture of the story, one clear subject, close or centred",
"hook": "2 sentences in the story language for the description, no spoiler"}}""", max_tokens=3000, temperature=1.0)
    for k in ("core", "lead", "look", "parts", "title", "thumb", "thumb_pic", "hook"):
        if not p.get(k):
            raise ValueError("idea misses " + k)
    if len(p["parts"]) < PARTS:
        raise ValueError("too few parts")
    p["parts"] = p["parts"][:PARTS]
    return p


HALF = PER_PART // 2


def outline(c, p):
    """The whole plot first, as concrete events, so the story holds together."""
    d = chat(RULES, f"""Story idea: {p['core']}
Main person: {p['lead']}. Place: {p.get('place', '')}
How this channel tells stories: {c['shape']}
Parts: {json.dumps([x['beats'] for x in p['parts']], ensure_ascii=False)}

Plan the complete film in English as {PARTS * 2} blocks (two per part) with exactly {HALF} events each. Every event is one short sentence with a concrete action, a spoken line
or a discovery ("He counts the passengers: eleven. The ticket list says ten."). Plant at least three small strange details early that the ending explains.
Around the middle the person tries something sensible to get out of it, and it fails for a clear reason. The last three events are the reveal and a final image that makes the viewer look back.
Return JSON {{"blocks": [["event", ...], ...]}}""", max_tokens=3800, temperature=0.9)
    bl = [[str(e) for e in b if str(e).strip()] for b in d["blocks"] if isinstance(b, list)]
    if len(bl) < PARTS * 2 or min(len(b) for b in bl[:PARTS * 2]) < HALF - 1:
        raise ValueError("outline too short")
    return bl[:PARTS * 2]


def part(c, p, i, half, so_far):
    b = p["parts"][i]
    tail = "\n".join(so_far[-24:]) or "(this is the beginning)"
    n = i * 2 + half
    first = "The very first line must grab the viewer at once with something strange and specific. No greeting." if n == 0 else "Continue directly from the last line."
    last = "This is the ending: the reveal must be fully understandable. The very last line is the most chilling one, short and simple." if n == PARTS * 2 - 1 else ""
    d = chat(RULES, f"""Channel: {c['name']}. {c['shape']}
{lang(c)}
{GOOD[c['lang']]}

Story idea: {p['core']}
Main person: {p['lead']}. Place: {p.get('place', '')}
Whole plot: {json.dumps(p['blocks'], ensure_ascii=False)}

Lines already shown on screen:
{tail}

Now write block {n + 1} of {PARTS * 2}, exactly these events, one scene per event: {json.dumps(p['blocks'][n], ensure_ascii=False)}
{first} {last}
Return JSON {{"scenes": [...]}} with exactly {HALF} scenes. Each scene:
{{"lines": ["line 1", "line 2"],   two lines, 6-15 words each, complete sentences that a viewer understands at first reading; in a shock scene only ONE line of 2-7 words
"pic": "English, max 18 words: the one thing the camera SEES: a clear object, place or person, with setting. Start with the subject. No names, no text, no close-ups of hands, no abstract things",
"person": true or false,   true only when the main person is in the picture
"mood": one of {MOODS},   at most 1 shock scene here, only for a real scare
"who": ["", ""],   for each line: who speaks the words inside its quotation marks: man, woman, old_man, old_woman, child, or "" when the narrator speaks or there is no quote; add ~ for a whisper, e.g. "old_man~"
"sound": one of {c['sounds']} or "none"   only a sound that the scene really has}}""",
             max_tokens=3800, temperature=0.75)
    out = []
    for s in d.get("scenes", []):
        ln = [tidy(x) for x in (s.get("lines") or []) if tidy(x)][:2]
        if not ln or not s.get("pic"):
            continue
        if c["lang"] == "hi" and any(has_roman(x) for x in ln):
            continue
        if ln[0] in so_far:
            continue
        if s.get("mood") == "shock" and sum(len(x.split()) for x in ln) > 9:
            s["mood"] = "dread"
        w = s.get("who") if isinstance(s.get("who"), list) else []
        w = [[str(x)] if re.fullmatch(r"(man|woman|old_man|old_woman|child)~?", str(x)) else [] for x in (w + ["", ""])[:len(ln)]]
        out.append(dict(who=w, lines=ln, pic=str(s["pic"])[:220], person=bool(s.get("person")),
                        mood=s.get("mood") if s.get("mood") in MOODS else "uneasy",
                        sound=s.get("sound") if s.get("sound") in c["sounds"] else "none", part=i))
    if len(out) < HALF * 0.7:
        raise ValueError(f"part {i + 1}: only {len(out)} usable scenes")
    return out[:HALF]


def retry(f, *a, n=4):
    for k in range(n):
        try:
            return f(*a)
        except (ValueError, KeyError, TypeError) as e:
            print("story retry:", e)
            err = e
    raise RuntimeError(f"story failed: {err}")


def polish(c, p, scenes):
    """A second reader fixes language mistakes and contradictions, line by line. Keeps the structure."""
    flat = [x for s in scenes for x in s["lines"]]
    try:
        d = chat(RULES, f"""You are the strict script editor of this film. {lang(c)}
Idea: {p['core']}
Below are the on-screen lines in order. Fix spelling, grammar, unnatural phrasing, contradictions (names, times, places) and dull repeated lines.
Keep the meaning, the order and the length. Return JSON {{"fix": {{"<line number>": "corrected line"}}}} with ONLY the lines that need a change.

""" + "\n".join(f"{i}. {x}" for i, x in enumerate(flat)), max_tokens=3800, temperature=0.3)
        n = 0
        for k, v in (d.get("fix") or {}).items():
            i = int(k)
            v = tidy(v)
            if 0 <= i < len(flat) and v and len(v) < 130 and not (c["lang"] == "hi" and has_roman(v)):
                flat[i] = v; n += 1
        it = iter(flat)
        for s in scenes:
            s["lines"] = [next(it) for _ in s["lines"]]
        print("editor fixed", n, "lines")
    except Exception as e:
        print("editor step skipped:", e)


def ready(c, key, past):
    """A hand-written story from horror/stories/<channel>-NN.txt that was not shown yet, or None."""
    used = {x.get("file") for x in past}
    for path in sorted(glob.glob(os.path.join(os.path.dirname(os.path.abspath(__file__)), "stories", key + "-*.txt"))):
        if os.path.basename(path) in used:
            continue
        p = dict(parts=[], scenes=[], file=os.path.basename(path), title_en="")
        for ln in open(path, encoding="utf-8"):
            ln = ln.strip()
            if not ln:
                continue
            if ln.startswith("## "):
                p["parts"].append(dict(name=tidy(ln[3:])))
            elif ln.count("|") == 2:
                a, b, pic = [x.strip() for x in ln.split("|")]
                a = a.split()
                assert a[0] in MOODS and (a[1] in SOUNDS), ln
                cast = [re.findall(r"\{(\w+~?)\}", x) for x in b.split(" / ")]  # {old_man~} = who speaks the quote, ~ = whispered
                p["scenes"].append(dict(who=cast, lines=[tidy(re.sub(r"\{\w+~?\}", "", x)) for x in b.split(" / ")], pic=pic, person="P" in a[2:], mood=a[0], sound=a[1], part=len(p["parts"]) - 1))
            else:
                k, v = ln.split(":", 1)
                p[k] = v.strip()
        for s in p["scenes"]:  # [boy] in a picture = the words of the header line "look_boy:", so a person looks the same in every scene
            n = s["pic"]
            s["pic"] = re.sub(r"\[(\w+)\]", lambda m: p.get("look_" + m.group(1), m.group(1)), n)
            s["long"] = s["pic"] != n
        if str(p.get("teaser", "")).isdigit():  # the most frightening moment, shown first for a few seconds
            t = int(p["teaser"])  # two scenes, so the viewer understands what is happening, not one short line
            p["scenes"][:0] = [{**x, "part": 0, "tz": True} for x in p["scenes"][t - 1:t + 1]]
        return p
    return None


def write(c, past, key=None):
    p = ready(c, key, past) if key else None
    if p:
        print("STORY (written by hand)", p["file"], p["title"])
        return p
    p = retry(idea, c, past)
    print("STORY", p["title"], "|", p["core"])
    p["blocks"] = retry(outline, c, p)
    for k in ("title", "title_en", "thumb", "hook"):
        p[k] = tidy(p.get(k, ""))
    for x in p["parts"]:
        x["name"] = tidy(x["name"])
    scenes, said = [], []
    for i in range(PARTS):
        for half in (0, 1):
            s = retry(part, c, p, i, half, said)
            scenes += s
            said += [x for q in s for x in q["lines"]]
    polish(c, p, scenes)
    p["scenes"] = scenes
    return p
