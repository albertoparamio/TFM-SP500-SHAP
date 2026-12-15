-- Reconstrucción de aperturas y rangos sin modificar cierres ni factores corporativos.
WITH base AS (
 SELECT c.*,
 lag((original->>'close')::numeric) OVER(PARTITION BY ticker ORDER BY price_date) prev,
 lag((original->>'adj_close')::numeric) OVER(PARTITION BY ticker ORDER BY price_date) aprev,
 (original->>'open')::numeric o,(original->>'high')::numeric h,
 (original->>'low')::numeric l,(original->>'close')::numeric cl,
 (original->>'adj_open')::numeric ao,(original->>'adj_high')::numeric ah,
 (original->>'adj_low')::numeric al,(original->>'adj_close')::numeric acl
 FROM clean.etl_wiki_prices c WHERE ticker=%(ticker)s
), changes AS (
 SELECT b.*,
 CASE WHEN h IS NULL AND l IS NULL THEN
  jsonb_build_object('open',coalesce(o,cl),'high',greatest(coalesce(o,cl),cl),
  'low',least(coalesce(o,cl),cl),'adj_open',coalesce(ao,acl),
  'adj_high',greatest(coalesce(ao,acl),acl),'adj_low',least(coalesce(ao,acl),acl))
 WHEN o IS NULL AND prev IS NOT NULL AND aprev IS NOT NULL THEN
  jsonb_build_object('open',greatest(l,least(h,(h+l+prev)/3)),
  'adj_open',greatest(al,least(ah,(ah+al+aprev)/3)))
 WHEN (o<l OR o>h) AND prev IS NOT NULL AND aprev IS NOT NULL THEN
  jsonb_build_object('open',greatest(l,least(h,(cl+prev)/2)),
  'adj_open',greatest(al,least(ah,(acl+aprev)/2))) END patch
 FROM base b
)
SELECT c.download_id,c.page_number,c.ordinal,c.price_date,m.instrument_id,
 jsonb_build_object('download_id',c.download_id,'page_number',c.page_number,'ordinal',c.ordinal,
 'ticker',c.ticker,'price_date',c.price_date,'original',c.original) old_row,
 c.original || c.patch new_value,
 jsonb_build_object('previous_close',prev,'previous_adj_close',aprev) details
FROM changes c JOIN clean.map_wiki_series m USING(ticker)
WHERE patch IS NOT NULL AND original IS DISTINCT FROM original || patch
