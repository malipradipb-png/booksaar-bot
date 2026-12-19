import re
"""Checks every hand-written story and says how many each channel still has waiting. Needs no extra packages."""
import glob, json, os, re, sys
HERE = os.path.dirname(os.path.abspath(__file__))
MOODS = "quiet uneasy dread shock silence".split()
SOUNDS = "none wind rain static whisper crickets heartbeat knock footsteps creak bell hum train horn thunder".split()
WHO = "man woman old_man old_woman child male female boy girl small father mother".split()
bad = 0
for ch in ("haveli", "gaon", "highway", "train", "blackfen"):
    data = os.path.join(HERE, "data", ch + ".json")
    used = {x.get("file") for x in json.load(open(data, encoding="utf-8"))} if os.path.exists(data) else set()
    files = sorted(glob.glob(os.path.join(HERE, "stories", ch + "-*.txt")))
    for f in files:
        err, head, parts = [], {}, []
        for n, ln in enumerate(open(f, encoding="utf-8"), 1):
            ln = ln.strip()
            if not ln:
                continue
            if ln.startswith("## "):
                if re.fullmatch(r"[\d:. ]+", ln[3:].strip()): err.append(f"line {n}: part name is only a time; YouTube reads it as a chapter mark")
                parts.append([])
            elif ln.count("|") == 2:
                a, b, pic = [x.strip() for x in ln.split("|")]
                a, lines = a.split(), b.split(" / ")
                if not parts: err.append(f"line {n}: scene before the first part"); continue
                parts[-1].append(a[0])
                if a[0] not in MOODS or len(a) < 2 or a[1] not in SOUNDS: err.append(f"line {n}: bad mood or sound: {a}")
                if len(lines) > 2: err.append(f"line {n}: more than two lines")
                if a[0] == "shock" and (len(lines) != 1 or len(b.split()) > 9): err.append(f"line {n}: a shock needs one short line")
                if any(len(x) > 170 for x in lines): err.append(f"line {n}: line too long")
                if not pic or len(pic.split()) > 22: err.append(f"line {n}: picture text missing or too long")
                err += [f"line {n}: unknown speaker {w}" for w in re.findall(r"\{(\w+)~?\}", b) if w not in WHO]
                if ch != "blackfen" and len(re.findall(r"[A-Za-z]", re.sub(r"\{\w+~?\}|GPS", "", b))) > 2: err.append(f"line {n}: Roman letters")
            elif ":" in ln:
                k, v = ln.split(":", 1); head[k] = v.strip()
            else:
                err.append(f"line {n}: not understood")
        err += [f"missing {k}" for k in ("title", "thumb", "look", "thumb_pic", "core", "hook") if not head.get(k)]
        text = open(f, encoding="utf-8").read()
        err += [f"[{w}] has no line look_{w}:" for w in set(re.findall(r"\[(\w+)\]", text)) if "look_" + w not in head]
        err += [f"two described people in one picture get mixed up: {ln.split('|')[2].strip()[:50]}" for ln in text.splitlines() if ln.count("|") == 2 and len(re.findall(r"\[\w+\]", ln.split("|")[2])) > 1]
        if "teaser" in head:
            said = [x for ln in text.splitlines() if ln.count("|") == 2 for x in ln.split("|")[1].split(" / ")]
            talk = sum("'{" in x for x in said) / len(said)
            if talk < .6 and not os.path.basename(f).startswith("blackfen"): err.append(f"only {talk:.0%} of the lines are spoken by the characters, at least 60% needed")
            if not 1 <= int(head["teaser"]) <= sum(map(len, parts)): err.append("teaser: no such scene")
        if len(head.get("title", "")) > 62: err.append("title too long")
        if len(parts) != 4: err.append(f"{len(parts)} parts instead of 4")
        least, most = (22, 36) if int(re.search(r"-(\d+)", os.path.basename(f)).group(1)) <= 5 and "teaser" not in head else (40, 60)
        if not least <= sum(map(len, parts)) <= most: err.append(f"{sum(map(len, parts))} scenes instead of {least}-{most}")
        if err:
            bad += 1; print("PROBLEM", os.path.basename(f), *err, sep="\n   ")
    print(f"{ch}: {sum(os.path.basename(f) not in used for f in files)} stories waiting, {len(files)} in all")
sys.exit(bool(bad))
