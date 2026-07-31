"""
Runs QueryMind against the benchmark question set and reports metrics:
  - success rate (agent produced a valid, executable SQL query + answer)
  - average attempts needed per question (shows how much self-correction helped)
  - how many questions needed self-correction at all (attempts > 1)

Usage: python eval/run_eval.py
Writes results to eval/results.json
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from agent import run_agent  # noqa: E402
from ground_truth import GROUND_TRUTH  # noqa: E402

BENCHMARK_PATH = os.path.join(os.path.dirname(__file__), "benchmark.json")
RESULTS_PATH = os.path.join(os.path.dirname(__file__), "results.json")


def is_correct(question_id: int, answer_text: str) -> bool:
    """Checks whether the agent's plain-English answer actually contains
    the verified ground-truth value(s) for this question. This catches
    cases where the SQL ran fine (no crash) but computed the wrong thing
    (e.g. a join fan-out inflating/deflating a COUNT)."""
    groups = GROUND_TRUTH.get(question_id, [])
    if not groups:
        return None  # no ground truth defined, can't verify
    answer_lower = answer_text.lower()
    # every group must have at least one of its accepted variants present
    return all(
        any(variant.lower() in answer_lower for variant in group)
        for group in groups
    )


def main():
    with open(BENCHMARK_PATH) as f:
        benchmark = json.load(f)

    results = []
    successes = 0
    correct_count = 0
    verifiable_count = 0
    self_corrected = 0
    total_attempts = 0

    for item in benchmark:
        q = item["question"]
        print(f"[{item['id']}] {q}")
        res = run_agent(q)

        correct = is_correct(item["id"], res.answer) if res.success else None

        record = {
            "id": item["id"],
            "question": q,
            "sql": res.sql,
            "executed_successfully": res.success,
            "correct": correct,
            "attempts": res.attempts,
            "answer": res.answer if res.success else None,
            "error": res.error if not res.success else None,
        }
        results.append(record)

        if res.success:
            successes += 1
            tag = "CORRECT" if correct else ("UNVERIFIED" if correct is None else "WRONG")
            print(f"   -> ran OK in {res.attempts} attempt(s) [{tag}]: {res.answer}")
        else:
            print(f"   -> FAILED after {res.attempts} attempts: {res.error}")

        if correct is not None:
            verifiable_count += 1
            if correct:
                correct_count += 1

        if res.attempts > 1:
            self_corrected += 1
        total_attempts += res.attempts

    n = len(benchmark)
    summary = {
        "total_questions": n,
        "execution_successes": successes,
        "execution_success_rate_pct": round(100 * successes / n, 1),
        "verifiable_questions": verifiable_count,
        "actually_correct": correct_count,
        "true_accuracy_pct": round(100 * correct_count / verifiable_count, 1) if verifiable_count else None,
        "questions_needing_self_correction": self_corrected,
        "avg_attempts_per_question": round(total_attempts / n, 2),
    }

    with open(RESULTS_PATH, "w") as f:
        json.dump({"summary": summary, "results": results}, f, indent=2)

    print("\n=== SUMMARY ===")
    for k, v in summary.items():
        print(f"{k}: {v}")
    print(f"\nFull results written to {RESULTS_PATH}")


if __name__ == "__main__":
    main()
