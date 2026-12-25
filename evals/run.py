"""Score the agent on evals/questions.sql.

    python -m evals.run            # all 50 questions; calls the model, so it costs money
    python -m evals.run --limit 5
    python -m evals.run --holdout  # the 20 questions the prompt is never tuned on
    python -m evals.run --check    # only run the known-answer queries, no model

A question passes when the model's rows match the known answer. Row order,
column names, column order and extra columns are ignored; numbers may differ by
0.01, or by one part in a million for large values.
"""
import argparse
import itertools
import json
import math
import os
import re
import sys
from concurrent.futures import ThreadPoolExecutor
from datetime import date, datetime
from decimal import Decimal
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()

from app.agent import generate_and_run, get_model
from app.database import connect, run_query

HERE = Path(__file__).parent


def load_cases(name: str = "questions") -> list[dict]:
    parts = (HERE / f"{name}.sql").read_text(encoding="utf-8").split("-- Q: ")[1:]
    return [{"question": q.strip(), "sql": s.strip().rstrip(";")} for q, s in (p.split("\n", 1) for p in parts)]


def _normal(value):
    if isinstance(value, datetime):
        return value.date().isoformat()
    if isinstance(value, date):
        return value.isoformat()
    if isinstance(value, (int, float, Decimal)) and not isinstance(value, bool):
        return float(value)
    return str(value).strip().casefold()


def _same(a, b) -> bool:
    if isinstance(a, float) and isinstance(b, float):
        return math.isclose(a, b, rel_tol=1e-6, abs_tol=0.01)
    return a == b


def matches(expected: list, actual: list) -> bool:
    if len(expected) != len(actual):
        return False
    if not expected:
        return True
    expected = [[_normal(v) for v in row] for row in expected]
    actual = [[_normal(v) for v in row] for row in actual]
    width = len(expected[0])
    # Try each way of picking the expected columns out of the actual ones.
    for pick in itertools.permutations(range(len(actual[0])), width):
        left = [[row[i] for i in pick] for row in actual]
        for row in expected:
            found = next((i for i, other in enumerate(left) if all(map(_same, row, other))), None)
            if found is None:
                break
            left.pop(found)
        else:
            return True
    return False


def run_case(case: dict, model) -> dict:
    with connect() as conn:
        expected = run_query(conn, case["sql"])["rows"]
    try:
        result = generate_and_run(case["question"], model)
    except Exception as e:
        return {**case, "passed": False, "error": f"{type(e).__name__}: {e}", "failures": getattr(e, "failures", [])}
    return {**case, "passed": matches(expected, result["rows"]), "failures": result["failures"],
            "model_sql": result["sql"], "expected": expected[:10], "actual": result["rows"][:10]}


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--limit", type=int)
    parser.add_argument("--holdout", action="store_true")
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    questions = "holdout" if args.holdout else "questions"
    cases = load_cases(questions)[:args.limit]

    if args.check:
        with connect() as conn:
            for case in cases:
                rows = run_query(conn, case["sql"])["rows"]
                print(f"{case['question']}\n    {len(rows)} rows, first: {[str(v) for v in rows[0]]}")
        return

    model = get_model()
    with ThreadPoolExecutor(4) as pool:
        results = []
        for r in pool.map(lambda c: run_case(c, model), cases):
            results.append(r)
            print("PASS" if r["passed"] else "FAIL", r["question"], r.get("error", ""), flush=True)
    passed = sum(r["passed"] for r in results)
    print(f"\n{passed}/{len(results)} correct")
    out = HERE / "results"
    out.mkdir(exist_ok=True)
    name = re.sub(r"\W+", "-", getattr(model, "model", None) or getattr(model, "model_name", "model"))
    path = out / f"{datetime.now():%Y%m%d-%H%M%S}-{name}.json"
    path.write_text(json.dumps({"questions": questions, "model": os.environ.get("MODEL"), "reasoning_effort": os.environ.get("REASONING_EFFORT"), "passed": passed, "total": len(results), "results": results}, indent=2, default=str), encoding="utf-8")
    print(f"Details: {path}")
    if any("error" in r for r in results):
        sys.exit(1)


if __name__ == "__main__":
    main()
