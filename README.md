# Natural Language to SQL Agent

Ask a sales database a question in plain English. The agent writes the SQL, checks it, runs it with a read-only database role, and shows the answer, a chart, the rows and the query.

**Stack:** Python, LangChain, FastAPI, PostgreSQL, React (Recharts)

## How it works

```mermaid
flowchart LR
    Q[Question] --> M[LLM writes SQL]
    M --> G{SQL guard}
    G -- ok --> D[(PostgreSQL<br/>read-only role)]
    G -- rejected --> M
    D -- error --> M
    D -- rows --> A[LLM words the answer]
    A --> U[Answer, chart, table, SQL]
```

1. **Prompt** (`app/agent.py`): the model gets the table schemas and column comments, read live from the database, plus business definitions (what counts as revenue, for example) and example queries.
2. **Guard** (`app/sql_guard.py`): `sqlglot` parses the query. Only one `SELECT` over the five sales tables is allowed, and functions the parser doesn't know must be on an allowlist.
3. **Execution** (`app/database.py`): the query runs in a read-only transaction with a 5 second timeout, and at most 200 rows are returned.
4. **Retries:** if the guard or PostgreSQL rejects a query, the error message goes back to the model. It gets three attempts in total.
5. **Chart** (`frontend/src/chart.js`): dates become a line and labels become bars. Anything else is shown as a table.

### Safety

The guard gives early, readable errors, but the database is the real boundary. The app logs in as a role that has only `SELECT` on the five tables and cannot create temporary tables. The tests turn read-only mode off and confirm that writes still fail.

## Run it

You need Python 3.11+, Node 22+, an LLM API key, and PostgreSQL (from Docker or your own install).

```bash
git clone https://github.com/MChandrahas/nl-to-sql
cd nl-to-sql
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env             # then add your API key to .env

docker compose up -d --wait      # or point ADMIN_DATABASE_URL at your own PostgreSQL
python -m db.setup               # creates the nl_to_sql database, sample data and read-only role

cd frontend && npm install && npm run build && cd ..
uvicorn app.main:app
```

Open <http://127.0.0.1:8000>. For frontend development, run `npm run dev` in `frontend/` as well and use the address it prints.

`MODEL` in `.env` takes any `provider:model` that LangChain supports. The Anthropic and OpenAI packages are included.

## Tests

```bash
python -m pytest                 # needs the database, not an API key
cd frontend && npm test
```

## Evaluation

`evals/questions.sql` holds 50 questions, each with a hand-written query that gives the known answer. The data comes from a fixed random seed, so the answers are the same on every machine.

```bash
python -m evals.run              # calls the model 50 or more times, which costs money
python -m evals.run --check      # prints the known answers without using a model
```

A question passes when the agent's rows match the known answer. Row order, column names, column order and extra columns are ignored. Each run saves its SQL and results in `evals/results/`, so runs can be compared after a change.

**Score:** not measured yet.

## Limitations

- There is no login or rate limiting, so run it locally. Every question costs model tokens.
- Each question stands alone. Follow-ups such as "and for 2024?" don't work.
- The guard and prompt are written for this one schema. Another database needs its own table list, definitions and examples.
- The evaluation questions were written alongside the prompt, so they show whether changes help or hurt, not how well the agent handles questions from real users.
- Charts show one series. Results such as revenue by month and channel appear only as a table.
