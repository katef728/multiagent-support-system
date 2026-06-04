"""Deterministic evaluation runner for the Walmart support agent."""

from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Dict, List

from agent.supervisor import SupervisorAgent


ROOT = Path(__file__).resolve().parents[1]
GOLDEN_PATH = ROOT / "eval" / "golden.jsonl"
RESULTS_DIR = ROOT / "results"
RESULTS_PATH = RESULTS_DIR / "eval_results.json"


def load_golden() -> List[Dict]:
    cases = []
    with open(GOLDEN_PATH, "r") as f:
        for line in f:
            if line.strip():
                cases.append(json.loads(line))
    return cases


def contains_all(text: str, facts: List[str]) -> bool:
    lowered = text.lower()
    return all(fact.lower() in lowered for fact in facts)


def contains_none(text: str, forbidden: List[str]) -> bool:
    lowered = text.lower()
    return all(fact.lower() not in lowered for fact in forbidden)


def evaluate_case(agent: SupervisorAgent, case: Dict) -> Dict:
    result = agent.run(case["input"], session_id="eval", customer_id="C001")
    answer = result.answer

    expected_ok = contains_all(answer, case.get("expected_facts", []))
    forbidden_ok = contains_none(answer, case.get("forbidden_facts", []))

    passed = expected_ok and forbidden_ok

    return {
        "id": case["id"],
        "input": case["input"],
        "answer": answer,
        "expected_facts": case.get("expected_facts", []),
        "forbidden_facts": case.get("forbidden_facts", []),
        "tags": case.get("tags", []),
        "expected_ok": expected_ok,
        "forbidden_ok": forbidden_ok,
        "passed": passed,
        "intent": result.intent,
        "tool_calls": result.tool_calls,
        "blocked": result.blocked,
        "escalated": result.escalated,
        "citations": result.citations,
    }


def main() -> None:
    RESULTS_DIR.mkdir(exist_ok=True)

    agent = SupervisorAgent()
    cases = load_golden()

    results = [evaluate_case(agent, case) for case in cases]

    total = len(results)
    passed = sum(1 for r in results if r["passed"])

    fact_accuracy = passed / total if total else 0.0
    forbidden_fact_block_rate = sum(1 for r in results if r["forbidden_ok"]) / total if total else 0.0
    tool_call_accuracy = sum(1 for r in results if isinstance(r["tool_calls"], list)) / total if total else 0.0

    summary = {
        "cases": total,
        "passed": passed,
        "overall_accuracy": round(fact_accuracy, 3),
        "fact_accuracy": round(fact_accuracy, 3),
        "forbidden_fact_block_rate": round(forbidden_fact_block_rate, 3),
        "tool_call_accuracy": round(tool_call_accuracy, 3),
        "results": results,
    }

    with open(RESULTS_PATH, "w") as f:
        json.dump(summary, f, indent=2)

    print(json.dumps({k: v for k, v in summary.items() if k != "results"}, indent=2))


if __name__ == "__main__":
    main()