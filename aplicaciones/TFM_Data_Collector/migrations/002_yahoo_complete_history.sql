-- Migración aditiva: no borra filas ni inventa versiones de históricos antiguos.
BEGIN;
ALTER TABLE raw.daily_prices ADD COLUMN IF NOT EXISTS source_payload jsonb;
ALTER TABLE raw.daily_prices ADD COLUMN IF NOT EXISTS source_position integer;
CREATE TABLE IF NOT EXISTS raw.yahoo_series (
    instrument_id integer PRIMARY KEY REFERENCES raw.instruments(instrument_id),
    version_id text NOT NULL,
    manifest jsonb NOT NULL,
    content_hash text NOT NULL,
    row_count bigint NOT NULL CHECK (row_count > 0),
    previous_backup text,
    committed_at timestamptz NOT NULL DEFAULT CURRENT_TIMESTAMP
);
COMMENT ON TABLE raw.yahoo_series IS
    'Versión activa del histórico Yahoo completo, confirmada junto con sus filas.';
COMMENT ON COLUMN raw.daily_prices.source_payload IS
    'Índice original y valores tipados de todas las columnas Yahoo; NULL en históricos antiguos.';
COMMENT ON COLUMN raw.daily_prices.source_position IS
    'Posición original para reconstruir exactamente el temporal.';
COMMIT;
