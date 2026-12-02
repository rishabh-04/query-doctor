select count(*) from (select * from customer where c_custkey <= 30000) c
join supplier s on c.c_nationkey = s.s_nationkey or c.c_phone = s.s_phone;