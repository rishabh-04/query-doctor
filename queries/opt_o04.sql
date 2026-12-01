select l_shipmode, count(*), avg(l_discount) from lineitem group by l_shipmode order by l_shipmode;
