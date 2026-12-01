select (select count(*) from lineitem where l_shipmode='AIR')  as air,
       (select count(*) from lineitem where l_shipmode='RAIL') as rail,
       (select count(*) from lineitem where l_shipmode='SHIP') as ship;
