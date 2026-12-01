"""Database helpers shared by every script and tool.

Rule: model-generated or user-supplied SQL only ever touches a READ-ONLY connection.
"""
import hashlib
import statistics
import threading
import time
from pathlib import Path

import duckdb

DB_PATH = Path(__file__).resolve().parents[2] / "data" / "tpch.duckdb"


def connect_ro(path: Path = DB_PATH) -> duckdb.DuckDBPyConnection:
    """Open the database read-only. Writes (INSERT/DROP/CREATE...) will raise."""
    return duckdb.connect(str(path), read_only=True)


def _normalize(value):
    # Round floats so harmless summation-order differences don't look like different results.
    if isinstance(value, float):
        return round(value, 6)
    return value


def result_fingerprint(rows, ordered: bool = False) -> str:
    """Hash of a result set. Order-insensitive unless `ordered` is True."""
    norm = [tuple(_normalize(v) for v in row) for row in rows]
    if not ordered:
        norm = sorted(norm, key=repr)
    return hashlib.sha256(repr(norm).encode()).hexdigest()[:16]


def run_with_timeout(con, sql: str, timeout_s: float = 60.0):
    """Run SQL; interrupt it if it exceeds timeout_s. Returns (rows, seconds).

    Raises TimeoutError on timeout.
    """
    timer = threading.Timer(timeout_s, con.interrupt)
    timer.start()
    start = time.perf_counter()
    try:
        rows = con.execute(sql).fetchall()
    except duckdb.InterruptException as e:
        raise TimeoutError(f"query exceeded {timeout_s}s") from e
    finally:
        timer.cancel()
    return rows, time.perf_counter() - start


def timed_runs(con, sql: str, warmups: int = 1, runs: int = 5, timeout_s: float = 60.0):
    """1 warm-up (not counted) + N timed runs. Returns dict with median and all times."""
    rows = None
    for _ in range(warmups):
        rows, _ = run_with_timeout(con, sql, timeout_s)
    times = []
    for _ in range(runs):
        rows, t = run_with_timeout(con, sql, timeout_s)
        times.append(t)
    return {
        "median_s": statistics.median(times),
        "min_s": min(times),
        "max_s": max(times),
        "times_s": times,
        "row_count": len(rows),
        "fingerprint": result_fingerprint(rows, ordered=False),
    }
