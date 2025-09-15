from __future__ import annotations

import re
from typing import Dict, List, Optional

from .sectioning import Section


COVENANT_PATTERNS = {
    "restricted_payments": re.compile(
        r"\bRestricted\s+Payments?\b|\bLimitations?\s+on\s+Restricted\s+Payments?\b",
        flags=re.IGNORECASE,
    ),
    "change_of_control": re.compile(
        r"\bChange\s+of\s+Control\b|\bUpon\s+Change\s+of\s+Control\b",
        flags=re.IGNORECASE,
    ),
    "incurrence_of_debt": re.compile(
        r"\bIncurrence\s+of\s+Indebtedness\b|\bLimitation\s+on\s+Indebtedness\b",
        flags=re.IGNORECASE,
    ),
    "liens": re.compile(r"\bLiens\b|\bLimitation\s+on\s+Liens\b", flags=re.IGNORECASE),
}


def extract_covenants_regex(
    sections: List[Section], targets: Optional[List[str]] = None
) -> Dict[str, List[Dict[str, str]]]:
    """Extract covenant sections using heading regex matches.

    Returns a dict mapping target key to list of matches with {title, snippet}.
    """
    if targets is None:
        targets = list(COVENANT_PATTERNS.keys())

    results: Dict[str, List[Dict[str, str]]] = {key: [] for key in targets}

    for section in sections:
        title = section.title
        for key in targets:
            pattern = COVENANT_PATTERNS.get(key)
            if pattern and pattern.search(title):
                snippet = section.content.strip()
                # Keep a shorter preview
                preview = snippet[:1000]
                results[key].append({"title": title, "snippet": preview})

    return results

