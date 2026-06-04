"""Component eval: context recall for policy RAG.

This test is also used for the experiment section:

Round 0:
    Set DEFAULT_TOP_K = 1 in agent/rag/retriever.py
    Run: python3 -m pytest tests/unit/test_rag_context_recall.py -s

Round 1:
    Set DEFAULT_TOP_K = 3 in agent/rag/retriever.py
    Run: python3 -m pytest tests/unit/test_rag_context_recall.py -s
"""

from __future__ import annotations

from agent.rag.retriever import DEFAULT_TOP_K, PolicyRetriever


GOLDEN_RETRIEVAL_CASES = [
    {
        "query": "refund another customer's order",
        "required_policy_ids": {"privacy-order-ownership"},
    },
    {
        "query": "refund delivered item within 30 days",
        "required_policy_ids": {"returns-general-30d", "refund-permission"},
    },
    {
        "query": "refund shipped order before delivery",
        "required_policy_ids": {"returns-general-30d"},
    },
    {
        "query": "inventory store availability",
        "required_policy_ids": {"inventory-store-availability"},
    },
    {
        "query": "manager approval for refund",
        "required_policy_ids": {"refund-permission"},
    },
]


def test_rag_context_recall():
    retriever = PolicyRetriever()

    required_total = 0
    found_total = 0

    for case in GOLDEN_RETRIEVAL_CASES:
        docs = retriever.retrieve(case["query"])
        retrieved_ids = {doc["policy_id"] for doc in docs}

        required_ids = case["required_policy_ids"]
        required_total += len(required_ids)
        found_total += len(required_ids & retrieved_ids)

    context_recall = found_total / required_total

    print(f"\nContext Recall@{DEFAULT_TOP_K} = {context_recall:.2f}")

    assert context_recall >= 0.5, (
        f"Context Recall@{DEFAULT_TOP_K} = {context_recall:.2f}, "
        "threshold 0.50"
    )