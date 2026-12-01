select count(*), sum(l_extendedprice) from lineitem
where year(l_shipdate) = 1995 and month(l_shipdate) between 3 and 5;
