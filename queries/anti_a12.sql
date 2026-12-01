select l.l_orderkey, l.l_linenumber, l.l_extendedprice
from lineitem l join (select l_orderkey, max(l_extendedprice) as m from lineitem group by l_orderkey) x
  on l.l_orderkey = x.l_orderkey and l.l_extendedprice = x.m;
