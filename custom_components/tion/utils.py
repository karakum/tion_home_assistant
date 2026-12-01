"""Helpers for the Tion integration."""
from __future__ import annotations

from typing import Any


def as_float(value: Any) -> float | None:
    """Return a float or None for non-numeric API placeholders."""
    if value is None or isinstance(value, bool):
        return None
    try:
        return float(value)
    except (TypeError, ValueError):
        return None
