select o.o_orderkey, (select count(*) from lineitem l where l.l_orderkey = o.o_orderkey) as n_lines
from orders o where o.o_orderdate < date '1993-01-01';
