"""Plan one batch of Book Saar films: free posting slots, one topic per slot, one real and new book per slot.
Pradip, 2 Jan 2027: 10 films a day (two batches of 5). Prints the GitHub Actions matrix.
`python bot/batch.py done FILE...` adds the finished books to data/done.json."""
import datetime, glob, json, os, re, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import requests
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
HOOKS = os.path.join(ROOT, "data", "hooks.json")   # titles and thumbnail words already used
DONE = os.path.join(ROOT, "data", "done.json")
IST = datetime.timezone(datetime.timedelta(hours=5, minutes=30))
SIZE = 5
LEAD = 5      # hours: a batch needs about 4 hours, so a film is never late for its slot
HABIT = "habits, discipline, focus, productivity, learning"
MIND = "overthinking, worry, calm, mindset, power of the mind, emotions, relationships and reading people"
MONEY = "money for ordinary people: saving, spending, debt, salary, simple investing, money mindset. Never a company or startup book"
SLOTS = [("06:00", HABIT), ("07:30", MIND), ("09:00", MONEY), ("11:00", HABIT), ("13:00", MIND),
         ("15:00", HABIT), ("17:00", MONEY), ("18:30", MIND), ("20:00", MONEY), ("21:30", MIND)]


def free_slots(now, taken, n):
    busy = [t.astimezone(IST) for t in taken]
    out = []
    for add in range(15):
        day = now + datetime.timedelta(days=add)
        for s, topic in SLOTS:
            h, m = map(int, s.split(":"))
            t = day.replace(hour=h, minute=m, second=0, microsecond=0)
            if t < now + datetime.timedelta(hours=LEAD) or any(abs((b - t).total_seconds()) < 2400 for b in busy):
                continue
            out.append((t, topic))
            if len(out) == n:
                return out
    return out


def key(s):
    s = re.sub(r"^(the|a|an)\s+", "", str(s or "").lower().split(":")[0].split("(")[0].strip())
    return re.sub(r"[^a-z0-9]", "", s)


def real(book, author):
    """Does this book exist? With 300 books a month the AI could start inventing them."""
    try:
        r = requests.get("https://openlibrary.org/search.json", timeout=40, headers={"User-Agent": "booksaar-bot"},
                         params={"title": book.split(":")[0], "author": author.split(",")[0].split("&")[0].split(" and ")[0], "limit": 3, "fields": "title,author_name"})
        r.raise_for_status()
        return bool(r.json().get("docs"))
    except Exception as e:
        print("book check not reachable:", type(e).__name__, file=sys.stderr)
        return True


def books(slots, done):
    from llm import chat
    made, chosen = {key(b) for b in done}, []
    bad, problems = [], [h["title"] for h in json.load(open(HOOKS, encoding="utf-8"))[-30:]]
    for t, topic in slots:
        got = None
        for _ in range(4):
            o = chat("You choose books for a Hindi YouTube channel that explains books. Reply with JSON only.",
                     f"""Already made or refused (never repeat): {json.dumps([b for b in done] + chosen + bad, ensure_ascii=False)}
Topic: {topic}.
Name 6 REAL, published, well-known non-fiction books on this topic that Indian viewers search for, best first. Only books you are sure exist, and whose ideas you know well.
No cooking, history, biography, religion, medical treatment or get-rich-quick trading books.
For each book also give "problem": the viewer's everyday problem this book answers, one short simple Hindi line. It must be clearly different from all of these: {json.dumps(problems, ensure_ascii=False)}
Return {{"books": [{{"book": "exact English title", "author": "author name", "problem": "..."}}]}}""", as_json=True, max_tokens=2500, temperature=0.7)
            for b in o.get("books") or []:
                name, author = str(b.get("book") or "").strip(), str(b.get("author") or "").strip()
                if not name or not author or not key(name) or key(name) in made:
                    continue
                if real(name, author):
                    got = name, str(b.get("problem") or "")
                    problems.append(got[1])
                    made.add(key(name)); chosen.append(name)
                    break
                print("not found in the library, skipped:", name, file=sys.stderr)
                bad.append(name)
            if got:
                break
        if got:
            yield t, got


def main():
    import youtube
    now = datetime.datetime.now(IST)
    taken = []
    if youtube.enabled():
        youtube.use_connected()
        taken = youtube.scheduled_times()
    forced = [b.strip() for b in os.environ.get("FORCE_BOOK", "").split("|") if b.strip()]
    size = SIZE
    if not forced:   # a film needs about 14 good text requests; never start films that would fail or get weak Hindi
        import llm
        size = min(SIZE, max(0, llm.left() - 6) // 15)
        print("films in this batch:", size)
        if not size:
            print("::warning::the free text service is used up, no films in this batch")
            with open(os.environ.get("GITHUB_OUTPUT", os.devnull), "a") as f:
                f.write("films=[]\n")
            return
    slots = free_slots(now, taken, len(forced) or size)
    picked = list(zip([t for t, _ in slots], [(b, "") for b in forced])) if forced else list(books(slots, json.load(open(DONE, encoding="utf-8"))))
    if not picked:
        raise SystemExit("no book found")
    m = [{"n": i, "book": b[0], "problem": b[1], "at": t.isoformat()} for i, (t, b) in enumerate(picked)]
    for x in m:
        print(x["at"], x["book"])
    with open(os.environ.get("GITHUB_OUTPUT", os.devnull), "a", encoding="utf-8") as f:
        f.write("films=" + json.dumps(m) + "\n")


def remember(files):
    hooks = json.load(open(HOOKS, encoding="utf-8"))
    done = json.load(open(DONE, encoding="utf-8"))
    for p in files:
        b, title, thumb = (open(p, encoding="utf-8").read().strip().split("\n") + ["", ""])[:3]
        if title:
            hooks.append({"title": title.split("|")[0].strip(), "thumb": thumb})
        if b and b not in done:
            done.append(b)
    json.dump(done, open(DONE, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    json.dump(hooks[-60:], open(HOOKS, "w", encoding="utf-8"), ensure_ascii=False, indent=1)


if __name__ == "__main__":
    remember(sorted(glob.glob(sys.argv[2], recursive=True))) if sys.argv[1:2] == ["done"] else main()
