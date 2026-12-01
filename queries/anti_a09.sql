select l_returnflag, sum(l_extendedprice) from lineitem
group by l_returnflag having l_returnflag = 'R';
