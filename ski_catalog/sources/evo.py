"""evo.com used gear ("Name - Used | size | grade").

Condition grades follow evo's Gear Condition Guide, mapped to the catalog scale."""
from __future__ import annotations

from typing import Any

EVO_GRADES = {
    "new blem": "new",
    "damaged packaging": "new",
    "premium": "like new",
    "standard plus": "excellent",
    "standard": "good",
    "value": "fair",
    "bargain bin": "worn",
}


def adapt(raw: dict[str, Any]) -> dict[str, Any]:
    parts = [p.strip() for p in raw["text"].split("|")]
    grade = parts[-1] if len(parts) > 1 else ""
    condition = EVO_GRADES.get(grade.lower())
    if condition is None:
        return {}
    return {"condition": condition, "source_condition": grade}
