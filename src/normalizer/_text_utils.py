from __future__ import annotations

import re

_WHITESPACE_RE = re.compile(r"\s+")
_SPACE_BEFORE_PUNCTUATION_RE = re.compile(r"\s+([,.;:!?])")


def collapse_whitespace(value: str) -> str:
    return _WHITESPACE_RE.sub(" ", value or "").strip()


def collapse_text(value: str) -> str:
    # Titles must use collapse_whitespace: removing the space before punctuation
    # would change their length and break the 110/130 limit validation.
    value = collapse_whitespace(value)
    return _SPACE_BEFORE_PUNCTUATION_RE.sub(r"\1", value)
