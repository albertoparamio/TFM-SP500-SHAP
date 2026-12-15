-- Interpolación sobre el índice de sesiones OPEN, con redondeo NUMERIC a dos decimales.
WITH calendar AS (
 SELECT calendar_date,row_number() OVER(ORDER BY calendar_date) seq
 FROM control.market_calendar WHERE status='OPEN'
), known AS MATERIALIZED (
 SELECT c.*,d.series_id,m.instrument_id,k.seq FROM clean.etl_fred_observations c
 JOIN raw.fred_downloads d USING(download_id)
 JOIN clean.map_fred_series m USING(series_id)
 JOIN calendar k ON k.calendar_date=c.observation_date
)
SELECT c.download_id,c.ordinal,c.instrument_id,c.observation_date price_date,
 to_jsonb(o) old_row,
 round(p.value_original::numeric+(n.value_original::numeric-p.value_original::numeric)*
 (c.seq-p.seq)::numeric/(n.seq-p.seq),2)::text new_value,
 jsonb_build_object('previous_date',p.observation_date,'next_date',n.observation_date,
 'previous_value',p.value_original,'next_value',n.value_original,
 'weight',(c.seq-p.seq)::numeric/(n.seq-p.seq)) details
FROM known c JOIN clean.etl_fred_observations o USING(download_id,ordinal)
JOIN LATERAL (SELECT * FROM known v WHERE v.download_id=c.download_id
 AND v.seq<c.seq AND v.value_original<>'.' ORDER BY seq DESC LIMIT 1) p ON true
JOIN LATERAL (SELECT * FROM known v WHERE v.download_id=c.download_id
 AND v.seq>c.seq AND v.value_original<>'.' ORDER BY seq LIMIT 1) n ON true
WHERE c.value_original='.' AND c.series_id IN ('DGS10','DGS2','VIXCLS')
