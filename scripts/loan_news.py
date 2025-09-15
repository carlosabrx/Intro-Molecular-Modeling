#!/usr/bin/env python3
import argparse
import datetime as dt
import json
import os
import sys
from typing import List, Dict

import feedparser
import yaml
from rich.console import Console

from ai_toolkit.llm_client import LLMClient

console = Console()


def load_feeds(path: str) -> List[str]:
	with open(path, "r", encoding="utf-8") as f:
		data = yaml.safe_load(f) or {}
	return list(data.get("feeds", []))


def filter_entries(entries, since_days: int) -> List[dict]:
	cutoff = dt.datetime.utcnow() - dt.timedelta(days=since_days)
	filtered = []
	for e in entries:
		published = None
		if getattr(e, 'published_parsed', None):
			published = dt.datetime(*e.published_parsed[:6])
		elif getattr(e, 'updated_parsed', None):
			published = dt.datetime(*e.updated_parsed[:6])
		if published and published < cutoff:
			continue
		d = {
			"title": getattr(e, 'title', ''),
			"link": getattr(e, 'link', ''),
			"summary": getattr(e, 'summary', ''),
			"published": published.isoformat() if published else '',
		}
		filtered.append(d)
	return filtered


def main() -> None:
	parser = argparse.ArgumentParser(description="Track leveraged-loan news via RSS and produce a digest.")
	parser.add_argument("--config", default="config/feeds.yaml", help="Path to feeds YAML")
	parser.add_argument("--days", type=int, default=7, help="Lookback window in days")
	parser.add_argument("--out", default="out/loan_news_digest.md", help="Output digest markdown path")
	args = parser.parse_args()

	os.makedirs(os.path.dirname(args.out), exist_ok=True)
	feeds = load_feeds(args.config)
	llm = LLMClient()

	all_entries: List[Dict[str, str]] = []
	for url in feeds:
		parsed = feedparser.parse(url)
		entries = filter_entries(parsed.entries, since_days=args.days)
		all_entries.extend(entries)

	# Build source text for summarization
	chunks: List[str] = []
	for e in all_entries:
		chunks.append(f"Title: {e['title']}\nLink: {e['link']}\nSummary: {e['summary']}\n")
	joined = "\n\n".join(chunks)
	bullet_digest = llm.summarize(joined, max_sentences=12) if joined else "No recent items."

	lines: List[str] = []
	lines.append(f"# Leveraged-Loan News Digest (last {args.days} days)")
	lines.append("")
	lines.append("## Summary")
	lines.append("")
	lines.append(bullet_digest)
	lines.append("")
	lines.append("## Items")
	lines.append("")
	for e in all_entries:
		lines.append(f"- [{e['title']}]({e['link']}) — {e['published']}")
	
	with open(args.out, "w", encoding="utf-8") as f:
		f.write("\n".join(lines))
	console.log(f"Wrote {args.out}")


if __name__ == "__main__":
	try:
		main()
	except KeyboardInterrupt:
		sys.exit(130)