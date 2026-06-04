"""RAG indexing utilities.

Documents are local text policy files.
Indexing is done in-process for reproducible grading.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
import re


@dataclass
class PolicyChunk:
    chunk_id: str
    text: str
    source: str
    policy_id: str


def extract_policy_id(text: str, fallback: str) -> str:
    match = re.search(r"Policy ID:\s*([A-Za-z0-9\-_]+)", text)
    return match.group(1) if match else fallback


def recursive_chunks(text: str, max_chars: int = 280, overlap: int = 40) -> list[str]:
    paragraphs = [p.strip() for p in text.split("\n\n") if p.strip()]
    chunks: list[str] = []
    current = ""

    for para in paragraphs:
        if len(current) + len(para) <= max_chars:
            current = f"{current}\n{para}".strip()
        else:
            if current:
                chunks.append(current)
            if len(para) <= max_chars:
                current = para
            else:
                for start in range(0, len(para), max_chars - overlap):
                    chunks.append(para[start : start + max_chars])
                current = ""

    if current:
        chunks.append(current)

    return chunks


def load_policy_chunks(docs_dir: str = "agent/rag/policy_docs") -> list[PolicyChunk]:
    base = Path(docs_dir)
    chunks: list[PolicyChunk] = []

    for path in sorted(base.glob("*.txt")):
        text = path.read_text().strip()
        policy_id = extract_policy_id(text, path.stem)

        for i, chunk in enumerate(recursive_chunks(text)):
            chunks.append(
                PolicyChunk(
                    chunk_id=f"{path.stem}-{i}",
                    text=chunk,
                    source=path.name,
                    policy_id=policy_id,
                )
            )

    return chunks
