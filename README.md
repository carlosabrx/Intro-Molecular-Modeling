## AI-assisted Finance Toolkit

Scripts for:
- Competitor feature scraping and summarization
- Covenant clause library comparison
- Leveraged-loan news tracking and digesting

### Quickstart

1) Create venv and install deps:
```bash
python3 -m venv .venv && . .venv/bin/activate && pip install -r requirements.txt
```

2) Show help for each CLI:
```bash
python scripts/comp_features.py --help
python scripts/covenant_compare.py --help
python scripts/loan_news.py --help
```

3) Configure:
- Edit `config/competitors.yaml`
- Edit `config/feeds.yaml`

4) Environment (optional):
- Set `OPENAI_API_KEY` to enable LLM summaries. Otherwise a local extractive summarizer is used.

### Outputs
- JSON/CSV for competitor features under `out/`
- Markdown diff reports for covenant comparisons under `out/`
- News digest markdown under `out/`
