# Natural Language to SQL Agent

Ask a sales database a question in plain English. The agent writes the SQL, checks it, runs it with a read-only database role, and shows the answer, a chart, the rows and the query.

**Stack:** Python, LangChain, FastAPI, PostgreSQL, React (Recharts)

With a free 9B model running on a laptop, it got **45 and 49 out of 50** test questions right in two runs, and **20 and 19 out of 20** on a separate set the prompt was never tuned on.

![The agent answering which five products made the most profit](docs/bar.png)

<details>
<summary>Another example: monthly revenue</summary>

![The agent answering what monthly revenue was in 2025](docs/line.png)

</details>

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

You need Python 3.11+, Node 22+, PostgreSQL (from Docker or your own install), and either an LLM API key or [LM Studio](https://lmstudio.ai).

```bash
git clone https://github.com/MChandrahas/nl-to-sql
cd nl-to-sql
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env             # then add your API key, or see below

docker compose up -d --wait      # or point ADMIN_DATABASE_URL at your own PostgreSQL
python -m db.setup               # creates the nl_to_sql database, sample data and read-only role

cd frontend && npm install && npm run build && cd ..
uvicorn app.main:app
```

Open <http://127.0.0.1:8000>. For frontend development, run `npm run dev` in `frontend/` as well and use the address it prints.

### Without an API key

Load `qwen3.5-9b` in LM Studio with a context length of 8192, start its server on port 1234, and use this in `.env` in place of the `MODEL` line:

```
MODEL=openai:qwen3.5-9b
OPENAI_BASE_URL=http://127.0.0.1:1234/v1
OPENAI_API_KEY=not-needed
ANSWER_REASONING_EFFORT=none
```

The last line stops the model from overthinking the final sentence, which could otherwise take minutes.

### Other models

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
python -m evals.run --holdout    # the 20 questions the prompt is never tuned on
python -m evals.run --check      # prints the known answers without using a model
```

A question passes when the agent's rows match the known answer. Row order, column names, column order and extra columns are ignored. Each run saves its SQL and results in `evals/results/`, so runs can be compared after a change.

### Score history

All 50 questions were rerun after each prompt change. The model is Qwen3.5-9B (Q4) with thinking on.

| Date | Version | 50 questions | 20 held-out questions |
|---|---|---|---|
| Dec 23 | First prompt | 42 | – |
| Dec 24 | First prompt, run again | 45 | 14, 17 |
| Dec 24 | Stricter rule about cancelled orders (**undone**) | 36 | – |
| Dec 24 | Narrower rule about cancelled orders, quarters as dates | 44 | – |
| Dec 24 | + counting rules | 48 | – |
| Dec 24 | + date and percentage rules (**current**) | 49, 45 | 20, 19 |

Two numbers are two runs of the same version.

- **The rerun caught a bad change.** The first rule about cancelled orders fixed 1 question and broke 10, mostly because the model began leaving them out of plain order counts too.
- **Scores move by 3 or 4 between identical runs,** so small differences in the 50 column prove little. The held-out set is the clearer sign: 31 of 40 answers were right before the changes and 39 of 40 after.
- LM Studio updated its engine between the two days, so the Dec 23 run is not strictly comparable with the rest.

The runs used LM Studio on a laptop (Intel Core Ultra 9 386H, integrated graphics) and took 11 to 16 minutes each on Dec 24. With thinking off, the first prompt got 36 of 50.

### What still goes wrong

The current version missed 6 answers across its two runs of the 50 questions, a different set each time:

- **Business rules (3):** profit margin worked out from sales instead of list price, cancelled orders left out of an order count, and a return rate that included orders not yet completed.
- **Wrong SQL logic (2):** results sorted by month instead of by count, and a date range that covered both years.
- **No working query after three attempts (1):** a running total over grouped data.

## Limitations

- There is no login or rate limiting, so run it locally. Every question costs model tokens.
- Each question stands alone. Follow-ups such as "and for 2024?" don't work.
- The guard and prompt are written for this one schema. Another database needs its own table list, definitions and examples.
- The prompt was tuned on the 50 questions, and the held-out 20 were written by the same author after seeing which of the 50 failed. Questions from real users will be harder.
- Charts show one series. Results such as revenue by month and channel appear only as a table.
