"""Session-scoped cache so an attacker who finds 'John Doe' keeps finding John Doe.

The honeypot's believability depends on consistency. If `/api/users/john.doe`
returns John Doe with title 'Marketing Director', then `/api/users` listing
this employee must show the same details, and so must any chat log mentioning
him. We get this for free by caching every (function, args) pair.
"""
from __future__ import annotations

import hashlib
import json
from typing import Any

_CACHE: dict[str, Any] = {}


def _key(fn_name: str, args: dict[str, Any]) -> str:
    """Stable hash of function name + sorted args."""
    blob = json.dumps({"fn": fn_name, "args": args}, sort_keys=True, default=str)
    return hashlib.sha256(blob.encode()).hexdigest()[:32]


def get(fn_name: str, args: dict[str, Any]) -> Any | None:
    return _CACHE.get(_key(fn_name, args))


def put(fn_name: str, args: dict[str, Any], value: Any) -> None:
    _CACHE[_key(fn_name, args)] = value


def clear() -> None:
    """For tests."""
    _CACHE.clear()


def size() -> int:
    return len(_CACHE)
