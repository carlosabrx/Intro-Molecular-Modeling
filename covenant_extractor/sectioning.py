from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Iterable, List, Tuple


SECTION_HEADING_PATTERN = re.compile(
    r"^(?P<num>(\d+\.)+|[IVXLCDM]+\.|[A-Z]\.|)\s*(?P<title>[A-Z][A-Za-z0-9 ,&'\-/()]+)$",
    flags=re.MULTILINE,
)


@dataclass
class Section:
    title: str
    start_index: int
    end_index: int
    content: str


def _find_heading_spans(text: str) -> List[Tuple[str, int, int]]:
    matches: List[Tuple[str, int, int]] = []
    for match in SECTION_HEADING_PATTERN.finditer(text):
        title = match.group("title").strip()
        matches.append((title, match.start(), match.end()))
    return matches


def split_into_sections(text: str) -> List[Section]:
    """Split normalized text into sections based on uppercase headings.

    The heuristic expects headings to be in Title Case or UPPER and to appear on
    their own lines. It returns a list of Section objects with bounds.
    """
    if not text:
        return []

    headings = _find_heading_spans(text)
    if not headings:
        # fallback: single pseudo-section
        return [Section(title="Document", start_index=0, end_index=len(text), content=text)]

    sections: List[Section] = []
    for i, (title, start, end) in enumerate(headings):
        next_start = headings[i + 1][1] if i + 1 < len(headings) else len(text)
        content = text[end:next_start].strip("\n")
        sections.append(
            Section(title=title, start_index=end, end_index=next_start, content=content)
        )
    return sections


def iterate_sections(text: str) -> Iterable[Section]:
    for section in split_into_sections(text):
        yield section

