"""What Instar keeps, as plain JSON files in the data folder."""
import fcntl
import json
from contextlib import contextmanager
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


@contextmanager
def held(name, default):
    """Load a file, let the caller change it, and save it, while no other process can do the same."""
    config.DATA.mkdir(parents=True, exist_ok=True)
    with open(config.DATA / f"{name}.lock", "w") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        value = load(name, default)
        yield value
        save(name, value)
