"""Story AI with patience: several free models in a row.
Only used when no hand-written story is waiting in horror/stories."""
import json, os, re, time
import requests

GQ = "https://api.groq.com/openai/v1/chat/completions"
ROUTES = [(GQ, "qwen/qwen3.8-27b"), (GQ, "openai/gpt-oss-120b"), (GQ, "openai/gpt-oss-20b")]
dead = set()


def read(text):
    text = re.sub(r"<think>.*?</think>", "", text or "", flags=re.S)
    m = re.search(r"\{.*\}", text, re.S)
    return json.loads(m.group(0)) if m else None


def chat(system, user, max_tokens=3800, temperature=0.8):
    why = []
    for url, model in ROUTES:
        key = os.environ.get("GROQ_KEY")
        if not key or model in dead:
            continue
        waited = 0
        for attempt in range(9):
            body = {"model": model, "temperature": temperature, "max_tokens": max_tokens, "response_format": {"type": "json_object"},
                    "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}]}
            if "gpt-oss" in model:
                body["reasoning_effort"] = "low"
            if "qwen" in model:
                body["reasoning_effort"] = "none"
            if attempt % 3 == 2:
                body.pop("response_format"); body.pop("reasoning_effort", None)
            try:
                r = requests.post(url, json=body, headers={"Authorization": "Bearer " + key}, timeout=240)
            except requests.RequestException as e:
                why.append(f"{model}: {e}"); time.sleep(10); continue
            if r.status_code == 429:
                w = float(r.headers.get("retry-after") or 30)
                why.append(f"{model}: busy, wait {w:.0f}s")
                if w > 150 or waited > 600:
                    dead.add(model); break
                time.sleep(w + 2); waited += w
                continue
            if r.status_code in (401, 403, 404, 410):
                why.append(f"{model}: {r.status_code} {r.text[:150]}"); dead.add(model); break
            if not r.ok:
                why.append(f"{model}: {r.status_code} {r.text[:200]}"); time.sleep(4); continue
            try:
                d = read(r.json()["choices"][0]["message"]["content"])
                if isinstance(d, dict):
                    print("  story AI:", model, flush=True)
                    return d
            except ValueError:
                pass
            why.append(f"{model}: unreadable answer")
        print("\n".join(why[-4:]), flush=True)
    raise RuntimeError("no story AI answered:\n" + "\n".join(why[-12:]))
