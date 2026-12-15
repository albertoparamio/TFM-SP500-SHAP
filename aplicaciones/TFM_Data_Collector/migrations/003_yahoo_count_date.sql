-- Aplicar después de 002. Retira únicamente el hash de la versión activa.
-- No modifica precios, payloads, fechas ni archivos históricos.
BEGIN;
ALTER TABLE raw.yahoo_series DROP COLUMN IF EXISTS content_hash;
COMMENT ON TABLE raw.yahoo_series IS
    'Versión activa Yahoo. Descargas consideradas iguales por cantidad y última fecha.';
COMMIT;
