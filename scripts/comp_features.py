#!/usr/bin/env python3
import argparse
import json
import os
import sys
from dataclasses import dataclass, asdict
from typing import List, Dict, Optional

import requests
import tldextract
import yaml
from bs4 import BeautifulSoup
from readability import Document
from rich.console import Console
from tenacity import retry, wait_exponential, stop_after_attempt

from ai_toolkit.llm_client import LLMClient

console = Console()


@dataclass
class Competitor:
	name: str
	url: str
	feature_pages: List[str]
	category: Optional[str] = None


def load_competitors(config_path: str) -> List[Competitor]:
	with open(config_path, "r", encoding="utf-8") as f:
		data = yaml.safe_load(f) or {}
	items = []
	for item in data.get("competitors", []):
		items.append(
			Competitor(
				name=item.get("name"),
				url=item.get("url"),
				feature_pages=item.get("feature_pages", []) or [item.get("url")],
				category=item.get("category"),
			)
		)
	return items


@retry(wait=wait_exponential(multiplier=1, min=1, max=8), stop=stop_after_attempt(3))
def fetch_url(url: str, timeout: int = 20) -> str:
	headers = {
		"User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/119.0 Safari/537.36",
	}
	resp = requests.get(url, headers=headers, timeout=timeout)
	resp.raise_for_status()
	return resp.text


def clean_html_to_text(html: str) -> str:
	doc = Document(html)
	content_html = doc.summary(html_partial=True)
	soup = BeautifulSoup(content_html, "lxml")
	for tag in soup(["script", "style", "noscript"]):
		tag.decompose()
	text = soup.get_text(" ")
	return " ".join(text.split())


def summarize_pages(pages: List[str], llm: LLMClient) -> str:
	texts: List[str] = []
	for p in pages:
		try:
			html = fetch_url(p)
			texts.append(clean_html_to_text(html))
		except Exception as e:
			console.log(f"[yellow]Warn[/] failed to fetch {p}: {e}")
	joined = "\n\n".join(texts)
	return llm.summarize(joined, max_sentences=10)


def main() -> None:
	parser = argparse.ArgumentParser(description="Scrape competitor feature pages and summarize.")
	parser.add_argument("--config", default="config/competitors.yaml", help="Path to competitors YAML")
	parser.add_argument("--out-json", default="out/competitor_features.json", help="Output JSON path")
	parser.add_argument("--out-csv", default="out/competitor_features.csv", help="Output CSV path")
	parser.add_argument("--domain-only", action="store_true", help="Only keep pages on the competitor domain")
	args = parser.parse_args()

	os.makedirs(os.path.dirname(args.out_json), exist_ok=True)
	competitors = load_competitors(args.config)
	llm = LLMClient()

	rows: List[Dict[str, str]] = []
	for comp in competitors:
		pages = comp.feature_pages
		if args.domain_only:
			root = tldextract.extract(comp.url)
			domain = f"{root.domain}.{root.suffix}" if root.suffix else root.domain
			filtered = []
			for p in pages:
				root_p = tldextract.extract(p)
				dom_p = f"{root_p.domain}.{root_p.suffix}" if root_p.suffix else root_p.domain
				if domain == dom_p:
					filtered.append(p)
			pages = filtered

		console.log(f"Scraping {comp.name} ({len(pages)} pages)...")
		summary = summarize_pages(pages, llm)
		rows.append({
			"name": comp.name,
			"category": comp.category or "",
			"url": comp.url,
			"pages": ",".join(pages),
			"summary": summary,
		})

	with open(args.out_json, "w", encoding="utf-8") as f:
		json.dump(rows, f, ensure_ascii=False, indent=2)
	console.log(f"Wrote {args.out_json}")

	# Optional: CSV
	try:
		import csv
		with open(args.out_csv, "w", encoding="utf-8", newline="") as f:
			writer = csv.DictWriter(f, fieldnames=["name", "category", "url", "pages", "summary"])
			writer.writeheader()
			for r in rows:
				writer.writerow(r)
		console.log(f"Wrote {args.out_csv}")
	except Exception as e:
		console.log(f"[yellow]Warn[/] CSV write failed: {e}")


if __name__ == "__main__":
	try:
		main()
	except KeyboardInterrupt:
		sys.exit(130)