"""These need the seeded database (python -m db.setup) but no API key."""
import psycopg
import pytest
from dotenv import load_dotenv
from fastapi.testclient import TestClient
from langchain_core.language_models import GenericFakeChatModel

load_dotenv()

from app import agent, database
from app.main import app, model_dependency


class ScriptedModel(GenericFakeChatModel):
    """Replies with fixed text and records what it was sent."""
    seen: list = []

    def _generate(self, messages, *args, **kwargs):
        self.seen.append(list(messages))
        return super()._generate(messages, *args, **kwargs)


def scripted(*replies):
    return ScriptedModel(messages=iter(replies), seen=[])


def sql(query):
    return f"```sql\n{query}\n```"


def test_retry_sends_the_database_error_back():
    model = scripted(sql("SELECT nme FROM customers"), sql("SELECT COUNT(*) FROM customers"))
    result = agent.generate_and_run("How many customers?", model)
    assert result["rows"] == [[300]]
    assert 'column "nme" does not exist' in result["failures"][0]["error"]
    assert 'column "nme" does not exist' in model.seen[1][-1].content


def test_unsafe_sql_is_never_run():
    model = scripted(*[sql("DELETE FROM returns")] * 3)
    with pytest.raises(agent.CannotAnswer, match="3 attempts"):
        agent.generate_and_run("Delete all returns", model)
    with database.connect() as conn:
        assert conn.execute("SELECT COUNT(*) FROM returns").fetchone()[0] > 0


def test_large_results_are_cut_off():
    result = agent.generate_and_run("List orders", scripted(sql("SELECT order_id FROM orders")))
    assert len(result["rows"]) == database.MAX_ROWS and result["truncated"]


def test_schema_text_has_comments_and_foreign_keys():
    text = database.schema_text()
    assert "customer_id integer -> customers" in text
    assert "Fraction off" in text


@pytest.mark.parametrize("statement", [
    "DELETE FROM returns", "CREATE TABLE x (a int)", "CREATE TEMP TABLE x (a int)", "UPDATE products SET list_price = 0",
])
def test_role_cannot_write_even_with_read_only_mode_off(statement):
    with database.connect() as conn:
        conn.read_only = False
        conn.execute("SET TRANSACTION READ WRITE")
        with pytest.raises(psycopg.errors.InsufficientPrivilege):
            conn.execute(statement)


@pytest.fixture
def client():
    yield TestClient(app)
    app.dependency_overrides.clear()


def test_api_returns_answer_and_json_safe_rows(client):
    app.dependency_overrides[model_dependency] = lambda: scripted(
        sql("SELECT MAX(order_date) AS last, MAX(list_price) AS price, 'NaN'::float8 AS bad FROM orders, products"), "Done.")
    body = client.post("/api/ask", json={"question": "Latest order?"}).json()
    assert body["answer"] == "Done."
    assert body["rows"] == [["2025-12-31", 1399.0, None]]


def test_api_errors(client):
    app.dependency_overrides[model_dependency] = lambda: scripted("CANNOT_ANSWER: No weather data.")
    response = client.post("/api/ask", json={"question": "Weather?"})
    assert (response.status_code, response.json()["detail"]) == (422, "No weather data.")
    assert client.post("/api/ask", json={"question": ""}).status_code == 422


def test_rows_are_returned_even_if_wording_the_answer_fails():
    result = agent.answer("How many customers?", scripted(sql("SELECT COUNT(*) FROM customers")))  # no second reply
    assert result["rows"] == [[300]] and "summary could not be written" in result["answer"]
