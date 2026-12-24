"""What it is shown of the real world: photographs taken at Lamport of things that exist. A part out of its box,
a print off the printer, a frame from its own camera. The file sits where the page can show it, and the record
says what it is and, once the mind has looked, what the mind said it saw.

    python -m instar.eyes add camera.jpg "Your depth camera, out of its box" "Taken at Lamport on 24 December ..."

Add one while the mind is not at work: a sitting writes the whole record back when it ends."""
import base64
import os
import secrets
import struct
import sys
from datetime import datetime, timezone

from . import config, store

DIR = config.SITE / "photos"  # JPEG files, with nothing in them but the picture
MOST = 3  # new photographs put before it at once


def find(record, id):
    return next((p for p in record.get("photos") or [] if p.get("id") == id), None)


def block(p):
    """One photograph, ready to be put before the mind. None when its file cannot be read."""
    try:
        name = p["file"]
        if os.path.basename(name) != name:
            return None
        data = (DIR / name).read_bytes()
    except (OSError, KeyError, TypeError):
        return None
    return {"type": "image", "source": {"type": "base64", "media_type": "image/jpeg", "data": base64.standard_b64encode(data).decode()}}


def unseen(record):
    """The photographs it has not been shown yet, oldest first, each with its picture."""
    out = []
    for p in reversed(record.get("photos") or []):
        picture = None if p.get("shown_at") else block(p)
        if picture:
            out.append((p, picture))
    return out[:MOST]


def size(data):
    """Width and height of a JPEG, read from its header."""
    if data[:2] != b"\xff\xd8":
        raise ValueError("not a JPEG")
    at = 2
    while at + 9 < len(data):
        if data[at] != 0xFF:
            raise ValueError("not a JPEG this can read")
        kind = data[at + 1]
        if kind in (0xC0, 0xC1, 0xC2):  # where a frame says how big it is
            height, width = struct.unpack(">HH", data[at + 5 : at + 9])
            return width, height
        at += 2 + struct.unpack(">H", data[at + 2 : at + 4])[0]
    raise ValueError("no size in this JPEG")


def add(file, title, text):
    """Put a photograph that is already in DIR into the record. The mind sees it the next time it works."""
    if os.path.basename(file) != file:
        raise ValueError("give the file's name, not a path")
    width, height = size((DIR / file).read_bytes())
    entry = {"id": secrets.token_hex(3), "at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), "title": title, "text": text, "file": file, "ar": round(width / height, 3)}
    with store.held("mind", {}) as record:
        record.setdefault("photos", []).insert(0, entry)
    return entry


if __name__ == "__main__":
    if len(sys.argv) != 5 or sys.argv[1] != "add":
        raise SystemExit('python -m instar.eyes add <file in photos/> "<title>" "<what it is, as facts>"')
    print(add(*sys.argv[2:]))
