-- Diez muestras positivas inmutables: cinco por lado, compensando los extremos.
-- Las ventanas de volume y adj_volume se calculan independientemente.
-- Solo los valores imputados se redondean a entero, como en el CLEAN histórico.
WITH base AS MATERIALIZED (
 SELECT c.*,(original->>'volume')::numeric v,(original->>'adj_volume')::numeric av
 FROM clean.etl_wiki_prices c WHERE ticker=%(ticker)s
), arrays AS (
 SELECT array_agg(v ORDER BY price_date) FILTER(WHERE v>0) vs,
 array_agg(av ORDER BY price_date) FILTER(WHERE av>0) avs FROM base
), positioned AS (
 SELECT b.*,count(*) FILTER(WHERE v>0) OVER(ORDER BY price_date) nv,
 count(*) FILTER(WHERE av>0) OVER(ORDER BY price_date) nav FROM base b
), changes AS (
 SELECT p.*,a.*,
 greatest(1,least(nv-4,cardinality(vs)-9))::integer start_v,
 greatest(1,least(nav-4,cardinality(avs)-9))::integer start_av
 FROM positioned p CROSS JOIN arrays a WHERE v=0 OR av=0
)
SELECT c.download_id,c.page_number,c.ordinal,c.price_date,m.instrument_id,
 jsonb_build_object('download_id',c.download_id,'page_number',c.page_number,'ordinal',c.ordinal,
 'ticker',c.ticker,'price_date',c.price_date,'original',c.original) old_row,
 c.original || CASE WHEN v=0 THEN jsonb_build_object('volume',
 (SELECT round(avg(x)) FROM unnest(vs[start_v:start_v+9]) x)) ELSE '{}'::jsonb END ||
 CASE WHEN av=0 THEN jsonb_build_object('adj_volume',
 (SELECT round(avg(x)) FROM unnest(avs[start_av:start_av+9]) x)) ELSE '{}'::jsonb END new_value,
 jsonb_build_object('volume_samples',vs[start_v:start_v+9],
 'adj_volume_samples',avs[start_av:start_av+9]) details
FROM changes c JOIN clean.map_wiki_series m USING(ticker)
WHERE (v<>0 OR cardinality(vs)>=10) AND (av<>0 OR cardinality(avs)>=10)
