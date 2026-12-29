"""Turn model objects into contract messages: plain dicts, ready for JSON and the schema."""
from __future__ import annotations

from dataclasses import asdict


def to_message(obj) -> dict:
    """Convert a model object to a dict. Tuples become lists and None fields are left out."""
    return _plain(asdict(obj))


def _plain(value):
    """Do the same conversion for every value inside the dict."""
    if isinstance(value, dict):
        return {key: _plain(item) for key, item in value.items() if item is not None}
    if isinstance(value, (tuple, list)):
        return [_plain(item) for item in value]
    return value
