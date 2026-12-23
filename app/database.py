import math
import os
from functools import lru_cache

import psycopg

MAX_ROWS = 200


def connect() -> psycopg.Connection:
    conn = psycopg.connect(os.environ["DATABASE_URL"], connect_timeout=5, options="-c statement_timeout=5000")
    conn.read_only = True
    return conn


def _plain(value):
    # JSON has no NaN or Infinity.
    if value is not None and not isinstance(value, (str, bool, int)):
        try:
            return value if math.isfinite(value) else None
        except TypeError:
            pass
    return value


def run_query(conn: psycopg.Connection, query: str) -> dict:
    """Run a query that sql_guard has checked. A server-side cursor means a huge
    result is never loaded into memory, only the first MAX_ROWS rows."""
    with conn.transaction(), conn.cursor(name="result") as cur:
        cur.execute(query)
        rows = cur.fetchmany(MAX_ROWS + 1)
        return {
            "columns": [c.name for c in cur.description],
            "rows": [[_plain(v) for v in row] for row in rows[:MAX_ROWS]],
            "truncated": len(rows) > MAX_ROWS,
        }


@lru_cache
def schema_text() -> str:
    """Describe the tables for the model, including the column comments."""
    with connect() as conn:
        columns = conn.execute("""
            SELECT c.relname, obj_description(c.oid), a.attname, format_type(a.atttypid, a.atttypmod),
                   col_description(c.oid, a.attnum),
                   (SELECT confrelid::regclass::text FROM pg_constraint
                    WHERE contype = 'f' AND conrelid = c.oid AND conkey = ARRAY[a.attnum])
            FROM pg_class c JOIN pg_attribute a ON a.attrelid = c.oid
            WHERE c.relnamespace = 'public'::regnamespace AND c.relkind = 'r'
              AND a.attnum > 0 AND NOT a.attisdropped
            ORDER BY c.relname, a.attnum""").fetchall()
    lines, current = [], None
    for table, table_note, column, type_, note, references in columns:
        if table != current:
            current = table
            lines.append(f"\n{table}" + (f" -- {table_note}" if table_note else ""))
        lines.append(f"  {column} {type_}" + (f" -> {references}" if references else "") + (f" -- {note}" if note else ""))
    return "\n".join(lines).strip()
