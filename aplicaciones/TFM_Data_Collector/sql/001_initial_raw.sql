-- Instalación EXPLÍCITA para una base vacía. Nunca se ejecuta desde download.
-- CREATE SCHEMA sin IF NOT EXISTS impide alterar un raw ya existente.
-- No aplicar a la base real durante la auditoría.
BEGIN;
CREATE SCHEMA raw;
CREATE TABLE raw.instruments (
    instrument_id integer GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    ticker varchar(20) UNIQUE NOT NULL, name text, instrument_type varchar(30),
    currency varchar(10), exchange varchar(100), timezone varchar(100), metadata jsonb,
    created_at timestamptz NOT NULL DEFAULT CURRENT_TIMESTAMP
);
CREATE TABLE raw.daily_prices (
    instrument_id integer NOT NULL REFERENCES raw.instruments,
    price_date date NOT NULL, open double precision, high double precision,
    low double precision, close double precision, adjusted_close double precision,
    volume bigint, dividends double precision, stock_splits double precision,
    capital_gains double precision, downloaded_at timestamptz NOT NULL,
    PRIMARY KEY (instrument_id, price_date)
);
CREATE TABLE raw.fred_series (series_id text PRIMARY KEY);
CREATE TABLE raw.fred_downloads (
    download_id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    series_id text NOT NULL REFERENCES raw.fred_series,
    content_sha256 text NOT NULL UNIQUE, source_file text NOT NULL,
    downloaded_at timestamptz NOT NULL,
    imported_at timestamptz NOT NULL DEFAULT CURRENT_TIMESTAMP,
    observation_count integer NOT NULL, metadata jsonb NOT NULL,
    request jsonb NOT NULL, page_metadata jsonb NOT NULL
);
CREATE TABLE raw.fred_observations (
    download_id bigint NOT NULL REFERENCES raw.fred_downloads,
    ordinal integer NOT NULL, observation_date date NOT NULL,
    value_original text NOT NULL, realtime_start date NOT NULL,
    realtime_end date NOT NULL, original jsonb NOT NULL,
    PRIMARY KEY (download_id, ordinal)
);
CREATE TABLE raw.wiki_downloads (
    download_id text PRIMARY KEY, started_at timestamptz NOT NULL,
    archive_directory text NOT NULL, complete boolean NOT NULL, row_count bigint NOT NULL
);
CREATE TABLE raw.wiki_pages (
    download_id text NOT NULL REFERENCES raw.wiki_downloads,
    page_number integer NOT NULL, sha256 text NOT NULL,
    received_at timestamptz NOT NULL, metadata jsonb NOT NULL,
    PRIMARY KEY (download_id, page_number)
);
CREATE TABLE raw.wiki_prices (
    download_id text NOT NULL, page_number integer NOT NULL, ordinal integer NOT NULL,
    ticker text NOT NULL, price_date date NOT NULL, original jsonb NOT NULL,
    PRIMARY KEY (download_id, page_number, ordinal),
    FOREIGN KEY (download_id, page_number) REFERENCES raw.wiki_pages
);
COMMIT;
