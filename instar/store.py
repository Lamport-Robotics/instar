"""What Instar keeps between rounds, as plain JSON files in the data folder."""
import json
import os
import threading

from . import config

_lock = threading.Lock()


def load(name, default):
    path = config.DATA / f"{name}.json"
    try:
        return json.loads(path.read_text())
    except (FileNotFoundError, ValueError):
        return default


def save(name, value):
    config.DATA.mkdir(parents=True, exist_ok=True)
    path = config.DATA / f"{name}.json"
    tmp = path.with_suffix(".tmp")
    with _lock:
        tmp.write_text(json.dumps(value, indent=1, ensure_ascii=False))
        os.replace(tmp, path)
