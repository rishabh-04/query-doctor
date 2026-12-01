select count(*) from lineitem
where l_orderkey in (select o_orderkey from orders where o_orderstatus='F' and o_totalprice > 300000);
