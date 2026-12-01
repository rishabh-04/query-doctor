select count(*) from customer c join supplier s
  on c.c_nationkey = s.s_nationkey or c.c_phone = s.s_phone;
