from datetime import date, datetime
from decimal import Decimal

from app.database import connect, run_query
from app.sql_guard import check
from evals.run import load_cases, matches


def test_all_reference_queries_pass_the_guard_and_return_rows():
    cases = load_cases() + load_cases("holdout")
    assert len(load_cases()) == 50
    assert len({c["question"] for c in cases}) == 70
    with connect() as conn:
        for case in cases:
            assert run_query(conn, check(case["sql"]))["rows"], case["question"]


def test_matching_ignores_layout_but_not_values():
    expected = [["Web", Decimal("10.001")], ["Store", Decimal("5")]]
    assert matches(expected, [["Store", 1, 5.0], ["Web", 2, 10.0]])
    assert not matches(expected, [["Store", 10.0], ["Web", 5.0]])
    assert not matches(expected, [["Web", 10.0]])
    assert not matches([[3]], [[4]])
    assert matches([[date(2024, 1, 1)]], [[datetime(2024, 1, 1)]])
