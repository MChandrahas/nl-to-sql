"""Reject anything that is not one plain SELECT over the sales tables.

This is the first line of defence and gives the model a useful error to fix.
The security boundary is the database: the app connects as a role that only has
SELECT on these tables (see db/setup.py).
"""
import sqlglot
from sqlglot import exp

TABLES = {"customers", "products", "orders", "order_items", "returns"}
FORBIDDEN_NODES = (exp.DML, exp.DDL, exp.Command, exp.Into, exp.Lock)
# Unknown functions (sqlglot parses them as Anonymous) must be on this list.
EXTRA_FUNCTIONS = {
    "age", "date_part", "make_date", "to_date", "percent_rank", "cume_dist",
    "regr_slope", "regr_intercept", "regr_r2", "width_bucket", "isfinite",
    "justify_days", "justify_interval", "btrim", "div", "mod", "power", "trunc",
}


class UnsafeSQL(ValueError):
    pass


def check(query: str) -> str:
    """Return the query without a trailing semicolon, or raise UnsafeSQL."""
    try:
        statements = [s for s in sqlglot.parse(query, dialect="postgres") if s is not None]
    except sqlglot.errors.SqlglotError as e:
        raise UnsafeSQL(f"Could not parse the SQL: {e}") from e
    if len(statements) != 1:
        raise UnsafeSQL("Write exactly one statement.")
    tree = statements[0]
    if not isinstance(tree, (exp.Select, exp.SetOperation)):
        raise UnsafeSQL("Only SELECT queries are allowed.")

    # exp.Query covers SELECT itself, which newer sqlglot versions class as DML.
    for node in tree.find_all(*FORBIDDEN_NODES):
        if not isinstance(node, exp.Query):
            raise UnsafeSQL(f"{node.key.upper()} is not allowed in a query.")

    ctes = {cte.alias.lower() for cte in tree.find_all(exp.CTE)}
    if any(name.startswith("pg_") or name == "information_schema" for name in ctes):
        raise UnsafeSQL("CTE names may not start with pg_.")
    for table in tree.find_all(exp.Table):
        if isinstance(table.this, exp.Func):
            continue  # e.g. generate_series(); checked with the functions below
        name = table.name.lower()
        if table.catalog or table.db.lower() not in ("", "public") or name not in TABLES | ctes:
            raise UnsafeSQL(f"Table {table.sql(dialect='postgres')} is not available. Use only: {', '.join(sorted(TABLES))}.")
    for func in tree.find_all(exp.Anonymous):
        if func.name.lower() not in EXTRA_FUNCTIONS:
            raise UnsafeSQL(f"Function {func.name}() is not allowed.")
    return query.strip().rstrip(";").rstrip()
