import os
import re
from dataclasses import dataclass
from typing import List, Optional


@dataclass
class LLMConfig:
	provider: str = "openai"
	model: str = "gpt-4o-mini"
	temperature: float = 0.2
	max_output_tokens: int = 512


class LLMClient:
	"""
	Thin wrapper that attempts to use an LLM provider if available, with a
	built-in extractive summarization fallback that requires no external APIs.
	"""

	def __init__(self, config: Optional[LLMConfig] = None) -> None:
		self.config = config or LLMConfig()
		self._openai_client = None
		if self.config.provider == "openai":
			api_key = os.environ.get("OPENAI_API_KEY")
			if api_key:
				try:
					# OpenAI Python SDK v1.x
					from openai import OpenAI  # type: ignore

					self._openai_client = OpenAI(api_key=api_key)
				except Exception:
					self._openai_client = None

	# ----------------------------- Public API ----------------------------- #

	def summarize(self, text: str, max_sentences: int = 6) -> str:
		if not text or not text.strip():
			return ""
		if self._openai_client is not None:
			try:
				return self._summarize_with_openai(text)
			except Exception:
				# Fall back safely
				pass
		return self._extractive_summarize(text, max_sentences=max_sentences)

	def summarize_many(self, texts: List[str], max_sentences: int = 6) -> List[str]:
		results: List[str] = []
		for t in texts:
			results.append(self.summarize(t, max_sentences=max_sentences))
		return results

	# ------------------------- Provider Implementations ------------------- #

	def _summarize_with_openai(self, text: str) -> str:
		if self._openai_client is None:
			raise RuntimeError("OpenAI client not configured")
		system_prompt = (
			"You are a concise analyst. Produce a tight, bullet-point summary of the key "
			"features, clauses, or facts. Use neutral tone. Avoid repetition."
		)
		user_prompt = (
			"Summarize the following content focusing on concrete, distinct items.\n\n" + text
		)
		response = self._openai_client.chat.completions.create(
			model=self.config.model,
			temperature=self.config.temperature,
			max_tokens=self.config.max_output_tokens,
			messages=[
				{"role": "system", "content": system_prompt},
				{"role": "user", "content": user_prompt},
			],
		)
		content = response.choices[0].message.content if response.choices else ""
		return content or ""

	# ------------------------------ Fallback ------------------------------ #

	def _extractive_summarize(self, text: str, max_sentences: int = 6) -> str:
		"""
		Simple frequency-based extractive summarizer with deduplication.
		"""
		sentences = _split_into_sentences(text)
		if not sentences:
			return ""
		scored = _score_sentences_by_word_frequency(sentences)
		# Pick top sentences, keep original order
		top = sorted(range(len(sentences)), key=lambda i: scored.get(i, 0.0), reverse=True)
		selected_indices = sorted(top[: max_sentences * 2])  # pick extra for dedup pass
		selected = [sentences[i].strip() for i in selected_indices]
		deduped: List[str] = []
		seen: set[str] = set()
		for s in selected:
			key = s.lower()
			if key in seen:
				continue
			seen.add(key)
			deduped.append(s)
			if len(deduped) >= max_sentences:
				break
		if not deduped:
			deduped = sentences[: max_sentences]
		bullets = [f"- {s}" for s in deduped]
		return "\n".join(bullets)


# ---------------------------- Utilities (local) ---------------------------- #

_sentence_splitter = re.compile(r"(?<=[.!?])\s+(?=[A-Z0-9\(\[])|(?<=\n)\s*(?=[A-Z0-9\(\[])", re.VERBOSE)
_word_matcher = re.compile(r"[A-Za-z0-9]+")


def _split_into_sentences(text: str) -> List[str]:
	text = text.strip()
	if not text:
		return []
	rough = _sentence_splitter.split(text)
	sentences = [s.strip() for s in rough if len(s.strip()) >= 20]
	return sentences


def _score_sentences_by_word_frequency(sentences: List[str]) -> dict[int, float]:
	word_freq: dict[str, int] = {}
	for s in sentences:
		for w in _word_matcher.findall(s.lower()):
			if len(w) <= 2:
				continue
			word_freq[w] = word_freq.get(w, 0) + 1
	if not word_freq:
		return {i: 0.0 for i in range(len(sentences))}
	max_freq = max(word_freq.values())
	scores: dict[int, float] = {}
	for i, s in enumerate(sentences):
		score = 0.0
		for w in _word_matcher.findall(s.lower()):
			if len(w) <= 2:
				continue
			score += word_freq.get(w, 0) / max_freq
		scores[i] = score / max(1, len(s))
	return scores