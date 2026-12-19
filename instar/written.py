"""What Instar writes for its own body: programs for parts on the bench, and the model of its
body for simulation. Kept as plain files. Nothing in here is ever run on this machine."""
import ast
import json
import os
import re
import tomllib
from xml.etree import ElementTree

from . import config, store

FOLDERS = ("bench", "sim")  # programs for real parts; the body as a model and what trains it
KINDS = (".py", ".md", ".txt", ".toml", ".json", ".xml", ".urdf", ".yaml", ".yml", ".csv", ".cfg")
NAME = re.compile(r"^[a-z0-9][a-z0-9_.-]{0,40}$")
MOST = 40  # files
LONG = 24000  # characters in one file
KEPT = 12  # versions of a file remembered in its history


class Bad(ValueError):
    """Why a file was not taken."""


def root():
    return config.DATA / "written"


def where(path):
    """The place on disk for one of its files, or Bad if the name is not allowed."""
    parts = str(path).strip().split("/")
    if not 2 <= len(parts) <= 3 or parts[0] not in FOLDERS or not all(NAME.match(p) for p in parts) or ".." in path:
        raise Bad(f"A file goes in {' or '.join(f + '/' for f in FOLDERS)}, at most one folder deeper, with a plain lower case name: bench/knee_test.py")
    if not parts[-1].endswith(KINDS):
        raise Bad("A file must end in one of: " + " ".join(KINDS))
    return root().joinpath(*parts)


def check(path, text):
    """Read the file the way its language would, without running it. Returns what was checked."""
    try:
        if path.endswith(".py"):
            ast.parse(text)
            return "Python syntax is fine."
        if path.endswith(".json"):
            json.loads(text)
            return "It reads as JSON."
        if path.endswith(".toml"):
            tomllib.loads(text)
            return "It reads as TOML."
        if path.endswith((".xml", ".urdf")):
            if "<!DOCTYPE" in text or "<!ENTITY" in text:
                raise Bad("No DOCTYPE or ENTITY in a model file.")
            ElementTree.fromstring(text)
            return "It reads as XML."
    except SyntaxError as e:
        raise Bad(f"Line {e.lineno}: {e.msg}. Nothing was saved.") from None
    except (ValueError, ElementTree.ParseError, RecursionError, MemoryError) as e:
        raise Bad(f"It does not read as {path.rsplit('.', 1)[1]}: {str(e)[:160]}. Nothing was saved.") from None
    return "Saved as it is."


def write(path, text, why, at):
    """Keep one file, whole. Returns its entry in the index and what was checked."""
    file = where(path)
    text = text.replace("\r\n", "\n").rstrip() + "\n"
    if len(text) > LONG:
        raise Bad(f"A file is at most {LONG} characters. Split it.")
    if any(ord(c) < 32 and c not in "\n\t" for c in text):
        raise Bad("Plain text only.")
    checked = check(path, text)
    with store.held("written", {}) as index:
        if path not in index and len(index) >= MOST:
            raise Bad(f"You have {MOST} files. Drop one first.")
        file.parent.mkdir(parents=True, exist_ok=True)
        tmp = file.with_name(file.name + ".tmp")
        tmp.write_text(text)
        os.replace(tmp, file)
        was = index.get(path, {"first": at, "n": 0, "log": []})
        lines = text.count("\n")
        index[path] = {"first": was["first"], "at": at, "n": was["n"] + 1, "why": why, "lines": lines, "log": ([{"at": at, "n": was["n"] + 1, "lines": lines, "why": why}] + was["log"])[:KEPT]}
        return index[path], checked


def read(path):
    file = where(path)
    if not file.is_file():
        raise Bad(f"You have no file called {path}.")
    return file.read_text()


def drop(path):
    file = where(path)
    with store.held("written", {}) as index:
        if path not in index:
            raise Bad(f"You have no file called {path}.")
        del index[path]
        file.unlink(missing_ok=True)


def listing():
    """Every file, newest first, without its text."""
    index = store.load("written", {})
    return sorted((dict(v, path=p) for p, v in index.items()), key=lambda f: f["at"], reverse=True)


def whole():
    """Every file with its text, for the page."""
    out = []
    for f in listing():
        try:
            out.append(dict(f, text=where(f["path"]).read_text()))
        except (OSError, Bad):
            continue
    return {"files": out}
