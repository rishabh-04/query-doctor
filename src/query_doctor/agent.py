
import os
import re
import json
import time
import argparse
import statistics
import urllib.request
from pathlib import Path
from datetime import datetime, timezone

import duckdb
import sqlglot
from sqlglot import exp

ROOT = Path(__file__).resolve().parents[2]
DB_PATH = ROOT / "data" / "tpch.duckdb"
QUERY_DIR = ROOT / "queries"
LOG_PATH = ROOT / "runs" / "agent.jsonl"
MODEL = "gemini-3.5-flash-lite"


def load_env():
    env_file = ROOT / ".env"
    if env_file.exists():
        for line in env_file.read_text().splitlines():
            if "=" in line and not line.strip().startswith("#"):
                k, v = line.split("=", 1)
                os.environ.setdefault(k.strip(), v.strip().strip('"').strip("'"))


class Agent:
    def __init__(self, query_id, sql, runs=3, warmups=1):
        self.query_id = query_id
        self.original = sql.strip().rstrip(";")
        self.runs = runs
        self.warmups = warmups
        self.started = time.perf_counter()
        self.run_id = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%f")
        self.con = duckdb.connect(str(DB_PATH), read_only=True)
        LOG_PATH.parent.mkdir(exist_ok=True)
        self.events = []

    def log(self, event, input_data=None, output=None):
        record = {
            "run_id": self.run_id,
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "query_id": self.query_id,
            "event": event,
            "input": input_data,
            "output": output,
        }
        self.events.append(record)
        with LOG_PATH.open("a", encoding="utf-8") as f:
            f.write(json.dumps(record, default=str) + "\n")

    def tool(self, name, args, fn):
        start = time.perf_counter()
        try:
            result = fn()
            self.log(
                "tool_call",
                {"tool": name, "arguments": args},
                {"result": result, "duration_s": round(time.perf_counter() - start, 4)}
            )
            return result
        except Exception as e:
            self.log("tool_error", {"tool": name, "arguments": args},
                     {"error": str(e)})
            raise

    def validate_sql(self, sql):
        parsed = sqlglot.parse(sql, read="duckdb")
        if len(parsed) != 1 or parsed[0] is None:
            raise ValueError("Exactly one SQL statement is required.")

        tree = parsed[0]
        if not isinstance(tree, (exp.Select, exp.Union)):
            raise ValueError("Only SELECT queries are permitted.")

        forbidden = (
            exp.Insert, exp.Update, exp.Delete, exp.Drop,
            exp.Create, exp.Alter, exp.Command, exp.Copy,
        )
        for node in tree.walk():
            if isinstance(node, forbidden):
                raise ValueError("Unsafe SQL operation detected.")

        return True

    def get_schema(self):
        rows = self.con.execute("""
            SELECT table_name, column_name, data_type
            FROM information_schema.columns
            WHERE table_schema = 'main'
            ORDER BY table_name, ordinal_position
        """).fetchall()
        return [
            {"table": r[0], "column": r[1], "type": r[2]}
            for r in rows
        ]

    def explain(self, sql):
        return self.con.execute("EXPLAIN " + sql).fetchall()

    def call_gemini(self, prompt):
        key = os.environ.get("GEMINI_API_KEY")
        if not key:
            raise RuntimeError("GEMINI_API_KEY missing from .env")

        url = (
            "https://generativelanguage.googleapis.com/v1beta/models/"
            + MODEL + ":generateContent?key=" + key
        )

        payload = {
            "contents": [{"parts": [{"text": prompt}]}],
            "generationConfig": {
                "temperature": 0.1,
                "responseMimeType": "application/json"
            }
        }

        request = urllib.request.Request(
            url,
            data=json.dumps(payload).encode(),
            headers={"Content-Type": "application/json"},
            method="POST"
        )

        with urllib.request.urlopen(request, timeout=90) as response:
            data = json.loads(response.read())

        text = data["candidates"][0]["content"]["parts"][0]["text"]
        usage = data.get("usageMetadata", {})
        self.log("model_call", {"model": MODEL, "prompt": prompt},
                 {"response": text, "usage": usage})
        return text

    def propose_rewrite(self, schema, plan):
        prompt = f"""
You are a careful DuckDB SQL optimization engineer.

Task: propose ONE faster SQL rewrite of the original query.

Rules:
- Preserve exact query semantics, including duplicates and NULL behavior.
- Do not change filters, joins, grouping, or output columns unless equivalent.
- Do not invent tables or columns.
- Return the original query unchanged if you cannot suggest a safe rewrite.
- Output valid JSON only:
  {{"sql": "SELECT ...", "reason": "brief explanation"}}

DATABASE SCHEMA:
{json.dumps(schema)}

ORIGINAL QUERY:
{self.original}

DUCKDB EXPLAIN PLAN:
{plan}
"""
        response = self.call_gemini(prompt)
        data = json.loads(response)
        candidate = data["sql"].strip().rstrip(";")
        reason = data.get("reason", "")
        return candidate, reason

    def equivalent(self, candidate):
        # EXCEPT ALL checks both directions and preserves duplicate counts.
        sql = f"""
        SELECT
          NOT EXISTS (
            SELECT * FROM ({self.original}) AS original_result
            EXCEPT ALL
            SELECT * FROM ({candidate}) AS candidate_result
          )
          AND
          NOT EXISTS (
            SELECT * FROM ({candidate}) AS candidate_result
            EXCEPT ALL
            SELECT * FROM ({self.original}) AS original_result
          )
        """
        return bool(self.con.execute(sql).fetchone()[0])

    def benchmark_once(self, sql):
        # Results remain inside DuckDB. The aggregate forces all result
        # rows and columns to be processed without fetching them into Python.
        wrapped = f"""
        SELECT count(*), bit_xor(hash(q))
        FROM ({sql}) AS q
        """
        start = time.perf_counter()
        self.con.execute(wrapped).fetchone()
        return time.perf_counter() - start

    def benchmark(self, sql):
        # Always use at least 1 warmup and 5 measured runs.
        warmups = max(self.warmups, 1)
        runs = max(self.runs, 5)

        for _ in range(warmups):
            self.benchmark_once(sql)

        times = [self.benchmark_once(sql) for _ in range(runs)]

        return {
            "median_s": round(statistics.median(times), 6),
            "times_s": [round(t, 6) for t in times],
            "runs": runs,
            "warmups": warmups
        }

    def run(self):
        result = {"status": "failed"}

        try:
            self.log("input", {"query_id": self.query_id,
                               "sql": self.original})

            plan_steps = [
                "Retrieve database schema",
                "Inspect original query plan",
                "Ask Gemini for a rewrite",
                "Validate candidate SQL",
                "Verify exact result equivalence",
                "Benchmark original and candidate"
            ]
            self.log("plan", {"steps": plan_steps})

            self.tool("validate_original", {"sql": self.original},
                      lambda: self.validate_sql(self.original))

            schema = self.tool("get_schema", {}, self.get_schema)
            plan = self.tool("explain", {"sql": self.original},
                             lambda: self.explain(self.original))

            candidate, reason = self.tool(
                "generate_rewrite",
                {"query_id": self.query_id},
                lambda: self.propose_rewrite(schema, plan)
            )

            self.tool("validate_candidate", {"sql": candidate},
                      lambda: self.validate_sql(candidate))

            same = self.tool(
                "compare_results",
                {"method": "EXCEPT ALL in both directions"},
                lambda: self.equivalent(candidate)
            )

            if not same:
                result = {
                    "status": "rejected",
                    "reason": "Candidate returned different results.",
                    "original_sql": self.original,
                    "candidate_sql": candidate
                }
            else:
                original_time = self.tool(
                    "benchmark_original",
                    {"runs": self.runs, "warmups": self.warmups},
                    lambda: self.benchmark(self.original)
                )
                candidate_time = self.tool(
                    "benchmark_candidate",
                    {"runs": self.runs, "warmups": self.warmups},
                    lambda: self.benchmark(candidate)
                )

                old = original_time["median_s"]
                new = candidate_time["median_s"]
                improvement = ((old - new) / old * 100) if old else 0

                if old < 0.1 or new < 0.1:
                    status = "inconclusive"
                    decision_reason = (
                        "Query execution is below 0.1 seconds. "
                        "Timing differences are too small to reliably "
                        "establish a performance improvement."
                    )
                elif improvement >= 20:
                    status = "optimized"
                    decision_reason = reason
                else:
                    status = "no_20_percent_gain"
                    decision_reason = reason

                result = {
                    "status": status,
                    "reason": decision_reason,
                    "original_sql": self.original,
                    "optimized_sql": candidate,
                    "equivalent": True,
                    "original_benchmark": original_time,
                    "candidate_benchmark": candidate_time,
                    "improvement_percent": round(improvement, 2)
                }

        except Exception as e:
            result = {"status": "error", "error": str(e)}

        finally:
            result["elapsed_s"] = round(time.perf_counter() - self.started, 3)
            self.log("final_output", result)
            self.con.close()

        return result


def main():
    load_env()

    parser = argparse.ArgumentParser()
    parser.add_argument("--query", help="Query ID, e.g. anti_a06")
    parser.add_argument("--all", action="store_true")
    parser.add_argument("--runs", type=int, default=3)
    parser.add_argument("--warmups", type=int, default=1)
    args = parser.parse_args()

    if not args.query and not args.all:
        parser.error("Provide --query QUERY_ID or --all")

    if args.all:
        manifest = json.loads((QUERY_DIR / "manifest.json").read_text())
        query_ids = sorted(manifest)
    else:
        query_ids = [args.query]

    for qid in query_ids:
        path = QUERY_DIR / f"{qid}.sql"
        if not path.exists():
            print(f"{qid}: query file not found")
            continue

        sql = path.read_text()
        print(f"\nRunning Query Doctor on {qid}...")
        result = Agent(qid, sql, args.runs, args.warmups).run()
        print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
