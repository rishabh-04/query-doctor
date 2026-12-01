select count(*) from lineitem l
where l_quantity > (select 0.5*avg(l2.l_quantity) from lineitem l2 where l2.l_partkey = l.l_partkey);
