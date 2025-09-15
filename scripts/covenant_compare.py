#!/usr/bin/env python3
import argparse
import os
import sys
from dataclasses import dataclass
from typing import List, Tuple

import yaml
from rapidfuzz import fuzz, process
from rich.console import Console

from ai_toolkit.llm_client import LLMClient

console = Console()


@dataclass
class Clause:
	name: str
	text: str


def load_clauses(path: str) -> List[Clause]:
	with open(path, "r", encoding="utf-8") as f:
		data = yaml.safe_load(f) or {}
	items: List[Clause] = []
	for item in data.get("clauses", []):
		items.append(Clause(name=item.get("name"), text=item.get("text", "")))
	return items


def match_clauses(base: List[Clause], target: List[Clause], threshold: int = 70) -> List[Tuple[Clause, Clause, int]]:
	matches: List[Tuple[Clause, Clause, int]] = []
	choices = {c.name: c for c in target}
	for b in base:
		# Try match by name first
		if b.name in choices:
			matches.append((b, choices[b.name], 100))
			continue
		# Fuzzy by name
		best = process.extractOne(b.name, [c.name for c in target], scorer=fuzz.token_set_ratio)
		if best and best[1] >= threshold:
			chosen = next(c for c in target if c.name == best[0])
			matches.append((b, chosen, int(best[1])))
			continue
		# Fallback: fuzzy by text
		best_text = process.extractOne(b.text, [c.text for c in target], scorer=fuzz.token_set_ratio)
		if best_text and best_text[1] >= threshold:
			chosen = next(c for c in target if c.text == best_text[0])
			matches.append((b, chosen, int(best_text[1])))
	return matches


def diff_markdown(a: str, b: str) -> str:
	import difflib
	a_lines = a.splitlines()
	b_lines = b.splitlines()
	d = difflib.unified_diff(a_lines, b_lines, lineterm="")
	md = ["```diff"]
	for line in d:
		md.append(line)
	md.append("```")
	return "\n".join(md)


def main() -> None:
	parser = argparse.ArgumentParser(description="Compare covenant clause libraries and produce diffs.")
	parser.add_argument("--base", required=True, help="Path to base clauses YAML")
	parser.add_argument("--target", required=True, help="Path to target clauses YAML")
	parser.add_argument("--out", default="out/covenant_diff.md", help="Output markdown path")
	parser.add_argument("--threshold", type=int, default=70, help="Fuzzy match threshold (0-100)")
	parser.add_argument("--summarize", action="store_true", help="Add LLM summaries of key differences")
	args = parser.parse_args()

	os.makedirs(os.path.dirname(args.out), exist_ok=True)
	base = load_clauses(args.base)
	target = load_clauses(args.target)
	pairs = match_clauses(base, target, threshold=args.threshold)

	llm = LLMClient()
	lines: List[str] = ["# Covenant Clause Comparison", ""]
	for b, t, score in pairs:
		lines.append(f"## {b.name} ↔ {t.name} (match {score}%)")
		lines.append("")
		lines.append(diff_markdown(b.text, t.text))
		if args.summarize:
			joined = f"Base clause:\n{b.text}\n\nTarget clause:\n{t.text}\n\nSummarize the key differences succinctly."
			lines.append("")
			lines.append("### Summary")
			lines.append("")
			lines.append(llm.summarize(joined, max_sentences=6))
		lines.append("")

	with open(args.out, "w", encoding="utf-8") as f:
		f.write("\n".join(lines))
	console.log(f"Wrote {args.out}")


if __name__ == "__main__":
	try:
		main()
	except KeyboardInterrupt:
		sys.exit(130)