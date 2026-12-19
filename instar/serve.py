"""Serves the page its state and takes ideas in. Listens on this machine only;
a web server in front of it faces the world."""
import json
import mimetypes
import threading
import time
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlsplit

from . import config, ideas, state, store, wallet


class Live:
    """The wallet as last read. One thread keeps it fresh; the page never waits on the chain."""

    def __init__(self, address):
        self.address = address
        self.sol = None
        self.earned = None
        self.rows = store.load("ledger", {}).get("rows", []) if address else []
        self.at = None

    def read(self, fees=True):
        if not self.address:
            return
        self.sol = wallet.balance(self.address)
        self.at = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        self.rows = wallet.sync(self.address)
        if fees:
            got = wallet.earned(self.address, config.MINT)
            self.earned = self.earned if got is None else got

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
    print(f"instar on http://127.0.0.1:{config.PORT}", flush=True)
    ThreadingHTTPServer(("127.0.0.1", config.PORT), Handler).serve_forever()


if __name__ == "__main__":
    main()
