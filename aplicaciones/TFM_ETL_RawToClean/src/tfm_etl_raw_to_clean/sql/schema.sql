-- Contrato CLEAN reconstruido del inventario auditado. No elimina objetos.
CREATE SCHEMA IF NOT EXISTS clean;
CREATE TABLE IF NOT EXISTS clean.control_etl_runs (
  run_id character varying NOT NULL,
  source character varying NOT NULL,
  processed_at timestamp with time zone NOT NULL,
  rule_version character varying NOT NULL,
  input_count integer NOT NULL,
  accepted_count integer NOT NULL,
  excluded_count integer NOT NULL,
  pending_count integer NOT NULL,
  PRIMARY KEY (run_id)
);
CREATE TABLE IF NOT EXISTS clean.audit_wiki_20171108 (
  ticker text NOT NULL,
  patch_id text NOT NULL,
  before_row jsonb,
  after_row jsonb NOT NULL,
  previous_row jsonb NOT NULL,
  volume_samples jsonb NOT NULL,
  n_before integer NOT NULL,
  n_after integer NOT NULL,
  adjustment_factor numeric NOT NULL,
  rule text NOT NULL,
  proposal_md5 text NOT NULL,
  executed_at timestamp with time zone NOT NULL,
  executed_by text NOT NULL,
  transaction_id bigint NOT NULL,
  reverted_at timestamp with time zone,
  reverted_by text,
  PRIMARY KEY (ticker)
);
CREATE TABLE IF NOT EXISTS clean.catalog_instruments (
  source character varying NOT NULL,
  instrument_id integer NOT NULL,
  ticker character varying NOT NULL,
  instrument_type character varying NOT NULL,
  source_field character varying NOT NULL,
  transformation character varying NOT NULL,
  unit character varying NOT NULL,
  rule_version character varying NOT NULL,
  PRIMARY KEY (source, instrument_id)
);
CREATE TABLE IF NOT EXISTS clean.control_etl_audit (
  run_id character varying NOT NULL,
  instrument_id integer NOT NULL,
  price_date date NOT NULL,
  action character varying NOT NULL,
  reason character varying NOT NULL,
  source_snapshot json NOT NULL,
  previous_snapshot json,
  result_snapshot json,
  PRIMARY KEY (run_id, instrument_id, price_date),
  FOREIGN KEY (run_id) REFERENCES clean.control_etl_runs(run_id) DEFERRABLE INITIALLY DEFERRED
);
CREATE TABLE IF NOT EXISTS clean.etl_daily_prices (
  instrument_id integer NOT NULL,
  price_date date NOT NULL,
  open double precision,
  high double precision,
  low double precision,
  close double precision,
  adjusted_close double precision,
  volume bigint,
  dividends double precision,
  stock_splits double precision,
  capital_gains double precision,
  downloaded_at timestamp with time zone NOT NULL,
  FOREIGN KEY (instrument_id) REFERENCES raw.instruments(instrument_id),
  PRIMARY KEY (instrument_id, price_date)
);
CREATE TABLE IF NOT EXISTS clean.etl_fred_observations (
  download_id bigint NOT NULL,
  ordinal integer NOT NULL,
  observation_date date NOT NULL,
  value_original text NOT NULL,
  realtime_start date NOT NULL,
  realtime_end date NOT NULL,
  original jsonb NOT NULL,
  FOREIGN KEY (download_id) REFERENCES raw.fred_downloads(download_id),
  PRIMARY KEY (download_id, ordinal)
);
CREATE TABLE IF NOT EXISTS clean.etl_wiki_prices (
  download_id text NOT NULL,
  page_number integer NOT NULL,
  ordinal integer NOT NULL,
  ticker text NOT NULL,
  price_date date NOT NULL,
  original jsonb NOT NULL,
  FOREIGN KEY (download_id, page_number) REFERENCES raw.wiki_pages(download_id, page_number),
  PRIMARY KEY (download_id, page_number, ordinal)
);
CREATE TABLE IF NOT EXISTS clean.map_fred_series (
  series_id character varying NOT NULL,
  instrument_id integer NOT NULL,
  UNIQUE (instrument_id),
  PRIMARY KEY (series_id)
);
CREATE TABLE IF NOT EXISTS clean.map_wiki_series (
  ticker character varying NOT NULL,
  instrument_id integer NOT NULL,
  UNIQUE (instrument_id),
  PRIMARY KEY (ticker)
);
CREATE UNIQUE INDEX IF NOT EXISTS etl_wiki_ticker_date ON clean.etl_wiki_prices(ticker,price_date);
CREATE INDEX IF NOT EXISTS etl_fred_download_date ON clean.etl_fred_observations(download_id,observation_date);

-- Metadatos de reproducción y muestras utilizadas por cada corrección.
CREATE TABLE IF NOT EXISTS clean.etl_manifests (
 run_id varchar PRIMARY KEY REFERENCES clean.control_etl_runs(run_id), details jsonb NOT NULL
);
CREATE TABLE IF NOT EXISTS clean.etl_rule_details (
 run_id varchar REFERENCES clean.control_etl_runs(run_id) DEFERRABLE INITIALLY DEFERRED,
 instrument_id integer NOT NULL, price_date date NOT NULL, details jsonb NOT NULL,
 PRIMARY KEY(run_id,instrument_id,price_date)
);
