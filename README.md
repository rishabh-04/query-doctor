# Query Doctor

**An AI-powered SQL optimization agent that analyzes, rewrites, verifies and benchmarks SQL queries using Gemini and DuckDB.**

## 1. Outcome

Given a slow SQL query on a local DuckDB database, Query Doctor attempts to generate a rewritten query that:

- Produces identical results to the original query.
- Runs at least 20% faster based on measured execution time.
- Is automatically validated before being recommended.

If no reliable improvement is found, the agent rejects the rewrite or reports that no change is justified.

## 2. How It Works

1. **Input:** Accepts a query ID from the predefined query collection.
2. **Schema retrieval:** Retrieves database table and column information.
3. **Query analysis:** Inspects the original SQL execution plan using DuckDB EXPLAIN.
4. **AI reasoning:** Gemini analyzes the query and proposes an optimization.
5. **SQL validation:** SQLGlot checks that the generated SQL is a permitted SELECT query.
6. **Correctness verification:** Executes the original and rewritten queries and compares results using EXCEPT ALL in both directions.
7. **Performance evaluation:** Benchmarks both queries using one warm-up and at least five measured runs.
8. **Decision:** Recommends the rewrite only when equivalence is established and measured improvement reaches 20%.

## 3. Technology Stack

- **Language:** Python
- **Database:** DuckDB
- **LLM:** Google Gemini API
- **SQL parsing:** SQLGlot
- **Testing:** Pytest
- **Logging:** JSON Lines (JSONL)

## 4. Key Features

- AI-generated SQL optimization suggestions.
- Database schema and execution-plan retrieval.
- SQL safety validation.
- Duplicate-preserving result equivalence checks.
- Median-based performance benchmarking.
- Minimum benchmark sampling to reduce timing noise.
- Inconclusive classification for queries executing below 0.1 seconds.
- Structured logs recording inputs, plans, tool calls, outputs and execution times.

## 5. Phase 2 Improvements

### Bug identified: unreliable performance measurements

Initial experiments showed that queries executing in approximately 35 milliseconds could report small percentage improvements based on only two measurements and zero warm-ups.

These differences were not sufficiently reliable to support optimization claims.

**Fix:** Enforced at least one warm-up and five measured runs, regardless of lower user-supplied values.

### Feature added: inconclusive benchmark classification

Queries with original or candidate execution times below 0.1 seconds are classified as `inconclusive`, rather than being presented as verified optimizations.

This prevents the agent from making misleading performance claims based on very small timing differences.

## 6. Evaluation

- Evaluated 25 distinct SQL queries from the query collection.
- Recorded 30 final-output events, including individual reruns.
- Verified result equivalence using bidirectional EXCEPT ALL comparisons.
- Added seven automated tests covering SQL validation, equivalence, duplicate handling and benchmark sampling.

Run the tests:

```bash
python -m pytest -q
```

## 7. Setup and Execution

### Prerequisites

- Python 3.10+
- Git
- Internet connection for initial dataset setup and Gemini API access

### Installation

Clone the repository and enter its directory:

```bash
git clone <your-repository-url>
cd query-doctor
```

Create and activate a virtual environment, then install dependencies:

```bash
python -m venv .venv
```

Windows PowerShell:

```powershell
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

macOS/Linux:

```bash
source .venv/bin/activate
pip install -r requirements.txt
```

### Configuration

Create a `.env` file in the project root:

```env
GEMINI_API_KEY=your_api_key_here
```

Never commit API keys or credentials.

### Prepare the database

```bash
python scripts/setup_data.py 1
```

### Run the agent

Windows PowerShell:

```powershell
$env:PYTHONPATH="src"
python scripts/run_agent.py --query anti_a06 --runs 2 --warmups 0
```

Evaluate all queries:

```powershell
python scripts/run_agent.py --all --runs 1 --warmups 0
```

The agent enforces a minimum of five measured runs and one warm-up internally.

### Run automated tests

```bash
python -m pytest -q
```

## 8. Logging

Execution logs are stored in:

```text
runs/agent.jsonl
```

Each run records:

- Query ID and input SQL.
- Execution plan and agent plan.
- Tool calls, arguments and outputs.
- Benchmark measurements.
- Final decision and elapsed time.

These logs support debugging, performance analysis and evaluation.

## 9. Limitations

- Performance measurements depend on the local machine and database state.
- Very fast queries are classified as inconclusive.
- SQL result comparison currently uses order-insensitive equivalence; preservation of ORDER BY semantics requires additional validation.
- The agent depends on Gemini API availability and network connectivity.
- A successful equivalence check does not guarantee an improvement in every production environment.

## 10. Future Improvements

- Support for additional SQL dialects and database engines.
- More robust benchmark confidence analysis.
- ORDER BY-aware result verification.
- Query-plan-based optimization recommendations.
- Expanded automated and integration testing.

---

**Query Doctor:** An AI agent that doesn't just suggest SQL optimizations—it verifies correctness and measures performance before recommending them.