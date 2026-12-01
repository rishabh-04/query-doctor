select distinct o_orderkey, o_custkey, o_totalprice
from orders join customer on c_custkey = o_custkey where c_mktsegment = 'AUTOMOBILE';
