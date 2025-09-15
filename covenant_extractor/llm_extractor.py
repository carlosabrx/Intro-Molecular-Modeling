from __future__ import annotations

import os
from typing import Dict, List, Optional

from .sectioning import Section


SYSTEM_PROMPT = (
    "You are a legal analyst. Given section titles and content, identify sections that match the requested "
    "covenants and return concise snippets (<= 1200 chars) from the section content that best represent the "
    "covenant language. Only return JSON."
)


def _get_openai_client():  # pragma: no cover - optional runtime
    try:
        from openai import OpenAI
    except Exception as exc:  # pragma: no cover
        raise RuntimeError(
            "Optional dependency 'openai' not installed. Install with: pip install openai"
        ) from exc
    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key:
        raise RuntimeError("OPENAI_API_KEY environment variable is not set.")
    return OpenAI(api_key=api_key)


def _build_messages(sections: List[Section], targets: List[str]):
    import json

    payload = [
        {"title": s.title, "content": (s.content[:4000] if s.content else "")} for s in sections
    ]
    user_prompt = {
        "targets": targets,
        "sections": payload,
        "instructions": (
            "For each target, find sections whose title or content indicates that covenant."
            " Return a JSON object mapping target to a list of {title, snippet}."
        ),
    }
    return [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": json.dumps(user_prompt)},
    ]


def extract_covenants_llm(
    sections: List[Section], targets: Optional[List[str]] = None, model: str = "gpt-4o-mini"
) -> Dict[str, List[Dict[str, str]]]:  # pragma: no cover - network
    if targets is None:
        targets = [
            "restricted_payments",
            "change_of_control",
            "incurrence_of_debt",
            "liens",
        ]

    client = _get_openai_client()
    messages = _build_messages(sections, targets)

    response = client.chat.completions.create(
        model=model,
        messages=messages,
        response_format={"type": "json_object"},
        temperature=0,
    )

    content = response.choices[0].message.content or "{}"
    import json

    try:
        data = json.loads(content)
    except Exception:
        data = {}
    # Ensure structure
    result: Dict[str, List[Dict[str, str]]] = {key: [] for key in targets}
    for key in targets:
        entries = data.get(key) or []
        sanitized = []
        for entry in entries:
            title = str(entry.get("title", "")).strip()
            snippet = str(entry.get("snippet", "")).strip()
            if title or snippet:
                sanitized.append({"title": title, "snippet": snippet[:1200]})
        result[key] = sanitized
    return result

