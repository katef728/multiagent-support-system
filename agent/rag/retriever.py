"""Hybrid RAG retriever: vector retrieval + keyword retrieval + RRF fusion.

DEFAULT_TOP_K is intentionally configurable so the project can run
baseline-vs-optimized retrieval experiments:

- Baseline: DEFAULT_TOP_K = 1
- Optimized: DEFAULT_TOP_K = 3
"""

from __future__ import annotations

from collections import Counter
import math
import re

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from agent.rag.index import PolicyChunk, load_policy_chunks


DEFAULT_TOP_K = 3
DEFAULT_FETCH_K = 8
RRF_K = 60


class PolicyRetriever:
    def __init__(self, docs_dir: str = "agent/rag/policy_docs"):
        self.chunks: list[PolicyChunk] = load_policy_chunks(docs_dir)

        if not self.chunks:
            raise ValueError(f"No policy chunks found in {docs_dir}")

        self.vectorizer = TfidfVectorizer(stop_words="english")
        self.matrix = self.vectorizer.fit_transform([chunk.text for chunk in self.chunks])

    @staticmethod
    def _tokens(text: str) -> list[str]:
        return re.findall(r"[a-z0-9]+", text.lower())

    def _vector_retrieve(self, query: str, fetch_k: int = DEFAULT_FETCH_K) -> list[dict]:
        q = self.vectorizer.transform([query])
        scores = cosine_similarity(q, self.matrix).flatten()
        order = scores.argsort()[::-1][:fetch_k]

        return [
            {
                "chunk_id": self.chunks[i].chunk_id,
                "text": self.chunks[i].text,
                "source": self.chunks[i].source,
                "policy_id": self.chunks[i].policy_id,
                "score": float(scores[i]),
                "ranker": "vector",
            }
            for i in order
            if scores[i] > 0
        ]

    def _keyword_retrieve(self, query: str, fetch_k: int = DEFAULT_FETCH_K) -> list[dict]:
        q_tokens = Counter(self._tokens(query))
        scored: list[tuple[float, PolicyChunk]] = []

        for chunk in self.chunks:
            c_tokens = Counter(self._tokens(chunk.text))
            overlap = sum(min(q_tokens[token], c_tokens[token]) for token in q_tokens)

            if overlap:
                score = overlap / math.sqrt(max(1, len(c_tokens)))
                scored.append((score, chunk))

        scored.sort(key=lambda item: item[0], reverse=True)

        return [
            {
                "chunk_id": chunk.chunk_id,
                "text": chunk.text,
                "source": chunk.source,
                "policy_id": chunk.policy_id,
                "score": float(score),
                "ranker": "keyword",
            }
            for score, chunk in scored[:fetch_k]
        ]

    @staticmethod
    def _rrf_merge(
        result_lists: list[list[dict]],
        *,
        k: int = RRF_K,
        top_k: int = DEFAULT_TOP_K,
    ) -> list[dict]:
        scores: dict[str, float] = {}
        docs: dict[str, dict] = {}

        for results in result_lists:
            for rank, doc in enumerate(results, start=1):
                chunk_id = doc["chunk_id"]
                scores[chunk_id] = scores.get(chunk_id, 0.0) + 1.0 / (k + rank)
                docs[chunk_id] = doc

        merged = [{**docs[chunk_id], "rrf_score": score} for chunk_id, score in scores.items()]
        merged.sort(key=lambda doc: doc["rrf_score"], reverse=True)

        return merged[:top_k]

    def retrieve(self, query: str, top_k: int = DEFAULT_TOP_K) -> list[dict]:
        """Retrieve policy chunks relevant to the query.

        top_k can be changed during experiments:
        - top_k=1 for baseline
        - top_k=3 for optimized retrieval
        """
        vector_hits = self._vector_retrieve(query)
        keyword_hits = self._keyword_retrieve(query)

        return self._rrf_merge(
            [vector_hits, keyword_hits],
            top_k=top_k,
        )
