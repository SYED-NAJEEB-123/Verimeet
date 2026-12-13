from abc import ABC, abstractmethod
import hashlib
import math
import re
from typing import TypeVar
from pydantic import BaseModel

T = TypeVar("T", bound=BaseModel)


# Domain concept clusters to give deterministic 64-d embeddings strong semantic signal
_CONCEPT_CLUSTERS: list[list[str]] = [
    ["launch", "release", "ship", "rollout", "deploy", "production", "go-live"],
    ["friday", "monday", "tuesday", "wednesday", "thursday", "deadline", "date", "week", "quarter", "q3", "q4"],
    ["budget", "cost", "spend", "price", "funding", "pricing", "dollar", "thousand", "k"],
    ["security", "audit", "soc2", "pentest", "vulnerability", "auth", "sso", "oauth", "compliance"],
    ["api", "migration", "database", "postgres", "schema", "endpoint", "backend", "v2"],
    ["mobile", "ios", "android", "frontend", "ui", "dashboard", "design"],
    ["hiring", "headcount", "contractor", "team", "engineer", "recruiting"],
    ["onboarding", "customer", "enterprise", "support", "sla", "billing"],
    ["cancel", "delay", "postpone", "pause", "defer", "drop", "reverse", "revert", "rollback"],
    ["approve", "confirm", "freeze", "lock", "finalize", "adopt", "mandatory"],
    ["test", "qa", "load", "benchmark", "latency", "performance", "coverage"],
    ["documentation", "runbook", "changelog", "spec", "readme", "guide"],
]


def compute_deterministic_embedding(text: str, dim: int = 64) -> list[float]:
    """Compute a normalized 64-dim vector combining concept axes and character/word hashing."""
    vec = [0.0] * dim
    tokens = re.findall(r"[a-z0-9]+", text.lower())
    if not tokens:
        return vec

    # First 16 dimensions encode high-level domain concept clusters
    token_set = set(tokens)
    for idx, keywords in enumerate(_CONCEPT_CLUSTERS):
        if idx >= 16:
            break
        hits = sum(1 for kw in keywords if kw in token_set or any(kw in t for t in tokens))
        if hits:
            vec[idx] += 2.0 * hits

    # Remaining dimensions encode unigram + bigram hashed features
    features = list(tokens) + [f"{tokens[i]}_{tokens[i+1]}" for i in range(len(tokens) - 1)]
    for feat in features:
        digest = hashlib.sha256(feat.encode("utf-8")).digest()
        bucket = 16 + (int.from_bytes(digest[:2], "big") % (dim - 16))
        sign = 1.0 if (digest[2] % 2 == 0) else -1.0
        vec[bucket] += sign

    norm = math.sqrt(sum(v * v for v in vec))
    if norm > 0:
        vec = [round(v / norm, 6) for v in vec]
    return vec


def cosine_similarity(a: list[float] | None, b: list[float] | None) -> float:
    if not a or not b or len(a) != len(b):
        return 0.0
    dot = sum(x * y for x, y in zip(a, b))
    na = math.sqrt(sum(x * x for x in a))
    nb = math.sqrt(sum(y * y for y in b))
    if na == 0 or nb == 0:
        return 0.0
    return dot / (na * nb)


def strip_json_fences(raw: str) -> str:
    text = raw.strip()
    if text.startswith("```"):
        text = re.sub(r"^```(?:json)?\s*", "", text, flags=re.IGNORECASE)
        text = re.sub(r"\s*```$", "", text)
    return text.strip()


class LLMProvider(ABC):
    """Abstract interface for JSON-structured LLM inference and embeddings."""

    @abstractmethod
    async def generate_json(
        self, prompt: str, schema: type[T], retries: int = 2
    ) -> T:
        """Execute prompt and return strictly validated Pydantic model."""

    async def embed(self, text: str) -> list[float]:
        """Return a 64-dim embedding vector for similarity/drift search."""
        return compute_deterministic_embedding(text, dim=64)
