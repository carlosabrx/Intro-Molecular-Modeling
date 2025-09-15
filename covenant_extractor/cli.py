from __future__ import annotations

import argparse
import json
import os
from typing import List, Dict

from .preprocess import normalize_text
from .readers import read_text_from_file
from .sectioning import split_into_sections
from .regex_extractor import extract_covenants_regex


def run_cli():
    parser = argparse.ArgumentParser(description="Covenant extraction prototype")
    parser.add_argument("input", help="Path to agreement file (.txt, .pdf, .docx)")
    parser.add_argument(
        "--method",
        choices=["regex", "llm", "both"],
        default="regex",
        help="Extraction method",
    )
    parser.add_argument(
        "--targets",
        nargs="*",
        default=["restricted_payments", "change_of_control"],
        help="Target covenant keys",
    )
    parser.add_argument("--output", help="Path to write JSON results", default=None)
    parser.add_argument(
        "--model",
        help="LLM model name (when using --method llm/both)",
        default="gpt-4o-mini",
    )

    args = parser.parse_args()

    text = read_text_from_file(args.input)
    text = normalize_text(text)
    sections = split_into_sections(text)

    results: Dict[str, List[Dict[str, str]]] = {}

    if args.method in ("regex", "both"):
        regex_results = extract_covenants_regex(sections, targets=args.targets)
        results["regex"] = regex_results  # type: ignore

    if args.method in ("llm", "both"):
        try:
            from .llm_extractor import extract_covenants_llm

            llm_results = extract_covenants_llm(sections, targets=args.targets, model=args.model)
        except Exception as exc:
            llm_results = {key: [] for key in args.targets}
            llm_results["_error"] = str(exc)  # type: ignore
        results["llm"] = llm_results  # type: ignore

    if args.output:
        os.makedirs(os.path.dirname(args.output) or ".", exist_ok=True)
        with open(args.output, "w", encoding="utf-8") as handle:
            json.dump(results, handle, ensure_ascii=False, indent=2)
        print(f"Wrote results to {args.output}")
    else:
        print(json.dumps(results, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    run_cli()

