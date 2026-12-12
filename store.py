"""Persistence and list operations for the named-lists plugin.

Two JSON stores share one logical namespace:

* **personal** — ``$HERMES_HOME/lists/lists.json`` (per profile)
* **shared**   — ``<shared-root>/shared-lists/lists.json``, where
  shared-root is the nearest ancestor of the profile home containing a
  ``profiles/`` directory (so every profile on this machine resolves the
  same file; falls back to the profile home when there is no profiles
  tree). Override with ``HERMES_SHARED_LISTS_DIR``.

Lists created with ``shared=true`` live in the shared store and are
visible to every profile; everything else is personal to one profile.
A name may exist in only one store per profile (personal beats shared
on lookup, but create refuses collisions).

Document format (both stores):

    {"version": 1, "lists": {"<slug>": {name, notes, created, updated,
                                        next_id, items:[{id,text,done,...}]}}}
"""

from __future__ import annotations

import contextlib
import fcntl
import json
import os
import re
from datetime import datetime, timezone
from pathlib import Path

try:  # profile-safe path resolution (inside and outside the gateway)
    from hermes_constants import get_hermes_home
except ImportError:  # fallback for bare-python testing
    def get_hermes_home() -> Path:
        return Path(os.environ.get("HERMES_HOME", str(Path.home() / ".hermes")))


class ListError(Exception):
    """User-facing error: bad name, missing list, bad item, ..."""


# ---------------------------------------------------------------- paths

def personal_path() -> Path:
    return Path(get_hermes_home()) / "lists" / "lists.json"


def _shared_root() -> Path:
    override = os.environ.get("HERMES_SHARED_LISTS_DIR", "").strip()
    if override:
        return Path(override)
    home = Path(get_hermes_home())
    for candidate in (home, *home.parents):
        if (candidate / "profiles").is_dir():
            return candidate
    return home


def shared_path() -> Path:
    return _shared_root() / "shared-lists" / "lists.json"


def _stores() -> list:
    """(scope, path) pairs — personal first so it wins name lookups."""
    return [("personal", personal_path()), ("shared", shared_path())]


# ---------------------------------------------------------------- io

@contextlib.contextmanager
def _file_lock(path: Path):
    lock = path.with_name(path.name + ".lock")
    lock.parent.mkdir(parents=True, exist_ok=True)
    with open(lock, "w") as fh:
        fcntl.flock(fh, fcntl.LOCK_EX)
        try:
            yield
        finally:
            fcntl.flock(fh, fcntl.LOCK_UN)


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _slug(name: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", name.strip().lower()).strip("-")
    return slug or "list"


def _read(path: Path) -> dict:
    """The stored document. A missing file is empty; a file that exists but can't be read is an
    error, never "empty": saving over it would wipe everything in it."""
    if not path.exists():
        return {"version": 1, "lists": {}}
    problem = None
    try:
        with open(path, "r", encoding="utf-8") as fh:
            data = json.load(fh)
    except (json.JSONDecodeError, UnicodeDecodeError) as exc:
        problem = f"it isn't valid JSON ({exc})"
    except OSError as exc:
        problem = f"it can't be opened ({exc})"
    else:
        if not isinstance(data, dict) or not isinstance(data.get("lists"), dict):
            problem = "it doesn't have the expected layout"
    if problem:
        raise ListError(
            f"The file {path} can't be read: {problem}. Nothing was changed. Tell the user: "
            "it needs fixing by hand or restoring from a backup before it can be used again."
        )
    return data


def _write(path: Path, data: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".tmp")
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump(data, fh, indent=2, ensure_ascii=False)
        fh.flush()
        os.fsync(fh.fileno())
    os.replace(tmp, path)


def _all_names() -> str:
    names = set()
    for _, path in _stores():
        for lst in _read(path)["lists"].values():
            names.add(lst["name"])
    return ", ".join(sorted(names, key=str.lower)) or "(none yet)"


def _locate(name: str):
    """Return (scope, path, lst) for the first store holding this slug."""
    slug = _slug(name or "")
    for scope, path in _stores():
        lst = _read(path)["lists"].get(slug)
        if lst is not None:
            return scope, path, lst
    raise ListError(f"No list called '{name}'. Existing lists: {_all_names()}")


def _render(lst: dict) -> list:
    return [
        {
            "index": i + 1,
            "id": it["id"],
            "text": it["text"],
            "done": bool(it.get("done")),
            "done_at": it.get("done_at"),
        }
        for i, it in enumerate(lst.get("items", []))
    ]


def _resolve_item(lst: dict, item):
    """Resolve an item by 1-based index, or by exact case-insensitive text."""
    items = lst.get("items", [])
    if isinstance(item, bool):
        raise ListError(
            "'item' must be a non-empty string or a 1-based index from lists_show."
        )
    if isinstance(item, int):
        if 1 <= item <= len(items):
            return items[item - 1]
        raise ListError(
            f"Index {item} out of range: '{lst['name']}' has {len(items)} item(s)."
        )
    text = str(item).strip()
    if not text:
        raise ListError(
            "'item' must be a non-empty string or a 1-based index from lists_show."
        )
    needle = text.lower()
    for it in items:
        if it["text"].strip().lower() == needle:
            return it
    if needle.lstrip("-").isdigit():  # model sent "3" as a string
        return _resolve_item(lst, int(needle))
    raise ListError(
        f"Item '{text}' not in '{lst['name']}'. "
        "Use lists_show to see current items or pass its 1-based index."
    )


# ---------------------------------------------------------------- operations

def list_summaries() -> list:
    out = []
    for scope, path in _stores():
        for lst in _read(path)["lists"].values():
            items = lst.get("items", [])
            done = sum(1 for it in items if it.get("done"))
            out.append(
                {
                    "name": lst["name"],
                    "scope": scope,
                    "items": len(items),
                    "done": done,
                    "open": len(items) - done,
                    "notes": lst.get("notes", ""),
                    "updated": lst.get("updated"),
                }
            )
    out.sort(key=lambda s: (s["name"].lower(), s["scope"]))
    return out


def create_list(name: str, items=None, notes: str = "", shared: bool = False) -> dict:
    name = (name or "").strip()
    if not name:
        raise ListError("List name must not be empty.")
    slug = _slug(name)
    for scope, path in _stores():
        existing = _read(path)["lists"].get(slug)
        if existing is not None:
            where = "shared across all profiles" if scope == "shared" else "already"
            raise ListError(
                f"List '{existing['name']}' already exists ({where}). "
                "Use lists_add to add items, or lists_delete to remove it first."
            )
    scope = "shared" if shared else "personal"
    target = shared_path() if shared else personal_path()
    with _file_lock(target):
        data = _read(target)
        existing = data["lists"].get(slug)
        if existing is not None:
            raise ListError(
                f"List '{existing['name']}' was just created by another profile — pick a different name."
            )
        now = _now()
        lst = {
            "name": name,
            "notes": (notes or "").strip(),
            "created": now,
            "updated": now,
            "next_id": 1,
            "items": [],
        }
        for text in items or []:
            text = str(text).strip()
            if text:
                lst["items"].append(
                    {
                        "id": lst["next_id"],
                        "text": text,
                        "done": False,
                        "added": now,
                        "done_at": None,
                    }
                )
                lst["next_id"] += 1
        data["lists"][slug] = lst
        _write(target, data)
    return {"name": lst["name"], "notes": lst["notes"], "scope": scope, "items": _render(lst)}


def add_items(list_name: str, items) -> dict:
    if isinstance(items, str):
        items = [items]
    cleaned = [str(t).strip() for t in (items or []) if str(t).strip()]
    if not cleaned:
        raise ListError("Nothing to add: 'items' was empty.")
    scope, path, _ = _locate(list_name)
    with _file_lock(path):
        data = _read(path)
        lst = data["lists"].get(_slug(list_name))
        if lst is None:
            raise ListError(f"No list called '{list_name}'. Existing lists: {_all_names()}")
        added = []
        for text in cleaned:
            lst["items"].append(
                {
                    "id": lst["next_id"],
                    "text": text,
                    "done": False,
                    "added": _now(),
                    "done_at": None,
                }
            )
            lst["next_id"] += 1
            added.append(text)
        lst["updated"] = _now()
        _write(path, data)
    return {"name": lst["name"], "scope": scope, "added": added, "items": _render(lst)}


def show_list(list_name: str) -> dict:
    scope, path, lst = _locate(list_name)
    return {
        "name": lst["name"],
        "scope": scope,
        "notes": lst.get("notes", ""),
        "created": lst.get("created"),
        "updated": lst.get("updated"),
        "items": _render(lst),
    }


def set_done(list_name: str, item, done: bool = True) -> dict:
    scope, path, _ = _locate(list_name)
    with _file_lock(path):
        data = _read(path)
        lst = data["lists"].get(_slug(list_name))
        if lst is None:
            raise ListError(f"No list called '{list_name}'. Existing lists: {_all_names()}")
        it = _resolve_item(lst, item)
        now = _now()
        it["done"] = bool(done)
        it["done_at"] = now if done else None
        lst["updated"] = now
        _write(path, data)
    return {
        "name": lst["name"],
        "scope": scope,
        "item": it["text"],
        "done": bool(done),
        "items": _render(lst),
    }


def remove_item(list_name: str, item) -> dict:
    scope, path, _ = _locate(list_name)
    with _file_lock(path):
        data = _read(path)
        lst = data["lists"].get(_slug(list_name))
        if lst is None:
            raise ListError(f"No list called '{list_name}'. Existing lists: {_all_names()}")
        it = _resolve_item(lst, item)
        lst["items"] = [x for x in lst["items"] if x["id"] != it["id"]]
        lst["updated"] = _now()
        _write(path, data)
    return {"name": lst["name"], "scope": scope, "removed": it["text"], "items": _render(lst)}


def delete_list(list_name: str) -> dict:
    scope, path, lst = _locate(list_name)
    name = lst["name"]
    with _file_lock(path):
        data = _read(path)
        slug = _slug(list_name)
        if slug in data["lists"]:
            del data["lists"][slug]
            _write(path, data)
    note = (
        "removed for ALL profiles" if scope == "shared" else "removed from this profile"
    )
    return {"deleted": name, "scope": scope, "note": note}
