select count(*) from customer where c_custkey not in (select o_custkey from orders);
