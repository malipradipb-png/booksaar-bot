"""Pick today's book from market signals and plan the whole video package."""
import datetime, json, re, requests
from llm import chat

UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126 Safari/537.36",
      "Accept-Language": "en-IN,en;q=0.9"}

AMAZON = ["https://www.amazon.in/gp/bestsellers/books/1318158031",   # self-help
          "https://www.amazon.in/gp/bestsellers/books/1318068031",   # business & economics
          "https://www.amazon.in/gp/bestsellers/books/1318073031"]   # health, family, personal dev
CHANNELS = ["@AudiobooksArc", "@BookSummaryClub", "@BookPointHindi"]


def amazon_titles():
    out = []
    for u in AMAZON:
        try:
            h = requests.get(u, headers=UA, timeout=25).text
            for alt in re.findall(r'<img alt="([^"]{4,140})" src="https://images-[^"]+"', h):
                alt = re.sub(r"\s+", " ", alt).strip()
                if alt not in out:
                    out.append(alt)
        except Exception as e:
            print("amazon fail", u, e)
    return out[:60]


def channel_hits():
    """Recent titles + views from competing Hindi book-summary channels."""
    rows = []
    for ch in CHANNELS:
        try:
            h = requests.get(f"https://www.youtube.com/{ch}/videos", headers=UA, timeout=25).text
            for m in re.finditer(r'"lockupViewModel".{0,4000}?"content":"([^"]{8,200})".{0,600}?"content":"([\d.,]+[KkMmLl]?) ?(?:views)?"', h):
                rows.append(f"{m.group(1)} — {m.group(2)} views")
        except Exception as e:
            print("yt fail", ch, e)
    return rows[:60]


SYSTEM = """You are the content head of the Hindi YouTube channel "Book Saar Hindi" (बुक सार हिंदी), which posts long
(12-15 minute) Hindi book summaries in the style of the channel Audio Books Arc: one screen with the book on the left,
big Hindi captions on the right, a clear Indian male Hindi voice. Your job is to pick ONE book that will get the most
views today and plan its package. Reply with JSON only."""


def plan(done, forced=None):
    amz = amazon_titles()
    hits = channel_hits()
    user = f"""Books already made on this channel (never repeat these or close variants):
{json.dumps(done, ensure_ascii=False)}

Amazon India bestsellers right now (self-help / business / personal development):
{json.dumps(amz, ensure_ascii=False)}

Recent videos on competing Hindi book-summary channels with their views (high views = hot topic):
{json.dumps(hits, ensure_ascii=False)}

{"The owner has asked for this book: " + forced if forced else "Choose the single best book for today: a real, well-known non-fiction book (self-help, psychology, money, habits, communication, mindset) that Indian viewers are searching for now. Prefer topics that are getting high views on competing channels, but pick a book that is not already on our list. What works for small Hindi channels now (checked 28 Dec 2026): the power of the mind and subconscious, discipline, focus, overthinking and worry, calm and peace, habits, reading people, money mindset. Avoid cooking, history, biographies, startups and long business books."}

Return JSON with exactly these keys:
{{
 "book": "English book title", "author": "author name", "book_hi": "book title in Hindi script",
 "angle": "the emotional promise of the video in one Hindi line",
 "title": "YouTube title, under 95 characters: a Hindi hook of 5-8 everyday words first that speaks to the viewer's own problem and opens a question (like 'ज़्यादा सोचते हो? दिमाग यहीं धोखा देता है'). Never use the worn-out '3 कदम' pattern, then '| <Book> Book Summary in Hindi | <Author>'",
 "tags": ["15 to 20 search tags, mixed Hindi and English"],
 "hashtags": ["#BookSummary", "3 more"],
 "cover_tag": "2-4 word Hindi tagline printed on top of the book",
 "cover_sub": "4-7 word Hindi subtitle printed on the book",
 "theme": {{"bg1": "dark hex for the screen background, matching the mood of this book", "bg2": "lighter hex for the glow behind the captions",
   "cover1": "light hex for the book cover", "cover2": "slightly darker hex for the cover gradient", "ink": "dark hex for text on the cover",
   "hi": "bright hex used to highlight the spoken word (green like #3CE36A unless the background is green, then yellow)",
   "dust": "r,g,b of the floating light particles", "thumb_bg": "a CSS linear-gradient for the thumbnail background"}},
 "thumb_a": ["line 1 (2-3 Hindi words)", "line 2: ONE punchy word or number to put in a yellow box", "line 3 (2-3 Hindi words)"],
 "thumb_b": ["line 1 (2-3 Hindi words)", "line 2: 1-2 words in a red brush stroke", "line 3 (2-3 Hindi words)"],
 "thumb_hook": ["main thumbnail headline, line 1: 1-2 big Hindi words (shown white)", "line 2: 1-2 Hindi words ending with ! (shown yellow), together a strong emotional promise like 'तनाव से' / 'मुक्त जीवन!'"],
 "thumb_lines": ["the CLICK hook in 3 parts, big on the thumbnail. Part 1 (white): 1-2 Hindi words", "part 2 (huge, yellow): 1-2 Hindi words with ! or ?, the shock or the secret", "part 3 (white on red): 1-3 Hindi words that open a question only the video answers. Examples: 'आपका दिमाग / झूठा है! / ऐसे पकड़ो', 'मेहनत / बेकार है? / असली वजह', '90% लोग / यहीं हारते हैं! / आप नहीं'. It must sting, surprise or warn, use everyday words, and be TRUE: the video has to answer it. No promises of money, cures or fixed results"],
 "thumb_who": "the person on the thumbnail, 3-6 English words: Indian man or woman, age, one detail, e.g. 'Indian woman, 30, long hair'",
 "thumb_feel": "the feeling on that face, exactly one of: shock, fear, anger, sad, secret",
 "thumb_points": ["3 very short Hindi benefit points of 2-3 words each, like 'कम सोचो', 'कम तनाव लो', 'ज़्यादा खुश रहो'"],
 "thumb_tag_en": "2-4 word catchy English tagline for the corner, like 'Less Stress More Life'",
 "person_query": "English Pexels search for a real person photo with a strong emotion that fits the hook, e.g. 'shocked indian man'",
 "why": "one Hindi line: why this book will do well today"
}}"""
    # 31 Dec 2026, Pradip agreed: the money film did best (25 views, others 0-4), so the 5 PM film is a money book until 10 January.
    # The 7 AM film stays open to all topics, so that the two can be compared in the 12 January report.
    now = datetime.datetime.now(datetime.timezone.utc)
    if not forced and now.date() <= datetime.date(2027, 1, 10) and (now.hour >= 17 or now.hour < 4):
        user += ("\n\nTODAY'S TOPIC IS FIXED: money for ordinary people (saving, spending, debt, salary, simple investing, money mindset, getting out of money stress). "
                 "Pick a real, well-known book on personal money, not a company or startup book. The hook must speak to a salaried Indian's own money problem. Never promise riches or fixed returns.")
        print("topic: money")
    # The AI sometimes repeats a book from the list anyway (The Slight Edge was made twice), so check it in code.
    def key(s):
        return re.sub(r"[^a-z0-9]", "", re.sub(r"^(the|a|an)\s+", "", str(s or "").lower().split(":")[0].split("(")[0].strip()))
    made = {key(re.sub(r"[\u200b\u2010\u2011]", "", b)) for b in done}
    p = None
    for _ in range(4):
        p = fix(chat(SYSTEM, user, as_json=True, max_tokens=2500, temperature=0.9))
        if forced or key(p.get("book")) not in made:
            return hook(p)
        print("picked a book already made, asking again:", p.get("book"))
        user += f"\n\nIMPORTANT: \"{p.get('book')}\" is ALREADY on the channel. Pick a different book."
    return p


# 2 Jan 2027: a thumbnail said "salary doubled!" (the book never says so), others used empty stock lines. Such words never pass again.
BAD_HOOK = re.compile("दोगुन|दुगुन|डबल|करोड़|लाख|अमीर बन|गारंटी|पक्का|तैयार|जानिए|समाधान|वाली किताब|ज़िंदगी बदल|जिंदगी बदल")


def hook(p):
    """The three thumbnail lines, asked for on their own and checked."""
    def good(l):
        return (len(l) == 3 and all(re.search("[ऀ-ॿ]", x) for x in l) and len(l[0]) <= 16 and len(l[1]) <= 15 and len(l[2]) <= 18
                and l[1][-1] in "?!" and not BAD_HOOK.search(" ".join(l)))
    for _ in range(3):
        try:
            o = chat("You write thumbnail text for a Hindi YouTube channel about books. Reply with JSON only.", f"""Book: {p['book']} by {p['author']}. Video title: {p['title']}. Promise: {p.get('angle')}
Write the 3 short lines on the thumbnail. Read together they must make sense to an ordinary person at once and name HIS problem or a surprising TRUE point of this book.
Line 1 (white): 1-3 words, max 14 letters. Line 2 (huge, yellow): 1-2 words, max 13 letters, ends with ? or !. Line 3 (on red): 2-3 words, max 16 letters, makes him want the answer.
Good: ["सैलरी आई", "कहाँ गई?", "असली वजह"], ["आपका दिमाग", "झूठा है!", "ऐसे पकड़ो"], ["फ़ोन छोड़ा", "तो क्या हुआ?", "30 दिन बाद"].
Bad: promises of money or results ("सैलरी दोगुना!"), empty lines ("क्या आप तैयार?", "जानिए कैसे", "समाधान?"), bookish words.
Everyday Hindi in Devanagari. Return {{"options": [[line1, line2, line3], five options, best first]}}""", as_json=True, max_tokens=700, temperature=0.8)
            for l in o.get("options") or []:
                l = [str(x).strip() for x in l] if isinstance(l, list) else []
                if good(l):
                    p["thumb_lines"] = l
                    print("thumbnail:", l)
                    return p
        except Exception as e:
            print("hook failed", str(e)[:120])
    if BAD_HOOK.search(" ".join(p["thumb_lines"])):   # last way out: the Hindi question from the title
        w = re.sub("[^ऀ-ॿ ?!]", " ", re.split("[?|]", p["title"])[0]).split()
        p["thumb_lines"] = [" ".join(w[:2]), " ".join(w[2:5]) + "?", "असली वजह"] if len(w) >= 4 else ["यही गलती", "आप भी?", "असली वजह"]
    return p


DEFAULT_THEME = {"bg1": "#121A24", "bg2": "#2B4A63", "cover1": "#F7F2E8", "cover2": "#E9DFCC", "ink": "#1E2B38",
                 "hi": "#3CE36A", "dust": "255,214,140", "thumb_bg": ""}


def _hex(v, d):
    v = str(v or "").strip()
    if re.fullmatch(r"#?[0-9a-fA-F]{6}", v):
        return "#" + v.lstrip("#")
    return d


def fix(p):
    """Make the AI's plan safe to use whatever shape it came back in."""
    t = p.get("theme") if isinstance(p.get("theme"), dict) else {}
    th = {}
    for k in ("bg1", "bg2", "cover1", "cover2", "ink", "hi"):
        th[k] = _hex(t.get(k), DEFAULT_THEME[k])
    dust = t.get("dust", DEFAULT_THEME["dust"])
    nums = re.findall(r"\d+", ",".join(map(str, dust)) if isinstance(dust, (list, tuple)) else str(dust))
    th["dust"] = ",".join(str(min(255, int(x))) for x in nums[:3]) if len(nums) >= 3 else DEFAULT_THEME["dust"]
    tb = str(t.get("thumb_bg") or "")
    th["thumb_bg"] = tb if tb.startswith(("linear-gradient", "radial-gradient", "#")) and "<" not in tb and ";" not in tb else ""
    p["theme"] = th
    hook = [str(x).strip() for x in p.get("thumb_hook") or [] if str(x).strip()] if isinstance(p.get("thumb_hook"), list) else []
    p["thumb_hook"] = hook[:2] if len(hook) >= 2 else ["ज़िंदगी बदलने", "वाली किताब!"]
    ln = [str(x).strip()[:22] for x in p.get("thumb_lines") or [] if str(x).strip()] if isinstance(p.get("thumb_lines"), list) else []
    p["thumb_lines"] = ln[:3] if len(ln) >= 3 else p["thumb_hook"] + ["जानिए कैसे"]
    pts = [str(x).strip() for x in p.get("thumb_points") or [] if str(x).strip()] if isinstance(p.get("thumb_points"), list) else []
    p["thumb_points"] = pts[:3] if len(pts) >= 3 else ["आसान हिंदी में", "हर बात का सार", "आज से लागू करो"]
    tag = str(p.get("thumb_tag_en") or "").strip()
    p["thumb_tag_en"] = tag[:30] if tag and "<" not in tag else "Read Less, Learn More"
    for k, dflt in (("thumb_a", ["रोज़ सुनें", "1 किताब", "बदल देगी"]), ("thumb_b", ["ये किताब", "ज़िंदगी", "बदल देगी"])):
        v = p.get(k)
        v = [str(x) for x in v] if isinstance(v, list) else [str(v or "")]
        p[k] = v[:3] if len(v) >= 3 else (v + ["", "", ""])[:3] if v and v[0] else dflt
    for k in ("tags", "hashtags"):
        v = p.get(k)
        p[k] = [str(x) for x in v] if isinstance(v, list) else [x.strip() for x in str(v or "").split(",") if x.strip()]
    for k in ("book", "author", "title"):
        if not p.get(k):
            raise RuntimeError("AI plan missing " + k)
    p.setdefault("book_hi", p["book"]); p.setdefault("angle", ""); p.setdefault("cover_tag", ""); p.setdefault("cover_sub", "")
    return p


def yt_suggest(q):
    try:
        r = requests.get("https://suggestqueries.google.com/complete/search",
                         params={"client": "firefox", "ds": "yt", "hl": "hi", "q": q}, headers=UA, timeout=15)
        return [s for s in r.json()[1] if isinstance(s, str)]
    except Exception as e:
        print("suggest fail", q, e)
        return []


def seo(p):
    """Use what people actually type in YouTube search to sharpen the title and tags."""
    seen = []
    for q in (f"{p['book']} summary in hindi", f"{p['book']} hindi", f"{p['book']} audiobook", p["book"], p.get("book_hi", ""),
              f"{p['author']} books hindi"):
        for s in yt_suggest(q) if q else []:
            if s not in seen:
                seen.append(s)
    if not seen:
        return p
    out = chat("You are a YouTube SEO expert for the Hindi book-summary channel 'Book Saar Hindi'. Reply with JSON only.",
               f"""Book: {p['book']} by {p['author']}. Current title: {p['title']}
Current tags: {json.dumps(p['tags'], ensure_ascii=False)}
Real YouTube search suggestions people type right now:
{json.dumps(seen[:40], ensure_ascii=False)}

Improve the title and tags using the most relevant real search phrases. Keep a strong Hindi hook of 5-8 everyday words at the start of the title (max 45 characters): it names the viewer's own problem or a
surprising truth and makes them curious, never just praise of the book. The English book name comes right after it. Keep it under 95
characters and keep the book name and 'Book Summary in Hindi' in it. Do not use clickbait that the video does not deliver.
Return JSON: {{"title": "...", "tags": ["15-25 tags, most searched first, include Hindi-script and English spellings"],
"hashtags": ["#BookSummary", "#BookSummaryInHindi", "1 tag with the book name"],
"desc_first_line": "first description line, under 140 characters: '<Book> Book Summary in Hindi | <Hindi title> का सार | <Author>' style, the exact words people search",
"lessons": ["5 to 7 key lessons from the book, each one short Hindi sentence"],
"author_line": "one Hindi sentence about who the author is",
"en_title": "English YouTube title under 95 characters with the book name and 'Book Summary in Hindi'",
"en_desc": "2-3 sentence English description of what the viewer learns"}}""",
               as_json=True, max_tokens=2000, temperature=0.4)
    t = str(out.get("title") or "").strip()
    if 20 <= len(t) <= 100:
        p["title"] = t
    if isinstance(out.get("tags"), list) and out["tags"]:
        p["tags"] = [str(x) for x in out["tags"]][:25]
    if isinstance(out.get("hashtags"), list) and out["hashtags"]:
        p["hashtags"] = [str(x) for x in out["hashtags"]][:5]
    for k in ("desc_first_line", "author_line", "en_title", "en_desc"):
        v = str(out.get(k) or "").strip().replace("<", "").replace(">", "")
        if v:
            p[k] = v
    if isinstance(out.get("lessons"), list):
        p["lessons"] = [str(x).strip() for x in out["lessons"] if str(x).strip()][:7]
    p["search_terms"] = seen[:15]
    return p
