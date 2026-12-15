-- Media de cinco observaciones anteriores y cinco posteriores para los tres huecos auditados.
SELECT c.instrument_id,c.price_date,to_jsonb(c) old_row,round(w.v)::bigint new_value,
       jsonb_build_object('samples',w.samples) details
FROM clean.etl_daily_prices c JOIN raw.instruments i USING(instrument_id)
CROSS JOIN LATERAL (
 SELECT avg(volume::numeric) v,jsonb_agg(to_jsonb(s)) samples,count(*) n FROM (
  (SELECT price_date,volume FROM clean.etl_daily_prices p WHERE p.instrument_id=c.instrument_id
   AND p.price_date<c.price_date ORDER BY price_date DESC LIMIT 5)
  UNION ALL
  (SELECT price_date,volume FROM clean.etl_daily_prices p WHERE p.instrument_id=c.instrument_id
   AND p.price_date>c.price_date ORDER BY price_date LIMIT 5)
 ) s
) w
WHERE c.volume=0 AND (i.ticker,c.price_date) IN
 (('XLI',DATE '1999-01-26'),('^GSPC',DATE '2023-05-24'),('UUP',DATE '2007-03-15'))
 AND w.n=10
