"""Create data/tpch.duckdb using DuckDB's built-in TPC-H generator.

Usage: python scripts/setup_data.py [scale_factor]     (default 1)
Needs internet once, to download DuckDB's `tpch` extension.
"""
import sys
from pathlib import Path

import duckdb

sf = float(sys.argv[1]) if len(sys.argv) > 1 else 1.0
path = Path(__file__).resolve().parents[1] / "data" / "tpch.duckdb"
path.parent.mkdir(exist_ok=True)
if path.exists():
    path.unlink()

con = duckdb.connect(str(path))
con.execute("INSTALL tpch; LOAD tpch;")
print(f"Generating TPC-H at scale factor {sf} (this can take a minute)...")
con.execute(f"CALL dbgen(sf={sf})")
for (t,) in con.execute("SHOW TABLES").fetchall():
    n = con.execute(f"SELECT count(*) FROM {t}").fetchone()[0]
    print(f"  {t:10s} {n:>12,} rows")
con.close()
print(f"Wrote {path}")
