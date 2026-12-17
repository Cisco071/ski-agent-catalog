"""Source adapters: one small module per source that maps that source's own fields to the
catalog schema (for example a retailer's condition grades). A listing whose source has no
adapter, or that has no source at all, goes through the free-text rules in enrich.py only."""
from __future__ import annotations

from typing import Any, Callable

from . import evo, sidelineswap

ADAPTERS: dict[str, Callable[[dict[str, Any]], dict[str, Any]]] = {
    "evo.com": evo.adapt,
    "sidelineswap.com": sidelineswap.adapt,
}


def adapt(raw: dict[str, Any]) -> dict[str, Any]:
    """Field overrides from the listing's source adapter; {} when there is none."""
    fn = ADAPTERS.get(raw.get("source") or "")
    return fn(raw) if fn else {}
