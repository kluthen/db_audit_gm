"""What the loader and the engine code share (v1.4.1 capture W1 §2.1)."""

import re
from pathlib import Path


class GmError(Exception):
    """A refusal or failure that gmctl reports to the GM (exit status 1)."""


def _item_label(item, index):
    if isinstance(item, dict):
        for key in ("name", "id", "setting", "instance", "key", "issue", "engine"):
            if isinstance(item.get(key), (str, int)):
                return str(item[key])
    return str(index)


def _rel(path, *bases):
    path = Path(path)
    for base in bases:
        try:
            return str(path.relative_to(base))
        except ValueError:
            continue
    return str(path)


def _inside(base, relpath):
    """`base / relpath` if it stays inside `base`, else None."""
    if not isinstance(relpath, str) or not relpath:
        return None
    path = (base / relpath).resolve()
    try:
        path.relative_to(base.resolve())
    except ValueError:
        return None
    return path


def _path_problem(path):
    """Why an in-container path is not absolute, whitespace-free and without a
    trailing / (capture W1 of v0.3, item 0), or None."""
    if not isinstance(path, str) or not path.startswith("/"):
        return f"{path!r} is not an absolute path"
    if re.search(r"\s", path):
        return f"{path!r} contains whitespace"
    if len(path) > 1 and path.endswith("/"):
        return f"{path} ends with /"
    return None


def _dict(value):
    return value if isinstance(value, dict) else {}
