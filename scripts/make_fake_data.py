"""Tiny synthetic database with the TPC-H schema, for tests and CI (no internet needed).

Usage: python scripts/make_fake_data.py [out_path] [n_orders]
Data is random: do NOT use it for real benchmarking, only to check code paths.
"""
import sys
from pathlib import Path

import duckdb

out = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("data/fake.duckdb")
n = int(sys.argv[2]) if len(sys.argv) > 2 else 2000
out.parent.mkdir(parents=True, exist_ok=True)
if out.exists():
    out.unlink()
con = duckdb.connect(str(out))
con.execute("SELECT setseed(0.42)")
con.execute("CREATE TABLE region AS SELECT i AS r_regionkey, (['AFRICA','AMERICA','ASIA','EUROPE','MIDDLE EAST'])[i+1] AS r_name, '' AS r_comment FROM range(5) t(i)")
con.execute("CREATE TABLE nation AS SELECT i AS n_nationkey, 'NATION'||i AS n_name, i%5 AS n_regionkey, '' AS n_comment FROM range(25) t(i)")
con.execute(f"CREATE TABLE supplier AS SELECT i AS s_suppkey, 'S'||i AS s_name, 'addr' AS s_address, i%25 AS s_nationkey, '10-'||(i%97) AS s_phone, random()*9000 AS s_acctbal, '' AS s_comment FROM range(1, {max(n//20,10)}) t(i)")
con.execute(f"CREATE TABLE customer AS SELECT i AS c_custkey, 'C'||i AS c_name, 'addr' AS c_address, i%25 AS c_nationkey, '10-'||(i%997) AS c_phone, random()*9000 AS c_acctbal, (['BUILDING','AUTOMOBILE','MACHINERY','HOUSEHOLD','FURNITURE'])[i%5+1] AS c_mktsegment, '' AS c_comment FROM range(1, {max(n//4,20)}) t(i)")
con.execute(f"CREATE TABLE part AS SELECT i AS p_partkey, 'part'||i AS p_name, 'M#1' AS p_mfgr, 'B#1' AS p_brand, (['PROMO BRUSHED','STANDARD POLISHED','ECONOMY ANODIZED'])[i%3+1] AS p_type, i%50 AS p_size, 'BOX' AS p_container, random()*1000 AS p_retailprice, '' AS p_comment FROM range(1, {max(n//10,20)}) t(i)")
con.execute(f"CREATE TABLE orders AS SELECT i AS o_orderkey, 1+(i*7)%{max(n//4,20)-1} AS o_custkey, (['F','O','P'])[i%3+1] AS o_orderstatus, random()*400000 AS o_totalprice, DATE '1992-01-01' + CAST(random()*2400 AS INT) AS o_orderdate, (['1-URGENT','2-HIGH','3-MEDIUM','4-NOT SPECIFIED','5-LOW'])[i%5+1] AS o_orderpriority, 'clerk' AS o_clerk, 0 AS o_shippriority, '' AS o_comment FROM range(1, {n}) t(i)")
con.execute(f"""CREATE TABLE lineitem AS SELECT o_orderkey AS l_orderkey, 1+CAST(random()*{max(n//10,20)-2} AS INT) AS l_partkey,
  1+CAST(random()*{max(n//20,10)-2} AS INT) AS l_suppkey, ln AS l_linenumber, 1+CAST(random()*49 AS INT) AS l_quantity,
  random()*100000 AS l_extendedprice, round(random()*0.1,2) AS l_discount, round(random()*0.08,2) AS l_tax,
  (['R','A','N'])[CAST(random()*2 AS INT)+1] AS l_returnflag, (['O','F'])[CAST(random()*1 AS INT)+1] AS l_linestatus,
  o_orderdate + CAST(random()*120 AS INT) AS l_shipdate, o_orderdate + CAST(random()*90 AS INT) AS l_commitdate,
  o_orderdate + CAST(random()*150 AS INT) AS l_receiptdate, 'NONE' AS l_shipinstruct,
  (['AIR','RAIL','SHIP','MAIL','TRUCK','FOB','REG AIR'])[CAST(random()*6 AS INT)+1] AS l_shipmode, '' AS l_comment
  FROM orders, range(1, 5) t(ln)""")
con.close()
print("wrote", out)
