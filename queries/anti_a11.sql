select l_orderkey from lineitem where l_shipmode = 'AIR'
union
select l_orderkey from lineitem where l_shipmode = 'RAIL';
