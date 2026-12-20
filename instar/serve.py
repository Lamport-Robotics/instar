"""Serves the page its state and takes ideas in. Listens on this machine only;
a web server in front of it faces the world."""
import json
import mimetypes
import os
import threading
import time
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlsplit

from . import config, ideas, state, store, wallet, written


class Live:
    """The wallet as last read. One thread keeps it fresh; the page never waits on the chain."""

    def __init__(self, address):
        self.address = address
        self.sol = None
        self.usdc = None
        self.rate = None
        self.earned = None
        self.rows = store.load("ledger", {}).get("rows", []) if address else []
        self.at = None

    def read(self, fees=True):
        if not self.address:
            return
        if fees:  # first, so a slow chain read never hides the rewards
            got = wallet.earned(self.address, config.MINT)
            self.earned = self.earned if got is None else got
            usd = wallet.sol_usd()
            if usd:  # the mind reads it too, but only while it is at work
                self.rate = {"usd": usd, "at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), "source": wallet.RATE}
        self.sol, self.usdc = wallet.balance(self.address), wallet.usdc(self.address)  # both or neither
        self.at = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        self.rows = wallet.sync(self.address)

    def keep(self, every=30):
        n = 0
        while True:
            try:
                self.read(fees=n % 10 == 0)
            except wallet.ReadError as e:
                print("wallet:", e, flush=True)
            n += 1
            time.sleep(every)


LIVE = Live(config.WALLET)


_made = [0.0, b""]


def composed():
    """The page's state as bytes, put together at most once every two seconds however many are watching."""
    if time.time() - _made[0] > 2:
        _made[:] = [time.time(), json.dumps(state.compose(LIVE)).encode()]
    return _made[1]


def code():
    """Everything Instar has written, with the text, as bytes. Put together again only when a file changes."""
    index = config.DATA / "written.json"
    stamp = index.stat().st_mtime_ns if index.exists() else 0
    if _code[0] != stamp:
        _code[:] = [stamp, json.dumps(written.whole(), ensure_ascii=False).encode()]
    return _code[1]


_code = [None, b""]


def publish(every=2):
    """Keep the page's state on disk as one file. With many people watching, the web server in
    front hands that file out and this process is left to take messages."""
    config.PUBLIC.mkdir(parents=True, exist_ok=True)
    while True:
        try:
            if LIVE.address and LIVE.sol is None and (config.PUBLIC / "state.json").exists():
                time.sleep(1)  # just started: keep the last page until the wallet has been read once
                continue
            tmp = config.PUBLIC / "state.tmp"
            tmp.write_bytes(composed())
            os.replace(tmp, config.PUBLIC / "state.json")
            was = _code[0]
            text = code()
            if was != _code[0] or not (config.PUBLIC / "code.json").exists():
                tmp = config.PUBLIC / "code.tmp"
                tmp.write_bytes(text)
                os.replace(tmp, config.PUBLIC / "code.json")
        except OSError as e:
            print("publish:", e, flush=True)
        time.sleep(every)


class Handler(BaseHTTPRequestHandler):
    server_version = "instar"

    def log_message(self, *args):
        pass

    def _send(self, code, body, kind):
        self.send_response(code)
        self.send_header("Content-Type", kind)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(body)

    def _json(self, code, value):
        self._send(code, json.dumps(value, ensure_ascii=False).encode(), "application/json; charset=utf-8")

    def _sender(self):
        for name in ("CF-Connecting-IP", "X-Forwarded-For"):
            value = (self.headers.get(name) or "").split(",")[0].strip()
            if value:
                return value
        return self.client_address[0]

    def do_GET(self):
        path = urlsplit(self.path).path
        if path in ("/api/state", "/api/state.json"):
            return self._send(200, composed(), "application/json")
        if path in ("/api/code", "/api/code.json"):
            return self._send(200, code(), "application/json")
        if path.startswith("/api/"):
            return self._json(404, {"ok": False})
        # the built site, for running everything on one machine
        root = config.SITE.resolve()
        file = (root / path.lstrip("/")).resolve()
        if root not in file.parents or not file.is_file():
            file = root / "index.html"
        if not file.is_file():
            return self._send(404, b"not built: run npm run build in web/", "text/plain")
        self._send(200, file.read_bytes(), mimetypes.guess_type(file.name)[0] or "application/octet-stream")

    do_HEAD = do_GET

    def do_POST(self):
        if urlsplit(self.path).path != "/api/ideas":
            return self._json(404, {"ok": False})
        try:
            size = int(self.headers.get("Content-Length") or 0)
        except ValueError:
            size = -1
        if not 0 < size <= 4096:
            return self._json(413, {"ok": False, "message": "Too long."})
        try:
            text = json.loads(self.rfile.read(size)).get("text")
        except (ValueError, AttributeError):
            return self._json(400, {"ok": False, "message": "Could not read that."})
        ok, message = ideas.accept(text, self._sender())
        self._json(200 if ok else 429, {"ok": ok, "message": message})


def main():
    threading.Thread(target=LIVE.keep, daemon=True).start()
    threading.Thread(target=publish, daemon=True).start()
    print(f"instar on http://127.0.0.1:{config.PORT}", flush=True)
    ThreadingHTTPServer(("127.0.0.1", config.PORT), Handler).serve_forever()


if __name__ == "__main__":
    main()
