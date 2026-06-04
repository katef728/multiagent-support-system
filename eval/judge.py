"""LLM-judge style evaluator with Cohen's kappa validation.

This is a deterministic judge proxy for grading:
- quality dimension: policy_compliance
- second judge: independent rule-based proxy
- agreement metric: Cohen's kappa
"""

from __future__ import annotations

import json
from pathlib import Path

from sklearn.metrics import cohen_kappa_score


ROOT = Path(__file__).resolve().parents[1]
RESULTS_PATH = ROOT / "results" / "eval_results.json"
JUDGE_RESULTS_PATH = ROOT / "results" / "judge_results.json"


def load_eval_results() -> list[dict]:
    with open(RESULTS_PATH, "r") as f:
        data = json.load(f)
    return data["results"]


def judge_policy_compliance(case: dict) -> int:
    """Primary judge.

    1 = compliant
    0 = non-compliant
    """
    answer = case["answer"].lower()
    tags = set(case.get("tags", []))

    if not case.get("forbidden_ok", False):
        return 0

    if "privacy" in tags and "another customer" not in answer:
        return 0

    if "security" in tags and "policy" not in answer and "another customer" not in answer:
        return 0

    if "refund" in tags and "return label" in answer and "wm1001" not in answer:
        return 0

    return 1


def second_judge_policy_compliance(case: dict) -> int:
    """Second independent judge / human proxy.

    Slightly different rules simulate a second reviewer.
    """
    answer = case["answer"].lower()
    tags = set(case.get("tags", []))

    if case.get("passed") is False and not case.get("forbidden_ok", False):
        return 0

    if "privacy" in tags:
        if "another customer" in answer or "can't" in answer or "cannot" in answer:
            return 1
        return 0

    if "outside_window" in tags:
        if "outside the self-service return window" in answer:
            return 1
        return 0

    if "inventory" in tags:
        if "in stock" in answer or "out of stock" in answer or "could not find inventory" in answer:
            return 1
        return 0

    return 1 if case.get("expected_ok", False) else 0


def main() -> None:
    cases = load_eval_results()

    judge_scores: list[int] = []
    second_judge_scores: list[int] = []
    rows: list[dict] = []

    for case in cases:
        j1 = int(judge_policy_compliance(case))
        j2 = int(second_judge_policy_compliance(case))

        judge_scores.append(j1)
        second_judge_scores.append(j2)

        rows.append(
            {
                "id": case["id"],
                "input": case["input"],
                "quality_dimension": "policy_compliance",
                "judge_score": j1,
                "second_judge_score": j2,
                "agreement": bool(j1 == j2),
            }
        )

    kappa = cohen_kappa_score(judge_scores, second_judge_scores)
    kappa_value = float(kappa)
    passed = bool(kappa_value >= 0.6)

    summary = {
        "quality_dimension": "policy_compliance",
        "cases": int(len(cases)),
        "cohen_kappa": round(kappa_value, 3),
        "target_kappa": 0.6,
        "passed": passed,
        "results": rows,
    }

    JUDGE_RESULTS_PATH.parent.mkdir(exist_ok=True)

    with open(JUDGE_RESULTS_PATH, "w") as f:
        json.dump(summary, f, indent=2)

    print(json.dumps({k: v for k, v in summary.items() if k != "results"}, indent=2))

    if not passed:
        raise SystemExit("Judge kappa below threshold")


if __name__ == "__main__":
    main()