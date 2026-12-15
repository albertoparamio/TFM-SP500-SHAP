-- Solo SELECT: aritmética NUMERIC, sin redondear el volumen.
WITH previous AS (
 SELECT * FROM clean.etl_wiki_prices WHERE price_date=DATE '2017-11-07'
), inputs AS (
 SELECT p.*, w.samples, w.n_before, w.n_after, w.n_dates, w.n_rows,
 w.bad_volume, w.imputed_volume,
 (p.original->>'close')::numeric prev_close,
 (p.original->>'adj_close')::numeric prev_adj_close,
 (p.original->>'adj_volume')::numeric / NULLIF((p.original->>'volume')::numeric,0) factor
 FROM previous p CROSS JOIN LATERAL (
  SELECT jsonb_agg(to_jsonb(s) ORDER BY price_date) samples,
   count(*) FILTER(WHERE price_date<DATE '2017-11-08') n_before,
   count(*) FILTER(WHERE price_date>DATE '2017-11-08') n_after,
   count(DISTINCT price_date) n_dates,count(*) n_rows,
   count(*) FILTER(WHERE volume IS NULL OR volume<0 OR volume::text IN ('NaN','Infinity','-Infinity')) bad_volume,
   avg(volume) imputed_volume
  FROM (
   (SELECT download_id,page_number,ordinal,price_date,(original->>'volume')::numeric volume
    FROM clean.etl_wiki_prices s WHERE s.ticker=p.ticker AND s.price_date<DATE '2017-11-08'
    ORDER BY price_date DESC,download_id,page_number,ordinal LIMIT 5)
   UNION ALL
   (SELECT download_id,page_number,ordinal,price_date,(original->>'volume')::numeric volume
    FROM clean.etl_wiki_prices s WHERE s.ticker=p.ticker AND s.price_date>DATE '2017-11-08'
    ORDER BY price_date,download_id,page_number,ordinal LIMIT 5)
  ) s
 ) w
)
SELECT download_id,page_number,(-ordinal::bigint-1)::integer ordinal,ticker,DATE '2017-11-08' price_date,
 jsonb_build_object('ticker',ticker,'date','2017-11-08',
 'open',prev_close,'high',prev_close,'low',prev_close,'close',prev_close,
 'adj_open',prev_adj_close,'adj_high',prev_adj_close,'adj_low',prev_adj_close,'adj_close',prev_adj_close,
 'volume',imputed_volume,'adj_volume',imputed_volume*factor,
 'ex-dividend',original->'ex-dividend','split_ratio',original->'split_ratio') original,
 jsonb_build_object('download_id',download_id,'page_number',page_number,'ordinal',ordinal,
 'ticker',ticker,'price_date',price_date,'original',original) previous_row,
 samples,n_before,n_after,n_dates,n_rows,bad_volume,factor,
 (NOT (original ? 'ex-dividend') OR NOT (original ? 'split_ratio') OR ordinal<0 OR prev_close IS NULL OR prev_close<=0 OR prev_close::text IN ('NaN','Infinity','-Infinity')
 OR prev_adj_close IS NULL OR prev_adj_close<=0 OR prev_adj_close::text IN ('NaN','Infinity','-Infinity')
 OR (original->>'volume')::numeric IS NULL OR (original->>'volume')::numeric<=0
 OR (original->>'volume')::numeric::text IN ('NaN','Infinity','-Infinity')
 OR factor IS NULL OR factor<0 OR factor::text IN ('NaN','Infinity','-Infinity')
 OR bad_volume>0 OR n_rows=0 OR n_dates<>n_rows) invalid
FROM inputs ORDER BY ticker
