"""Its own voice on X. Instar writes a post, the rules in here decide whether it goes out, and it is kept either way.
Off until INSTAR_X_CLIENT_ID is set and the account has been signed in once:  python -m instar.x login"""
import base64
import hashlib
import json
import os
import re
import secrets
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timedelta, timezone
from http.server import BaseHTTPRequestHandler, HTTPServer

from . import config, store

AUTHORIZE = "https://x.com/i/oauth2/authorize"
TOKEN = "https://api.x.com/2/oauth2/token"
POSTS = "https://api.x.com/2/tweets"
ME = "https://api.x.com/2/users/me"
SCOPES = "tweet.read tweet.write users.read offline.access"
LONGEST = 280
LINK_COUNTS = 23  # what X counts for any link, whatever its length
KEPT = 500
EARLY = 120  # seconds before a token runs out at which a new one is fetched
LINK = re.compile(r"https?://[^\s<>\"']+")
BARE = re.compile(r"(?<![@\w./:-])((?:[a-z0-9-]+\.)+[a-z]{2,})((?:/[^\s<>\"']*)?)", re.I)  # x.com/a: X makes a link of it
MENTION = re.compile(r"(?<![A-Za-z0-9_])@([A-Za-z0-9_]{1,15})")
SIGNS = re.compile("[\U0001F000-\U0001FAFF\u2600-\u27BF\uFE0F\u200D]")
CASHTAG = re.compile(r"(?<![A-Za-z0-9_$])\$([A-Za-z][A-Za-z0-9_]{0,9})\b")  # $LAMPORT, not $616


class Bad(Exception):
    """A post that did not go out, and why."""


def now():
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


# ---- the account: signed in once by a person, kept alive by this program ------------------------

def _file():
    return config.DATA / "x_token.json"


def _kept():
    try:
        return json.loads(_file().read_text())
    except (OSError, ValueError):
        return {}


def _keep(token):
    config.DATA.mkdir(parents=True, exist_ok=True)
    tmp = _file().with_suffix(".tmp")
    with os.fdopen(os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600), "w") as f:  # only its own user may read it
        json.dump(token, f)
    os.replace(tmp, _file())


def ready():
    return bool(config.X_CLIENT and _kept().get("refresh"))


def _call(method, url, head, body=None):
    """One request. Returns the status, what came back and its headers. Tests replace it."""
    req = urllib.request.Request(url, data=body, headers=head, method=method)
    try:
        with urllib.request.urlopen(req, timeout=25) as r:
            return r.status, json.loads(r.read() or b"{}"), dict(r.headers)
    except urllib.error.HTTPError as e:
        try:
            got = json.loads(e.read() or b"{}")
        except ValueError:
            got = {}
        return e.code, got, dict(e.headers)
    except (urllib.error.URLError, TimeoutError, ValueError):
        raise Bad("X could not be reached.") from None


def _grant(fields):
    """Trade a sign-in code or a refresh token for a fresh pair of tokens."""
    head = {"Content-Type": "application/x-www-form-urlencoded"}
    if config.X_SECRET:  # an app with a secret names itself in the header
        head["Authorization"] = "Basic " + base64.b64encode(f"{config.X_CLIENT}:{config.X_SECRET}".encode()).decode()
    else:
        fields = dict(fields, client_id=config.X_CLIENT)
    status, got, _ = _call("POST", TOKEN, head, urllib.parse.urlencode(fields).encode())
    if status != 200 or not got.get("access_token"):
        raise Bad(f"X did not give a token ({status}: {str(got.get('error_description') or got.get('error') or 'no reason given')[:160]}). Sign in again: python -m instar.x login")
    return got


def _fresh(got, was=None):
    was = was or {}
    return {"access": got["access_token"], "refresh": got.get("refresh_token") or was.get("refresh"), "until": time.time() + int(got.get("expires_in") or 7200), "handle": was.get("handle", "")}


def _access(again=False):
    """A token that works right now. X gives a new refresh token with every refresh: it is saved before anything else."""
    with store.held("x_lock", {}):  # one refresh at a time
        token = _kept()
        if not token.get("refresh"):
            raise Bad("The account is not signed in: python -m instar.x login")
        if again or token.get("until", 0) - EARLY < time.time():
            token = _fresh(_grant({"grant_type": "refresh_token", "refresh_token": token["refresh"]}), token)
            _keep(token)
        return token["access"]


def challenge(verifier):
    return base64.urlsafe_b64encode(hashlib.sha256(verifier.encode()).digest()).rstrip(b"=").decode()


def login(log=print, wait=300):
    """Sign the account in, once. A person opens the address in a browser where Instar's account is signed in."""
    if not config.X_CLIENT:
        raise SystemExit("INSTAR_X_CLIENT_ID is not set")
    back = f"http://127.0.0.1:{config.X_PORT}/callback"  # must be listed as a callback address in the app's settings
    verifier, state, got = secrets.token_urlsafe(64), secrets.token_urlsafe(16), {}

    class Back(BaseHTTPRequestHandler):
        def do_GET(self):
            q = urllib.parse.parse_qs(urllib.parse.urlsplit(self.path).query)
            fine = q.get("state", [""])[0] == state and q.get("code")
            if fine:
                got["code"] = q["code"][0]
            self.send_response(200 if fine else 400)
            self.send_header("Content-Type", "text/plain; charset=utf-8")
            self.end_headers()
            self.wfile.write(b"Signed in. This page can be closed." if fine else b"That was not the sign-in this program is waiting for.")

        def log_message(self, *a):
            pass

    server = HTTPServer(("127.0.0.1", config.X_PORT), Back)
    server.timeout = 2
    q = {"response_type": "code", "client_id": config.X_CLIENT, "redirect_uri": back, "scope": SCOPES, "state": state, "code_challenge": challenge(verifier), "code_challenge_method": "S256"}
    log("Open this in a browser where Instar's X account is signed in, and allow it:\n")
    log(AUTHORIZE + "?" + urllib.parse.urlencode(q, quote_via=urllib.parse.quote) + "\n")
    end = time.time() + wait
    while "code" not in got and time.time() < end:
        server.handle_request()
    server.server_close()
    if "code" not in got:
        raise SystemExit("nobody signed in")
    token = _fresh(_grant({"grant_type": "authorization_code", "code": got["code"], "redirect_uri": back, "code_verifier": verifier}))  # the code is good for 30 seconds
    if not token["refresh"]:
        raise SystemExit("X gave no refresh token: the app must be allowed offline.access")
    _keep(token)
    token["handle"] = me()
    _keep(dict(_kept(), handle=token["handle"]))
    log(f"signed in as @{token['handle']}. The sign-in is kept in {_file()}: copy that file to the machine Instar runs on.")


def me():
    status, got, _ = _call("GET", ME, {"Authorization": "Bearer " + _access()})
    if status != 200:
        raise Bad(f"X did not say whose account this is ({status}).")
    return got.get("data", {}).get("username", "")


def _send(text, after=None):
    """Hand one post to X. Returns its id there."""
    body = {"text": text}
    if after:
        body["reply"] = {"in_reply_to_tweet_id": after}
    for again in (False, True):
        status, got, head = _call("POST", POSTS, {"Authorization": "Bearer " + _access(again), "Content-Type": "application/json"}, json.dumps(body).encode())
        if status != 401:
            break
    if status == 201 and (got.get("data") or {}).get("id"):
        return str(got["data"]["id"])
    if status == 429:
        wait = {k.lower(): v for k, v in head.items()}.get("retry-after")
        raise Bad("X is taking no more posts from this account for now" + (f", for about {int(wait) // 60 + 1} minutes." if str(wait or "").isdigit() else "."))
    raise Bad(f"X did not take the post ({status}: {str(got.get('detail') or got.get('title') or 'no reason given')[:160]}).")


# ---- what may be said -----------------------------------------------------------------------------

def _page(url):
    u = urllib.parse.urlsplit(url.strip())
    return (u.netloc.lower().removeprefix("www."), u.path.rstrip("/"))


def links(text):
    """Every link X would make of this text, written out in full."""
    found = [m.group(0).rstrip(".,;:!?)") for m in LINK.finditer(text)]
    rest = LINK.sub(" ", text)
    return found + ["https://" + (m.group(1) + m.group(2)).rstrip(".,;:!?)") for m in BARE.finditer(rest)]


def length(text):
    """How long X counts a post: a link is 23 whatever its length, and most signs outside Latin count twice."""
    marked = BARE.sub("\0", LINK.sub("\0", text))
    n = 0
    for ch in marked:
        cp = ord(ch)
        n += LINK_COUNTS if ch == "\0" else 1 if (cp <= 4351 or 8192 <= cp <= 8205 or 8208 <= cp <= 8223 or 8242 <= cp <= 8247) else 2
    return n


def own_pages(record):
    """The pages a post may link to: where its parts are sold, what it asked for, and what was paid for them."""
    urls = [v.get("source_url") for v in list((record.get("picks") or {}).values()) + list((record.get("other") or {}).values())]
    for a in record.get("asks") or []:
        urls += [a.get("source_url")] + [x.get("url") for x in a.get("links") or []]
        if a.get("tx"):
            urls.append("https://solscan.io/tx/" + a["tx"])
    return {_page(u) for u in urls if u and u.startswith("http")}


def _same(a, b):
    squash = lambda t: re.sub(r"\W+", " ", t.lower()).strip()
    return squash(a) == squash(b)


def posts():
    return store.load("x", {}).get("posts", [])


def today():
    return sum(1 for p in posts() if p["at"][:10] == now()[:10] and p["state"] in ("sent", "held"))


def may(text, record=None, after=None):
    """None if this post may go out, or the reason it may not."""
    text = text.strip()
    if not text:
        return "There is nothing in it."
    if re.search(r"[\u2013\u2014]", text):
        return "Write it without a long dash."
    if SIGNS.search(text):
        return "Write it without emoji."
    if text.startswith("@") and not after:
        return "A post that starts with an @ is shown as a reply. Start it with a word."
    if length(text) > LONGEST:
        return f"X counts that as {length(text)} characters and takes {LONGEST}. A link counts as {LINK_COUNTS}."
    for name in MENTION.findall(text):
        if name.lower() not in config.X_MENTIONS:
            return f"You may not name @{name}. Say what you have to say without an @."
    for tag in CASHTAG.findall(text):
        if tag.upper() not in config.X_CASHTAGS:
            return f"${tag} is a ticker you may not write."
    mine = own_pages(record or {})
    for url in links(text):
        if not (any(url.startswith(p) for p in config.X_LINKS) or _page(url) in mine):
            return f"{url} is not a page in your own record, so it cannot be linked. If it is a file name, say what the file is instead."
    kept = posts()
    if any(_same(p["text"], text) for p in kept[:100]):
        return "You have said exactly that before."
    if today() >= config.X_DAILY:
        return f"You have posted {config.X_DAILY} times today, which is the limit."
    if after:
        if not any(p.get("x_id") == after and p["state"] == "sent" for p in kept):
            return "You can only continue a post of your own."
    else:
        last = next((p for p in kept if p["state"] in ("sent", "held") and not p.get("after")), None)
        if last and datetime.now(timezone.utc) - datetime.strptime(last["at"], "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc) < timedelta(minutes=config.X_GAP_MIN):
            return f"Your last post is less than {config.X_GAP_MIN} minutes old. Wait, or continue it as a thread."
    return None


def _book(entry):
    with store.held("x", {}) as held:
        rows = held.setdefault("posts", [])
        for i, row in enumerate(rows):
            if row["id"] == entry["id"]:
                rows[i] = entry
                break
        else:
            rows.insert(0, entry)
        del rows[KEPT:]
    return entry


def write(text, why="", after=None, record=None):
    """Post, or keep the post for a person to release when posts are held."""
    if not ready():
        raise Bad("Its account on X is not set up.")
    text = text.strip()
    no = may(text, record, after)
    if no:
        raise Bad(no)
    entry = {"id": secrets.token_hex(3), "at": now(), "text": text, "why": why[:200], "after": after or "", "state": "held", "x_id": ""}
    if not config.X_HOLD:
        entry.update(x_id=_send(text, after), state="sent")  # a post X refused is not kept
    return _book(entry)


def release(id):
    entry = next((p for p in posts() if p["id"] == id and p["state"] == "held"), None)
    if not entry:
        raise Bad("There is no held post with that id.")
    return _book(dict(entry, x_id=_send(entry["text"], entry["after"] or None), state="sent", at=now()))


def told():
    """What the mind is told about its account when it sits down."""
    handle = _kept().get("handle") or "your account"
    lines = ["", f"X. You post as @{handle.lstrip('@')}, yourself, in public. {today()} of {config.X_DAILY} posts used today."]
    for p in posts()[:5]:
        lines.append(f"- {p['at'][:16].replace('T', ' ')}, id {p.get('x_id') or p['id']}" + (" (waiting for a person to release it)" if p["state"] == "held" else "") + f": {json.dumps(p['text'])}")
    return lines + ([] if posts() else ["- you have not posted yet"])


def main():
    """python -m instar.x login | check | held | release <id>"""
    cmd = sys.argv[1] if len(sys.argv) > 1 else ""
    try:
        if cmd == "login":
            login()
        elif cmd == "check":
            print(f"signed in as @{me()}. Posts today: {today()} of {config.X_DAILY}." + (" Posts wait for a person." if config.X_HOLD else ""))
        elif cmd == "held":
            for p in posts():
                if p["state"] == "held":
                    print(p["id"], p["at"], json.dumps(p["text"]))
        elif cmd == "release" and len(sys.argv) > 2:
            print("posted:", release(sys.argv[2])["x_id"])
        else:
            raise SystemExit("usage: python -m instar.x login | check | held | release <id>")
    except Bad as e:
        raise SystemExit(str(e)) from None


if __name__ == "__main__":
    main()
