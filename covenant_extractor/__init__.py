"""Top-level package for covenant extraction prototype."""

from .readers import read_text_from_file
from .preprocess import normalize_text
from .sectioning import split_into_sections, Section
from .regex_extractor import extract_covenants_regex

__all__ = [
    "read_text_from_file",
    "normalize_text",
    "split_into_sections",
    "Section",
    "extract_covenants_regex",
]

__version__ = "0.1.0"
