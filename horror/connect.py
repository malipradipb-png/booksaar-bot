"""Connect a channel once: turns the one-time Google code into a lasting permission and stores it locked (AES) in horror/data/connect.json.
The lock key comes from the YT_CLIENT_SECRET secret, so the file is useless to anyone who only sees the repository."""
import base64, hashlib, json, os, sys, urllib.parse
import requests

HERE = os.path.dirname(os.path.abspath(__file__))
FILE = os.path.join(HERE, "data", "connect.json")
BACK = "https://developers.google.com/oauthplayground"


def box():
    from cryptography.fernet import Fernet
    k = hashlib.scrypt(os.environ["YT_CLIENT_SECRET"].strip().encode(), salt=b"horror-channels", n=2 ** 14, r=8, p=1, dklen=32)
    return Fernet(base64.urlsafe_b64encode(k))


def load(key):
    if not os.path.exists(FILE):
        return ""
    v = json.load(open(FILE)).get(key)
    return box().decrypt(v.encode()).decode() if v else ""


def main():
    sys.path.insert(0, HERE)
    from channels import CHANNELS
    code = os.environ.get("CODE", "").strip()
    if "code=" in code:
        code = urllib.parse.parse_qs(urllib.parse.urlparse(code).query)["code"][0]
    code = urllib.parse.unquote(code)
    r = requests.post("https://oauth2.googleapis.com/token", timeout=30, data=dict(
        code=code, client_id=os.environ["YT_CLIENT_ID"].strip(), client_secret=os.environ["YT_CLIENT_SECRET"].strip(),
        redirect_uri=BACK, grant_type="authorization_code"))
    if not r.ok:
        sys.exit(f"::error::Google did not accept the code ({r.json().get('error')}). Codes work once and only for a few minutes: make a new one.")
    d = r.json()
    print("::add-mask::" + d["access_token"])
    if not d.get("refresh_token"):
        sys.exit("::error::Google gave no lasting permission. Use the link again (it must contain prompt=consent).")
    print("::add-mask::" + d["refresh_token"])
    c = requests.get("https://www.googleapis.com/youtube/v3/channels", params={"part": "snippet", "mine": "true"}, timeout=30,
                     headers={"Authorization": "Bearer " + d["access_token"]})
    c.raise_for_status()
    sn = (c.json().get("items") or [{}])[0].get("snippet", {})
    handle = sn.get("customUrl", "").lstrip("@").lower()
    key = next((k for k, v in CHANNELS.items() if v["handle"].lower() == handle), None)
    if not key and sn.get("title", "").lower().startswith("book saar"):
        key = "booksaar"   # 28 Dec 2026: Google had cancelled the permission kept in the secrets
    if not key and handle == "midwestfrontporch":
        key = "midwest"    # 30 Dec 2026: the new US channel
    if not key:
        sys.exit(f"::error::This permission is for {sn.get('title')!r}, which is not one of our channels. Pick the right channel on Google's page.")
    data = json.load(open(FILE)) if os.path.exists(FILE) else {}
    data[key] = box().encrypt(d["refresh_token"].encode()).decode()
    json.dump(data, open(FILE, "w"), indent=1, sort_keys=True)
    if os.environ.get("GITHUB_OUTPUT"):
        open(os.environ["GITHUB_OUTPUT"], "a").write(f"key={key}\n")
    left = [CHANNELS[k]["name"] for k in CHANNELS if k not in data]
    print(f"::notice::CONNECTED: {CHANNELS[key]['name'] if key in CHANNELS else sn.get('title')}. Still to connect: {', '.join(left) or 'none, all five are ready'}")


if __name__ == "__main__":
    main()
