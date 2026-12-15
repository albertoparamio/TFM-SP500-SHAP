-- FRED: una descarga vigente por serie. No aplicar hasta integrar el repositorio nuevo.
-- Requiere las tres tablas FRED existentes. Primera aplicación solo con tablas vacías:
-- si existen instantáneas antiguas, deben exportarse/verificarse mediante otro proceso.
-- No borra observaciones ni descargas. No usa CASCADE. Repetible una vez aplicada.
BEGIN;
SET LOCAL lock_timeout = '10s';
LOCK TABLE raw.fred_series, raw.fred_downloads, raw.fred_observations IN ACCESS EXCLUSIVE MODE;
DO $$
BEGIN
    IF EXISTS (
        SELECT 1 FROM information_schema.columns
        WHERE table_schema = 'raw' AND table_name = 'fred_downloads'
          AND column_name = 'content_sha256'
    ) AND (
        EXISTS (SELECT 1 FROM raw.fred_downloads)
        OR EXISTS (SELECT 1 FROM raw.fred_observations)
    ) THEN
        RAISE EXCEPTION 'FRED contiene instantáneas antiguas. Exportarlas y verificarlas antes de migrar; no se ha borrado nada.';
    END IF;
END $$;
ALTER TABLE raw.fred_downloads ADD COLUMN IF NOT EXISTS previous_backup text;
ALTER TABLE raw.fred_downloads DROP COLUMN IF EXISTS content_sha256;
DO $$
BEGIN
    IF NOT EXISTS (
        SELECT 1 FROM pg_constraint
        WHERE conrelid = 'raw.fred_downloads'::regclass
          AND conname = 'fred_downloads_series_id_key'
    ) THEN
        ALTER TABLE raw.fred_downloads ADD CONSTRAINT fred_downloads_series_id_key UNIQUE (series_id);
    END IF;
END $$;
COMMENT ON TABLE raw.fred_downloads IS
    'Una descarga vigente por serie FRED. Cada descarga completa válida sustituye la anterior junto con sus observaciones.';
COMMENT ON COLUMN raw.fred_downloads.previous_backup IS
    'Ruta de la primera copia diaria conservada; puede no representar el estado inmediatamente anterior a esta operación. NULL en carga inicial.';
COMMENT ON TABLE raw.fred_observations IS
    'Observaciones originales de la descarga vigente; sustitución transaccional por serie, sin ETL ni calendario.';
COMMIT;
