"""Small, auditable runbook index with lexical or optional semantic retrieval."""

import math
import re
from collections import Counter
from dataclasses import dataclass
from pathlib import Path
from typing import Callable

from app.schemas.incident_schema import RunbookSource

RUNBOOK_DIR = Path(__file__).resolve().parents[1] / "runbooks"
_STOP = {"a", "an", "the", "and", "in", "of", "to", "for", "is", "error", "warn", "warning", "info", "debug", "redacted", "email"}


@dataclass(frozen=True)
class Runbook:
    """One short, synthetic troubleshooting guide."""

    id: str
    title: str
    text: str


def load_runbooks(directory: Path = RUNBOOK_DIR) -> list[Runbook]:
    """Load deterministic Markdown documents, one indexed unit per runbook."""
    runbooks = []
    for path in sorted(directory.glob("*.md")):
        title, _, text = path.read_text(encoding="utf-8").strip().partition("\n")
        if text.strip():
            runbooks.append(Runbook(path.stem, title.lstrip("# ").strip(), text.strip()))
    return runbooks


def tokenize(text: str) -> list[str]:
    """Return normalized useful words for local lexical retrieval."""
    return [word for word in re.findall(r"[a-z0-9]+", text.lower()) if word not in _STOP and len(word) > 1]


def cosine(a: list[float], b: list[float]) -> float:
    """Calculate cosine similarity with zero-vector protection."""
    if len(a) != len(b):
        raise ValueError("Embedding dimensions differ")
    denominator = math.sqrt(sum(x*x for x in a) * sum(y*y for y in b))
    return max(0.0, min(1.0, sum(x*y for x, y in zip(a, b)) / denominator)) if denominator else 0.0


class RunbookRetriever:
    """Rank runbooks with TF-IDF cosine or a provided embedding function."""

    def __init__(self, runbooks: list[Runbook] | None = None):
        self.runbooks = load_runbooks() if runbooks is None else runbooks
        self.documents = [tokenize(f"{book.title} {book.text}") for book in self.runbooks]
        frequencies = Counter(word for doc in self.documents for word in set(doc))
        self.vocabulary = sorted(frequencies)
        self.idf = {word: math.log((1 + len(self.documents))/(1 + count)) + 1 for word, count in frequencies.items()}
        self.vectors = [self._vector(doc) for doc in self.documents]

    def _vector(self, words: list[str]) -> list[float]:
        counts = Counter(words)
        return [math.log1p(counts[word]) * self.idf[word] for word in self.vocabulary]

    def retrieve(self, query: str, top_k: int = 3, embed: Callable[[list[str]], list[list[float]]] | None = None) -> list[RunbookSource]:
        """Return ranked sources; lexical zero matches are never fabricated."""
        if not self.runbooks:
            return []
        if embed:
            vectors = embed([query] + [f"{b.title}\n{b.text}" for b in self.runbooks])
            if len(vectors) != 1 + len(self.runbooks):
                raise ValueError("Unexpected embedding count")
            scores = [cosine(vectors[0], vector) for vector in vectors[1:]]
            threshold = 0.25
        else:
            vector = self._vector(tokenize(query))
            scores = [cosine(vector, doc) for doc in self.vectors]
            threshold = 0.03
        ranked = sorted(zip(self.runbooks, scores), key=lambda item: (-item[1], item[0].id))
        return [RunbookSource(id=book.id, title=book.title, excerpt=book.text, score=round(score, 4))
                for book, score in ranked if score > threshold][:top_k]
