# Query Doctor

**Outcome:** Given a slow SQL query on a local DuckDB database, return a rewritten query that returns
identical results and runs at least 20% faster, verified automatically. If the query is already fine,
the correct output is "no change needed".

**Pass definition**
1. Result sets identical (order-insensitive unless the query has an ORDER BY).
2. Median runtime at least 20% lower over 5 timed runs after 1 warm-up run.
3. Already-optimal queries: verdict "no change needed" counts as a pass.

## Quick start (Stage 1 only so far)
```bash
git clone <repo> && cd query-doctor && python -m venv .venv && source .venv/bin/activate && pip install -r requirements.txt
export PYTHONPATH=src            # Windows PowerShell: $env:PYTHONPATH="src"
python scripts/setup_data.py 1   # generate TPC-H data (needs internet once)
python scripts/baseline.py       # time all 25 queries -> baselines.json
```
(The final README will collapse this to three commands.)
