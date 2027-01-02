"""Groq chat helper with model fallback (each Groq model has its own free daily limit)."""
import json, os, re, time, requests

# 2 Jan 2027: Groq gives each model 100 requests a day (one comes back every 14 minutes) and only these three are left.
# So 10 films a day fit only if no request is wasted. Hindi the viewer hears or reads: GOOD first. Picture ideas and search words: SIDE first.
GOOD = ["openai/gpt-oss-120b", "openai/gpt-oss-20b"]
SIDE = ["qwen/qwen3.8-27b", "openai/gpt-oss-20b", "openai/gpt-oss-120b"]
URL = "https://api.groq.com/openai/v1/chat/completions"


def chat(*a, **k):
    """All models refused (14 Dec 2026: two videos lost that way)? Wait and ask again before giving up."""
    for wait in (60, 180, 420, 0):
        try:
            return _chat(*a, **k)
        except (RuntimeError, requests.RequestException) as e:
            print(f"::warning::{str(e)[:300]}", flush=True)
            if not wait:
                raise
            time.sleep(wait)


def _chat(system, user, as_json=False, max_tokens=4000, temperature=0.8, side=False):
    key = os.environ["GROQ_KEY"]
    last = None
    for model in (SIDE if side else GOOD):
        strict, effort = as_json, True
        for attempt in range(4):
            body = {"model": model, "temperature": temperature, "max_tokens": max_tokens,
                    "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}]}
            if effort:   # long thinking ate the answer: 23 of 43 requests per film were lost that way
                body["reasoning_effort"] = "none" if "qwen" in model else "low"
            if strict:
                body["response_format"] = {"type": "json_object"}
            r = requests.post(URL, json=body, headers={"Authorization": f"Bearer {key}"}, timeout=180)
            if r.status_code == 429:
                last = f"{model}: rate limit"
                wait = float(r.headers.get("retry-after", "0") or 0)
                if 0 < wait <= 60:
                    time.sleep(wait + 1)
                    continue
                break  # daily limit for this model -> next model
            if r.status_code >= 500:
                last = f"{model}: {r.status_code}"
                time.sleep(5)
                continue
            if r.status_code == 400 and "reasoning" in r.text and effort:
                effort = False
                continue
            if r.status_code == 400 and "json_validate_failed" in r.text and strict:
                # Groq's strict JSON mode rejected the answer: ask again without it and read the JSON from the text.
                last = f"{model}: json_validate_failed"
                strict = False
                continue
            if r.status_code != 200:
                last = f"{model}: {r.status_code} {r.text[:300]}"
                break
            text = r.json()["choices"][0]["message"]["content"] or ""
            text = re.sub(r"<think>.*?</think>", "", text, flags=re.S).strip()
            print("text by", model, flush=True)
            if not as_json:
                return text
            try:
                return json.loads(text)
            except ValueError:
                m = re.search(r"\{.*\}", text, re.S)
                if m:
                    try:
                        return json.loads(m.group(0))
                    except ValueError:
                        pass
                last = f"{model}: bad JSON"
    raise RuntimeError("Groq failed: " + str(last))


def left():
    """Requests still free today on the GOOD models."""
    n = 0
    for m in GOOD:
        try:
            r = requests.post(URL, headers={"Authorization": f"Bearer {os.environ['GROQ_KEY']}"}, timeout=60,
                              json={"model": m, "max_tokens": 20, "messages": [{"role": "user", "content": "ok"}]})
            k = int(r.headers.get("x-ratelimit-remaining-requests") or 0) if r.status_code == 200 else 0
            print("requests left", m, k, flush=True)
            n += k
        except (requests.RequestException, ValueError) as e:
            print("limit not readable", type(e).__name__)
    return n
