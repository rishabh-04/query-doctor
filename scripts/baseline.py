"""Run every query in queries/ (1 warm-up + 5 timed runs) and save baselines.json.

Usage: python scripts/baseline.py [--db PATH] [--out PATH]
"""
import argparse
import json
from pathlib import Path

from query_doctor.db import DB_PATH, connect_ro, timed_runs

ROOT = Path(__file__).resolve().parents[1]
ap = argparse.ArgumentParser()
ap.add_argument("--db", default=str(DB_PATH))
ap.add_argument("--out", default=str(ROOT / "baselines.json"))
ap.add_argument("--timeout", type=float, default=120.0)
args = ap.parse_args()

con = connect_ro(Path(args.db))
manifest = json.loads((ROOT / "queries" / "manifest.json").read_text())
out = {}
print(f"{'query':12s} {'median(s)':>10s} {'rows':>9s}  note")
for qid in sorted(manifest):
    sql = (ROOT / "queries" / f"{qid}.sql").read_text()
    try:
        r = timed_runs(con, sql, timeout_s=args.timeout)
        note = "TOO FAST (<0.1s): timings will be noisy" if r["median_s"] < 0.1 else ""
        print(f"{qid:12s} {r['median_s']:10.3f} {r['row_count']:9d}  {note}")
        out[qid] = r
    except Exception as e:  # keep going: a broken query is useful information
        print(f"{qid:12s} {'ERROR':>10s}  {str(e)[:80]}")
        out[qid] = {"error": str(e)}
Path(args.out).write_text(json.dumps(out, indent=2))
print(f"Saved {args.out}")
