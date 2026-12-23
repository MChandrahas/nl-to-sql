import pytest

from app.sql_guard import UnsafeSQL, check


@pytest.mark.parametrize("query", [
    "SELECT name FROM customers;",
    "WITH t AS (SELECT customer_id FROM orders) SELECT COUNT(*) FROM t",
    "SELECT 1 FROM orders UNION ALL SELECT 2 FROM public.returns",
    "SELECT d::date FROM generate_series('2024-01-01'::date, '2024-03-01', interval '1 month') AS d",
    "SELECT DATE_TRUNC('month', order_date), COUNT(*) FROM orders GROUP BY 1",
    "SELECT name FROM customers WHERE name = 'x; DROP TABLE orders'",
    "SELECT RANK() OVER (ORDER BY list_price), PERCENTILE_CONT(0.5) WITHIN GROUP (ORDER BY list_price) FROM products GROUP BY list_price",
    "SELECT EXTRACT(year FROM order_date), TO_CHAR(order_date, 'YYYY-MM') FROM orders",
])
def test_allows_reads(query):
    assert check(query) == query.rstrip(";")


@pytest.mark.parametrize("query", [
    "",
    "not sql at all (",
    "DELETE FROM orders",
    "UPDATE products SET list_price = 0",
    "DROP TABLE orders",
    "TRUNCATE orders",
    "COPY orders TO '/tmp/x'",
    "SET statement_timeout = 0",
    "SELECT 1; DROP TABLE orders",
    "WITH d AS (DELETE FROM orders RETURNING *) SELECT * FROM d",
    "SELECT * INTO copy_of_orders FROM orders",
    "SELECT * FROM orders FOR UPDATE",
    "SELECT * FROM pg_shadow",
    "SELECT * FROM pg_catalog.pg_roles",
    "SELECT * FROM information_schema.tables",
    "SELECT * FROM (WITH pg_roles AS (SELECT 1) SELECT * FROM pg_roles) a, pg_roles",
    "SELECT pg_sleep(60)",
    "SELECT pg_read_file('/etc/passwd')",
    "SELECT * FROM pg_ls_dir('/')",
    "SELECT set_config('statement_timeout', '0', false)",
    "SELECT * FROM dblink('host=x', 'SELECT 1') AS t(a int)",
    "SELECT query_to_xml('SELECT 1', true, true, '')",
    "EXPLAIN ANALYZE SELECT * FROM orders",
])
def test_blocks_everything_else(query):
    with pytest.raises(UnsafeSQL):
        check(query)
