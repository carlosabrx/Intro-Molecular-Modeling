from __future__ import annotations

import re


def normalize_text(text: str) -> str:
    """Light normalization suitable for legal agreements.

    - Normalize newlines to \n
    - Replace non-breaking spaces and tabs with single spaces
    - Collapse multiple spaces
    - Normalize fancy quotes and dashes
    """
    if not text:
        return ""

    normalized = text.replace("\r\n", "\n").replace("\r", "\n")
    normalized = (
        normalized.replace("\u00A0", " ")
        .replace("\t", " ")
        .replace("\u2013", "-")
        .replace("\u2014", "-")
        .replace("\u2018", "'")
        .replace("\u2019", "'")
        .replace("\u201c", '"')
        .replace("\u201d", '"')
    )
    # Collapse spaces but preserve paragraph breaks
    normalized = re.sub(r"[ \f\v]+", " ", normalized)
    normalized = re.sub(r" *\n *", "\n", normalized)
    normalized = re.sub(r"\n{3,}", "\n\n", normalized)
    return normalized.strip()

