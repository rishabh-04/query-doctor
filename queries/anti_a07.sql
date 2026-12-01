select o_orderkey, o_orderdate, t.total
from (select l_orderkey, sum(l_extendedprice*(1-l_discount)) as total from lineitem group by l_orderkey) t
join orders on o_orderkey = t.l_orderkey
where o_orderdate < date '1992-03-01';
