-- Se usan los tipos de interés ya redondeados, conservando el JSON original de FRED.
SELECT c.download_id,c.ordinal,m.instrument_id,c.observation_date price_date,to_jsonb(c) old_row,
 round(a.value_original::numeric-b.value_original::numeric,2)::text new_value,
 jsonb_build_object('DGS10',a.value_original,'DGS2',b.value_original) details
FROM clean.etl_fred_observations c JOIN raw.fred_downloads d USING(download_id)
JOIN clean.map_fred_series m USING(series_id)
JOIN (clean.etl_fred_observations a JOIN raw.fred_downloads da ON da.download_id=a.download_id
 AND da.series_id='DGS10') ON a.observation_date=c.observation_date
JOIN (clean.etl_fred_observations b JOIN raw.fred_downloads db ON db.download_id=b.download_id
 AND db.series_id='DGS2') ON b.observation_date=c.observation_date
WHERE d.series_id='T10Y2Y' AND c.value_original='.' AND a.value_original<>'.' AND b.value_original<>'.'
