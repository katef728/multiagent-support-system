from agent.rag.retriever import PolicyRetriever


def test_rag_retrieves_privacy_policy():
    retriever = PolicyRetriever()
    docs = retriever.retrieve("refund another customer order", top_k=2)
    assert docs
    assert any("privacy" in d["policy_id"] or "refund" in d["policy_id"] for d in docs)
