--
-- PostgreSQL database dump
--


-- Dumped from database version 16.16 (Ubuntu 16.16-1.pgdg24.04+1)
-- Dumped by pg_dump version 16.16 (Ubuntu 16.16-1.pgdg24.04+1)

SET statement_timeout = 0;
SET lock_timeout = 0;
SET idle_in_transaction_session_timeout = 0;
SET client_encoding = 'UTF8';
SET standard_conforming_strings = on;
SELECT pg_catalog.set_config('search_path', '', false);
SET check_function_bodies = false;
SET xmloption = content;
SET client_min_messages = warning;
SET row_security = off;

--
-- Name: clean; Type: SCHEMA; Schema: -; Owner: -
--

CREATE SCHEMA clean;


--
-- Name: SCHEMA clean; Type: COMMENT; Schema: -; Owner: -
--

COMMENT ON SCHEMA clean IS 'Esquema reservado para datos transformados y controles del ETL. Actualmente sin tablas; no existe un pipeline implementado en este proyecto.';


--
-- Name: control; Type: SCHEMA; Schema: -; Owner: -
--

CREATE SCHEMA control;


--
-- Name: SCHEMA control; Type: COMMENT; Schema: -; Owner: -
--

COMMENT ON SCHEMA control IS 'Esquema auxiliar de control y validación del TFM.
Contiene calendarios históricos de mercados estadounidenses,
funciones de comprobación y estructuras de referencia.
No modifica los datos originales RAW ni los datos CLEAN.';


--
-- Name: model; Type: SCHEMA; Schema: -; Owner: -
--

CREATE SCHEMA model;


--
-- Name: SCHEMA model; Type: COMMENT; Schema: -; Owner: -
--

COMMENT ON SCHEMA model IS 'Esquema reservado para conjuntos y resultados de modelización. Actualmente sin tablas; no implica que se hayan calculado indicadores o entrenado modelos.';


--
-- Name: raw; Type: SCHEMA; Schema: -; Owner: -
--

CREATE SCHEMA raw;


--
-- Name: SCHEMA raw; Type: COMMENT; Schema: -; Owner: -
--

COMMENT ON SCHEMA raw IS 'Datos de origen y trazabilidad de las ingestas Yahoo, FRED y WIKI. Las validaciones operativas no equivalen a una limpieza analítica completa.';


--
-- Name: calculate_all_model_schema(); Type: FUNCTION; Schema: model; Owner: -
--

CREATE FUNCTION model.calculate_all_model_schema() RETURNS void
    LANGUAGE plpgsql
    SET search_path TO 'pg_catalog', 'model', 'public'
    SET jit TO 'off'
    AS $$
DECLARE
    v_table text;
    v_has_rows boolean;
    v_started timestamptz;
BEGIN
    -- Coordina llamadas de esta función en la misma base de datos.
    PERFORM pg_advisory_xact_lock(7260212027);
    FOREACH v_table IN ARRAY ARRAY['calendar_features','fred_dgs10_change','fred_t10y2y','fred_t10y2y_change','fred_vix_change','fred_vix_vxv_ratio','fred_vix_zscore','fredyahoo_variance_risk_premium_aprox','wiki_breadth_ad_line','wiki_breadth_advance_decline','wiki_breadth_daily','wiki_breadth_equal_weight','wiki_breadth_mcclellan','wiki_breadth_nhnl','wiki_breadth_traded_value','wiki_breadth_trin_wma','wiki_daily_returns','wiki_return_dispersion','yahoo_bull_bear_volume','yahoo_consumer_discretionary_staples','yahoo_defensive_cyclical','yahoo_downside_variation_ratio','yahoo_etf_breadth_sma','yahoo_hyg_ief_ratio','yahoo_iwm_spy_ratio','yahoo_log_returns','yahoo_long_term_volatility','yahoo_lqd_ief_ratio','yahoo_momentum','yahoo_relative_volume','yahoo_return_vix_interaction','yahoo_returns','yahoo_rsi','yahoo_rsp_spy_ratio','yahoo_sectoral_return_dispersion','yahoo_short_term_volatility','yahoo_sma','yahoo_sma_distance','yahoo_sma_distance_volatility_adjusted','yahoo_spy_gld_corr','yahoo_spy_tlt_corr','yahoo_spy_uup_corr','yahoo_vix9d_vix_ratio','yahoo_volatility_short_long_ratio'] LOOP
        EXECUTE format('SELECT EXISTS (SELECT 1 FROM model.%I)', v_table) INTO v_has_rows;
        IF v_has_rows THEN
            RAISE EXCEPTION 'MODEL debe estar vacío antes de reproducirlo. Tabla con datos: %', v_table;
        END IF;
    END LOOP;
    IF NOT EXISTS (SELECT 1 FROM clean.etl_daily_prices)
       OR NOT EXISTS (SELECT 1 FROM clean.etl_fred_observations)
       OR NOT EXISTS (SELECT 1 FROM clean.etl_wiki_prices)
       OR NOT EXISTS (SELECT 1 FROM control.market_calendar)
       OR NOT EXISTS (SELECT 1 FROM model.catalog_instruments)
       OR NOT EXISTS (SELECT 1 FROM model.catalog_features)
       OR NOT EXISTS (SELECT 1 FROM model.catalog_feature_families)
       OR NOT EXISTS (SELECT 1 FROM model.catalog_feature_instruments) THEN
        RAISE EXCEPTION 'Faltan datos CLEAN, calendario o catálogos para reproducir MODEL';
    END IF;

    -- Paso 1/44: calculate_fred_dgs10_change.
    v_started := clock_timestamp();
    RAISE NOTICE 'Paso 1/44: calculate_fred_dgs10_change';
    PERFORM model.calculate_fred_dgs10_change();
    RAISE NOTICE 'Completado calculate_fred_dgs10_change en % segundos', EXTRACT(EPOCH FROM clock_timestamp()-v_started);
    -- Paso 2/44: calculate_fred_t10y2y.
    v_started := clock_timestamp();
    RAISE NOTICE 'Paso 2/44: calculate_fred_t10y2y';
    PERFORM model.calculate_fred_t10y2y();
    RAISE NOTICE 'Completado calculate_fred_t10y2y en % segundos', EXTRACT(EPOCH FROM clock_timestamp()-v_started);
    -- Paso 3/44: calculate_fred_t10y2y_change.
    v_started := clock_timestamp();
    RAISE NOTICE 'Paso 3/44: calculate_fred_t10y2y_change';
    PERFORM model.calculate_fred_t10y2y_change();
    RAISE NOTICE 'Completado calculate_fred_t10y2y_change en % segundos', EXTRACT(EPOCH FROM clock_timestamp()-v_started);
    -- Paso 4/44: calculate_fred_vix_change.
    v_started := clock_timestamp();
    RAISE NOTICE 'Paso 4/44: calculate_fred_vix_change';
    PERFORM model.calculate_fred_vix_change();
    RAISE NOTICE 'Completado calculate_fred_vix_change en % segundos', EXTRACT(EPOCH FROM clock_timestamp()-v_started);
    -- Paso 5/44: calculate_fred_vix_vxv_ratio.
    v_started := clock_timestamp();
    RAISE NOTICE 'Paso 5/44: calculate_fred_vix_vxv_ratio';
    PERFORM model.calculate_fred_vix_vxv_ratio();
    RAISE NOTICE 'Completado calculate_fred_vix_vxv_ratio en % segundos', EXTRACT(EPOCH FROM clock_timestamp()-v_started);
    -- Paso 6/44: calculate_fred_vix_zscore.
    v_started := clock_timestamp();
    RAISE NOTICE 'Paso 6/44: calculate_fred_vix_zscore';
    PERFORM model.calculate_fred_vix_zscore();
    RAISE NOTICE 'Completado calculate_fred_vix_zscore en % segundos', EXTRACT(EPOCH FROM clock_timestamp()-v_started);
    -- Paso 7/44: calculate_fredyahoo_variance_risk_premium_aprox.
    v_started := clock_timestamp();
    RAISE NOTICE 'Paso 7/44: calculate_fredyahoo_variance_risk_premium_aprox';
    PERFORM model.calculate_fredyahoo_variance_risk_premium_aprox();
    RAISE NOTICE 'Completado calculate_fredyahoo_variance_risk_premium_aprox en % segundos', EXTRACT(EPOCH FROM clock_timestamp()-v_started);
    -- Paso 8/44: calculate_wiki_breadth_daily.
    v_started := clock_timestamp();
    RAISE NOTICE 'Paso 8/44: calculate_wiki_breadth_daily';
    PERFORM model.calculate_wiki_breadth_daily();
    RAISE NOTICE 'Completado calculate_wiki_breadth_daily en % segundos', EXTRACT(EPOCH FROM clock_timestamp()-v_started);
    -- Paso 9/44: calculate_wiki_daily_returns.
    v_started := clock_timestamp();
    RAISE NOTICE 'Paso 9/44: calculate_wiki_daily_returns';
    PERFORM model.calculate_wiki_daily_returns();
    RAISE NOTICE 'Completado calculate_wiki_daily_returns en % segundos', EXTRACT(EPOCH FROM clock_timestamp()-v_started);
    -- Paso 10/44: calculate_yahoo_etf_breadth_sma.
    v_started := clock_timestamp();
    RAISE NOTICE 'Paso 10/44: calculate_yahoo_etf_breadth_sma';
    PERFORM model.calculate_yahoo_etf_breadth_sma();
    RAISE NOTICE 'Completado calculate_yahoo_etf_breadth_sma en % segundos', EXTRACT(EPOCH FROM clock_timestamp()-v_started);
    -- Paso 11/44: calculate_yahoo_hyg_ief_ratio.
    v_started := clock_timestamp();
    RAISE NOTICE 'Paso 11/44: calculate_yahoo_hyg_ief_ratio';
    PERFORM model.calculate_yahoo_hyg_ief_ratio();
    RAISE NOTICE 'Completado calculate_yahoo_hyg_ief_ratio en % segundos', EXTRACT(EPOCH FROM clock_timestamp()-v_started);
    -- Paso 12/44: calculate_yahoo_iwm_spy_ratio.
    v_started := clock_timestamp();
    RAISE NOTICE 'Paso 12/44: calculate_yahoo_iwm_spy_ratio';
    PERFORM model.calculate_yahoo_iwm_spy_ratio();
    RAISE NOTICE 'Completado calculate_yahoo_iwm_spy_ratio en % segundos', EXTRACT(EPOCH FROM clock_timestamp()-v_started);
    -- Paso 13/44: calculate_yahoo_log_returns.
    v_started := clock_timestamp();
    RAISE NOTICE 'Paso 13/44: calculate_yahoo_log_returns';
    PERFORM model.calculate_yahoo_log_returns();
    RAISE NOTICE 'Completado calculate_yahoo_log_returns en % segundos', EXTRACT(EPOCH FROM clock_timestamp()-v_started);
    -- Paso 14/44: calculate_yahoo_long_term_volatility.
    v_started := clock_timestamp();
    RAISE NOTICE 'Paso 14/44: calculate_yahoo_long_term_volatility';
    PERFORM model.calculate_yahoo_long_term_volatility();
    RAISE NOTICE 'Completado calculate_yahoo_long_term_volatility en % segundos', EXTRACT(EPOCH FROM clock_timestamp()-v_started);
    -- Paso 15/44: calculate_yahoo_lqd_ief_ratio.
    v_started := clock_timestamp();
    RAISE NOTICE 'Paso 15/44: calculate_yahoo_lqd_ief_ratio';
    PERFORM model.calculate_yahoo_lqd_ief_ratio();
    RAISE NOTICE 'Completado calculate_yahoo_lqd_ief_ratio en % segundos', EXTRACT(EPOCH FROM clock_timestamp()-v_started);
    -- Paso 16/44: calculate_yahoo_relative_volume.
    v_started := clock_timestamp();
    RAISE NOTICE 'Paso 16/44: calculate_yahoo_relative_volume';
    PERFORM model.calculate_yahoo_relative_volume();
    RAISE NOTICE 'Completado calculate_yahoo_relative_volume en % segundos', EXTRACT(EPOCH FROM clock_timestamp()-v_started);
    -- Paso 17/44: calculate_yahoo_return_vix_interaction.
    v_started := clock_timestamp();
    RAISE NOTICE 'Paso 17/44: calculate_yahoo_return_vix_interaction';
    PERFORM model.calculate_yahoo_return_vix_interaction();
    RAISE NOTICE 'Completado calculate_yahoo_return_vix_interaction en % segundos', EXTRACT(EPOCH FROM clock_timestamp()-v_started);
    -- Paso 18/44: calculate_yahoo_returns.
    v_started := clock_timestamp();
    RAISE NOTICE 'Paso 18/44: calculate_yahoo_returns';
    PERFORM model.calculate_yahoo_returns();
    RAISE NOTICE 'Completado calculate_yahoo_returns en % segundos', EXTRACT(EPOCH FROM clock_timestamp()-v_started);
    -- Paso 19/44: calculate_yahoo_rsi.
    v_started := clock_timestamp();
    RAISE NOTICE 'Paso 19/44: calculate_yahoo_rsi';
    PERFORM model.calculate_yahoo_rsi();
    RAISE NOTICE 'Completado calculate_yahoo_rsi en % segundos', EXTRACT(EPOCH FROM clock_timestamp()-v_started);
    -- Paso 20/44: calculate_yahoo_rsp_spy_ratio.
    v_started := clock_timestamp();
    RAISE NOTICE 'Paso 20/44: calculate_yahoo_rsp_spy_ratio';
    PERFORM model.calculate_yahoo_rsp_spy_ratio();
    RAISE NOTICE 'Completado calculate_yahoo_rsp_spy_ratio en % segundos', EXTRACT(EPOCH FROM clock_timestamp()-v_started);
    -- Paso 21/44: calculate_yahoo_short_term_volatility.
    v_started := clock_timestamp();
    RAISE NOTICE 'Paso 21/44: calculate_yahoo_short_term_volatility';
    PERFORM model.calculate_yahoo_short_term_volatility();
    RAISE NOTICE 'Completado calculate_yahoo_short_term_volatility en % segundos', EXTRACT(EPOCH FROM clock_timestamp()-v_started);
    -- Paso 22/44: calculate_yahoo_sma_distance.
    v_started := clock_timestamp();
    RAISE NOTICE 'Paso 22/44: calculate_yahoo_sma_distance';
    PERFORM model.calculate_yahoo_sma_distance();
    RAISE NOTICE 'Completado calculate_yahoo_sma_distance en % segundos', EXTRACT(EPOCH FROM clock_timestamp()-v_started);
    -- Paso 23/44: calculate_yahoo_sma_distance_volatility_adjusted.
    v_started := clock_timestamp();
    RAISE NOTICE 'Paso 23/44: calculate_yahoo_sma_distance_volatility_adjusted';
    PERFORM model.calculate_yahoo_sma_distance_volatility_adjusted();
    RAISE NOTICE 'Completado calculate_yahoo_sma_distance_volatility_adjusted en % segundos', EXTRACT(EPOCH FROM clock_timestamp()-v_started);
    -- Paso 24/44: calculate_yahoo_spy_gld_corr.
    v_started := clock_timestamp();
    RAISE NOTICE 'Paso 24/44: calculate_yahoo_spy_gld_corr';
    PERFORM model.calculate_yahoo_spy_gld_corr();
    RAISE NOTICE 'Completado calculate_yahoo_spy_gld_corr en % segundos', EXTRACT(EPOCH FROM clock_timestamp()-v_started);
    -- Paso 25/44: calculate_yahoo_spy_tlt_corr.
    v_started := clock_timestamp();
    RAISE NOTICE 'Paso 25/44: calculate_yahoo_spy_tlt_corr';
    PERFORM model.calculate_yahoo_spy_tlt_corr();
    RAISE NOTICE 'Completado calculate_yahoo_spy_tlt_corr en % segundos', EXTRACT(EPOCH FROM clock_timestamp()-v_started);
    -- Paso 26/44: calculate_yahoo_spy_uup_corr.
    v_started := clock_timestamp();
    RAISE NOTICE 'Paso 26/44: calculate_yahoo_spy_uup_corr';
    PERFORM model.calculate_yahoo_spy_uup_corr();
    RAISE NOTICE 'Completado calculate_yahoo_spy_uup_corr en % segundos', EXTRACT(EPOCH FROM clock_timestamp()-v_started);
    -- Paso 27/44: calculate_yahoo_vix9d_vix_ratio.
    v_started := clock_timestamp();
    RAISE NOTICE 'Paso 27/44: calculate_yahoo_vix9d_vix_ratio';
    PERFORM model.calculate_yahoo_vix9d_vix_ratio();
    RAISE NOTICE 'Completado calculate_yahoo_vix9d_vix_ratio en % segundos', EXTRACT(EPOCH FROM clock_timestamp()-v_started);
    -- Paso 28/44: calculate_yahoo_volatility_short_long_ratio.
    v_started := clock_timestamp();
    RAISE NOTICE 'Paso 28/44: calculate_yahoo_volatility_short_long_ratio';
    PERFORM model.calculate_yahoo_volatility_short_long_ratio();
    RAISE NOTICE 'Completado calculate_yahoo_volatility_short_long_ratio en % segundos', EXTRACT(EPOCH FROM clock_timestamp()-v_started);
    -- Paso 29/44: calculate_calendar_features.
    v_started := clock_timestamp();
    RAISE NOTICE 'Paso 29/44: calculate_calendar_features';
    PERFORM model.calculate_calendar_features();
    RAISE NOTICE 'Completado calculate_calendar_features en % segundos', EXTRACT(EPOCH FROM clock_timestamp()-v_started);
    -- Paso 30/44: calculate_wiki_breadth_ad_line.
    v_started := clock_timestamp();
    RAISE NOTICE 'Paso 30/44: calculate_wiki_breadth_ad_line';
    PERFORM model.calculate_wiki_breadth_ad_line();
    RAISE NOTICE 'Completado calculate_wiki_breadth_ad_line en % segundos', EXTRACT(EPOCH FROM clock_timestamp()-v_started);
    -- Paso 31/44: calculate_wiki_breadth_advance_decline.
    v_started := clock_timestamp();
    RAISE NOTICE 'Paso 31/44: calculate_wiki_breadth_advance_decline';
    PERFORM model.calculate_wiki_breadth_advance_decline();
    RAISE NOTICE 'Completado calculate_wiki_breadth_advance_decline en % segundos', EXTRACT(EPOCH FROM clock_timestamp()-v_started);
    -- Paso 32/44: calculate_wiki_breadth_mcclellan.
    v_started := clock_timestamp();
    RAISE NOTICE 'Paso 32/44: calculate_wiki_breadth_mcclellan';
    PERFORM model.calculate_wiki_breadth_mcclellan();
    RAISE NOTICE 'Completado calculate_wiki_breadth_mcclellan en % segundos', EXTRACT(EPOCH FROM clock_timestamp()-v_started);
    -- Paso 33/44: calculate_wiki_breadth_nhnl.
    v_started := clock_timestamp();
    RAISE NOTICE 'Paso 33/44: calculate_wiki_breadth_nhnl';
    PERFORM model.calculate_wiki_breadth_nhnl();
    RAISE NOTICE 'Completado calculate_wiki_breadth_nhnl en % segundos', EXTRACT(EPOCH FROM clock_timestamp()-v_started);
    -- Paso 34/44: calculate_wiki_breadth_trin.
    v_started := clock_timestamp();
    RAISE NOTICE 'Paso 34/44: calculate_wiki_breadth_trin';
    PERFORM model.calculate_wiki_breadth_trin();
    RAISE NOTICE 'Completado calculate_wiki_breadth_trin en % segundos', EXTRACT(EPOCH FROM clock_timestamp()-v_started);
    -- Paso 35/44: calculate_wiki_return_dispersion.
    v_started := clock_timestamp();
    RAISE NOTICE 'Paso 35/44: calculate_wiki_return_dispersion';
    PERFORM model.calculate_wiki_return_dispersion();
    RAISE NOTICE 'Completado calculate_wiki_return_dispersion en % segundos', EXTRACT(EPOCH FROM clock_timestamp()-v_started);
    -- Paso 36/44: calculate_yahoo_bull_bear_volume.
    v_started := clock_timestamp();
    RAISE NOTICE 'Paso 36/44: calculate_yahoo_bull_bear_volume';
    PERFORM model.calculate_yahoo_bull_bear_volume();
    RAISE NOTICE 'Completado calculate_yahoo_bull_bear_volume en % segundos', EXTRACT(EPOCH FROM clock_timestamp()-v_started);
    -- Paso 37/44: calculate_yahoo_consumer_discretionary_staples.
    v_started := clock_timestamp();
    RAISE NOTICE 'Paso 37/44: calculate_yahoo_consumer_discretionary_staples';
    PERFORM model.calculate_yahoo_consumer_discretionary_staples();
    RAISE NOTICE 'Completado calculate_yahoo_consumer_discretionary_staples en % segundos', EXTRACT(EPOCH FROM clock_timestamp()-v_started);
    -- Paso 38/44: calculate_yahoo_defensive_cyclical.
    v_started := clock_timestamp();
    RAISE NOTICE 'Paso 38/44: calculate_yahoo_defensive_cyclical';
    PERFORM model.calculate_yahoo_defensive_cyclical();
    RAISE NOTICE 'Completado calculate_yahoo_defensive_cyclical en % segundos', EXTRACT(EPOCH FROM clock_timestamp()-v_started);
    -- Paso 39/44: calculate_yahoo_downside_variation_ratio.
    v_started := clock_timestamp();
    RAISE NOTICE 'Paso 39/44: calculate_yahoo_downside_variation_ratio';
    PERFORM model.calculate_yahoo_downside_variation_ratio();
    RAISE NOTICE 'Completado calculate_yahoo_downside_variation_ratio en % segundos', EXTRACT(EPOCH FROM clock_timestamp()-v_started);
    -- Paso 40/44: calculate_yahoo_momentum.
    v_started := clock_timestamp();
    RAISE NOTICE 'Paso 40/44: calculate_yahoo_momentum';
    PERFORM model.calculate_yahoo_momentum();
    RAISE NOTICE 'Completado calculate_yahoo_momentum en % segundos', EXTRACT(EPOCH FROM clock_timestamp()-v_started);
    -- Paso 41/44: calculate_yahoo_sectoral_return_dispersion.
    v_started := clock_timestamp();
    RAISE NOTICE 'Paso 41/44: calculate_yahoo_sectoral_return_dispersion';
    PERFORM model.calculate_yahoo_sectoral_return_dispersion();
    RAISE NOTICE 'Completado calculate_yahoo_sectoral_return_dispersion en % segundos', EXTRACT(EPOCH FROM clock_timestamp()-v_started);
    -- Paso 42/44: calculate_yahoo_sma.
    v_started := clock_timestamp();
    RAISE NOTICE 'Paso 42/44: calculate_yahoo_sma';
    PERFORM model.calculate_yahoo_sma();
    RAISE NOTICE 'Completado calculate_yahoo_sma en % segundos', EXTRACT(EPOCH FROM clock_timestamp()-v_started);
    -- Paso 43/44: calculate_wiki_breadth_trin_wma.
    v_started := clock_timestamp();
    RAISE NOTICE 'Paso 43/44: calculate_wiki_breadth_trin_wma';
    PERFORM model.calculate_wiki_breadth_trin_wma();
    RAISE NOTICE 'Completado calculate_wiki_breadth_trin_wma en % segundos', EXTRACT(EPOCH FROM clock_timestamp()-v_started);
    -- Paso 44/44: calculate_wiki_breadth_wma.
    v_started := clock_timestamp();
    RAISE NOTICE 'Paso 44/44: calculate_wiki_breadth_wma';
    PERFORM model.calculate_wiki_breadth_wma();
    RAISE NOTICE 'Completado calculate_wiki_breadth_wma en % segundos', EXTRACT(EPOCH FROM clock_timestamp()-v_started);
    -- La ausencia completa de una salida indica una carga o configuración incompleta.
    FOREACH v_table IN ARRAY ARRAY['calendar_features','fred_dgs10_change','fred_t10y2y','fred_t10y2y_change','fred_vix_change','fred_vix_vxv_ratio','fred_vix_zscore','fredyahoo_variance_risk_premium_aprox','wiki_breadth_ad_line','wiki_breadth_advance_decline','wiki_breadth_daily','wiki_breadth_equal_weight','wiki_breadth_mcclellan','wiki_breadth_nhnl','wiki_breadth_traded_value','wiki_breadth_trin_wma','wiki_daily_returns','wiki_return_dispersion','yahoo_bull_bear_volume','yahoo_consumer_discretionary_staples','yahoo_defensive_cyclical','yahoo_downside_variation_ratio','yahoo_etf_breadth_sma','yahoo_hyg_ief_ratio','yahoo_iwm_spy_ratio','yahoo_log_returns','yahoo_long_term_volatility','yahoo_lqd_ief_ratio','yahoo_momentum','yahoo_relative_volume','yahoo_return_vix_interaction','yahoo_returns','yahoo_rsi','yahoo_rsp_spy_ratio','yahoo_sectoral_return_dispersion','yahoo_short_term_volatility','yahoo_sma','yahoo_sma_distance','yahoo_sma_distance_volatility_adjusted','yahoo_spy_gld_corr','yahoo_spy_tlt_corr','yahoo_spy_uup_corr','yahoo_vix9d_vix_ratio','yahoo_volatility_short_long_ratio'] LOOP
        EXECUTE format('SELECT EXISTS (SELECT 1 FROM model.%I)', v_table) INTO v_has_rows;
        IF NOT v_has_rows THEN
            RAISE EXCEPTION 'El generador no ha producido datos en model.%', v_table;
        END IF;
    END LOOP;
END;
$$;


--
-- Name: FUNCTION calculate_all_model_schema(); Type: COMMENT; Schema: model; Owner: -
--

COMMENT ON FUNCTION model.calculate_all_model_schema() IS 'Coordina la reproducción de las 44 tablas de datos MODEL desde CLEAN; requiere MODEL vacío y catálogos preparados. Una sola transacción, sin modificar los esquemas de entrada.';


--
-- Name: calculate_calendar_features(); Type: FUNCTION; Schema: model; Owner: -
--

CREATE FUNCTION model.calculate_calendar_features() RETURNS void
    LANGUAGE plpgsql
    AS $$
BEGIN

    INSERT INTO model.calendar_features (
        instrument_id,
        date,
        weekday,
        month
    )
    SELECT
        15 AS instrument_id,
        r.date,
        EXTRACT(ISODOW FROM r.date)::smallint AS weekday,
        EXTRACT(MONTH FROM r.date)::smallint AS month
    FROM model.yahoo_returns r
    WHERE r.instrument_id = 26

    ON CONFLICT (instrument_id, date)
    DO UPDATE SET
        weekday = EXCLUDED.weekday,
        month = EXCLUDED.month;

END;
$$;


--
-- Name: calculate_fred_dgs10_change(); Type: FUNCTION; Schema: model; Owner: -
--

CREATE FUNCTION model.calculate_fred_dgs10_change() RETURNS integer
    LANGUAGE plpgsql
    AS $$
DECLARE
    v_registros INTEGER;
BEGIN

    DELETE FROM model.fred_dgs10_change
    WHERE instrument_id = 501;

    WITH observaciones AS (
        SELECT
            o.observation_date AS date,
            o.value_original::DOUBLE PRECISION AS rendimiento
        FROM clean.etl_fred_observations AS o
        JOIN raw.fred_downloads AS d
            ON o.download_id = d.download_id
        WHERE d.series_id = 'DGS10'
          AND o.value_original IS NOT NULL
          AND TRIM(o.value_original) NOT IN ('', '.')
    ),
    diferencias AS (
        SELECT
            date,
            rendimiento
                - LAG(rendimiento) OVER (ORDER BY date)
                AS dgs10_change
        FROM observaciones
    )
    INSERT INTO model.fred_dgs10_change (
        instrument_id,
        date,
        dgs10_change
    )
    SELECT
        501,
        date,
        dgs10_change
    FROM diferencias
    WHERE dgs10_change IS NOT NULL;

    GET DIAGNOSTICS v_registros = ROW_COUNT;

    RETURN v_registros;

END;
$$;


--
-- Name: calculate_fred_t10y2y(); Type: FUNCTION; Schema: model; Owner: -
--

CREATE FUNCTION model.calculate_fred_t10y2y() RETURNS integer
    LANGUAGE plpgsql
    AS $_$
DECLARE
    v_registros INTEGER;
BEGIN
    -- Reconstruir los datos de la característica.
    -- Identificador de la serie FRED T10Y2Y: 503.
    DELETE FROM model.fred_t10y2y
    WHERE instrument_id = 503;

    -- Los datos siguen procediendo de FRED T10Y2Y.
    INSERT INTO model.fred_t10y2y (
        instrument_id,
        date,
        t10y2y
    )
    SELECT
        503,
        observation_date,
        TRIM(value_original)::DOUBLE PRECISION
    FROM clean.etl_fred_observations
    WHERE download_id = 3
      AND TRIM(value_original) ~
          '^[+-]?[0-9]+(\.[0-9]+)?$'
    ORDER BY observation_date;

    GET DIAGNOSTICS v_registros = ROW_COUNT;

    RETURN v_registros;
END;
$_$;


--
-- Name: calculate_fred_t10y2y_change(); Type: FUNCTION; Schema: model; Owner: -
--

CREATE FUNCTION model.calculate_fred_t10y2y_change() RETURNS integer
    LANGUAGE plpgsql
    AS $$
DECLARE
    v_registros INTEGER;
BEGIN
    -- Regenerar los resultados de esta característica.
    DELETE FROM model.fred_t10y2y_change;

    WITH serie AS (
        SELECT
            o.observation_date AS fecha,
            TRIM(o.value_original)::DOUBLE PRECISION AS valor
        FROM clean.etl_fred_observations AS o
        JOIN raw.fred_downloads AS d
            ON o.download_id = d.download_id
        WHERE d.series_id = 'T10Y2Y'
    ),
    variaciones AS (
        SELECT
            fecha,
            valor - LAG(valor) OVER (
                ORDER BY fecha
            ) AS variacion
        FROM serie
    )
    INSERT INTO model.fred_t10y2y_change (
        instrument_id,
        date,
        t10y2y_change
    )
    SELECT
        503,
        fecha,
        variacion
    FROM variaciones
    WHERE variacion IS NOT NULL;

    GET DIAGNOSTICS v_registros = ROW_COUNT;

    RETURN v_registros;
END;
$$;


--
-- Name: calculate_fred_vix_change(); Type: FUNCTION; Schema: model; Owner: -
--

CREATE FUNCTION model.calculate_fred_vix_change() RETURNS void
    LANGUAGE plpgsql
    AS $$
BEGIN
    INSERT INTO model.fred_vix_change (
        instrument_id,
        date,
        vix_change_1,
        vix_change_5,
        vix_change_20
    )
    WITH vix AS (
        SELECT
            o.observation_date,
            o.value_original::double precision AS vix_value
        FROM clean.etl_fred_observations AS o
        JOIN raw.fred_downloads AS d
            ON d.download_id = o.download_id
        WHERE d.series_id = 'VIXCLS'
    ),
    calculated AS (
        SELECT
            observation_date,
            vix_value
                - LAG(vix_value, 1) OVER (
                    ORDER BY observation_date
                ) AS change_1,
            vix_value
                - LAG(vix_value, 5) OVER (
                    ORDER BY observation_date
                ) AS change_5,
            vix_value
                - LAG(vix_value, 20) OVER (
                    ORDER BY observation_date
                ) AS change_20
        FROM vix
    )
    SELECT
        504,
        observation_date,
        change_1,
        change_5,
        change_20
    FROM calculated
    WHERE change_1 IS NOT NULL
      AND change_5 IS NOT NULL
      AND change_20 IS NOT NULL
    ON CONFLICT (instrument_id, date)
    DO UPDATE SET
        vix_change_1 = EXCLUDED.vix_change_1,
        vix_change_5 = EXCLUDED.vix_change_5,
        vix_change_20 = EXCLUDED.vix_change_20;
END;
$$;


--
-- Name: calculate_fred_vix_vxv_ratio(); Type: FUNCTION; Schema: model; Owner: -
--

CREATE FUNCTION model.calculate_fred_vix_vxv_ratio() RETURNS void
    LANGUAGE plpgsql
    AS $$
BEGIN
    INSERT INTO model.fred_vix_vxv_ratio (
        instrument_id,
        date,
        vix_vxv_ratio
    )
    SELECT
        504 AS instrument_id,
        vix.observation_date AS date,
        vix.value_original::double precision
            / vxv.value_original::double precision
            AS vix_vxv_ratio
    FROM clean.etl_fred_observations AS vix
    JOIN raw.fred_downloads AS dvix
        ON dvix.download_id = vix.download_id
       AND dvix.series_id = 'VIXCLS'
    JOIN clean.etl_fred_observations AS vxv
        ON vxv.observation_date = vix.observation_date
    JOIN raw.fred_downloads AS dvxv
        ON dvxv.download_id = vxv.download_id
       AND dvxv.series_id = 'VXVCLS'
    WHERE vxv.value_original::double precision <> 0

    ON CONFLICT (instrument_id, date)
    DO UPDATE SET
        vix_vxv_ratio = EXCLUDED.vix_vxv_ratio;
END;
$$;


--
-- Name: calculate_fred_vix_zscore(); Type: FUNCTION; Schema: model; Owner: -
--

CREATE FUNCTION model.calculate_fred_vix_zscore() RETURNS void
    LANGUAGE plpgsql
    AS $$
BEGIN
    INSERT INTO model.fred_vix_zscore (
        instrument_id,
        date,
        vix_zscore_5,
        vix_zscore_20,
        vix_zscore_60,
        vix_zscore_125,
        vix_zscore_250
    )
    WITH vix AS (
        SELECT
            o.observation_date,
            o.value_original::double precision AS vix_value
        FROM clean.etl_fred_observations AS o
        JOIN raw.fred_downloads AS d
            ON d.download_id = o.download_id
        WHERE d.series_id = 'VIXCLS'
    ),
    rolling AS (
        SELECT
            observation_date,
            vix_value,

            COUNT(*) OVER w5 AS n5,
            AVG(vix_value) OVER w5 AS avg5,
            STDDEV_SAMP(vix_value) OVER w5 AS std5,

            COUNT(*) OVER w20 AS n20,
            AVG(vix_value) OVER w20 AS avg20,
            STDDEV_SAMP(vix_value) OVER w20 AS std20,

            COUNT(*) OVER w60 AS n60,
            AVG(vix_value) OVER w60 AS avg60,
            STDDEV_SAMP(vix_value) OVER w60 AS std60,

            COUNT(*) OVER w125 AS n125,
            AVG(vix_value) OVER w125 AS avg125,
            STDDEV_SAMP(vix_value) OVER w125 AS std125,

            COUNT(*) OVER w250 AS n250,
            AVG(vix_value) OVER w250 AS avg250,
            STDDEV_SAMP(vix_value) OVER w250 AS std250

        FROM vix
        WINDOW
            w5 AS (
                ORDER BY observation_date
                ROWS BETWEEN 4 PRECEDING AND CURRENT ROW
            ),
            w20 AS (
                ORDER BY observation_date
                ROWS BETWEEN 19 PRECEDING AND CURRENT ROW
            ),
            w60 AS (
                ORDER BY observation_date
                ROWS BETWEEN 59 PRECEDING AND CURRENT ROW
            ),
            w125 AS (
                ORDER BY observation_date
                ROWS BETWEEN 124 PRECEDING AND CURRENT ROW
            ),
            w250 AS (
                ORDER BY observation_date
                ROWS BETWEEN 249 PRECEDING AND CURRENT ROW
            )
    )
    SELECT
        504,
        observation_date,
        (vix_value - avg5) / std5,
        (vix_value - avg20) / std20,
        (vix_value - avg60) / std60,
        (vix_value - avg125) / std125,
        (vix_value - avg250) / std250
    FROM rolling
    WHERE n5 = 5
      AND n20 = 20
      AND n60 = 60
      AND n125 = 125
      AND n250 = 250
      AND std5 > 0
      AND std20 > 0
      AND std60 > 0
      AND std125 > 0
      AND std250 > 0

    ON CONFLICT (instrument_id, date)
    DO UPDATE SET
        vix_zscore_5 = EXCLUDED.vix_zscore_5,
        vix_zscore_20 = EXCLUDED.vix_zscore_20,
        vix_zscore_60 = EXCLUDED.vix_zscore_60,
        vix_zscore_125 = EXCLUDED.vix_zscore_125,
        vix_zscore_250 = EXCLUDED.vix_zscore_250;
END;
$$;


--
-- Name: calculate_fredyahoo_variance_risk_premium_aprox(); Type: FUNCTION; Schema: model; Owner: -
--

CREATE FUNCTION model.calculate_fredyahoo_variance_risk_premium_aprox() RETURNS void
    LANGUAGE plpgsql
    AS $$
BEGIN

    INSERT INTO model.fredyahoo_variance_risk_premium_aprox (
        instrument_id,
        date,
        vrp_5,
        vrp_20,
        vrp_60
    )

    WITH precios AS (
        SELECT
            price_date,
            adjusted_close
        FROM clean.etl_daily_prices
        WHERE instrument_id = 15
          AND adjusted_close > 0
    ),

    retornos AS (
        SELECT
            price_date,
            LN(
                adjusted_close /
                LAG(adjusted_close) OVER (
                    ORDER BY price_date
                )
            ) AS log_return
        FROM precios
    ),

    varianzas AS (
        SELECT
            price_date,
            VAR_POP(log_return) OVER w5 AS var_5,
            VAR_POP(log_return) OVER w20 AS var_20,
            VAR_POP(log_return) OVER w60 AS var_60,

            COUNT(log_return) OVER w5 AS n_5,
            COUNT(log_return) OVER w20 AS n_20,
            COUNT(log_return) OVER w60 AS n_60

        FROM retornos

        WINDOW
            w5 AS (
                ORDER BY price_date
                ROWS BETWEEN 4 PRECEDING AND CURRENT ROW
            ),
            w20 AS (
                ORDER BY price_date
                ROWS BETWEEN 19 PRECEDING AND CURRENT ROW
            ),
            w60 AS (
                ORDER BY price_date
                ROWS BETWEEN 59 PRECEDING AND CURRENT ROW
            )
    ),

    vix AS (
        SELECT
            o.observation_date AS date,
            o.value_original::double precision AS vix_value
        FROM clean.etl_fred_observations o
        JOIN raw.fred_downloads d
            ON d.download_id = o.download_id
        WHERE d.series_id = 'VIXCLS'
    )

    SELECT
        15 AS instrument_id,
        v.price_date AS date,

        POWER(x.vix_value / 100.0, 2)
            - 252.0 * v.var_5 AS vrp_5,

        POWER(x.vix_value / 100.0, 2)
            - 252.0 * v.var_20 AS vrp_20,

        POWER(x.vix_value / 100.0, 2)
            - 252.0 * v.var_60 AS vrp_60

    FROM varianzas v
    JOIN vix x
        ON x.date = v.price_date

    WHERE v.n_5 = 5
      AND v.n_20 = 20
      AND v.n_60 = 60

    ON CONFLICT (instrument_id, date)
    DO UPDATE SET
        vrp_5 = EXCLUDED.vrp_5,
        vrp_20 = EXCLUDED.vrp_20,
        vrp_60 = EXCLUDED.vrp_60;

END;
$$;


--
-- Name: calculate_wiki_breadth_ad_line(); Type: FUNCTION; Schema: model; Owner: -
--

CREATE FUNCTION model.calculate_wiki_breadth_ad_line() RETURNS void
    LANGUAGE plpgsql
    AS $$
BEGIN

    DELETE FROM model.wiki_breadth_ad_line;

    INSERT INTO model.wiki_breadth_ad_line (
        instrument_id,
        date,
        ad_line
    )
    SELECT
        15::bigint AS instrument_id,
        date,
        SUM(
            ticker_up_count::bigint
            - ticker_down_count::bigint
        ) OVER (
            ORDER BY date
            ROWS BETWEEN UNBOUNDED PRECEDING
                     AND CURRENT ROW
        )::double precision AS ad_line
    FROM model.wiki_breadth_daily
    ORDER BY date;

END;
$$;


--
-- Name: calculate_wiki_breadth_advance_decline(); Type: FUNCTION; Schema: model; Owner: -
--

CREATE FUNCTION model.calculate_wiki_breadth_advance_decline() RETURNS void
    LANGUAGE plpgsql
    AS $$
BEGIN

    DELETE FROM model.wiki_breadth_advance_decline;

    INSERT INTO model.wiki_breadth_advance_decline (
        instrument_id,
        date,
        breadth_balance_1,
        breadth_balance_5,
        breadth_balance_20,
        breadth_balance_50,
        breadth_balance_60,
        breadth_balance_125,
        breadth_balance_200,
        breadth_balance_250
    )

    WITH daily AS (
        SELECT
            date,
            ticker_count,
            ticker_up_count - ticker_down_count AS net_advances
        FROM model.wiki_breadth_daily
    ),

    rolling AS (
        SELECT
            date,

            100.0 * net_advances
                / NULLIF(ticker_count, 0)
                AS balance_1,

            100.0 * SUM(net_advances) OVER w5
                / NULLIF(SUM(ticker_count) OVER w5, 0)
                AS balance_5,

            100.0 * SUM(net_advances) OVER w20
                / NULLIF(SUM(ticker_count) OVER w20, 0)
                AS balance_20,

            100.0 * SUM(net_advances) OVER w50
                / NULLIF(SUM(ticker_count) OVER w50, 0)
                AS balance_50,

            100.0 * SUM(net_advances) OVER w60
                / NULLIF(SUM(ticker_count) OVER w60, 0)
                AS balance_60,

            100.0 * SUM(net_advances) OVER w125
                / NULLIF(SUM(ticker_count) OVER w125, 0)
                AS balance_125,

            100.0 * SUM(net_advances) OVER w200
                / NULLIF(SUM(ticker_count) OVER w200, 0)
                AS balance_200,

            100.0 * SUM(net_advances) OVER w250
                / NULLIF(SUM(ticker_count) OVER w250, 0)
                AS balance_250,

            ROW_NUMBER() OVER (ORDER BY date) AS rn

        FROM daily

        WINDOW
            w5 AS (
                ORDER BY date ROWS BETWEEN 4 PRECEDING AND CURRENT ROW
            ),
            w20 AS (
                ORDER BY date ROWS BETWEEN 19 PRECEDING AND CURRENT ROW
            ),
            w50 AS (
                ORDER BY date ROWS BETWEEN 49 PRECEDING AND CURRENT ROW
            ),
            w60 AS (
                ORDER BY date ROWS BETWEEN 59 PRECEDING AND CURRENT ROW
            ),
            w125 AS (
                ORDER BY date ROWS BETWEEN 124 PRECEDING AND CURRENT ROW
            ),
            w200 AS (
                ORDER BY date ROWS BETWEEN 199 PRECEDING AND CURRENT ROW
            ),
            w250 AS (
                ORDER BY date ROWS BETWEEN 249 PRECEDING AND CURRENT ROW
            )
    )

    SELECT
        15::bigint AS instrument_id,
        date,
        balance_1::double precision,
        CASE WHEN rn >= 5 THEN balance_5::double precision END,
        CASE WHEN rn >= 20 THEN balance_20::double precision END,
        CASE WHEN rn >= 50 THEN balance_50::double precision END,
        CASE WHEN rn >= 60 THEN balance_60::double precision END,
        CASE WHEN rn >= 125 THEN balance_125::double precision END,
        CASE WHEN rn >= 200 THEN balance_200::double precision END,
        CASE WHEN rn >= 250 THEN balance_250::double precision END
    FROM rolling;

END;
$$;


--
-- Name: calculate_wiki_breadth_daily(); Type: FUNCTION; Schema: model; Owner: -
--

CREATE FUNCTION model.calculate_wiki_breadth_daily() RETURNS void
    LANGUAGE plpgsql
    AS $$
DECLARE
    r RECORD;
    v_trin DOUBLE PRECISION;
    v_last_valid_trin DOUBLE PRECISION := NULL;
    v_is_imputed BOOLEAN;
BEGIN

    TRUNCATE TABLE model.wiki_breadth_daily;

    INSERT INTO model.wiki_breadth_daily (
        date,
        ticker_count,
        ticker_up_count,
        traded_value_total_usd,
        traded_value_up_usd,
        ticker_down_count,
        traded_value_down_usd
    )

    WITH nyse_sessions AS (
        SELECT
            calendar_date,
            LAG(calendar_date) OVER (
                ORDER BY calendar_date
            ) AS previous_session
        FROM control.market_calendar
        WHERE status = 'OPEN'
    ),

    wiki_prices AS (
        SELECT
            ticker,
            price_date,
            (original->>'adj_close')::numeric AS adj_close,
            (original->>'close')::numeric AS close_price,
            (original->>'volume')::numeric AS volume
        FROM clean.etl_wiki_prices
    ),

    ticker_daily AS (
        SELECT
            current_price.price_date AS date,
            current_price.ticker,

            CASE
                WHEN current_price.adj_close >
                     previous_price.adj_close
                THEN 1
                ELSE 0
            END AS is_up,

            CASE
                WHEN current_price.adj_close <
                     previous_price.adj_close
                THEN 1
                ELSE 0
            END AS is_down,

            current_price.close_price *
            current_price.volume AS traded_value_usd

        FROM wiki_prices current_price

        JOIN nyse_sessions sessions
            ON sessions.calendar_date = current_price.price_date

        JOIN wiki_prices previous_price
            ON previous_price.ticker = current_price.ticker
           AND previous_price.price_date = sessions.previous_session
    )

    SELECT
        date,

        COUNT(*)::integer AS ticker_count,

        SUM(is_up)::integer AS ticker_up_count,

        SUM(traded_value_usd) AS traded_value_total_usd,

        SUM(
            CASE
                WHEN is_up = 1 THEN traded_value_usd
                ELSE 0
            END
        ) AS traded_value_up_usd,

        SUM(is_down)::integer AS ticker_down_count,

        SUM(
            CASE
                WHEN is_down = 1 THEN traded_value_usd
                ELSE 0
            END
        ) AS traded_value_down_usd

    FROM ticker_daily
    GROUP BY date;

    -- TRIN diario e imputación con el último valor válido.
    FOR r IN
        SELECT
            date,
            ticker_up_count,
            ticker_down_count,
            traded_value_up_usd,
            traded_value_down_usd
        FROM model.wiki_breadth_daily
        ORDER BY date
    LOOP

        IF r.ticker_up_count > 0
           AND r.ticker_down_count > 0
           AND r.traded_value_up_usd > 0
           AND r.traded_value_down_usd > 0
        THEN

            v_trin :=
                (
                    r.ticker_up_count::DOUBLE PRECISION
                    * r.traded_value_down_usd::DOUBLE PRECISION
                )
                /
                (
                    r.ticker_down_count::DOUBLE PRECISION
                    * r.traded_value_up_usd::DOUBLE PRECISION
                );

            v_last_valid_trin := v_trin;
            v_is_imputed := FALSE;

        ELSE

            v_trin := v_last_valid_trin;
            v_is_imputed := TRUE;

        END IF;

        UPDATE model.wiki_breadth_daily
        SET
            trin = v_trin,
            trin_is_imputed = v_is_imputed
        WHERE date = r.date;

    END LOOP;

    -- Nuevos máximos, mínimos y NHNL de 52 semanas.
    PERFORM model.calculate_wiki_breadth_new_high_low_252();

END;
$$;


--
-- Name: calculate_wiki_breadth_mcclellan(); Type: FUNCTION; Schema: model; Owner: -
--

CREATE FUNCTION model.calculate_wiki_breadth_mcclellan() RETURNS void
    LANGUAGE plpgsql
    AS $$
DECLARE
    r RECORD;
    v_balance DOUBLE PRECISION;
    v_ema19 DOUBLE PRECISION;
    v_ema39 DOUBLE PRECISION;
BEGIN
    DELETE FROM model.wiki_breadth_mcclellan;

    v_balance := NULL;
    v_ema19 := NULL;
    v_ema39 := NULL;

    FOR r IN
        SELECT
            date,
            ticker_up_count,
            ticker_down_count
        FROM model.wiki_breadth_daily
        ORDER BY date
    LOOP
        IF (r.ticker_up_count + r.ticker_down_count) > 0 THEN

            v_balance :=
                1000.0 *
                (r.ticker_up_count - r.ticker_down_count)::DOUBLE PRECISION
                /
                (r.ticker_up_count + r.ticker_down_count);

        END IF;

        IF v_balance IS NOT NULL THEN

            IF v_ema19 IS NULL THEN
                v_ema19 := v_balance;
                v_ema39 := v_balance;
            ELSE
                v_ema19 := 0.10 * v_balance
                           + 0.90 * v_ema19;

                v_ema39 := 0.05 * v_balance
                           + 0.95 * v_ema39;
            END IF;

            INSERT INTO model.wiki_breadth_mcclellan (
                instrument_id,
                date,
                mcclellan_oscillator
            )
            VALUES (
                15,
                r.date,
                v_ema19 - v_ema39
            );

        END IF;
    END LOOP;
END;
$$;


--
-- Name: calculate_wiki_breadth_new_high_low_252(); Type: FUNCTION; Schema: model; Owner: -
--

CREATE FUNCTION model.calculate_wiki_breadth_new_high_low_252() RETURNS void
    LANGUAGE plpgsql
    AS $$
BEGIN

    -- Reinicializar los cuatro resultados.
    UPDATE model.wiki_breadth_daily
    SET
        new_high_252 = 0,
        new_low_252 = 0,
        eligible_252 = 0,
        nhnl_252 = NULL
    WHERE new_high_252 <> 0
       OR new_low_252 <> 0
       OR eligible_252 <> 0
       OR nhnl_252 IS NOT NULL;

    WITH sesiones AS MATERIALIZED (
        SELECT
            calendar_date,
            ROW_NUMBER() OVER (
                ORDER BY calendar_date
            )::bigint AS sesion_id
        FROM control.market_calendar
        WHERE status = 'OPEN'
    ),

    precios AS MATERIALIZED (
        SELECT
            p.ticker,
            p.price_date AS date,
            s.sesion_id,
            (p.original->>'adj_high')::numeric AS adj_high,
            (p.original->>'adj_low')::numeric AS adj_low
        FROM clean.etl_wiki_prices p
        JOIN sesiones s
            ON s.calendar_date = p.price_date
    ),

    diferencias AS (
        SELECT
            *,
            LAG(sesion_id) OVER (
                PARTITION BY ticker
                ORDER BY sesion_id
            ) AS sesion_anterior
        FROM precios
    ),

    segmentos AS (
        SELECT
            *,
            SUM(
                CASE
                    WHEN sesion_anterior IS NULL
                      OR sesion_id - sesion_anterior - 1 > 5
                    THEN 1
                    ELSE 0
                END
            ) OVER (
                PARTITION BY ticker
                ORDER BY sesion_id
                ROWS UNBOUNDED PRECEDING
            ) AS segmento_id
        FROM diferencias
    ),

    ventanas AS (
        SELECT
            ticker,
            date,
            sesion_id,
            adj_high,
            adj_low,

            MIN(sesion_id) OVER (
                PARTITION BY ticker, segmento_id
            ) AS inicio_segmento,

            MAX(adj_high) OVER (
                PARTITION BY ticker, segmento_id
                ORDER BY sesion_id
                RANGE BETWEEN 252 PRECEDING
                          AND 1 PRECEDING
            ) AS max_anterior,

            MIN(adj_low) OVER (
                PARTITION BY ticker, segmento_id
                ORDER BY sesion_id
                RANGE BETWEEN 252 PRECEDING
                          AND 1 PRECEDING
            ) AS min_anterior

        FROM segmentos
    ),

    eventos AS (
        SELECT
            date,

            CASE
                WHEN sesion_id - inicio_segmento >= 252
                THEN 1
                ELSE 0
            END AS elegible,

            CASE
                WHEN sesion_id - inicio_segmento >= 252
                 AND adj_high > max_anterior
                THEN 1
                ELSE 0
            END AS nuevo_maximo,

            CASE
                WHEN sesion_id - inicio_segmento >= 252
                 AND adj_low < min_anterior
                THEN 1
                ELSE 0
            END AS nuevo_minimo

        FROM ventanas
    ),

    agregados AS (
        SELECT
            date,
            SUM(elegible)::integer AS k,
            SUM(nuevo_maximo)::integer AS nh,
            SUM(nuevo_minimo)::integer AS nl
        FROM eventos
        GROUP BY date
    )

    UPDATE model.wiki_breadth_daily d
    SET
        new_high_252 = a.nh,
        new_low_252 = a.nl,
        eligible_252 = a.k,
        nhnl_252 = (a.nh - a.nl)::numeric
                   / NULLIF(a.k, 0)
    FROM agregados a
    WHERE d.date = a.date;

END;
$$;


--
-- Name: calculate_wiki_breadth_nhnl(); Type: FUNCTION; Schema: model; Owner: -
--

CREATE FUNCTION model.calculate_wiki_breadth_nhnl() RETURNS void
    LANGUAGE plpgsql
    AS $$
BEGIN

    TRUNCATE TABLE model.wiki_breadth_nhnl;

    INSERT INTO model.wiki_breadth_nhnl (
        instrument_id,
        date,
        nhnl_252
    )
    SELECT
        15 AS instrument_id,
        date,
        nhnl_252::double precision
    FROM model.wiki_breadth_daily
    ORDER BY date;

END;
$$;


--
-- Name: calculate_wiki_breadth_trin(); Type: FUNCTION; Schema: model; Owner: -
--

CREATE FUNCTION model.calculate_wiki_breadth_trin() RETURNS void
    LANGUAGE plpgsql
    AS $$
DECLARE
    r RECORD;
    v_trin DOUBLE PRECISION;
    v_last_valid_trin DOUBLE PRECISION := NULL;
    v_is_imputed BOOLEAN;
BEGIN
    FOR r IN
        SELECT
            date,
            ticker_up_count,
            ticker_down_count,
            traded_value_up_usd,
            traded_value_down_usd
        FROM model.wiki_breadth_daily
        ORDER BY date
    LOOP
        IF r.ticker_up_count > 0
           AND r.ticker_down_count > 0
           AND r.traded_value_up_usd > 0
           AND r.traded_value_down_usd > 0
        THEN
            v_trin :=
                (
                    r.ticker_up_count::DOUBLE PRECISION
                    * r.traded_value_down_usd::DOUBLE PRECISION
                )
                /
                (
                    r.ticker_down_count::DOUBLE PRECISION
                    * r.traded_value_up_usd::DOUBLE PRECISION
                );

            v_last_valid_trin := v_trin;
            v_is_imputed := FALSE;
        ELSE
            v_trin := v_last_valid_trin;
            v_is_imputed := TRUE;
        END IF;

        UPDATE model.wiki_breadth_daily
        SET
            trin = v_trin,
            trin_is_imputed = v_is_imputed
        WHERE date = r.date;
    END LOOP;
END;
$$;


--
-- Name: calculate_wiki_breadth_trin_wma(); Type: FUNCTION; Schema: model; Owner: -
--

CREATE FUNCTION model.calculate_wiki_breadth_trin_wma() RETURNS void
    LANGUAGE plpgsql
    AS $$
BEGIN

    TRUNCATE TABLE model.wiki_breadth_trin_wma;

    INSERT INTO model.wiki_breadth_trin_wma (
        instrument_id,
        date,
        trin_wma_1,
        trin_wma_5,
        trin_wma_20,
        trin_wma_50,
        trin_wma_60,
        trin_wma_125,
        trin_wma_200,
        trin_wma_250
    )

    WITH ordered_data AS (
        SELECT
            date,
            trin,
            ROW_NUMBER() OVER (ORDER BY date) AS rn
        FROM model.wiki_breadth_daily
    ),

    weighted_values AS (
        SELECT
            current_row.date,
            current_row.rn,
            horizons.horizon_n,

            COUNT(previous_row.trin) AS observations,

            SUM(
                previous_row.trin
                * (
                    horizons.horizon_n
                    - (current_row.rn - previous_row.rn)
                )
            ) AS weighted_sum

        FROM ordered_data current_row

        CROSS JOIN (
            VALUES
                (1), (5), (20), (50), (60),
                (125), (200), (250)
        ) AS horizons(horizon_n)

        LEFT JOIN ordered_data previous_row
            ON previous_row.rn BETWEEN
                current_row.rn - horizons.horizon_n + 1
                AND current_row.rn

        GROUP BY
            current_row.date,
            current_row.rn,
            horizons.horizon_n
    ),

    calculated_wma AS (
        SELECT
            date,
            horizon_n,

            CASE
                WHEN observations = horizon_n
                THEN
                    weighted_sum
                    / (
                        horizon_n
                        * (horizon_n + 1) / 2.0
                    )
                ELSE NULL
            END AS wma

        FROM weighted_values
    )

    SELECT
        15 AS instrument_id,
        date,

        MAX(wma) FILTER (WHERE horizon_n = 1),
        MAX(wma) FILTER (WHERE horizon_n = 5),
        MAX(wma) FILTER (WHERE horizon_n = 20),
        MAX(wma) FILTER (WHERE horizon_n = 50),
        MAX(wma) FILTER (WHERE horizon_n = 60),
        MAX(wma) FILTER (WHERE horizon_n = 125),
        MAX(wma) FILTER (WHERE horizon_n = 200),
        MAX(wma) FILTER (WHERE horizon_n = 250)

    FROM calculated_wma
    GROUP BY date
    ORDER BY date;

END;
$$;


--
-- Name: calculate_wiki_breadth_wma(); Type: FUNCTION; Schema: model; Owner: -
--

CREATE FUNCTION model.calculate_wiki_breadth_wma() RETURNS void
    LANGUAGE plpgsql
    AS $$
BEGIN

    DELETE FROM model.wiki_breadth_equal_weight;
    DELETE FROM model.wiki_breadth_traded_value;

    DROP TABLE IF EXISTS pg_temp.tmp_wiki_breadth_wma;

    CREATE TEMP TABLE tmp_wiki_breadth_wma
    ON COMMIT DROP
    AS
    WITH windows AS (
        SELECT unnest(
            ARRAY[1, 5, 20, 50, 60, 125, 200, 250]
        ) AS horizon_n
    ),

    rolling AS (
        SELECT
            d.date,
            w.horizon_n,

            ROW_NUMBER() OVER (
                PARTITION BY w.horizon_n
                ORDER BY d.date
            ) AS row_num,

            SUM(d.ticker_count) OVER (
                PARTITION BY w.horizon_n
                ORDER BY d.date
                ROWS BETWEEN UNBOUNDED PRECEDING
                         AND CURRENT ROW
            ) AS cumulative_tickers,

            SUM(d.ticker_up_count) OVER (
                PARTITION BY w.horizon_n
                ORDER BY d.date
                ROWS BETWEEN UNBOUNDED PRECEDING
                         AND CURRENT ROW
            ) AS cumulative_up,

            SUM(d.traded_value_total_usd) OVER (
                PARTITION BY w.horizon_n
                ORDER BY d.date
                ROWS BETWEEN UNBOUNDED PRECEDING
                         AND CURRENT ROW
            ) AS cumulative_value,

            SUM(d.traded_value_up_usd) OVER (
                PARTITION BY w.horizon_n
                ORDER BY d.date
                ROWS BETWEEN UNBOUNDED PRECEDING
                         AND CURRENT ROW
            ) AS cumulative_up_value

        FROM model.wiki_breadth_daily d
        CROSS JOIN windows w
    ),

    calculated AS (
        SELECT
            date,
            horizon_n,
            row_num,

            cumulative_tickers
              - COALESCE(
                    LAG(cumulative_tickers, horizon_n)
                    OVER (
                        PARTITION BY horizon_n
                        ORDER BY date
                    ), 0
                ) AS ticker_count,

            cumulative_up
              - COALESCE(
                    LAG(cumulative_up, horizon_n)
                    OVER (
                        PARTITION BY horizon_n
                        ORDER BY date
                    ), 0
                ) AS ticker_up_count,

            cumulative_value
              - COALESCE(
                    LAG(cumulative_value, horizon_n)
                    OVER (
                        PARTITION BY horizon_n
                        ORDER BY date
                    ), 0
                ) AS traded_value_total_usd,

            cumulative_up_value
              - COALESCE(
                    LAG(cumulative_up_value, horizon_n)
                    OVER (
                        PARTITION BY horizon_n
                        ORDER BY date
                    ), 0
                ) AS traded_value_up_usd

        FROM rolling
    )

    SELECT
        date,
        horizon_n,
        ticker_count,
        ticker_up_count,
        traded_value_total_usd,
        traded_value_up_usd
    FROM calculated
    WHERE row_num >= horizon_n;

    -- Familia 25: amplitud ponderada por número de tickers

    INSERT INTO model.wiki_breadth_equal_weight (
        instrument_id,
        date,
        breadth_count_1,
        breadth_count_5,
        breadth_count_20,
        breadth_count_50,
        breadth_count_60,
        breadth_count_125,
        breadth_count_200,
        breadth_count_250
    )
    SELECT
        15 AS instrument_id,
        d.date,

        MAX(100.0 * t.ticker_up_count
            / NULLIF(t.ticker_count, 0))
            FILTER (WHERE t.horizon_n = 1),

        MAX(100.0 * t.ticker_up_count
            / NULLIF(t.ticker_count, 0))
            FILTER (WHERE t.horizon_n = 5),

        MAX(100.0 * t.ticker_up_count
            / NULLIF(t.ticker_count, 0))
            FILTER (WHERE t.horizon_n = 20),

        MAX(100.0 * t.ticker_up_count
            / NULLIF(t.ticker_count, 0))
            FILTER (WHERE t.horizon_n = 50),

        MAX(100.0 * t.ticker_up_count
            / NULLIF(t.ticker_count, 0))
            FILTER (WHERE t.horizon_n = 60),

        MAX(100.0 * t.ticker_up_count
            / NULLIF(t.ticker_count, 0))
            FILTER (WHERE t.horizon_n = 125),

        MAX(100.0 * t.ticker_up_count
            / NULLIF(t.ticker_count, 0))
            FILTER (WHERE t.horizon_n = 200),

        MAX(100.0 * t.ticker_up_count
            / NULLIF(t.ticker_count, 0))
            FILTER (WHERE t.horizon_n = 250)

    FROM model.wiki_breadth_daily d
    LEFT JOIN tmp_wiki_breadth_wma t
        ON t.date = d.date
    GROUP BY d.date;

    -- Familia 26: amplitud ponderada por dinero negociado

    INSERT INTO model.wiki_breadth_traded_value (
        instrument_id,
        date,
        breadth_value_1,
        breadth_value_5,
        breadth_value_20,
        breadth_value_50,
        breadth_value_60,
        breadth_value_125,
        breadth_value_200,
        breadth_value_250
    )
    SELECT
        15 AS instrument_id,
        d.date,

        MAX(100.0 * t.traded_value_up_usd
            / NULLIF(t.traded_value_total_usd, 0))
            FILTER (WHERE t.horizon_n = 1),

        MAX(100.0 * t.traded_value_up_usd
            / NULLIF(t.traded_value_total_usd, 0))
            FILTER (WHERE t.horizon_n = 5),

        MAX(100.0 * t.traded_value_up_usd
            / NULLIF(t.traded_value_total_usd, 0))
            FILTER (WHERE t.horizon_n = 20),

        MAX(100.0 * t.traded_value_up_usd
            / NULLIF(t.traded_value_total_usd, 0))
            FILTER (WHERE t.horizon_n = 50),

        MAX(100.0 * t.traded_value_up_usd
            / NULLIF(t.traded_value_total_usd, 0))
            FILTER (WHERE t.horizon_n = 60),

        MAX(100.0 * t.traded_value_up_usd
            / NULLIF(t.traded_value_total_usd, 0))
            FILTER (WHERE t.horizon_n = 125),

        MAX(100.0 * t.traded_value_up_usd
            / NULLIF(t.traded_value_total_usd, 0))
            FILTER (WHERE t.horizon_n = 200),

        MAX(100.0 * t.traded_value_up_usd
            / NULLIF(t.traded_value_total_usd, 0))
            FILTER (WHERE t.horizon_n = 250)

    FROM model.wiki_breadth_daily d
    LEFT JOIN tmp_wiki_breadth_wma t
        ON t.date = d.date
    GROUP BY d.date;

END;
$$;


--
-- Name: calculate_wiki_daily_returns(); Type: FUNCTION; Schema: model; Owner: -
--

CREATE FUNCTION model.calculate_wiki_daily_returns() RETURNS void
    LANGUAGE plpgsql
    AS $$
BEGIN

    TRUNCATE TABLE model.wiki_daily_returns;

    INSERT INTO model.wiki_daily_returns (
        ticker,
        date,
        adjusted_close,
        previous_adjusted_close,
        daily_return
    )

    WITH nyse_sessions AS (
        SELECT
            calendar_date,
            LAG(calendar_date) OVER (
                ORDER BY calendar_date
            ) AS previous_session
        FROM control.market_calendar
        WHERE status = 'OPEN'
    ),

    wiki_prices AS (
        SELECT
            ticker,
            price_date,
            (original->>'adj_close')::numeric AS adjusted_close
        FROM clean.etl_wiki_prices
    )

    SELECT
        current_price.ticker,
        current_price.price_date,
        current_price.adjusted_close,
        previous_price.adjusted_close,

        CASE
            WHEN previous_price.adjusted_close > 0
            THEN (
                current_price.adjusted_close
                / previous_price.adjusted_close
                - 1
            )::DOUBLE PRECISION
            ELSE NULL
        END AS daily_return

    FROM wiki_prices current_price

    JOIN nyse_sessions sessions
        ON sessions.calendar_date = current_price.price_date

    LEFT JOIN wiki_prices previous_price
        ON previous_price.ticker = current_price.ticker
       AND previous_price.price_date = sessions.previous_session
       AND previous_price.adjusted_close > 0

    WHERE current_price.adjusted_close > 0;

END;
$$;


--
-- Name: calculate_wiki_return_dispersion(); Type: FUNCTION; Schema: model; Owner: -
--

CREATE FUNCTION model.calculate_wiki_return_dispersion() RETURNS void
    LANGUAGE plpgsql
    AS $$
BEGIN

    DELETE FROM model.wiki_return_dispersion;

    INSERT INTO model.wiki_return_dispersion (
        instrument_id,
        date,
        ticker_count,
        dispersion
    )
    SELECT
        15 AS instrument_id,
        d.date,
        COUNT(r.daily_return)::INTEGER AS ticker_count,

        CASE
            WHEN COUNT(r.daily_return) >= 2
            THEN STDDEV_POP(r.daily_return)
            ELSE NULL
        END AS dispersion

    FROM (
        SELECT DISTINCT date
        FROM model.wiki_daily_returns
    ) d

    LEFT JOIN model.wiki_daily_returns r
        ON r.date = d.date
       AND r.daily_return IS NOT NULL

    GROUP BY d.date
    ORDER BY d.date;

END;
$$;


--
-- Name: calculate_yahoo_bull_bear_volume(); Type: FUNCTION; Schema: model; Owner: -
--

CREATE FUNCTION model.calculate_yahoo_bull_bear_volume() RETURNS void
    LANGUAGE plpgsql
    AS $$
BEGIN
    DELETE FROM model.yahoo_bull_bear_volume
    WHERE instrument_id = 1;

    INSERT INTO model.yahoo_bull_bear_volume (
        instrument_id,
        date,
        bv_5,
        bv_20,
        bv_50,
        bv_60,
        bv_125,
        bv_200,
        bv_250
    )
    WITH base AS (
        SELECT
            c.instrument_id,
            c.price_date AS date,
            c.volume::double precision AS volumen,
            CASE
                WHEN r.return_1 > 0 THEN 1.0
                WHEN r.return_1 < 0 THEN -1.0
                WHEN r.return_1 = 0 THEN 0.0
                ELSE NULL
            END AS signo
        FROM clean.etl_daily_prices c
        JOIN model.yahoo_returns r
            ON c.instrument_id = r.instrument_id
           AND c.price_date = r.date
        WHERE c.instrument_id = 1
    ),
    calculos AS (
        SELECT
            instrument_id,
            date,
            ROW_NUMBER() OVER (
                PARTITION BY instrument_id
                ORDER BY date
            ) AS rn,

            SUM(volumen * signo) OVER w5 AS num_5,
            SUM(volumen) OVER w5 AS den_5,
            COUNT(signo) OVER w5 AS cnt_5,

            SUM(volumen * signo) OVER w20 AS num_20,
            SUM(volumen) OVER w20 AS den_20,
            COUNT(signo) OVER w20 AS cnt_20,

            SUM(volumen * signo) OVER w50 AS num_50,
            SUM(volumen) OVER w50 AS den_50,
            COUNT(signo) OVER w50 AS cnt_50,

            SUM(volumen * signo) OVER w60 AS num_60,
            SUM(volumen) OVER w60 AS den_60,
            COUNT(signo) OVER w60 AS cnt_60,

            SUM(volumen * signo) OVER w125 AS num_125,
            SUM(volumen) OVER w125 AS den_125,
            COUNT(signo) OVER w125 AS cnt_125,

            SUM(volumen * signo) OVER w200 AS num_200,
            SUM(volumen) OVER w200 AS den_200,
            COUNT(signo) OVER w200 AS cnt_200,

            SUM(volumen * signo) OVER w250 AS num_250,
            SUM(volumen) OVER w250 AS den_250,
            COUNT(signo) OVER w250 AS cnt_250

        FROM base
        WINDOW
            w5 AS (
                PARTITION BY instrument_id
                ORDER BY date
                ROWS BETWEEN 4 PRECEDING AND CURRENT ROW
            ),
            w20 AS (
                PARTITION BY instrument_id
                ORDER BY date
                ROWS BETWEEN 19 PRECEDING AND CURRENT ROW
            ),
            w50 AS (
                PARTITION BY instrument_id
                ORDER BY date
                ROWS BETWEEN 49 PRECEDING AND CURRENT ROW
            ),
            w60 AS (
                PARTITION BY instrument_id
                ORDER BY date
                ROWS BETWEEN 59 PRECEDING AND CURRENT ROW
            ),
            w125 AS (
                PARTITION BY instrument_id
                ORDER BY date
                ROWS BETWEEN 124 PRECEDING AND CURRENT ROW
            ),
            w200 AS (
                PARTITION BY instrument_id
                ORDER BY date
                ROWS BETWEEN 199 PRECEDING AND CURRENT ROW
            ),
            w250 AS (
                PARTITION BY instrument_id
                ORDER BY date
                ROWS BETWEEN 249 PRECEDING AND CURRENT ROW
            )
    )
    SELECT
        instrument_id,
        date,
        CASE WHEN rn >= 5 AND cnt_5 = 5
            THEN num_5 / NULLIF(den_5, 0) END,
        CASE WHEN rn >= 20 AND cnt_20 = 20
            THEN num_20 / NULLIF(den_20, 0) END,
        CASE WHEN rn >= 50 AND cnt_50 = 50
            THEN num_50 / NULLIF(den_50, 0) END,
        CASE WHEN rn >= 60 AND cnt_60 = 60
            THEN num_60 / NULLIF(den_60, 0) END,
        CASE WHEN rn >= 125 AND cnt_125 = 125
            THEN num_125 / NULLIF(den_125, 0) END,
        CASE WHEN rn >= 200 AND cnt_200 = 200
            THEN num_200 / NULLIF(den_200, 0) END,
        CASE WHEN rn >= 250 AND cnt_250 = 250
            THEN num_250 / NULLIF(den_250, 0) END
    FROM calculos
    ORDER BY date;
END;
$$;


--
-- Name: calculate_yahoo_consumer_discretionary_staples(); Type: FUNCTION; Schema: model; Owner: -
--

CREATE FUNCTION model.calculate_yahoo_consumer_discretionary_staples() RETURNS void
    LANGUAGE plpgsql
    AS $$
BEGIN

    INSERT INTO model.yahoo_consumer_discretionary_staples (
        instrument_id,
        date,
        consumer_discretionary_staples_1,
        consumer_discretionary_staples_5,
        consumer_discretionary_staples_20,
        consumer_discretionary_staples_60,
        consumer_discretionary_staples_125,
        consumer_discretionary_staples_250
    )
    SELECT
        15 AS instrument_id,
        xly.date,

        xly.return_1 - xlp.return_1,
        xly.return_5 - xlp.return_5,
        xly.return_20 - xlp.return_20,
        xly.return_60 - xlp.return_60,
        xly.return_125 - xlp.return_125,
        xly.return_250 - xlp.return_250

    FROM model.yahoo_returns xly

    JOIN model.yahoo_returns xlp
        ON xlp.date = xly.date
        AND xlp.instrument_id = 11

    WHERE xly.instrument_id = 14

    ON CONFLICT (instrument_id, date)
    DO UPDATE SET
        consumer_discretionary_staples_1 =
            EXCLUDED.consumer_discretionary_staples_1,
        consumer_discretionary_staples_5 =
            EXCLUDED.consumer_discretionary_staples_5,
        consumer_discretionary_staples_20 =
            EXCLUDED.consumer_discretionary_staples_20,
        consumer_discretionary_staples_60 =
            EXCLUDED.consumer_discretionary_staples_60,
        consumer_discretionary_staples_125 =
            EXCLUDED.consumer_discretionary_staples_125,
        consumer_discretionary_staples_250 =
            EXCLUDED.consumer_discretionary_staples_250;

END;
$$;


--
-- Name: calculate_yahoo_defensive_cyclical(); Type: FUNCTION; Schema: model; Owner: -
--

CREATE FUNCTION model.calculate_yahoo_defensive_cyclical() RETURNS void
    LANGUAGE plpgsql
    AS $$
BEGIN

    INSERT INTO model.yahoo_defensive_cyclical (
        instrument_id,
        date,
        defensive_cyclical_1,
        defensive_cyclical_5,
        defensive_cyclical_20,
        defensive_cyclical_60,
        defensive_cyclical_125,
        defensive_cyclical_250
    )
    SELECT
        15 AS instrument_id,
        xlu.date,

        (xlu.return_1 + xlp.return_1) / 2.0
        - (xly.return_1 + xlk.return_1) / 2.0,

        (xlu.return_5 + xlp.return_5) / 2.0
        - (xly.return_5 + xlk.return_5) / 2.0,

        (xlu.return_20 + xlp.return_20) / 2.0
        - (xly.return_20 + xlk.return_20) / 2.0,

        (xlu.return_60 + xlp.return_60) / 2.0
        - (xly.return_60 + xlk.return_60) / 2.0,

        (xlu.return_125 + xlp.return_125) / 2.0
        - (xly.return_125 + xlk.return_125) / 2.0,

        (xlu.return_250 + xlp.return_250) / 2.0
        - (xly.return_250 + xlk.return_250) / 2.0

    FROM model.yahoo_returns xlu

    JOIN model.yahoo_returns xlp
        ON xlp.date = xlu.date
        AND xlp.instrument_id = 11

    JOIN model.yahoo_returns xly
        ON xly.date = xlu.date
        AND xly.instrument_id = 14

    JOIN model.yahoo_returns xlk
        ON xlk.date = xlu.date
        AND xlk.instrument_id = 10

    WHERE xlu.instrument_id = 12

    ON CONFLICT (instrument_id, date)
    DO UPDATE SET
        defensive_cyclical_1 = EXCLUDED.defensive_cyclical_1,
        defensive_cyclical_5 = EXCLUDED.defensive_cyclical_5,
        defensive_cyclical_20 = EXCLUDED.defensive_cyclical_20,
        defensive_cyclical_60 = EXCLUDED.defensive_cyclical_60,
        defensive_cyclical_125 = EXCLUDED.defensive_cyclical_125,
        defensive_cyclical_250 = EXCLUDED.defensive_cyclical_250;

END;
$$;


--
-- Name: calculate_yahoo_downside_variation_ratio(); Type: FUNCTION; Schema: model; Owner: -
--

CREATE FUNCTION model.calculate_yahoo_downside_variation_ratio() RETURNS void
    LANGUAGE plpgsql
    AS $$
BEGIN
    INSERT INTO model.yahoo_downside_variation_ratio (
        instrument_id,
        date,
        downside_ratio_5,
        downside_ratio_10,
        downside_ratio_20
    )
    WITH prices AS (
        SELECT
            p.instrument_id,
            p.price_date,
            p.adjusted_close,
            LAG(p.adjusted_close) OVER (
                PARTITION BY p.instrument_id
                ORDER BY p.price_date
            ) AS previous_close
        FROM clean.etl_daily_prices p
        WHERE p.instrument_id IN (
            SELECT DISTINCT instrument_id
            FROM model.yahoo_short_term_volatility
        )
    ),
    returns AS (
        SELECT
            instrument_id,
            price_date,
            CASE
                WHEN adjusted_close > 0
                 AND previous_close > 0
                THEN LN(adjusted_close / previous_close)
            END AS r
        FROM prices
    ),
    squares AS (
        SELECT
            instrument_id,
            price_date,
            r,
            r * r AS r2,
            CASE
                WHEN r < 0 THEN r * r
                WHEN r IS NOT NULL THEN 0.0
            END AS negative_r2
        FROM returns
    ),
    rolling AS (
        SELECT
            instrument_id,
            price_date,

            COUNT(r) OVER w5 AS n5,
            COUNT(r) OVER w10 AS n10,
            COUNT(r) OVER w20 AS n20,

            SUM(negative_r2) OVER w5
                / NULLIF(SUM(r2) OVER w5, 0) AS b5,

            SUM(negative_r2) OVER w10
                / NULLIF(SUM(r2) OVER w10, 0) AS b10,

            SUM(negative_r2) OVER w20
                / NULLIF(SUM(r2) OVER w20, 0) AS b20

        FROM squares
        WINDOW
            w5 AS (
                PARTITION BY instrument_id
                ORDER BY price_date
                ROWS BETWEEN 4 PRECEDING AND CURRENT ROW
            ),
            w10 AS (
                PARTITION BY instrument_id
                ORDER BY price_date
                ROWS BETWEEN 9 PRECEDING AND CURRENT ROW
            ),
            w20 AS (
                PARTITION BY instrument_id
                ORDER BY price_date
                ROWS BETWEEN 19 PRECEDING AND CURRENT ROW
            )
    ),
    complete_windows AS (
        SELECT *
        FROM rolling
        WHERE n20 = 20
    ),
    previous_dates AS (
        SELECT
            instrument_id,
            price_date,
            b5,
            b10,
            b20,

            MAX(price_date) FILTER (WHERE b5 IS NOT NULL)
                OVER (
                    PARTITION BY instrument_id
                    ORDER BY price_date
                    ROWS BETWEEN UNBOUNDED PRECEDING
                             AND 1 PRECEDING
                ) AS previous_b5_date,

            MAX(price_date) FILTER (WHERE b10 IS NOT NULL)
                OVER (
                    PARTITION BY instrument_id
                    ORDER BY price_date
                    ROWS BETWEEN UNBOUNDED PRECEDING
                             AND 1 PRECEDING
                ) AS previous_b10_date,

            MAX(price_date) FILTER (WHERE b20 IS NOT NULL)
                OVER (
                    PARTITION BY instrument_id
                    ORDER BY price_date
                    ROWS BETWEEN UNBOUNDED PRECEDING
                             AND 1 PRECEDING
                ) AS previous_b20_date

        FROM complete_windows
    ),
    filled AS (
        SELECT
            p.instrument_id,
            p.price_date,

            COALESCE(p.b5, h5.b5) AS downside_ratio_5,
            COALESCE(p.b10, h10.b10) AS downside_ratio_10,
            COALESCE(p.b20, h20.b20) AS downside_ratio_20

        FROM previous_dates p

        LEFT JOIN complete_windows h5
            ON h5.instrument_id = p.instrument_id
           AND h5.price_date = p.previous_b5_date

        LEFT JOIN complete_windows h10
            ON h10.instrument_id = p.instrument_id
           AND h10.price_date = p.previous_b10_date

        LEFT JOIN complete_windows h20
            ON h20.instrument_id = p.instrument_id
           AND h20.price_date = p.previous_b20_date
    )
    SELECT
        instrument_id,
        price_date,
        downside_ratio_5,
        downside_ratio_10,
        downside_ratio_20
    FROM filled

    ON CONFLICT (instrument_id, date)
    DO UPDATE SET
        downside_ratio_5 = EXCLUDED.downside_ratio_5,
        downside_ratio_10 = EXCLUDED.downside_ratio_10,
        downside_ratio_20 = EXCLUDED.downside_ratio_20;

END;
$$;


--
-- Name: calculate_yahoo_etf_breadth_sma(); Type: FUNCTION; Schema: model; Owner: -
--

CREATE FUNCTION model.calculate_yahoo_etf_breadth_sma() RETURNS void
    LANGUAGE plpgsql
    AS $$
BEGIN

    DELETE FROM model.yahoo_etf_breadth_sma;

    INSERT INTO model.yahoo_etf_breadth_sma (
        instrument_id,
        date,
        breadth_sma_5,
        breadth_sma_10,
        breadth_sma_20,
        breadth_sma_50,
        breadth_sma_60,
        breadth_sma_100,
        breadth_sma_200,
        breadth_sma_250
    )

    WITH precios AS (
        SELECT
            instrument_id,
            price_date AS date,
            adjusted_close
        FROM clean.etl_daily_prices
        WHERE instrument_id BETWEEN 6 AND 14
    ),

    medias AS (
        SELECT
            instrument_id,
            date,
            adjusted_close,

            ROW_NUMBER() OVER w AS numero_sesion,

            AVG(adjusted_close) OVER (
                PARTITION BY instrument_id
                ORDER BY date
                ROWS BETWEEN 4 PRECEDING AND CURRENT ROW
            ) AS sma_5,

            AVG(adjusted_close) OVER (
                PARTITION BY instrument_id
                ORDER BY date
                ROWS BETWEEN 9 PRECEDING AND CURRENT ROW
            ) AS sma_10,

            AVG(adjusted_close) OVER (
                PARTITION BY instrument_id
                ORDER BY date
                ROWS BETWEEN 19 PRECEDING AND CURRENT ROW
            ) AS sma_20,

            AVG(adjusted_close) OVER (
                PARTITION BY instrument_id
                ORDER BY date
                ROWS BETWEEN 49 PRECEDING AND CURRENT ROW
            ) AS sma_50,

            AVG(adjusted_close) OVER (
                PARTITION BY instrument_id
                ORDER BY date
                ROWS BETWEEN 59 PRECEDING AND CURRENT ROW
            ) AS sma_60,

            AVG(adjusted_close) OVER (
                PARTITION BY instrument_id
                ORDER BY date
                ROWS BETWEEN 99 PRECEDING AND CURRENT ROW
            ) AS sma_100,

            AVG(adjusted_close) OVER (
                PARTITION BY instrument_id
                ORDER BY date
                ROWS BETWEEN 199 PRECEDING AND CURRENT ROW
            ) AS sma_200,

            AVG(adjusted_close) OVER (
                PARTITION BY instrument_id
                ORDER BY date
                ROWS BETWEEN 249 PRECEDING AND CURRENT ROW
            ) AS sma_250

        FROM precios

        WINDOW w AS (
            PARTITION BY instrument_id
            ORDER BY date
        )
    ),

    amplitud AS (
        SELECT
            date,

            COUNT(*) AS etf_count,

            COUNT(*) FILTER (
                WHERE numero_sesion >= 5
                  AND adjusted_close > sma_5
            ) AS above_5,

            COUNT(*) FILTER (
                WHERE numero_sesion >= 10
                  AND adjusted_close > sma_10
            ) AS above_10,

            COUNT(*) FILTER (
                WHERE numero_sesion >= 20
                  AND adjusted_close > sma_20
            ) AS above_20,

            COUNT(*) FILTER (
                WHERE numero_sesion >= 50
                  AND adjusted_close > sma_50
            ) AS above_50,

            COUNT(*) FILTER (
                WHERE numero_sesion >= 60
                  AND adjusted_close > sma_60
            ) AS above_60,

            COUNT(*) FILTER (
                WHERE numero_sesion >= 100
                  AND adjusted_close > sma_100
            ) AS above_100,

            COUNT(*) FILTER (
                WHERE numero_sesion >= 200
                  AND adjusted_close > sma_200
            ) AS above_200,

            COUNT(*) FILTER (
                WHERE numero_sesion >= 250
                  AND adjusted_close > sma_250
            ) AS above_250,

            COUNT(*) FILTER (
                WHERE numero_sesion >= 5
            ) AS valid_5,

            COUNT(*) FILTER (
                WHERE numero_sesion >= 10
            ) AS valid_10,

            COUNT(*) FILTER (
                WHERE numero_sesion >= 20
            ) AS valid_20,

            COUNT(*) FILTER (
                WHERE numero_sesion >= 50
            ) AS valid_50,

            COUNT(*) FILTER (
                WHERE numero_sesion >= 60
            ) AS valid_60,

            COUNT(*) FILTER (
                WHERE numero_sesion >= 100
            ) AS valid_100,

            COUNT(*) FILTER (
                WHERE numero_sesion >= 200
            ) AS valid_200,

            COUNT(*) FILTER (
                WHERE numero_sesion >= 250
            ) AS valid_250

        FROM medias
        GROUP BY date
    )

    SELECT
        15 AS instrument_id,
        date,

        CASE WHEN etf_count = 9 AND valid_5 = 9
            THEN 100.0 * above_5 / 9.0 END,

        CASE WHEN etf_count = 9 AND valid_10 = 9
            THEN 100.0 * above_10 / 9.0 END,

        CASE WHEN etf_count = 9 AND valid_20 = 9
            THEN 100.0 * above_20 / 9.0 END,

        CASE WHEN etf_count = 9 AND valid_50 = 9
            THEN 100.0 * above_50 / 9.0 END,

        CASE WHEN etf_count = 9 AND valid_60 = 9
            THEN 100.0 * above_60 / 9.0 END,

        CASE WHEN etf_count = 9 AND valid_100 = 9
            THEN 100.0 * above_100 / 9.0 END,

        CASE WHEN etf_count = 9 AND valid_200 = 9
            THEN 100.0 * above_200 / 9.0 END,

        CASE WHEN etf_count = 9 AND valid_250 = 9
            THEN 100.0 * above_250 / 9.0 END

    FROM amplitud
    ORDER BY date;

END;
$$;


--
-- Name: calculate_yahoo_hyg_ief_ratio(); Type: FUNCTION; Schema: model; Owner: -
--

CREATE FUNCTION model.calculate_yahoo_hyg_ief_ratio() RETURNS void
    LANGUAGE plpgsql
    AS $$
BEGIN
    INSERT INTO model.yahoo_hyg_ief_ratio (
        instrument_id,
        date,
        hyg_ief_ratio
    )
    SELECT
        19 AS instrument_id,
        hyg.price_date AS date,
        hyg.adjusted_close / ief.adjusted_close
            AS hyg_ief_ratio
    FROM clean.etl_daily_prices AS hyg
    INNER JOIN clean.etl_daily_prices AS ief
        ON hyg.price_date = ief.price_date
       AND ief.instrument_id = 21
    WHERE hyg.instrument_id = 19
      AND hyg.adjusted_close > 0
      AND ief.adjusted_close > 0
    ON CONFLICT (instrument_id, date)
    DO UPDATE SET
        hyg_ief_ratio = EXCLUDED.hyg_ief_ratio;
END;
$$;


--
-- Name: calculate_yahoo_iwm_spy_ratio(); Type: FUNCTION; Schema: model; Owner: -
--

CREATE FUNCTION model.calculate_yahoo_iwm_spy_ratio() RETURNS void
    LANGUAGE plpgsql
    AS $$
BEGIN

    INSERT INTO model.yahoo_iwm_spy_ratio (
        instrument_id,
        date,
        iwm_spy_ratio
    )
    SELECT
        18 AS instrument_id,
        iwm.price_date AS date,
        iwm.adjusted_close / spy.adjusted_close AS iwm_spy_ratio
    FROM clean.etl_daily_prices AS iwm
    INNER JOIN clean.etl_daily_prices AS spy
        ON iwm.price_date = spy.price_date
    WHERE iwm.instrument_id = 18
      AND spy.instrument_id = 1
      AND iwm.adjusted_close IS NOT NULL
      AND spy.adjusted_close IS NOT NULL
      AND spy.adjusted_close <> 0

    ON CONFLICT (instrument_id, date)
    DO UPDATE SET
        iwm_spy_ratio = EXCLUDED.iwm_spy_ratio;

END;
$$;


--
-- Name: calculate_yahoo_log_returns(); Type: FUNCTION; Schema: model; Owner: -
--

CREATE FUNCTION model.calculate_yahoo_log_returns() RETURNS bigint
    LANGUAGE plpgsql
    AS $$
DECLARE
    v_registros BIGINT;
BEGIN

    -- ========================================================
    -- 1. SELECCIÓN DE PRECIOS DE ORIGEN
    -- ========================================================

    WITH precios AS (
        SELECT
            instrument_id,
            price_date AS fecha,

            CASE
                WHEN instrument_id = 26 THEN close
                ELSE adjusted_close
            END AS precio

        FROM clean.etl_daily_prices

        WHERE instrument_id IN (
            1, 6, 7, 8, 9, 10, 11, 12, 13, 14,
            17, 18, 19, 20, 21, 22, 23, 24, 26
        )
    ),

    -- ========================================================
    -- 2. OBTENCIÓN DE PRECIOS HISTÓRICOS
    -- ========================================================

    desfases AS (
        SELECT
            instrument_id,
            fecha,
            precio,

            LAG(precio, 1) OVER ventana AS precio_1,
            LAG(precio, 5) OVER ventana AS precio_5,
            LAG(precio, 20) OVER ventana AS precio_20,
            LAG(precio, 60) OVER ventana AS precio_60,
            LAG(precio, 125) OVER ventana AS precio_125,
            LAG(precio, 250) OVER ventana AS precio_250

        FROM precios

        WINDOW ventana AS (
            PARTITION BY instrument_id
            ORDER BY fecha
        )
    ),

    -- ========================================================
    -- 3. CÁLCULO DE RETORNOS LOGARÍTMICOS
    -- ========================================================

    retornos_log AS (
        SELECT
            instrument_id,
            fecha,

            CASE
                WHEN precio > 0 AND precio_1 > 0
                THEN LN(precio / precio_1)
            END AS log_return_1,

            CASE
                WHEN precio > 0 AND precio_5 > 0
                THEN LN(precio / precio_5)
            END AS log_return_5,

            CASE
                WHEN precio > 0 AND precio_20 > 0
                THEN LN(precio / precio_20)
            END AS log_return_20,

            CASE
                WHEN precio > 0 AND precio_60 > 0
                THEN LN(precio / precio_60)
            END AS log_return_60,

            CASE
                WHEN precio > 0 AND precio_125 > 0
                THEN LN(precio / precio_125)
            END AS log_return_125,

            CASE
                WHEN precio > 0 AND precio_250 > 0
                THEN LN(precio / precio_250)
            END AS log_return_250

        FROM desfases
    )

    -- ========================================================
    -- 4. INSERCIÓN O ACTUALIZACIÓN DE RESULTADOS
    -- ========================================================

    INSERT INTO model.yahoo_log_returns (
        instrument_id,
        date,
        log_return_1,
        log_return_5,
        log_return_20,
        log_return_60,
        log_return_125,
        log_return_250
    )

    SELECT
        instrument_id,
        fecha,
        log_return_1,
        log_return_5,
        log_return_20,
        log_return_60,
        log_return_125,
        log_return_250

    FROM retornos_log

    ON CONFLICT (instrument_id, date)
    DO UPDATE SET
        log_return_1 = EXCLUDED.log_return_1,
        log_return_5 = EXCLUDED.log_return_5,
        log_return_20 = EXCLUDED.log_return_20,
        log_return_60 = EXCLUDED.log_return_60,
        log_return_125 = EXCLUDED.log_return_125,
        log_return_250 = EXCLUDED.log_return_250;

    -- ========================================================
    -- 5. NÚMERO DE REGISTROS PROCESADOS
    -- ========================================================

    GET DIAGNOSTICS v_registros = ROW_COUNT;

    RETURN v_registros;

END;
$$;


--
-- Name: FUNCTION calculate_yahoo_log_returns(); Type: COMMENT; Schema: model; Owner: -
--

COMMENT ON FUNCTION model.calculate_yahoo_log_returns() IS 'Calcula los retornos logarítmicos históricos de 19 instrumentos de Yahoo Finance para horizontes de 1, 5, 20, 60, 125 y 250 sesiones bursátiles. Utiliza directamente clean.etl_daily_prices como origen, adjusted_close para los ETF y close para ^SP500TR. Aplica la fórmula ln(P_t / P_(t-N)), únicamente con precios positivos. Almacena los resultados en model.yahoo_log_returns mediante inserción o actualización y devuelve el número de filas procesadas. No modifica los datos de origen.';


--
-- Name: calculate_yahoo_long_term_volatility(); Type: FUNCTION; Schema: model; Owner: -
--

CREATE FUNCTION model.calculate_yahoo_long_term_volatility() RETURNS void
    LANGUAGE plpgsql
    AS $$
BEGIN
    INSERT INTO model.yahoo_long_term_volatility (
        instrument_id,
        date,
        volatility_60,
        volatility_125,
        volatility_250
    )
    WITH precios AS (
        SELECT
            instrument_id,
            price_date,
            adjusted_close,
            LAG(adjusted_close) OVER (
                PARTITION BY instrument_id
                ORDER BY price_date
            ) AS precio_anterior
        FROM clean.etl_daily_prices
        WHERE instrument_id NOT IN (16, 25)
    ),
    retornos AS (
        SELECT
            instrument_id,
            price_date,
            CASE
                WHEN adjusted_close > 0
                 AND precio_anterior > 0
                THEN LN(adjusted_close / precio_anterior)
            END AS log_return
        FROM precios
    ),
    volatilidades AS (
        SELECT
            instrument_id,
            price_date,
            STDDEV_SAMP(log_return) OVER (
                PARTITION BY instrument_id
                ORDER BY price_date
                ROWS BETWEEN 59 PRECEDING AND CURRENT ROW
            ) AS volatility_60,
            STDDEV_SAMP(log_return) OVER (
                PARTITION BY instrument_id
                ORDER BY price_date
                ROWS BETWEEN 124 PRECEDING AND CURRENT ROW
            ) AS volatility_125,
            STDDEV_SAMP(log_return) OVER (
                PARTITION BY instrument_id
                ORDER BY price_date
                ROWS BETWEEN 249 PRECEDING AND CURRENT ROW
            ) AS volatility_250,
            COUNT(log_return) OVER (
                PARTITION BY instrument_id
                ORDER BY price_date
                ROWS BETWEEN 249 PRECEDING AND CURRENT ROW
            ) AS n_250
        FROM retornos
    )
    SELECT
        instrument_id,
        price_date,
        volatility_60,
        volatility_125,
        volatility_250
    FROM volatilidades
    WHERE n_250 = 250

    ON CONFLICT (instrument_id, date)
    DO UPDATE SET
        volatility_60 = EXCLUDED.volatility_60,
        volatility_125 = EXCLUDED.volatility_125,
        volatility_250 = EXCLUDED.volatility_250;
END;
$$;


--
-- Name: calculate_yahoo_lqd_ief_ratio(); Type: FUNCTION; Schema: model; Owner: -
--

CREATE FUNCTION model.calculate_yahoo_lqd_ief_ratio() RETURNS void
    LANGUAGE plpgsql
    AS $$
BEGIN
    INSERT INTO model.yahoo_lqd_ief_ratio (
        instrument_id,
        date,
        lqd_ief_ratio
    )
    SELECT
        20 AS instrument_id,
        lqd.price_date AS date,
        lqd.adjusted_close / ief.adjusted_close
            AS lqd_ief_ratio
    FROM clean.etl_daily_prices AS lqd
    INNER JOIN clean.etl_daily_prices AS ief
        ON lqd.price_date = ief.price_date
       AND ief.instrument_id = 21
    WHERE lqd.instrument_id = 20
      AND lqd.adjusted_close > 0
      AND ief.adjusted_close > 0
    ON CONFLICT (instrument_id, date)
    DO UPDATE SET
        lqd_ief_ratio = EXCLUDED.lqd_ief_ratio;
END;
$$;


--
-- Name: calculate_yahoo_momentum(); Type: FUNCTION; Schema: model; Owner: -
--

CREATE FUNCTION model.calculate_yahoo_momentum() RETURNS bigint
    LANGUAGE plpgsql
    AS $$
DECLARE
    v_rows BIGINT;

BEGIN

    -- =========================================================
    -- 1. Eliminar instrumentos ajenos al universo de retornos
    -- =========================================================

    DELETE FROM model.yahoo_momentum m
    WHERE NOT EXISTS (
        SELECT 1
        FROM model.yahoo_returns r
        WHERE r.instrument_id = m.instrument_id
    );


    -- =========================================================
    -- 2. Obtener precios de los instrumentos seleccionados
    -- =========================================================

    WITH prices AS (
        SELECT
            p.instrument_id,
            p.price_date AS date,

            p.adjusted_close AS price

        FROM clean.etl_daily_prices p

        WHERE EXISTS (
            SELECT 1
            FROM model.yahoo_returns r
            WHERE r.instrument_id = p.instrument_id
        )
    ),


    -- =========================================================
    -- 3. Calcular las 18 combinaciones de momentum
    -- =========================================================

    momentum AS (
        SELECT
            instrument_id,
            date,

            -- Desfase K = 1

            LAG(price, 1) OVER w /
                NULLIF(LAG(price, 2) OVER w, 0) - 1
                AS momentum_1_1,

            LAG(price, 1) OVER w /
                NULLIF(LAG(price, 6) OVER w, 0) - 1
                AS momentum_1_5,

            LAG(price, 1) OVER w /
                NULLIF(LAG(price, 21) OVER w, 0) - 1
                AS momentum_1_20,

            LAG(price, 1) OVER w /
                NULLIF(LAG(price, 61) OVER w, 0) - 1
                AS momentum_1_60,

            LAG(price, 1) OVER w /
                NULLIF(LAG(price, 126) OVER w, 0) - 1
                AS momentum_1_125,

            LAG(price, 1) OVER w /
                NULLIF(LAG(price, 251) OVER w, 0) - 1
                AS momentum_1_250,


            -- Desfase K = 5

            LAG(price, 5) OVER w /
                NULLIF(LAG(price, 6) OVER w, 0) - 1
                AS momentum_5_1,

            LAG(price, 5) OVER w /
                NULLIF(LAG(price, 10) OVER w, 0) - 1
                AS momentum_5_5,

            LAG(price, 5) OVER w /
                NULLIF(LAG(price, 25) OVER w, 0) - 1
                AS momentum_5_20,

            LAG(price, 5) OVER w /
                NULLIF(LAG(price, 65) OVER w, 0) - 1
                AS momentum_5_60,

            LAG(price, 5) OVER w /
                NULLIF(LAG(price, 130) OVER w, 0) - 1
                AS momentum_5_125,

            LAG(price, 5) OVER w /
                NULLIF(LAG(price, 255) OVER w, 0) - 1
                AS momentum_5_250,


            -- Desfase K = 20

            LAG(price, 20) OVER w /
                NULLIF(LAG(price, 21) OVER w, 0) - 1
                AS momentum_20_1,

            LAG(price, 20) OVER w /
                NULLIF(LAG(price, 25) OVER w, 0) - 1
                AS momentum_20_5,

            LAG(price, 20) OVER w /
                NULLIF(LAG(price, 40) OVER w, 0) - 1
                AS momentum_20_20,

            LAG(price, 20) OVER w /
                NULLIF(LAG(price, 80) OVER w, 0) - 1
                AS momentum_20_60,

            LAG(price, 20) OVER w /
                NULLIF(LAG(price, 145) OVER w, 0) - 1
                AS momentum_20_125,

            LAG(price, 20) OVER w /
                NULLIF(LAG(price, 270) OVER w, 0) - 1
                AS momentum_20_250

        FROM prices

        WINDOW w AS (
            PARTITION BY instrument_id
            ORDER BY date
        )
    )


    -- =========================================================
    -- 4. Insertar o actualizar los resultados
    -- =========================================================

    INSERT INTO model.yahoo_momentum (
        instrument_id,
        date,

        momentum_1_1,
        momentum_1_5,
        momentum_1_20,
        momentum_1_60,
        momentum_1_125,
        momentum_1_250,

        momentum_5_1,
        momentum_5_5,
        momentum_5_20,
        momentum_5_60,
        momentum_5_125,
        momentum_5_250,

        momentum_20_1,
        momentum_20_5,
        momentum_20_20,
        momentum_20_60,
        momentum_20_125,
        momentum_20_250
    )

    SELECT
        instrument_id,
        date,

        momentum_1_1,
        momentum_1_5,
        momentum_1_20,
        momentum_1_60,
        momentum_1_125,
        momentum_1_250,

        momentum_5_1,
        momentum_5_5,
        momentum_5_20,
        momentum_5_60,
        momentum_5_125,
        momentum_5_250,

        momentum_20_1,
        momentum_20_5,
        momentum_20_20,
        momentum_20_60,
        momentum_20_125,
        momentum_20_250

    FROM momentum

    ON CONFLICT (instrument_id, date)

    DO UPDATE SET

        momentum_1_1 = EXCLUDED.momentum_1_1,
        momentum_1_5 = EXCLUDED.momentum_1_5,
        momentum_1_20 = EXCLUDED.momentum_1_20,
        momentum_1_60 = EXCLUDED.momentum_1_60,
        momentum_1_125 = EXCLUDED.momentum_1_125,
        momentum_1_250 = EXCLUDED.momentum_1_250,

        momentum_5_1 = EXCLUDED.momentum_5_1,
        momentum_5_5 = EXCLUDED.momentum_5_5,
        momentum_5_20 = EXCLUDED.momentum_5_20,
        momentum_5_60 = EXCLUDED.momentum_5_60,
        momentum_5_125 = EXCLUDED.momentum_5_125,
        momentum_5_250 = EXCLUDED.momentum_5_250,

        momentum_20_1 = EXCLUDED.momentum_20_1,
        momentum_20_5 = EXCLUDED.momentum_20_5,
        momentum_20_20 = EXCLUDED.momentum_20_20,
        momentum_20_60 = EXCLUDED.momentum_20_60,
        momentum_20_125 = EXCLUDED.momentum_20_125,
        momentum_20_250 = EXCLUDED.momentum_20_250;


    -- =========================================================
    -- 5. Devolver el número de registros procesados
    -- =========================================================

    GET DIAGNOSTICS v_rows = ROW_COUNT;

    RETURN v_rows;

END;
$$;


--
-- Name: FUNCTION calculate_yahoo_momentum(); Type: COMMENT; Schema: model; Owner: -
--

COMMENT ON FUNCTION model.calculate_yahoo_momentum() IS 'Calcula 18 características de momentum para los mismos instrumentos
incluidos en model.yahoo_returns.

Fuente de precios: clean.etl_daily_prices.
Universo de instrumentos: model.yahoo_returns.

Desfases K: 1, 5 y 20 sesiones.
Horizontes N: 1, 5, 20, 60, 125 y 250 sesiones.

Fórmula: M_t(K,N) = P(t-K)/P(t-K-N) - 1.

Utiliza close para ^SP500TR (instrument_id=26)
y adjusted_close para los demás instrumentos.

Los desfases corresponden a sesiones observadas.
Los resultados se almacenan en model.yahoo_momentum.';


--
-- Name: calculate_yahoo_relative_volume(); Type: FUNCTION; Schema: model; Owner: -
--

CREATE FUNCTION model.calculate_yahoo_relative_volume() RETURNS void
    LANGUAGE plpgsql
    AS $$
BEGIN
    DELETE FROM model.yahoo_relative_volume
    WHERE instrument_id = 1;

    INSERT INTO model.yahoo_relative_volume (
        instrument_id,
        date,
        vr_5,
        vr_20,
        vr_50,
        vr_60,
        vr_125,
        vr_200,
        vr_250
    )
    WITH volumen AS (
        SELECT
            instrument_id,
            price_date AS date,
            volume::double precision AS volume
        FROM clean.etl_daily_prices
        WHERE instrument_id = 1
    ),
    calculos AS (
        SELECT
            instrument_id,
            date,
            volume,
            AVG(volume) OVER w5 AS media_5,
            AVG(volume) OVER w20 AS media_20,
            AVG(volume) OVER w50 AS media_50,
            AVG(volume) OVER w60 AS media_60,
            AVG(volume) OVER w125 AS media_125,
            AVG(volume) OVER w200 AS media_200,
            AVG(volume) OVER w250 AS media_250,
            ROW_NUMBER() OVER (
                PARTITION BY instrument_id
                ORDER BY date
            ) AS rn
        FROM volumen
        WINDOW
            w5 AS (
                PARTITION BY instrument_id
                ORDER BY date
                ROWS BETWEEN 5 PRECEDING AND 1 PRECEDING
            ),
            w20 AS (
                PARTITION BY instrument_id
                ORDER BY date
                ROWS BETWEEN 20 PRECEDING AND 1 PRECEDING
            ),
            w50 AS (
                PARTITION BY instrument_id
                ORDER BY date
                ROWS BETWEEN 50 PRECEDING AND 1 PRECEDING
            ),
            w60 AS (
                PARTITION BY instrument_id
                ORDER BY date
                ROWS BETWEEN 60 PRECEDING AND 1 PRECEDING
            ),
            w125 AS (
                PARTITION BY instrument_id
                ORDER BY date
                ROWS BETWEEN 125 PRECEDING AND 1 PRECEDING
            ),
            w200 AS (
                PARTITION BY instrument_id
                ORDER BY date
                ROWS BETWEEN 200 PRECEDING AND 1 PRECEDING
            ),
            w250 AS (
                PARTITION BY instrument_id
                ORDER BY date
                ROWS BETWEEN 250 PRECEDING AND 1 PRECEDING
            )
    )
    SELECT
        instrument_id,
        date,
        CASE WHEN rn > 5
            THEN volume / NULLIF(media_5, 0) END,
        CASE WHEN rn > 20
            THEN volume / NULLIF(media_20, 0) END,
        CASE WHEN rn > 50
            THEN volume / NULLIF(media_50, 0) END,
        CASE WHEN rn > 60
            THEN volume / NULLIF(media_60, 0) END,
        CASE WHEN rn > 125
            THEN volume / NULLIF(media_125, 0) END,
        CASE WHEN rn > 200
            THEN volume / NULLIF(media_200, 0) END,
        CASE WHEN rn > 250
            THEN volume / NULLIF(media_250, 0) END
    FROM calculos
    ORDER BY date;
END;
$$;


--
-- Name: calculate_yahoo_return_vix_interaction(); Type: FUNCTION; Schema: model; Owner: -
--

CREATE FUNCTION model.calculate_yahoo_return_vix_interaction() RETURNS void
    LANGUAGE plpgsql
    AS $$
BEGIN

    INSERT INTO model.yahoo_return_vix_interaction (
        instrument_id,
        date,
        interaction_1,
        interaction_5,
        interaction_20,
        interaction_60,
        interaction_125,
        interaction_250
    )

    WITH precios AS (
        SELECT
            price_date,
            close,
            LAG(close, 1) OVER w AS close_1,
            LAG(close, 5) OVER w AS close_5,
            LAG(close, 20) OVER w AS close_20,
            LAG(close, 60) OVER w AS close_60,
            LAG(close, 125) OVER w AS close_125,
            LAG(close, 250) OVER w AS close_250
        FROM clean.etl_daily_prices
        WHERE instrument_id = 15
        WINDOW w AS (ORDER BY price_date)
    ),

    interacciones AS (
        SELECT
            15 AS instrument_id,
            p.price_date AS date,

            (p.close / p.close_1 - 1) * v.close / 100.0
                AS interaction_1,

            (p.close / p.close_5 - 1) * v.close / 100.0
                AS interaction_5,

            (p.close / p.close_20 - 1) * v.close / 100.0
                AS interaction_20,

            (p.close / p.close_60 - 1) * v.close / 100.0
                AS interaction_60,

            (p.close / p.close_125 - 1) * v.close / 100.0
                AS interaction_125,

            (p.close / p.close_250 - 1) * v.close / 100.0
                AS interaction_250

        FROM precios p
        INNER JOIN clean.etl_daily_prices v
            ON v.instrument_id = 16
           AND v.price_date = p.price_date

        WHERE p.close_250 IS NOT NULL
          AND p.close_1 > 0
          AND p.close_5 > 0
          AND p.close_20 > 0
          AND p.close_60 > 0
          AND p.close_125 > 0
          AND p.close_250 > 0
    )

    SELECT
        instrument_id,
        date,
        interaction_1,
        interaction_5,
        interaction_20,
        interaction_60,
        interaction_125,
        interaction_250

    FROM interacciones

    ON CONFLICT (instrument_id, date)
    DO UPDATE SET
        interaction_1 = EXCLUDED.interaction_1,
        interaction_5 = EXCLUDED.interaction_5,
        interaction_20 = EXCLUDED.interaction_20,
        interaction_60 = EXCLUDED.interaction_60,
        interaction_125 = EXCLUDED.interaction_125,
        interaction_250 = EXCLUDED.interaction_250;

END;
$$;


--
-- Name: calculate_yahoo_returns(); Type: FUNCTION; Schema: model; Owner: -
--

CREATE FUNCTION model.calculate_yahoo_returns() RETURNS bigint
    LANGUAGE plpgsql
    AS $$
DECLARE
    v_registros BIGINT;
BEGIN

    -- Calcular los precios anteriores de cada instrumento
    WITH precios AS (
        SELECT
            instrument_id,
            price_date AS fecha,

            CASE
                WHEN instrument_id = 26 THEN close
                ELSE adjusted_close
            END AS precio

        FROM clean.etl_daily_prices

        WHERE instrument_id IN (
            1, 6, 7, 8, 9, 10, 11, 12, 13, 14,
            17, 18, 19, 20, 21, 22, 23, 24, 26
        )
    ),

    desfases AS (
        SELECT
            instrument_id,
            fecha,
            precio,

            LAG(precio, 1) OVER ventana AS precio_1,
            LAG(precio, 5) OVER ventana AS precio_5,
            LAG(precio, 20) OVER ventana AS precio_20,
            LAG(precio, 60) OVER ventana AS precio_60,
            LAG(precio, 125) OVER ventana AS precio_125,
            LAG(precio, 250) OVER ventana AS precio_250

        FROM precios

        WINDOW ventana AS (
            PARTITION BY instrument_id
            ORDER BY fecha
        )
    ),

    retornos AS (
        SELECT
            instrument_id,
            fecha,

            precio / NULLIF(precio_1, 0) - 1 AS return_1,
            precio / NULLIF(precio_5, 0) - 1 AS return_5,
            precio / NULLIF(precio_20, 0) - 1 AS return_20,
            precio / NULLIF(precio_60, 0) - 1 AS return_60,
            precio / NULLIF(precio_125, 0) - 1 AS return_125,
            precio / NULLIF(precio_250, 0) - 1 AS return_250

        FROM desfases
    )

    INSERT INTO model.yahoo_returns (
        instrument_id,
        date,
        return_1,
        return_5,
        return_20,
        return_60,
        return_125,
        return_250
    )

    SELECT
        instrument_id,
        fecha,
        return_1,
        return_5,
        return_20,
        return_60,
        return_125,
        return_250
    FROM retornos

    ON CONFLICT (instrument_id, date)
    DO UPDATE SET
        return_1 = EXCLUDED.return_1,
        return_5 = EXCLUDED.return_5,
        return_20 = EXCLUDED.return_20,
        return_60 = EXCLUDED.return_60,
        return_125 = EXCLUDED.return_125,
        return_250 = EXCLUDED.return_250;

    GET DIAGNOSTICS v_registros = ROW_COUNT;

    RETURN v_registros;

END;
$$;


--
-- Name: FUNCTION calculate_yahoo_returns(); Type: COMMENT; Schema: model; Owner: -
--

COMMENT ON FUNCTION model.calculate_yahoo_returns() IS 'Calcula los retornos simples históricos de 19 instrumentos procedentes de Yahoo Finance, para horizontes de 1, 5, 20, 60, 125 y 250 sesiones. Utiliza adjusted_close para los ETF y close para ^SP500TR. Almacena los resultados en model.yahoo_returns mediante inserción o actualización. Devuelve el número de registros procesados.';


--
-- Name: calculate_yahoo_rsi(); Type: FUNCTION; Schema: model; Owner: -
--

CREATE FUNCTION model.calculate_yahoo_rsi() RETURNS void
    LANGUAGE plpgsql
    AS $$
DECLARE
    v_instrument_id INTEGER;
    v_period INTEGER;
    v_row RECORD;

    v_previous_close DOUBLE PRECISION;
    v_gain DOUBLE PRECISION;
    v_loss DOUBLE PRECISION;
    v_avg_gain DOUBLE PRECISION;
    v_avg_loss DOUBLE PRECISION;
    v_rsi DOUBLE PRECISION;
    v_count INTEGER;
BEGIN
    FOR v_instrument_id IN
        SELECT DISTINCT instrument_id
        FROM clean.etl_daily_prices
        WHERE instrument_id NOT IN (16, 25)
        ORDER BY instrument_id
    LOOP
        FOREACH v_period IN ARRAY ARRAY[7, 14, 21]
        LOOP
            v_previous_close := NULL;
            v_avg_gain := 0;
            v_avg_loss := 0;
            v_count := 0;

            FOR v_row IN
                SELECT
                    price_date,
                    adjusted_close
                FROM clean.etl_daily_prices
                WHERE instrument_id = v_instrument_id
                ORDER BY price_date
            LOOP
                IF v_previous_close IS NULL THEN
                    v_previous_close := v_row.adjusted_close;
                    CONTINUE;
                END IF;

                v_gain := GREATEST(
                    v_row.adjusted_close - v_previous_close,
                    0
                );

                v_loss := GREATEST(
                    v_previous_close - v_row.adjusted_close,
                    0
                );

                v_count := v_count + 1;

                IF v_count <= v_period THEN
                    v_avg_gain := v_avg_gain + v_gain;
                    v_avg_loss := v_avg_loss + v_loss;

                    IF v_count = v_period THEN
                        v_avg_gain := v_avg_gain / v_period;
                        v_avg_loss := v_avg_loss / v_period;
                    END IF;
                ELSE
                    v_avg_gain := (
                        (v_period - 1) * v_avg_gain + v_gain
                    ) / v_period;

                    v_avg_loss := (
                        (v_period - 1) * v_avg_loss + v_loss
                    ) / v_period;
                END IF;

                IF v_count >= v_period THEN
                    IF v_avg_loss = 0 AND v_avg_gain = 0 THEN
                        v_rsi := 50;
                    ELSIF v_avg_loss = 0 THEN
                        v_rsi := 100;
                    ELSIF v_avg_gain = 0 THEN
                        v_rsi := 0;
                    ELSE
                        v_rsi := 100 - 100 / (
                            1 + v_avg_gain / v_avg_loss
                        );
                    END IF;

                    INSERT INTO model.yahoo_rsi (
                        instrument_id,
                        date,
                        rsi_7,
                        rsi_14,
                        rsi_21
                    )
                    VALUES (
                        v_instrument_id,
                        v_row.price_date,
                        CASE WHEN v_period = 7
                             THEN v_rsi END,
                        CASE WHEN v_period = 14
                             THEN v_rsi END,
                        CASE WHEN v_period = 21
                             THEN v_rsi END
                    )
                    ON CONFLICT (instrument_id, date)
                    DO UPDATE SET
                        rsi_7 = CASE
                            WHEN v_period = 7
                            THEN EXCLUDED.rsi_7
                            ELSE model.yahoo_rsi.rsi_7
                        END,
                        rsi_14 = CASE
                            WHEN v_period = 14
                            THEN EXCLUDED.rsi_14
                            ELSE model.yahoo_rsi.rsi_14
                        END,
                        rsi_21 = CASE
                            WHEN v_period = 21
                            THEN EXCLUDED.rsi_21
                            ELSE model.yahoo_rsi.rsi_21
                        END;
                END IF;

                v_previous_close := v_row.adjusted_close;
            END LOOP;
        END LOOP;
    END LOOP;
END;
$$;


--
-- Name: calculate_yahoo_rsp_spy_ratio(); Type: FUNCTION; Schema: model; Owner: -
--

CREATE FUNCTION model.calculate_yahoo_rsp_spy_ratio() RETURNS void
    LANGUAGE plpgsql
    AS $$
BEGIN

    INSERT INTO model.yahoo_rsp_spy_ratio (
        instrument_id,
        date,
        rsp_spy_ratio
    )
    SELECT
        17 AS instrument_id,
        rsp.price_date,
        rsp.adjusted_close / spy.adjusted_close
    FROM clean.etl_daily_prices rsp
    INNER JOIN clean.etl_daily_prices spy
        ON rsp.price_date = spy.price_date
    WHERE rsp.instrument_id = 17
      AND spy.instrument_id = 1
      AND rsp.adjusted_close > 0
      AND spy.adjusted_close > 0

    ON CONFLICT (instrument_id, date)
    DO UPDATE SET
        rsp_spy_ratio = EXCLUDED.rsp_spy_ratio;

END;
$$;


--
-- Name: calculate_yahoo_sectoral_return_dispersion(); Type: FUNCTION; Schema: model; Owner: -
--

CREATE FUNCTION model.calculate_yahoo_sectoral_return_dispersion() RETURNS void
    LANGUAGE plpgsql
    AS $$
BEGIN
    INSERT INTO model.yahoo_sectoral_return_dispersion (
        instrument_id,
        date,
        dispersion_1,
        dispersion_5,
        dispersion_20,
        dispersion_60,
        dispersion_125,
        dispersion_250
    )
    SELECT
        15 AS instrument_id,
        date,

        CASE WHEN COUNT(return_1) = 9
            THEN STDDEV_POP(return_1)
        END AS dispersion_1,

        CASE WHEN COUNT(return_5) = 9
            THEN STDDEV_POP(return_5)
        END AS dispersion_5,

        CASE WHEN COUNT(return_20) = 9
            THEN STDDEV_POP(return_20)
        END AS dispersion_20,

        CASE WHEN COUNT(return_60) = 9
            THEN STDDEV_POP(return_60)
        END AS dispersion_60,

        CASE WHEN COUNT(return_125) = 9
            THEN STDDEV_POP(return_125)
        END AS dispersion_125,

        CASE WHEN COUNT(return_250) = 9
            THEN STDDEV_POP(return_250)
        END AS dispersion_250

    FROM model.yahoo_returns
    WHERE instrument_id IN (6, 7, 8, 9, 10, 11, 12, 13, 14)
    GROUP BY date
    HAVING COUNT(*) = 9
       AND COUNT(DISTINCT instrument_id) = 9

    ON CONFLICT (instrument_id, date)
    DO UPDATE SET
        dispersion_1 = EXCLUDED.dispersion_1,
        dispersion_5 = EXCLUDED.dispersion_5,
        dispersion_20 = EXCLUDED.dispersion_20,
        dispersion_60 = EXCLUDED.dispersion_60,
        dispersion_125 = EXCLUDED.dispersion_125,
        dispersion_250 = EXCLUDED.dispersion_250;
END;
$$;


--
-- Name: calculate_yahoo_short_term_volatility(); Type: FUNCTION; Schema: model; Owner: -
--

CREATE FUNCTION model.calculate_yahoo_short_term_volatility() RETURNS void
    LANGUAGE plpgsql
    AS $$
BEGIN
    INSERT INTO model.yahoo_short_term_volatility (
        instrument_id,
        date,
        volatility_5,
        volatility_10,
        volatility_20
    )
    WITH precios AS (
        SELECT
            instrument_id,
            price_date,
            adjusted_close,
            LAG(adjusted_close) OVER (
                PARTITION BY instrument_id
                ORDER BY price_date
            ) AS precio_anterior
        FROM clean.etl_daily_prices
        WHERE instrument_id NOT IN (16, 25)
    ),
    retornos AS (
        SELECT
            instrument_id,
            price_date,
            CASE
                WHEN adjusted_close > 0
                 AND precio_anterior > 0
                THEN LN(adjusted_close / precio_anterior)
            END AS log_return
        FROM precios
    ),
    volatilidades AS (
        SELECT
            instrument_id,
            price_date,
            STDDEV_SAMP(log_return) OVER (
                PARTITION BY instrument_id
                ORDER BY price_date
                ROWS BETWEEN 4 PRECEDING AND CURRENT ROW
            ) AS volatility_5,
            STDDEV_SAMP(log_return) OVER (
                PARTITION BY instrument_id
                ORDER BY price_date
                ROWS BETWEEN 9 PRECEDING AND CURRENT ROW
            ) AS volatility_10,
            STDDEV_SAMP(log_return) OVER (
                PARTITION BY instrument_id
                ORDER BY price_date
                ROWS BETWEEN 19 PRECEDING AND CURRENT ROW
            ) AS volatility_20,
            COUNT(log_return) OVER (
                PARTITION BY instrument_id
                ORDER BY price_date
                ROWS BETWEEN 19 PRECEDING AND CURRENT ROW
            ) AS n_20
        FROM retornos
    )
    SELECT
        instrument_id,
        price_date,
        volatility_5,
        volatility_10,
        volatility_20
    FROM volatilidades
    WHERE n_20 = 20

    ON CONFLICT (instrument_id, date)
    DO UPDATE SET
        volatility_5 = EXCLUDED.volatility_5,
        volatility_10 = EXCLUDED.volatility_10,
        volatility_20 = EXCLUDED.volatility_20;
END;
$$;


--
-- Name: calculate_yahoo_sma(); Type: FUNCTION; Schema: model; Owner: -
--

CREATE FUNCTION model.calculate_yahoo_sma() RETURNS bigint
    LANGUAGE plpgsql
    AS $$
DECLARE
    v_rows BIGINT;

BEGIN

    -- =========================================================
    -- 1. Eliminar instrumentos ajenos al universo seleccionado
    -- =========================================================

    DELETE FROM model.yahoo_sma s
    WHERE NOT EXISTS (
        SELECT 1
        FROM model.yahoo_returns r
        WHERE r.instrument_id = s.instrument_id
    );


    -- =========================================================
    -- 2. Obtener los precios de los instrumentos seleccionados
    -- =========================================================

    WITH prices AS (
        SELECT
            p.instrument_id,
            p.price_date AS date,

            CASE
                WHEN p.instrument_id = 26 THEN p.close
                ELSE p.adjusted_close
            END AS price

        FROM clean.etl_daily_prices p

        WHERE EXISTS (
            SELECT 1
            FROM model.yahoo_returns r
            WHERE r.instrument_id = p.instrument_id
        )
    ),


    -- =========================================================
    -- 3. Calcular las cinco medias móviles simples
    -- =========================================================

    moving_averages AS (
        SELECT
            instrument_id,
            date,

            CASE
                WHEN COUNT(price) OVER w10 = 10
                THEN AVG(price) OVER w10
            END AS sma_10,

            CASE
                WHEN COUNT(price) OVER w20 = 20
                THEN AVG(price) OVER w20
            END AS sma_20,

            CASE
                WHEN COUNT(price) OVER w50 = 50
                THEN AVG(price) OVER w50
            END AS sma_50,

            CASE
                WHEN COUNT(price) OVER w100 = 100
                THEN AVG(price) OVER w100
            END AS sma_100,

            CASE
                WHEN COUNT(price) OVER w200 = 200
                THEN AVG(price) OVER w200
            END AS sma_200

        FROM prices

        WINDOW
            w10 AS (
                PARTITION BY instrument_id
                ORDER BY date
                ROWS BETWEEN 9 PRECEDING AND CURRENT ROW
            ),

            w20 AS (
                PARTITION BY instrument_id
                ORDER BY date
                ROWS BETWEEN 19 PRECEDING AND CURRENT ROW
            ),

            w50 AS (
                PARTITION BY instrument_id
                ORDER BY date
                ROWS BETWEEN 49 PRECEDING AND CURRENT ROW
            ),

            w100 AS (
                PARTITION BY instrument_id
                ORDER BY date
                ROWS BETWEEN 99 PRECEDING AND CURRENT ROW
            ),

            w200 AS (
                PARTITION BY instrument_id
                ORDER BY date
                ROWS BETWEEN 199 PRECEDING AND CURRENT ROW
            )
    )


    -- =========================================================
    -- 4. Insertar o actualizar los resultados
    -- =========================================================

    INSERT INTO model.yahoo_sma (
        instrument_id,
        date,
        sma_10,
        sma_20,
        sma_50,
        sma_100,
        sma_200
    )

    SELECT
        instrument_id,
        date,
        sma_10,
        sma_20,
        sma_50,
        sma_100,
        sma_200

    FROM moving_averages

    ON CONFLICT (instrument_id, date)

    DO UPDATE SET
        sma_10  = EXCLUDED.sma_10,
        sma_20  = EXCLUDED.sma_20,
        sma_50  = EXCLUDED.sma_50,
        sma_100 = EXCLUDED.sma_100,
        sma_200 = EXCLUDED.sma_200;


    -- =========================================================
    -- 5. Devolver el número de registros procesados
    -- =========================================================

    GET DIAGNOSTICS v_rows = ROW_COUNT;

    RETURN v_rows;

END;
$$;


--
-- Name: FUNCTION calculate_yahoo_sma(); Type: COMMENT; Schema: model; Owner: -
--

COMMENT ON FUNCTION model.calculate_yahoo_sma() IS 'Calcula medias móviles simples de 10, 20, 50, 100 y 200
sesiones para los instrumentos seleccionados del TFM.

Fuente de precios: clean.etl_daily_prices.
Universo de instrumentos: model.yahoo_returns.

Fórmula: SMA_t(N) = (1/N) * SUM(P(t-i)),
para i=0,...,N-1.

Utiliza close para ^SP500TR (instrument_id=26)
y adjusted_close para los demás instrumentos.

Las ventanas se calculan sobre sesiones observadas.
La media móvil se considera válida únicamente cuando
dispone de N precios no nulos.

Los resultados se almacenan en model.yahoo_sma.';


--
-- Name: calculate_yahoo_sma_distance(); Type: FUNCTION; Schema: model; Owner: -
--

CREATE FUNCTION model.calculate_yahoo_sma_distance() RETURNS void
    LANGUAGE plpgsql
    AS $$
BEGIN

    INSERT INTO model.yahoo_sma_distance (
        instrument_id,
        date,
        distance_5,
        distance_20,
        distance_60,
        distance_125,
        distance_250
    )

    WITH medias AS (
        SELECT
            instrument_id,
            price_date,
            adjusted_close,

            AVG(adjusted_close) OVER (
                PARTITION BY instrument_id
                ORDER BY price_date
                ROWS BETWEEN 4 PRECEDING AND CURRENT ROW
            ) AS sma_5,

            AVG(adjusted_close) OVER (
                PARTITION BY instrument_id
                ORDER BY price_date
                ROWS BETWEEN 19 PRECEDING AND CURRENT ROW
            ) AS sma_20,

            AVG(adjusted_close) OVER (
                PARTITION BY instrument_id
                ORDER BY price_date
                ROWS BETWEEN 59 PRECEDING AND CURRENT ROW
            ) AS sma_60,

            AVG(adjusted_close) OVER (
                PARTITION BY instrument_id
                ORDER BY price_date
                ROWS BETWEEN 124 PRECEDING AND CURRENT ROW
            ) AS sma_125,

            AVG(adjusted_close) OVER (
                PARTITION BY instrument_id
                ORDER BY price_date
                ROWS BETWEEN 249 PRECEDING AND CURRENT ROW
            ) AS sma_250,

            COUNT(*) OVER (
                PARTITION BY instrument_id
                ORDER BY price_date
                ROWS BETWEEN 249 PRECEDING AND CURRENT ROW
            ) AS n_250

        FROM clean.etl_daily_prices
        WHERE instrument_id NOT IN (16, 25)
          AND adjusted_close > 0
    )

    SELECT
        instrument_id,
        price_date,
        adjusted_close / sma_5 - 1,
        adjusted_close / sma_20 - 1,
        adjusted_close / sma_60 - 1,
        adjusted_close / sma_125 - 1,
        adjusted_close / sma_250 - 1

    FROM medias
    WHERE n_250 = 250

    ON CONFLICT (instrument_id, date)
    DO UPDATE SET
        distance_5 = EXCLUDED.distance_5,
        distance_20 = EXCLUDED.distance_20,
        distance_60 = EXCLUDED.distance_60,
        distance_125 = EXCLUDED.distance_125,
        distance_250 = EXCLUDED.distance_250;

END;
$$;


--
-- Name: calculate_yahoo_sma_distance_volatility_adjusted(); Type: FUNCTION; Schema: model; Owner: -
--

CREATE FUNCTION model.calculate_yahoo_sma_distance_volatility_adjusted() RETURNS void
    LANGUAGE plpgsql
    AS $$
BEGIN

    WITH precios AS (
        SELECT
            instrument_id,
            price_date,
            adjusted_close,

            adjusted_close /
                LAG(adjusted_close) OVER (
                    PARTITION BY instrument_id
                    ORDER BY price_date
                ) - 1 AS simple_return

        FROM clean.etl_daily_prices
        WHERE instrument_id NOT IN (16, 25)
          AND adjusted_close > 0
    ),

    indicadores AS (
        SELECT
            instrument_id,
            price_date,
            adjusted_close,

            AVG(adjusted_close) OVER w5 AS sma_5,
            AVG(adjusted_close) OVER w20 AS sma_20,
            AVG(adjusted_close) OVER w60 AS sma_60,
            AVG(adjusted_close) OVER w125 AS sma_125,
            AVG(adjusted_close) OVER w250 AS sma_250,

            STDDEV_SAMP(simple_return) OVER w5 AS vol_5,
            STDDEV_SAMP(simple_return) OVER w20 AS vol_20,
            STDDEV_SAMP(simple_return) OVER w60 AS vol_60,
            STDDEV_SAMP(simple_return) OVER w125 AS vol_125,
            STDDEV_SAMP(simple_return) OVER w250 AS vol_250,

            COUNT(simple_return) OVER w250 AS n_250

        FROM precios

        WINDOW
            w5 AS (
                PARTITION BY instrument_id
                ORDER BY price_date
                ROWS BETWEEN 4 PRECEDING AND CURRENT ROW
            ),
            w20 AS (
                PARTITION BY instrument_id
                ORDER BY price_date
                ROWS BETWEEN 19 PRECEDING AND CURRENT ROW
            ),
            w60 AS (
                PARTITION BY instrument_id
                ORDER BY price_date
                ROWS BETWEEN 59 PRECEDING AND CURRENT ROW
            ),
            w125 AS (
                PARTITION BY instrument_id
                ORDER BY price_date
                ROWS BETWEEN 124 PRECEDING AND CURRENT ROW
            ),
            w250 AS (
                PARTITION BY instrument_id
                ORDER BY price_date
                ROWS BETWEEN 249 PRECEDING AND CURRENT ROW
            )
    )

    INSERT INTO model.yahoo_sma_distance_volatility_adjusted (
        instrument_id,
        date,
        distance_vol_5,
        distance_vol_20,
        distance_vol_60,
        distance_vol_125,
        distance_vol_250
    )

    SELECT
        instrument_id,
        price_date,

        (adjusted_close / sma_5 - 1) / vol_5,
        (adjusted_close / sma_20 - 1) / vol_20,
        (adjusted_close / sma_60 - 1) / vol_60,
        (adjusted_close / sma_125 - 1) / vol_125,
        (adjusted_close / sma_250 - 1) / vol_250

    FROM indicadores
    WHERE n_250 = 250
      AND vol_5 > 0
      AND vol_20 > 0
      AND vol_60 > 0
      AND vol_125 > 0
      AND vol_250 > 0

    ON CONFLICT (instrument_id, date)
    DO UPDATE SET
        distance_vol_5 = EXCLUDED.distance_vol_5,
        distance_vol_20 = EXCLUDED.distance_vol_20,
        distance_vol_60 = EXCLUDED.distance_vol_60,
        distance_vol_125 = EXCLUDED.distance_vol_125,
        distance_vol_250 = EXCLUDED.distance_vol_250;

END;
$$;


--
-- Name: calculate_yahoo_spy_gld_corr(); Type: FUNCTION; Schema: model; Owner: -
--

CREATE FUNCTION model.calculate_yahoo_spy_gld_corr() RETURNS void
    LANGUAGE plpgsql
    AS $$
BEGIN

    DELETE FROM model.yahoo_spy_gld_corr;

    INSERT INTO model.yahoo_spy_gld_corr (
        instrument_id,
        date,
        corr_20,
        corr_60,
        corr_125,
        corr_250
    )

    WITH precios AS (
        SELECT
            spy.price_date AS date,
            spy.adjusted_close AS spy_close,
            gld.adjusted_close AS gld_close,
            ROW_NUMBER() OVER (
                ORDER BY spy.price_date
            ) AS numero_sesion
        FROM clean.etl_daily_prices spy
        JOIN clean.etl_daily_prices gld
            ON spy.price_date = gld.price_date
        JOIN control.market_calendar mc
            ON mc.calendar_date = spy.price_date
           AND mc.status = 'OPEN'
        WHERE spy.instrument_id = 1
          AND gld.instrument_id = 24
    ),

    retornos AS (
        SELECT
            date,
            numero_sesion,

            spy_close / LAG(spy_close) OVER (
                ORDER BY date
            ) - 1.0 AS spy_return,

            gld_close / LAG(gld_close) OVER (
                ORDER BY date
            ) - 1.0 AS gld_return

        FROM precios
    ),

    correlaciones AS (
        SELECT
            date,
            numero_sesion,

            CORR(spy_return, gld_return) OVER w20 AS c20,
            CORR(spy_return, gld_return) OVER w60 AS c60,
            CORR(spy_return, gld_return) OVER w125 AS c125,
            CORR(spy_return, gld_return) OVER w250 AS c250,

            COUNT(spy_return) OVER w20 AS n20,
            COUNT(spy_return) OVER w60 AS n60,
            COUNT(spy_return) OVER w125 AS n125,
            COUNT(spy_return) OVER w250 AS n250

        FROM retornos

        WINDOW
            w20 AS (
                ORDER BY date
                ROWS BETWEEN 19 PRECEDING AND CURRENT ROW
            ),
            w60 AS (
                ORDER BY date
                ROWS BETWEEN 59 PRECEDING AND CURRENT ROW
            ),
            w125 AS (
                ORDER BY date
                ROWS BETWEEN 124 PRECEDING AND CURRENT ROW
            ),
            w250 AS (
                ORDER BY date
                ROWS BETWEEN 249 PRECEDING AND CURRENT ROW
            )
    )

    SELECT
        1 AS instrument_id,
        date,

        CASE WHEN n20 = 20
            THEN c20 END,

        CASE WHEN n60 = 60
            THEN c60 END,

        CASE WHEN n125 = 125
            THEN c125 END,

        CASE WHEN n250 = 250
            THEN c250 END

    FROM correlaciones
    ORDER BY date;

END;
$$;


--
-- Name: calculate_yahoo_spy_tlt_corr(); Type: FUNCTION; Schema: model; Owner: -
--

CREATE FUNCTION model.calculate_yahoo_spy_tlt_corr() RETURNS void
    LANGUAGE plpgsql
    AS $$
BEGIN

    DELETE FROM model.yahoo_spy_tlt_corr;

    INSERT INTO model.yahoo_spy_tlt_corr (
        instrument_id,
        date,
        corr_20,
        corr_60,
        corr_125,
        corr_250
    )

    WITH precios AS (
        SELECT
            spy.price_date AS date,
            spy.adjusted_close AS spy_close,
            tlt.adjusted_close AS tlt_close,
            ROW_NUMBER() OVER (
                ORDER BY spy.price_date
            ) AS numero_sesion
        FROM clean.etl_daily_prices spy
        JOIN clean.etl_daily_prices tlt
            ON spy.price_date = tlt.price_date
        JOIN control.market_calendar mc
            ON mc.calendar_date = spy.price_date
           AND mc.status = 'OPEN'
        WHERE spy.instrument_id = 1
          AND tlt.instrument_id = 22
    ),

    retornos AS (
        SELECT
            date,
            numero_sesion,

            spy_close / LAG(spy_close) OVER (
                ORDER BY date
            ) - 1.0 AS spy_return,

            tlt_close / LAG(tlt_close) OVER (
                ORDER BY date
            ) - 1.0 AS tlt_return

        FROM precios
    ),

    correlaciones AS (
        SELECT
            date,
            numero_sesion,

            CORR(spy_return, tlt_return) OVER w20 AS c20,
            CORR(spy_return, tlt_return) OVER w60 AS c60,
            CORR(spy_return, tlt_return) OVER w125 AS c125,
            CORR(spy_return, tlt_return) OVER w250 AS c250,

            COUNT(spy_return) OVER w20 AS n20,
            COUNT(spy_return) OVER w60 AS n60,
            COUNT(spy_return) OVER w125 AS n125,
            COUNT(spy_return) OVER w250 AS n250

        FROM retornos

        WINDOW
            w20 AS (
                ORDER BY date
                ROWS BETWEEN 19 PRECEDING AND CURRENT ROW
            ),
            w60 AS (
                ORDER BY date
                ROWS BETWEEN 59 PRECEDING AND CURRENT ROW
            ),
            w125 AS (
                ORDER BY date
                ROWS BETWEEN 124 PRECEDING AND CURRENT ROW
            ),
            w250 AS (
                ORDER BY date
                ROWS BETWEEN 249 PRECEDING AND CURRENT ROW
            )
    )

    SELECT
        1 AS instrument_id,
        date,

        CASE WHEN n20 = 20
            THEN c20 END,

        CASE WHEN n60 = 60
            THEN c60 END,

        CASE WHEN n125 = 125
            THEN c125 END,

        CASE WHEN n250 = 250
            THEN c250 END

    FROM correlaciones
    ORDER BY date;

END;
$$;


--
-- Name: calculate_yahoo_spy_uup_corr(); Type: FUNCTION; Schema: model; Owner: -
--

CREATE FUNCTION model.calculate_yahoo_spy_uup_corr() RETURNS void
    LANGUAGE plpgsql
    AS $$
BEGIN

    DELETE FROM model.yahoo_spy_uup_corr;

    INSERT INTO model.yahoo_spy_uup_corr (
        instrument_id,
        date,
        corr_20,
        corr_60,
        corr_125,
        corr_250
    )

    WITH precios AS (
        SELECT
            spy.price_date AS date,
            spy.adjusted_close AS spy_close,
            uup.adjusted_close AS uup_close,
            ROW_NUMBER() OVER (
                ORDER BY spy.price_date
            ) AS numero_sesion
        FROM clean.etl_daily_prices spy
        JOIN clean.etl_daily_prices uup
            ON spy.price_date = uup.price_date
        JOIN control.market_calendar mc
            ON mc.calendar_date = spy.price_date
           AND mc.status = 'OPEN'
        WHERE spy.instrument_id = 1
          AND uup.instrument_id = 23
    ),

    retornos AS (
        SELECT
            date,
            numero_sesion,

            spy_close / LAG(spy_close) OVER (
                ORDER BY date
            ) - 1.0 AS spy_return,

            uup_close / LAG(uup_close) OVER (
                ORDER BY date
            ) - 1.0 AS uup_return

        FROM precios
    ),

    correlaciones AS (
        SELECT
            date,
            numero_sesion,

            CORR(spy_return, uup_return) OVER w20 AS c20,
            CORR(spy_return, uup_return) OVER w60 AS c60,
            CORR(spy_return, uup_return) OVER w125 AS c125,
            CORR(spy_return, uup_return) OVER w250 AS c250,

            COUNT(spy_return) OVER w20 AS n20,
            COUNT(spy_return) OVER w60 AS n60,
            COUNT(spy_return) OVER w125 AS n125,
            COUNT(spy_return) OVER w250 AS n250

        FROM retornos

        WINDOW
            w20 AS (
                ORDER BY date
                ROWS BETWEEN 19 PRECEDING AND CURRENT ROW
            ),
            w60 AS (
                ORDER BY date
                ROWS BETWEEN 59 PRECEDING AND CURRENT ROW
            ),
            w125 AS (
                ORDER BY date
                ROWS BETWEEN 124 PRECEDING AND CURRENT ROW
            ),
            w250 AS (
                ORDER BY date
                ROWS BETWEEN 249 PRECEDING AND CURRENT ROW
            )
    )

    SELECT
        1 AS instrument_id,
        date,

        CASE WHEN n20 = 20
            THEN c20 END,

        CASE WHEN n60 = 60
            THEN c60 END,

        CASE WHEN n125 = 125
            THEN c125 END,

        CASE WHEN n250 = 250
            THEN c250 END

    FROM correlaciones
    ORDER BY date;

END;
$$;


--
-- Name: calculate_yahoo_vix9d_vix_ratio(); Type: FUNCTION; Schema: model; Owner: -
--

CREATE FUNCTION model.calculate_yahoo_vix9d_vix_ratio() RETURNS void
    LANGUAGE plpgsql
    AS $_$
BEGIN

    TRUNCATE TABLE model.yahoo_vix9d_vix_ratio;

    INSERT INTO model.yahoo_vix9d_vix_ratio (
        instrument_id,
        date,
        vix9d_vix_ratio
    )
    SELECT
        25 AS instrument_id,
        y.price_date AS date,
        y.close / f.value_original::double precision
            AS vix9d_vix_ratio

    FROM clean.etl_daily_prices AS y

    INNER JOIN clean.etl_fred_observations AS f
        ON f.observation_date = y.price_date

    WHERE y.instrument_id = 25
      AND f.download_id = 5
      AND y.close > 0
      AND f.value_original ~ '^[0-9]+(\.[0-9]+)?$'
      AND f.value_original::double precision > 0;

END;
$_$;


--
-- Name: calculate_yahoo_volatility_short_long_ratio(); Type: FUNCTION; Schema: model; Owner: -
--

CREATE FUNCTION model.calculate_yahoo_volatility_short_long_ratio() RETURNS void
    LANGUAGE plpgsql
    AS $$
BEGIN

    INSERT INTO model.yahoo_volatility_short_long_ratio (
        instrument_id,
        date,
        ratio_5_60,
        ratio_10_60,
        ratio_10_125,
        ratio_20_60,
        ratio_20_125,
        ratio_20_250
    )

    WITH precios AS (
        SELECT
            instrument_id,
            price_date,
            adjusted_close,
            LAG(adjusted_close) OVER (
                PARTITION BY instrument_id
                ORDER BY price_date
            ) AS precio_anterior
        FROM clean.etl_daily_prices
        WHERE instrument_id NOT IN (16, 25)
    ),

    retornos AS (
        SELECT
            instrument_id,
            price_date,
            CASE
                WHEN adjusted_close > 0
                 AND precio_anterior > 0
                THEN LN(adjusted_close / precio_anterior)
            END AS log_return
        FROM precios
    ),

    volatilidades AS (
        SELECT
            instrument_id,
            price_date,

            STDDEV_SAMP(log_return) OVER (
                PARTITION BY instrument_id
                ORDER BY price_date
                ROWS BETWEEN 4 PRECEDING AND CURRENT ROW
            ) AS vol_5,

            STDDEV_SAMP(log_return) OVER (
                PARTITION BY instrument_id
                ORDER BY price_date
                ROWS BETWEEN 9 PRECEDING AND CURRENT ROW
            ) AS vol_10,

            STDDEV_SAMP(log_return) OVER (
                PARTITION BY instrument_id
                ORDER BY price_date
                ROWS BETWEEN 19 PRECEDING AND CURRENT ROW
            ) AS vol_20,

            STDDEV_SAMP(log_return) OVER (
                PARTITION BY instrument_id
                ORDER BY price_date
                ROWS BETWEEN 59 PRECEDING AND CURRENT ROW
            ) AS vol_60,

            STDDEV_SAMP(log_return) OVER (
                PARTITION BY instrument_id
                ORDER BY price_date
                ROWS BETWEEN 124 PRECEDING AND CURRENT ROW
            ) AS vol_125,

            STDDEV_SAMP(log_return) OVER (
                PARTITION BY instrument_id
                ORDER BY price_date
                ROWS BETWEEN 249 PRECEDING AND CURRENT ROW
            ) AS vol_250,

            COUNT(log_return) OVER (
                PARTITION BY instrument_id
                ORDER BY price_date
                ROWS BETWEEN 249 PRECEDING AND CURRENT ROW
            ) AS n_250

        FROM retornos
    )

    SELECT
        instrument_id,
        price_date,
        vol_5  / NULLIF(vol_60, 0),
        vol_10 / NULLIF(vol_60, 0),
        vol_10 / NULLIF(vol_125, 0),
        vol_20 / NULLIF(vol_60, 0),
        vol_20 / NULLIF(vol_125, 0),
        vol_20 / NULLIF(vol_250, 0)

    FROM volatilidades
    WHERE n_250 = 250
      AND vol_60  > 0
      AND vol_125 > 0
      AND vol_250 > 0

    ON CONFLICT (instrument_id, date)
    DO UPDATE SET
        ratio_5_60   = EXCLUDED.ratio_5_60,
        ratio_10_60  = EXCLUDED.ratio_10_60,
        ratio_10_125 = EXCLUDED.ratio_10_125,
        ratio_20_60  = EXCLUDED.ratio_20_60,
        ratio_20_125 = EXCLUDED.ratio_20_125,
        ratio_20_250 = EXCLUDED.ratio_20_250;

END;
$$;


--
-- Name: inspect_feature_family(integer); Type: FUNCTION; Schema: model; Owner: -
--

CREATE FUNCTION model.inspect_feature_family(p_family_id integer) RETURNS jsonb
    LANGUAGE plpgsql STABLE
    AS $$
DECLARE
    v_result jsonb;
BEGIN

    -- ============================================================
    -- 1. Validar la existencia de la familia en el respaldo
    -- ============================================================

    IF p_family_id IS NULL THEN
        RAISE EXCEPTION
            'Debe indicar un family_id original.';
    END IF;

    IF NOT EXISTS (
        SELECT 1
        FROM model.catalog_feature_families__
        WHERE family_id = p_family_id
    ) THEN
        RAISE EXCEPTION
            'La familia original % no existe en el respaldo.',
            p_family_id;
    END IF;


    -- ============================================================
    -- 2. Construir el informe integral de inspección
    -- ============================================================

    SELECT jsonb_build_object(

        -- --------------------------------------------------------
        -- Identificación
        -- --------------------------------------------------------

        'family_id_original',
        p_family_id,


        -- --------------------------------------------------------
        -- Familia original: todas las columnas
        -- --------------------------------------------------------

        'familia_original',
        (
            SELECT to_jsonb(f)
            FROM model.catalog_feature_families__ f
            WHERE f.family_id = p_family_id
        ),


        -- --------------------------------------------------------
        -- Características completas con sus instrumentos
        -- --------------------------------------------------------

        'caracteristicas',
        (
            SELECT COALESCE(
                jsonb_agg(
                    jsonb_build_object(

                        'caracteristica_original',
                        to_jsonb(c),

                        'instrumentos_asociados',
                        (
                            SELECT COALESCE(
                                jsonb_agg(
                                    jsonb_build_object(

                                        'relacion_original',
                                        to_jsonb(r),

                                        'instrumento',
                                        to_jsonb(i)

                                    )
                                    ORDER BY r.instrument_id
                                ),
                                '[]'::jsonb
                            )
                            FROM model.catalog_feature_instruments__ r

                            LEFT JOIN model.catalog_instruments i
                                ON i.instrument_id = r.instrument_id

                            WHERE r.feature_id = c.feature_id
                        ),

                        'numero_instrumentos',
                        (
                            SELECT COUNT(*)
                            FROM model.catalog_feature_instruments__ r
                            WHERE r.feature_id = c.feature_id
                        )

                    )
                    ORDER BY c.feature_id
                ),
                '[]'::jsonb
            )

            FROM model.catalog_features__ c
            WHERE c.family_id = p_family_id
        ),


        -- --------------------------------------------------------
        -- Relaciones originales completas
        -- --------------------------------------------------------

        'relaciones_originales',
        (
            SELECT COALESCE(
                jsonb_agg(
                    to_jsonb(r)
                    ORDER BY r.feature_id, r.instrument_id
                ),
                '[]'::jsonb
            )

            FROM model.catalog_feature_instruments__ r

            JOIN model.catalog_features__ c
                ON c.feature_id = r.feature_id

            WHERE c.family_id = p_family_id
        ),


        -- --------------------------------------------------------
        -- Instrumentos únicos utilizados por la familia
        -- --------------------------------------------------------

        'instrumentos_unicos',
        (
            SELECT COALESCE(
                jsonb_agg(
                    to_jsonb(i)
                    ORDER BY i.instrument_id
                ),
                '[]'::jsonb
            )

            FROM model.catalog_instruments i

            WHERE EXISTS (
                SELECT 1
                FROM model.catalog_feature_instruments__ r

                JOIN model.catalog_features__ c
                    ON c.feature_id = r.feature_id

                WHERE c.family_id = p_family_id
                  AND r.instrument_id = i.instrument_id
            )
        ),


        -- --------------------------------------------------------
        -- Recuentos de origen
        -- --------------------------------------------------------

        'recuentos_origen',
        jsonb_build_object(

            'familias', 1,

            'caracteristicas',
            (
                SELECT COUNT(*)
                FROM model.catalog_features__
                WHERE family_id = p_family_id
            ),

            'relaciones',
            (
                SELECT COUNT(*)
                FROM model.catalog_feature_instruments__ r

                JOIN model.catalog_features__ c
                    ON c.feature_id = r.feature_id

                WHERE c.family_id = p_family_id
            ),

            'instrumentos_unicos',
            (
                SELECT COUNT(DISTINCT r.instrument_id)
                FROM model.catalog_feature_instruments__ r

                JOIN model.catalog_features__ c
                    ON c.feature_id = r.feature_id

                WHERE c.family_id = p_family_id
            )

        ),


        -- --------------------------------------------------------
        -- Estado actual del catálogo de destino
        -- --------------------------------------------------------

        'estado_destino',
        jsonb_build_object(

            'familias_existentes',
            (
                SELECT COUNT(*)
                FROM model.catalog_feature_families
            ),

            'caracteristicas_existentes',
            (
                SELECT COUNT(*)
                FROM model.catalog_features
            ),

            'relaciones_existentes',
            (
                SELECT COUNT(*)
                FROM model.catalog_feature_instruments
            ),

            'max_family_id',
            (
                SELECT COALESCE(MAX(family_id), 0)
                FROM model.catalog_feature_families
            ),

            'max_feature_id',
            (
                SELECT COALESCE(MAX(feature_id), 0)
                FROM model.catalog_features
            ),

            'family_id_original_ocupado',
            EXISTS (
                SELECT 1
                FROM model.catalog_feature_families
                WHERE family_id = p_family_id
            ),

            'family_code_ya_existente',
            EXISTS (
                SELECT 1
                FROM model.catalog_feature_families d

                JOIN model.catalog_feature_families__ o
                    ON o.family_code = d.family_code

                WHERE o.family_id = p_family_id
            )

        ),


        -- --------------------------------------------------------
        -- Diagnóstico de integridad
        -- --------------------------------------------------------

        'integridad',
        jsonb_build_object(

            -- Relaciones que apuntan a instrumentos inexistentes

            'relaciones_sin_instrumento',
            (
                SELECT COUNT(*)

                FROM model.catalog_feature_instruments__ r

                JOIN model.catalog_features__ c
                    ON c.feature_id = r.feature_id

                LEFT JOIN model.catalog_instruments i
                    ON i.instrument_id = r.instrument_id

                WHERE c.family_id = p_family_id
                  AND i.instrument_id IS NULL
            ),


            -- Relaciones duplicadas en el respaldo

            'relaciones_duplicadas',
            (
                SELECT COUNT(*)
                FROM (
                    SELECT
                        r.feature_id,
                        r.instrument_id

                    FROM model.catalog_feature_instruments__ r

                    JOIN model.catalog_features__ c
                        ON c.feature_id = r.feature_id

                    WHERE c.family_id = p_family_id

                    GROUP BY
                        r.feature_id,
                        r.instrument_id

                    HAVING COUNT(*) > 1
                ) d
            ),


            -- Códigos originales duplicados dentro de la familia

            'codigos_duplicados_origen',
            (
                SELECT COUNT(*)
                FROM (
                    SELECT c.code

                    FROM model.catalog_features__ c

                    WHERE c.family_id = p_family_id

                    GROUP BY c.code

                    HAVING COUNT(*) > 1
                ) d
            ),


            -- Códigos que ya existen en el catálogo de destino

            'codigos_existentes_destino',
            (
                SELECT COALESCE(
                    jsonb_agg(
                        jsonb_build_object(
                            'feature_id_original', c.feature_id,
                            'feature_id_destino', d.feature_id,
                            'code', c.code
                        )
                        ORDER BY c.feature_id, d.feature_id
                    ),
                    '[]'::jsonb
                )

                FROM model.catalog_features__ c

                JOIN model.catalog_features d
                    ON d.code = c.code

                WHERE c.family_id = p_family_id
            ),


            -- Identificadores originales de características
            -- que ya están ocupados en el destino

            'feature_ids_originales_ocupados',
            (
                SELECT COALESCE(
                    jsonb_agg(
                        jsonb_build_object(
                            'feature_id_original', c.feature_id,
                            'code_original', c.code,
                            'code_destino', d.code
                        )
                        ORDER BY c.feature_id
                    ),
                    '[]'::jsonb
                )

                FROM model.catalog_features__ c

                JOIN model.catalog_features d
                    ON d.feature_id = c.feature_id

                WHERE c.family_id = p_family_id
            )

        ),


        -- --------------------------------------------------------
        -- Estructura técnica de las tablas de destino
        -- --------------------------------------------------------

        'estructura_columnas_destino',
        (
            SELECT COALESCE(
                jsonb_agg(
                    jsonb_build_object(
                        'tabla', cols.table_name,
                        'posicion', cols.ordinal_position,
                        'columna', cols.column_name,
                        'tipo', cols.data_type,
                        'tipo_udt', cols.udt_name,
                        'nullable', cols.is_nullable,
                        'valor_defecto', cols.column_default
                    )
                    ORDER BY
                        cols.table_name,
                        cols.ordinal_position
                ),
                '[]'::jsonb
            )

            FROM information_schema.columns cols

            WHERE cols.table_schema = 'model'

              AND cols.table_name IN (
                  'catalog_feature_families',
                  'catalog_features',
                  'catalog_feature_instruments'
              )
        ),


        -- --------------------------------------------------------
        -- Restricciones de las tablas de destino
        -- --------------------------------------------------------

        'restricciones_destino',
        (
            SELECT COALESCE(
                jsonb_agg(
                    jsonb_build_object(
                        'tabla', cl.relname,
                        'nombre', con.conname,
                        'tipo', con.contype,
                        'definicion',
                            pg_get_constraintdef(con.oid)
                    )
                    ORDER BY cl.relname, con.conname
                ),
                '[]'::jsonb
            )

            FROM pg_constraint con

            JOIN pg_class cl
                ON cl.oid = con.conrelid

            JOIN pg_namespace ns
                ON ns.oid = cl.relnamespace

            WHERE ns.nspname = 'model'

              AND cl.relname IN (
                  'catalog_feature_families',
                  'catalog_features',
                  'catalog_feature_instruments'
              )
        )

    )
    INTO v_result;


    -- ============================================================
    -- 3. Devolver el informe completo
    -- ============================================================

    RETURN v_result;

END;
$$;


--
-- Name: migrate_feature_families_batch(); Type: FUNCTION; Schema: model; Owner: -
--

CREATE FUNCTION model.migrate_feature_families_batch() RETURNS jsonb
    LANGUAGE plpgsql
    AS $$
DECLARE
    v_map RECORD;
    v_result jsonb;

    v_expected_families bigint;
    v_expected_features bigint;
    v_expected_relations bigint;

    v_actual_families bigint;
    v_actual_features bigint;
    v_actual_relations bigint;

    v_map_count bigint;
    v_invalid_count bigint;

    v_sequence text;
    v_reports jsonb := '[]'::jsonb;
BEGIN
    -- 1. Comprobar que existe la tabla temporal.
    IF to_regclass('pg_temp.feature_family_migration_map')
       IS NULL THEN
        RAISE EXCEPTION
            'No existe la tabla temporal de correspondencias.';
    END IF;

    -- 2. Bloquear los catálogos activos y los respaldos.
    LOCK TABLE
        model.catalog_feature_instruments,
        model.catalog_features,
        model.catalog_feature_families
    IN ACCESS EXCLUSIVE MODE;

    LOCK TABLE
        model.catalog_feature_families__,
        model.catalog_features__,
        model.catalog_feature_instruments__
    IN SHARE MODE;

    -- 3. Obtener recuentos originales.
    SELECT COUNT(*) INTO v_expected_families
    FROM model.catalog_feature_families__;

    SELECT COUNT(*) INTO v_expected_features
    FROM model.catalog_features__;

    SELECT COUNT(*) INTO v_expected_relations
    FROM model.catalog_feature_instruments__;

    SELECT COUNT(*) INTO v_map_count
    FROM pg_temp.feature_family_migration_map;

    IF v_expected_families = 0 THEN
        RAISE EXCEPTION 'El respaldo no contiene familias.';
    END IF;

    IF v_expected_families > 32767 THEN
        RAISE EXCEPTION
            'Número de familias superior al rango admitido.';
    END IF;

    -- 4. Exigir cobertura completa.
    IF v_map_count <> v_expected_families THEN
        RAISE EXCEPTION
            'Correspondencias: %, familias del respaldo: %.',
            v_map_count, v_expected_families;
    END IF;

    -- 5. Comprobar identificadores válidos.
    SELECT COUNT(*) INTO v_invalid_count
    FROM pg_temp.feature_family_migration_map
    WHERE family_id_origen IS NULL
       OR family_id_destino IS NULL
       OR family_id_origen < 1
       OR family_id_destino < 1;

    IF v_invalid_count <> 0 THEN
        RAISE EXCEPTION
            'Existen identificadores nulos o no positivos.';
    END IF;

    -- 6. Comprobar unicidad.
    SELECT COUNT(*) INTO v_invalid_count
    FROM (
        SELECT family_id_origen
        FROM pg_temp.feature_family_migration_map
        GROUP BY family_id_origen
        HAVING COUNT(*) > 1
    ) x;

    IF v_invalid_count <> 0 THEN
        RAISE EXCEPTION
            'Existen familias de origen duplicadas.';
    END IF;

    SELECT COUNT(*) INTO v_invalid_count
    FROM (
        SELECT family_id_destino
        FROM pg_temp.feature_family_migration_map
        GROUP BY family_id_destino
        HAVING COUNT(*) > 1
    ) x;

    IF v_invalid_count <> 0 THEN
        RAISE EXCEPTION
            'Existen familias de destino duplicadas.';
    END IF;

    -- 7. Comprobar coincidencia exacta de orígenes.
    SELECT COUNT(*) INTO v_invalid_count
    FROM (
        (
            SELECT family_id
            FROM model.catalog_feature_families__
            EXCEPT
            SELECT family_id_origen
            FROM pg_temp.feature_family_migration_map
        )
        UNION ALL
        (
            SELECT family_id_origen
            FROM pg_temp.feature_family_migration_map
            EXCEPT
            SELECT family_id
            FROM model.catalog_feature_families__
        )
    ) x;

    IF v_invalid_count <> 0 THEN
        RAISE EXCEPTION
            'Los orígenes no coinciden con el respaldo.';
    END IF;

    -- 8. Exigir destinos consecutivos desde 1.
    SELECT COUNT(*) INTO v_invalid_count
    FROM (
        SELECT
            family_id_destino,
            ROW_NUMBER() OVER (
                ORDER BY family_id_destino
            ) AS posicion
        FROM pg_temp.feature_family_migration_map
    ) x
    WHERE family_id_destino <> posicion;

    IF v_invalid_count <> 0 THEN
        RAISE EXCEPTION
            'Los destinos deben ser consecutivos desde 1.';
    END IF;

    -- 9. Validar integridad del respaldo.
    IF EXISTS (
        SELECT 1
        FROM model.catalog_feature_families__ f
        LEFT JOIN model.catalog_features__ c
          ON c.family_id = f.family_id
        GROUP BY f.family_id
        HAVING COUNT(c.feature_id) = 0
    ) THEN
        RAISE EXCEPTION
            'Existen familias del respaldo sin características.';
    END IF;

    IF EXISTS (
        SELECT 1
        FROM model.catalog_features__ c
        LEFT JOIN model.catalog_feature_families__ f
          ON f.family_id = c.family_id
        WHERE f.family_id IS NULL
    ) THEN
        RAISE EXCEPTION
            'Existen características sin familia en el respaldo.';
    END IF;

    IF EXISTS (
        SELECT 1
        FROM model.catalog_feature_instruments__ r
        LEFT JOIN model.catalog_features__ c
          ON c.feature_id = r.feature_id
        LEFT JOIN model.catalog_instruments i
          ON i.instrument_id = r.instrument_id
        WHERE c.feature_id IS NULL
           OR i.instrument_id IS NULL
    ) THEN
        RAISE EXCEPTION
            'Existen relaciones inválidas en el respaldo.';
    END IF;

    -- 10. Identificar la secuencia.
    SELECT pg_get_serial_sequence(
        'model.catalog_features', 'feature_id'
    ) INTO v_sequence;

    IF v_sequence IS NULL THEN
        RAISE EXCEPTION
            'No se ha encontrado la secuencia de feature_id.';
    END IF;

    -- 11. Vaciar los catálogos activos.
    DELETE FROM model.catalog_feature_instruments;
    DELETE FROM model.catalog_features;
    DELETE FROM model.catalog_feature_families;

    -- 12. Migrar en orden ascendente de destino.
    FOR v_map IN
        SELECT family_id_origen, family_id_destino
        FROM pg_temp.feature_family_migration_map
        ORDER BY family_id_destino
    LOOP
        v_result := model.migrate_feature_family(
            v_map.family_id_origen,
            v_map.family_id_destino
        );

        IF v_result->>'resultado'
           IS DISTINCT FROM 'MIGRACION_VALIDADA' THEN
            RAISE EXCEPTION
                'Migración no validada: origen %, destino %.',
                v_map.family_id_origen,
                v_map.family_id_destino;
        END IF;

        v_reports := v_reports || jsonb_build_array(
            jsonb_build_object(
                'origen', v_map.family_id_origen,
                'destino', v_map.family_id_destino,
                'caracteristicas',
                    v_result->'caracteristicas_migradas',
                'relaciones',
                    v_result->'relaciones_migradas'
            )
        );
    END LOOP;

    -- 13. Verificar recuentos finales.
    SELECT COUNT(*) INTO v_actual_families
    FROM model.catalog_feature_families;

    SELECT COUNT(*) INTO v_actual_features
    FROM model.catalog_features;

    SELECT COUNT(*) INTO v_actual_relations
    FROM model.catalog_feature_instruments;

    IF v_actual_families <> v_expected_families
       OR v_actual_features <> v_expected_features
       OR v_actual_relations <> v_expected_relations THEN
        RAISE EXCEPTION
            'Los recuentos finales no coinciden con el respaldo.';
    END IF;

    -- 14. Verificar numeración consecutiva.
    IF EXISTS (
        SELECT 1
        FROM (
            SELECT feature_id,
                   ROW_NUMBER() OVER (
                       ORDER BY feature_id
                   ) AS posicion
            FROM model.catalog_features
        ) x
        WHERE feature_id <> posicion
    ) THEN
        RAISE EXCEPTION
            'La numeración de características no es consecutiva.';
    END IF;

    -- 15. Sincronizar secuencia transaccionalmente.
    EXECUTE format(
        'ALTER SEQUENCE %s RESTART WITH %s',
        v_sequence::regclass,
        v_actual_features + 1
    );

    -- 16. Informe final.
    RETURN jsonb_build_object(
        'resultado', 'MIGRACION_MASIVA_VALIDADA',
        'familias', v_actual_families,
        'caracteristicas', v_actual_features,
        'relaciones', v_actual_relations,
        'orden', 'ASCENDENTE_DESTINO',
        'secuencia_sincronizada', true,
        'migraciones', v_reports
    );
END;
$$;


--
-- Name: migrate_feature_family(integer, integer); Type: FUNCTION; Schema: model; Owner: -
--

CREATE FUNCTION model.migrate_feature_family(p_old_family_id integer, p_new_family_id integer) RETURNS jsonb
    LANGUAGE plpgsql
    AS $$
DECLARE
    v_family             model.catalog_feature_families__%ROWTYPE;
    v_feature            model.catalog_features__%ROWTYPE;

    v_new_feature_id     integer;
    v_first_feature_id   bigint;
    v_next_feature_id    bigint;

    v_feature_count      bigint;
    v_relation_count     bigint;
    v_inserted_features  bigint := 0;
    v_inserted_relations bigint := 0;
    v_expected_relations bigint;

    v_mapping            jsonb := '[]'::jsonb;
    v_differences        bigint;
BEGIN

    -- ============================================================
    -- 1. VALIDACIÓN DE PARÁMETROS
    -- ============================================================

    IF p_old_family_id IS NULL
       OR p_new_family_id IS NULL THEN
        RAISE EXCEPTION
            'Los dos identificadores de familia son obligatorios.';
    END IF;

    IF p_old_family_id < 1
       OR p_new_family_id < 1
       OR p_new_family_id > 32767 THEN
        RAISE EXCEPTION
            'Identificadores de familia fuera del rango permitido.';
    END IF;


    -- ============================================================
    -- 2. BLOQUEO DE LAS TABLAS DE DESTINO
    --    Serializa migraciones y escrituras concurrentes.
    -- ============================================================

    LOCK TABLE
        model.catalog_feature_families,
        model.catalog_features,
        model.catalog_feature_instruments
    IN SHARE ROW EXCLUSIVE MODE;


    -- ============================================================
    -- 3. OBTENER LA FAMILIA ORIGINAL
    -- ============================================================

    SELECT *
    INTO v_family
    FROM model.catalog_feature_families__
    WHERE family_id = p_old_family_id;

    IF NOT FOUND THEN
        RAISE EXCEPTION
            'No existe la familia original %.',
            p_old_family_id;
    END IF;


    -- ============================================================
    -- 4. COMPROBAR CONFLICTOS EN DESTINO
    -- ============================================================

    IF EXISTS (
        SELECT 1
        FROM model.catalog_feature_families
        WHERE family_id = p_new_family_id
    ) THEN
        RAISE EXCEPTION
            'El nuevo family_id % ya está ocupado.',
            p_new_family_id;
    END IF;

    IF EXISTS (
        SELECT 1
        FROM model.catalog_feature_families
        WHERE family_code = v_family.family_code
    ) THEN
        RAISE EXCEPTION
            'La familia % ya existe en el catálogo destino.',
            v_family.family_code;
    END IF;

    IF EXISTS (
        SELECT 1
        FROM model.catalog_features__ o
        JOIN model.catalog_features d
          ON d.code = o.code
        WHERE o.family_id = p_old_family_id
    ) THEN
        RAISE EXCEPTION
            'Existen códigos de características duplicados en destino.';
    END IF;


    -- ============================================================
    -- 5. COMPROBAR INTEGRIDAD DEL ORIGEN
    -- ============================================================

    SELECT COUNT(*)
    INTO v_feature_count
    FROM model.catalog_features__
    WHERE family_id = p_old_family_id;

    IF v_feature_count = 0 THEN
        RAISE EXCEPTION
            'La familia original % no contiene características.',
            p_old_family_id;
    END IF;

    -- Comprobar códigos duplicados en origen.

    IF EXISTS (
        SELECT 1
        FROM model.catalog_features__
        WHERE family_id = p_old_family_id
        GROUP BY code
        HAVING COUNT(*) > 1
    ) THEN
        RAISE EXCEPTION
            'Existen códigos duplicados en la familia original.';
    END IF;

    -- Comprobar relaciones duplicadas.

    IF EXISTS (
        SELECT 1
        FROM model.catalog_feature_instruments__ r
        JOIN model.catalog_features__ f
          ON f.feature_id = r.feature_id
        WHERE f.family_id = p_old_family_id
        GROUP BY r.feature_id, r.instrument_id
        HAVING COUNT(*) > 1
    ) THEN
        RAISE EXCEPTION
            'Existen relaciones duplicadas en el respaldo.';
    END IF;

    -- Comprobar que todos los instrumentos existen.

    IF EXISTS (
        SELECT 1
        FROM model.catalog_feature_instruments__ r
        JOIN model.catalog_features__ f
          ON f.feature_id = r.feature_id
        LEFT JOIN model.catalog_instruments i
          ON i.instrument_id = r.instrument_id
        WHERE f.family_id = p_old_family_id
          AND i.instrument_id IS NULL
    ) THEN
        RAISE EXCEPTION
            'Existen relaciones con instrumentos inexistentes.';
    END IF;

    SELECT COUNT(*)
    INTO v_expected_relations
    FROM model.catalog_feature_instruments__ r
    JOIN model.catalog_features__ f
      ON f.feature_id = r.feature_id
    WHERE f.family_id = p_old_family_id;


    -- ============================================================
    -- 6. CALCULAR LOS NUEVOS FEATURE_ID
    -- ============================================================

    SELECT COALESCE(MAX(feature_id), 0)::bigint + 1
    INTO v_first_feature_id
    FROM model.catalog_features;

    IF v_first_feature_id + v_feature_count - 1 > 2147483647 THEN
        RAISE EXCEPTION
            'No hay identificadores INTEGER disponibles.';
    END IF;

    v_next_feature_id := v_first_feature_id;


    -- ============================================================
    -- 7. INSERTAR LA FAMILIA
    -- ============================================================

    INSERT INTO model.catalog_feature_families (
        family_id,
        family_code,
        family_name,
        description
    )
    VALUES (
        p_new_family_id,
        v_family.family_code,
        v_family.family_name,
        v_family.description
    );


    -- ============================================================
    -- 8. MIGRAR CARACTERÍSTICAS Y RELACIONES
    -- ============================================================

    FOR v_feature IN
        SELECT *
        FROM model.catalog_features__
        WHERE family_id = p_old_family_id
        ORDER BY feature_id
    LOOP

        v_new_feature_id := v_next_feature_id::integer;

        -- Insertar la característica completa.
        -- Solo cambian feature_id y family_id.

        INSERT INTO model.catalog_features (
            feature_id,
            family_id,
            code,
            description,
            formula,
            parameters,
            price_field,
            source_table,
            destination_table,
            destination_column
        )
        VALUES (
            v_new_feature_id,
            p_new_family_id,
            v_feature.code,
            v_feature.description,
            v_feature.formula,
            v_feature.parameters,
            v_feature.price_field,
            v_feature.source_table,
            v_feature.destination_table,
            v_feature.destination_column
        );

        v_inserted_features := v_inserted_features + 1;

        -- Reconstruir las relaciones con los mismos instrument_id.

        INSERT INTO model.catalog_feature_instruments (
            feature_id,
            instrument_id
        )
        SELECT
            v_new_feature_id,
            r.instrument_id
        FROM model.catalog_feature_instruments__ r
        WHERE r.feature_id = v_feature.feature_id;

        GET DIAGNOSTICS v_relation_count = ROW_COUNT;

        v_inserted_relations :=
            v_inserted_relations + v_relation_count;

        -- Registrar correspondencia entre identificadores.

        v_mapping := v_mapping || jsonb_build_array(
            jsonb_build_object(
                'feature_id_original', v_feature.feature_id,
                'feature_id_nuevo', v_new_feature_id,
                'code', v_feature.code,
                'relaciones', v_relation_count
            )
        );

        v_next_feature_id := v_next_feature_id + 1;

    END LOOP;


    -- ============================================================
    -- 9. VERIFICAR RECUENTOS
    -- ============================================================

    IF v_inserted_features <> v_feature_count THEN
        RAISE EXCEPTION
            'Diferencia en características: esperado %, insertado %.',
            v_feature_count,
            v_inserted_features;
    END IF;

    IF v_inserted_relations <> v_expected_relations THEN
        RAISE EXCEPTION
            'Diferencia en relaciones: esperado %, insertado %.',
            v_expected_relations,
            v_inserted_relations;
    END IF;


    -- ============================================================
    -- 10. VERIFICAR EQUIVALENCIA DE LA FAMILIA
    -- ============================================================

    IF NOT EXISTS (
        SELECT 1
        FROM model.catalog_feature_families d
        WHERE d.family_id = p_new_family_id
          AND d.family_code IS NOT DISTINCT FROM v_family.family_code
          AND d.family_name IS NOT DISTINCT FROM v_family.family_name
          AND d.description IS NOT DISTINCT FROM v_family.description
    ) THEN
        RAISE EXCEPTION
            'La familia migrada difiere del respaldo.';
    END IF;


    -- ============================================================
    -- 11. VERIFICAR CARACTERÍSTICAS CAMPO A CAMPO
    --     Excluidos únicamente los dos IDs reasignados.
    -- ============================================================

    WITH mapping AS (
        SELECT
            (m.value->>'feature_id_original')::integer AS old_id,
            (m.value->>'feature_id_nuevo')::integer AS new_id
        FROM jsonb_array_elements(v_mapping) AS m(value)
    ),
    original_rows AS (
        SELECT to_jsonb(f) - 'feature_id' - 'family_id' AS data
        FROM model.catalog_features__ f
        WHERE f.family_id = p_old_family_id
    ),
    destination_rows AS (
        SELECT to_jsonb(f) - 'feature_id' - 'family_id' AS data
        FROM model.catalog_features f
        JOIN mapping m
          ON m.new_id = f.feature_id
        WHERE f.family_id = p_new_family_id
    ),
    differences AS (
        (
            SELECT data FROM original_rows
            EXCEPT ALL
            SELECT data FROM destination_rows
        )
        UNION ALL
        (
            SELECT data FROM destination_rows
            EXCEPT ALL
            SELECT data FROM original_rows
        )
    )
    SELECT COUNT(*)
    INTO v_differences
    FROM differences;

    IF v_differences <> 0 THEN
        RAISE EXCEPTION
            'Las características migradas no coinciden con el respaldo.';
    END IF;


    -- ============================================================
    -- 12. VERIFICAR RELACIONES EXACTAS
    --     Se compara cada instrumento mediante el mapeo de IDs.
    -- ============================================================

    WITH mapping AS (
        SELECT
            (m.value->>'feature_id_original')::integer AS old_id,
            (m.value->>'feature_id_nuevo')::integer AS new_id
        FROM jsonb_array_elements(v_mapping) AS m(value)
    ),
    expected_rows AS (
        SELECT
            m.new_id AS feature_id,
            r.instrument_id
        FROM model.catalog_feature_instruments__ r
        JOIN mapping m
          ON m.old_id = r.feature_id
    ),
    destination_rows AS (
        SELECT
            r.feature_id,
            r.instrument_id
        FROM model.catalog_feature_instruments r
        JOIN mapping m
          ON m.new_id = r.feature_id
    ),
    differences AS (
        (
            SELECT * FROM expected_rows
            EXCEPT ALL
            SELECT * FROM destination_rows
        )
        UNION ALL
        (
            SELECT * FROM destination_rows
            EXCEPT ALL
            SELECT * FROM expected_rows
        )
    )
    SELECT COUNT(*)
    INTO v_differences
    FROM differences;

    IF v_differences <> 0 THEN
        RAISE EXCEPTION
            'Las relaciones migradas no coinciden con el respaldo.';
    END IF;


    -- ============================================================
    -- 13. INFORME FINAL
    -- ============================================================

    RETURN jsonb_build_object(

        'resultado', 'MIGRACION_VALIDADA',

        'familia', jsonb_build_object(
            'family_id_original', p_old_family_id,
            'family_id_nuevo', p_new_family_id,
            'family_code', v_family.family_code,
            'family_name', v_family.family_name
        ),

        'caracteristicas_migradas', v_inserted_features,

        'relaciones_migradas', v_inserted_relations,

        'primer_feature_id_nuevo', v_first_feature_id,

        'ultimo_feature_id_nuevo', v_next_feature_id - 1,

        'correspondencias', v_mapping,

        'validaciones', jsonb_build_object(
            'familia_equivalente', true,
            'caracteristicas_equivalentes', true,
            'relaciones_equivalentes', true,
            'instrument_ids_conservados', true,
            'recuentos_correctos', true
        )

    );

END;
$$;


--
-- Name: protect_backup_tables(); Type: FUNCTION; Schema: model; Owner: -
--

CREATE FUNCTION model.protect_backup_tables() RETURNS trigger
    LANGUAGE plpgsql
    AS $$
BEGIN
    RAISE EXCEPTION
        'OPERACIÓN BLOQUEADA: la tabla %.% es una copia de seguridad protegida.',
        TG_TABLE_SCHEMA,
        TG_TABLE_NAME;
END;
$$;


--
-- Name: sync_feature_catalog(); Type: FUNCTION; Schema: model; Owner: -
--

CREATE FUNCTION model.sync_feature_catalog() RETURNS TABLE(detected_count integer, inserted_count integer, existing_count integer)
    LANGUAGE plpgsql
    AS $_$
DECLARE
    r RECORD;
    v_family_id SMALLINT;
    v_existing RECORD;
    v_detected INTEGER := 0;
    v_inserted INTEGER := 0;
    v_existing_count INTEGER := 0;
BEGIN
    /*
      Sincronización conservadora del catálogo.

      - Detecta características en tablas MODEL reconocidas.
      - Inserta configuraciones que no existen.
      - Conserva íntegramente los registros existentes.
      - No modifica tablas históricas.
      - Aborta ante inconsistencias de identificación.
    */

    FOR r IN
        WITH columns_found AS (
            SELECT
                c.table_name,
                c.column_name,

                CASE
                    WHEN c.table_name = 'yahoo_returns'
                     AND c.column_name ~ '^return_[0-9]+$'
                        THEN 'RET'

                    WHEN c.table_name = 'yahoo_log_returns'
                     AND c.column_name ~ '^log_return_[0-9]+$'
                        THEN 'LOG_RET'

                    WHEN c.table_name = 'yahoo_momentum'
                     AND c.column_name ~ '^momentum_[0-9]+_[0-9]+$'
                        THEN 'MOM'

                    WHEN c.table_name = 'yahoo_sma'
                     AND c.column_name ~ '^sma_[0-9]+$'
                        THEN 'SMA'

                    WHEN c.table_name = 'fred_vix_vxv_ratio'
                     AND c.column_name = 'vix_vxv_ratio'
                        THEN 'VIX_VXV_RATIO'
                END AS family_code

            FROM information_schema.columns c
            WHERE c.table_schema = 'model'
              AND c.table_name IN (
                  'yahoo_returns',
                  'yahoo_log_returns',
                  'yahoo_momentum',
                  'yahoo_sma',
                  'fred_vix_vxv_ratio'
              )
        ),
        parsed AS (
            SELECT
                table_name,
                column_name,
                family_code,

                CASE family_code
                    WHEN 'RET' THEN
                        substring(column_name FROM '^return_([0-9]+)$')::INTEGER
                    WHEN 'LOG_RET' THEN
                        substring(column_name FROM '^log_return_([0-9]+)$')::INTEGER
                    WHEN 'MOM' THEN
                        substring(column_name FROM '^momentum_[0-9]+_([0-9]+)$')::INTEGER
                    WHEN 'SMA' THEN
                        substring(column_name FROM '^sma_([0-9]+)$')::INTEGER
                END AS n,

                CASE
                    WHEN family_code = 'MOM' THEN
                        substring(column_name FROM '^momentum_([0-9]+)_[0-9]+$')::INTEGER
                END AS k

            FROM columns_found
            WHERE family_code IS NOT NULL
        )
        SELECT *
        FROM parsed
        ORDER BY table_name, column_name

    LOOP
        v_detected := v_detected + 1;

        -- Identificar la familia registrada.
        SELECT f.family_id
        INTO v_family_id
        FROM model.catalog_feature_families f
        WHERE f.family_code = r.family_code;

        IF v_family_id IS NULL THEN
            RAISE EXCEPTION
                'Familia no registrada: %',
                r.family_code;
        END IF;

        -- Preparar el registro científico.
        DECLARE
            v_code TEXT;
            v_description TEXT;
            v_formula TEXT;
            v_parameters JSONB;
            v_price_field TEXT := 'adjusted_close';
            v_source_table TEXT := 'clean.etl_daily_prices';
            v_destination_table TEXT;
        BEGIN

            v_destination_table := 'model.' || r.table_name;

            CASE r.family_code

                WHEN 'RET' THEN
                    v_code := 'RET_' || r.n;

                    v_description := format(
                        'Retorno simple de %s sesiones bursátiles.',
                        r.n
                    );

                    v_formula := format(
                        'R_t(%s) = P_t / P_(t-%s) - 1',
                        r.n, r.n
                    );

                    v_parameters := jsonb_build_object(
                        'N', r.n
                    );

                WHEN 'LOG_RET' THEN
                    v_code := 'LOG_RET_' || r.n;

                    v_description := format(
                        'Retorno logarítmico de %s sesiones bursátiles.',
                        r.n
                    );

                    v_formula := format(
                        'LR_t(%s) = ln(P_t / P_(t-%s))',
                        r.n, r.n
                    );

                    v_parameters := jsonb_build_object(
                        'N', r.n
                    );

                WHEN 'MOM' THEN
                    v_code := format(
                        'MOM_%s_%s', r.k, r.n
                    );

                    v_description := format(
                        'Momentum con desfase K=%s y horizonte N=%s sesiones.',
                        r.k, r.n
                    );

                    v_formula := format(
                        'M_t(%s,%s) = P_(t-%s) / P_(t-%s-%s) - 1',
                        r.k, r.n, r.k, r.k, r.n
                    );

                    v_parameters := jsonb_build_object(
                        'K', r.k,
                        'N', r.n
                    );

                WHEN 'SMA' THEN
                    v_code := 'SMA_' || r.n;

                    v_description := format(
                        'Media móvil simple de %s sesiones bursátiles.',
                        r.n
                    );

                    v_formula := format(
                        'SMA_t(%s) = (1/%s) * SUM(P_(t-i), i=0..%s)',
                        r.n, r.n, r.n - 1
                    );

                    v_parameters := jsonb_build_object(
                        'N', r.n
                    );

                WHEN 'VIX_VXV_RATIO' THEN
                    v_code := 'VIX_VXV_RATIO';

                    v_description :=
                        'Relación entre la volatilidad implícita ' ||
                        'del S&P 500 a 30 días (VIX) y a tres meses (VXV).';

                    v_formula :=
                        'VIX_VXV_RATIO_t = VIXCLS_t / VXVCLS_t';

                    v_parameters := '{}'::jsonb;

                    v_price_field := NULL;

                    v_source_table :=
                        'clean.etl_fred_observations';

            END CASE;

            -- Comprobar si existe el código o la columna destino.
            SELECT
                c.feature_id,
                c.code,
                c.family_id,
                c.destination_table,
                c.destination_column
            INTO v_existing
            FROM model.catalog_features c
            WHERE c.code = v_code
               OR (
                   c.destination_table = v_destination_table
                   AND c.destination_column = r.column_name
               );

            IF FOUND THEN

                -- Impedir asociaciones contradictorias.
                IF v_existing.code <> v_code
                   OR v_existing.family_id <> v_family_id
                   OR v_existing.destination_table <> v_destination_table
                   OR v_existing.destination_column <> r.column_name
                THEN
                    RAISE EXCEPTION
                        'Conflicto de catálogo para % / %',
                        v_code, r.column_name;
                END IF;

                v_existing_count := v_existing_count + 1;

            ELSE

                INSERT INTO model.catalog_features (
                    feature_id,
                    family_id,
                    code,
                    description,
                    formula,
                    parameters,
                    price_field,
                    source_table,
                    destination_table,
                    destination_column
                )
                VALUES (
                    nextval(
                        'model.catalog_features_feature_id_seq'::regclass
                    ),
                    v_family_id,
                    v_code,
                    v_description,
                    v_formula,
                    v_parameters,
                    v_price_field,
                    v_source_table,
                    v_destination_table,
                    r.column_name
                );

                v_inserted := v_inserted + 1;

            END IF;

        END;
    END LOOP;

    RETURN QUERY
    SELECT
        v_detected,
        v_inserted,
        v_existing_count;
END;
$_$;


SET default_tablespace = '';

SET default_table_access_method = heap;

--
-- Name: audit_wiki_20171108; Type: TABLE; Schema: clean; Owner: -
--

CREATE TABLE clean.audit_wiki_20171108 (
    ticker text NOT NULL,
    patch_id text DEFAULT 'wiki-20171108-v1'::text NOT NULL,
    before_row jsonb,
    after_row jsonb NOT NULL,
    previous_row jsonb NOT NULL,
    volume_samples jsonb NOT NULL,
    n_before integer NOT NULL,
    n_after integer NOT NULL,
    adjustment_factor numeric NOT NULL,
    rule text DEFAULT 'OHLC=previous close; adj OHLC=previous adj_close; volume=avg(up to 5 before + up to 5 after); adj_volume=volume*previous adj_volume/volume; ex-dividend and split_ratio copied from previous day'::text NOT NULL,
    proposal_md5 text DEFAULT '11c650c71d15e40463cc2837c715fe0d'::text NOT NULL,
    executed_at timestamp with time zone DEFAULT clock_timestamp() NOT NULL,
    executed_by text DEFAULT CURRENT_USER NOT NULL,
    transaction_id bigint DEFAULT txid_current() NOT NULL,
    reverted_at timestamp with time zone,
    reverted_by text
);


--
-- Name: catalog_instruments; Type: TABLE; Schema: clean; Owner: -
--

CREATE TABLE clean.catalog_instruments (
    source character varying(30) NOT NULL,
    instrument_id integer NOT NULL,
    ticker character varying(100) NOT NULL,
    instrument_type character varying(30) NOT NULL,
    source_field character varying(30) NOT NULL,
    transformation character varying(30) NOT NULL,
    unit character varying(30) NOT NULL,
    rule_version character varying(20) NOT NULL
);


--
-- Name: TABLE catalog_instruments; Type: COMMENT; Schema: clean; Owner: -
--

COMMENT ON TABLE clean.catalog_instruments IS 'Catálogo de instrumentos y series financieras disponibles en el esquema PROCESSED. Identifica cada serie por su fuente y código interno, y registra sus características, transformaciones y versión de reglas aplicadas.';


--
-- Name: COLUMN catalog_instruments.source; Type: COMMENT; Schema: clean; Owner: -
--

COMMENT ON COLUMN clean.catalog_instruments.source IS 'Fuente de procedencia de la serie financiera, como Yahoo Finance, FRED o WIKI. Forma parte de la clave primaria compuesta.';


--
-- Name: COLUMN catalog_instruments.instrument_id; Type: COMMENT; Schema: clean; Owner: -
--

COMMENT ON COLUMN clean.catalog_instruments.instrument_id IS 'Identificador numérico del instrumento dentro de su fuente de procedencia. Forma parte de la clave primaria compuesta.';


--
-- Name: COLUMN catalog_instruments.ticker; Type: COMMENT; Schema: clean; Owner: -
--

COMMENT ON COLUMN clean.catalog_instruments.ticker IS 'Símbolo o identificador de la serie financiera utilizado para reconocer el instrumento.';


--
-- Name: COLUMN catalog_instruments.instrument_type; Type: COMMENT; Schema: clean; Owner: -
--

COMMENT ON COLUMN clean.catalog_instruments.instrument_type IS 'Clasificación del instrumento o serie financiera según su naturaleza económica o financiera.';


--
-- Name: COLUMN catalog_instruments.source_field; Type: COMMENT; Schema: clean; Owner: -
--

COMMENT ON COLUMN clean.catalog_instruments.source_field IS 'Campo de la fuente original utilizado para obtener los valores de la serie procesada.';


--
-- Name: COLUMN catalog_instruments.transformation; Type: COMMENT; Schema: clean; Owner: -
--

COMMENT ON COLUMN clean.catalog_instruments.transformation IS 'Transformación definida para obtener la serie procesada a partir de los datos originales.';


--
-- Name: COLUMN catalog_instruments.unit; Type: COMMENT; Schema: clean; Owner: -
--

COMMENT ON COLUMN clean.catalog_instruments.unit IS 'Unidad de medida en la que se expresan los valores de la serie financiera.';


--
-- Name: COLUMN catalog_instruments.rule_version; Type: COMMENT; Schema: clean; Owner: -
--

COMMENT ON COLUMN clean.catalog_instruments.rule_version IS 'Versión de las reglas de transformación y tratamiento de datos asociadas al instrumento, utilizada para garantizar la trazabilidad y reproducibilidad del procesamiento.';


--
-- Name: control_etl_audit; Type: TABLE; Schema: clean; Owner: -
--

CREATE TABLE clean.control_etl_audit (
    run_id character varying(36) NOT NULL,
    instrument_id integer NOT NULL,
    price_date date NOT NULL,
    action character varying(20) NOT NULL,
    reason character varying(80) NOT NULL,
    source_snapshot json NOT NULL,
    previous_snapshot json,
    result_snapshot json
);


--
-- Name: TABLE control_etl_audit; Type: COMMENT; Schema: clean; Owner: -
--

COMMENT ON TABLE clean.control_etl_audit IS 'Registro de auditoría de las operaciones ETL sobre observaciones financieras diarias. Permite identificar la ejecución, el instrumento, la fecha, la acción realizada, su justificación y los estados de los datos antes y después del procesamiento.';


--
-- Name: COLUMN control_etl_audit.run_id; Type: COMMENT; Schema: clean; Owner: -
--

COMMENT ON COLUMN clean.control_etl_audit.run_id IS 'Identificador de la ejecución ETL en la que se registra la operación de auditoría.';


--
-- Name: COLUMN control_etl_audit.instrument_id; Type: COMMENT; Schema: clean; Owner: -
--

COMMENT ON COLUMN clean.control_etl_audit.instrument_id IS 'Identificador del instrumento financiero al que corresponde la observación auditada.';


--
-- Name: COLUMN control_etl_audit.price_date; Type: COMMENT; Schema: clean; Owner: -
--

COMMENT ON COLUMN clean.control_etl_audit.price_date IS 'Fecha de negociación de la observación financiera objeto de auditoría.';


--
-- Name: COLUMN control_etl_audit.action; Type: COMMENT; Schema: clean; Owner: -
--

COMMENT ON COLUMN clean.control_etl_audit.action IS 'Acción registrada durante el proceso ETL, como aceptación, exclusión, actualización o tratamiento de una observación.';


--
-- Name: COLUMN control_etl_audit.reason; Type: COMMENT; Schema: clean; Owner: -
--

COMMENT ON COLUMN clean.control_etl_audit.reason IS 'Motivo o regla de validación que justifica la acción registrada durante el proceso ETL.';


--
-- Name: COLUMN control_etl_audit.source_snapshot; Type: COMMENT; Schema: clean; Owner: -
--

COMMENT ON COLUMN clean.control_etl_audit.source_snapshot IS 'Representación JSON de los datos originales de la observación utilizados como entrada de la operación ETL.';


--
-- Name: COLUMN control_etl_audit.previous_snapshot; Type: COMMENT; Schema: clean; Owner: -
--

COMMENT ON COLUMN clean.control_etl_audit.previous_snapshot IS 'Representación JSON del estado anterior de la observación procesada. Puede ser NULL cuando no existe un registro previo.';


--
-- Name: COLUMN control_etl_audit.result_snapshot; Type: COMMENT; Schema: clean; Owner: -
--

COMMENT ON COLUMN clean.control_etl_audit.result_snapshot IS 'Representación JSON del estado resultante de la operación ETL. Puede ser NULL cuando la operación no genera una observación procesada.';


--
-- Name: control_etl_runs; Type: TABLE; Schema: clean; Owner: -
--

CREATE TABLE clean.control_etl_runs (
    run_id character varying(36) NOT NULL,
    source character varying(30) NOT NULL,
    processed_at timestamp with time zone NOT NULL,
    rule_version character varying(20) NOT NULL,
    input_count integer NOT NULL,
    accepted_count integer NOT NULL,
    excluded_count integer NOT NULL,
    pending_count integer NOT NULL
);


--
-- Name: TABLE control_etl_runs; Type: COMMENT; Schema: clean; Owner: -
--

COMMENT ON TABLE clean.control_etl_runs IS 'Registro de las ejecuciones de los procesos ETL. Almacena la fuente de datos, fecha de procesamiento, versión de las reglas aplicadas y recuentos de observaciones según su resultado. Permite garantizar la trazabilidad, auditoría y reproducibilidad de las transformaciones.';


--
-- Name: COLUMN control_etl_runs.run_id; Type: COMMENT; Schema: clean; Owner: -
--

COMMENT ON COLUMN clean.control_etl_runs.run_id IS 'Identificador único de la ejecución ETL. Permite relacionar los datos procesados y los registros de auditoría con la ejecución que los generó.';


--
-- Name: COLUMN control_etl_runs.source; Type: COMMENT; Schema: clean; Owner: -
--

COMMENT ON COLUMN clean.control_etl_runs.source IS 'Fuente de procedencia de los datos tratados durante la ejecución ETL, como Yahoo Finance, FRED o WIKI.';


--
-- Name: COLUMN control_etl_runs.processed_at; Type: COMMENT; Schema: clean; Owner: -
--

COMMENT ON COLUMN clean.control_etl_runs.processed_at IS 'Fecha y hora, con zona horaria, registradas para la ejecución del proceso ETL.';


--
-- Name: COLUMN control_etl_runs.rule_version; Type: COMMENT; Schema: clean; Owner: -
--

COMMENT ON COLUMN clean.control_etl_runs.rule_version IS 'Versión del conjunto de reglas de validación, limpieza y transformación aplicado durante la ejecución ETL.';


--
-- Name: COLUMN control_etl_runs.input_count; Type: COMMENT; Schema: clean; Owner: -
--

COMMENT ON COLUMN clean.control_etl_runs.input_count IS 'Número total de observaciones de entrada consideradas durante la ejecución ETL.';


--
-- Name: COLUMN control_etl_runs.accepted_count; Type: COMMENT; Schema: clean; Owner: -
--

COMMENT ON COLUMN clean.control_etl_runs.accepted_count IS 'Número de observaciones aceptadas por el proceso ETL conforme a las reglas de tratamiento establecidas.';


--
-- Name: COLUMN control_etl_runs.excluded_count; Type: COMMENT; Schema: clean; Owner: -
--

COMMENT ON COLUMN clean.control_etl_runs.excluded_count IS 'Número de observaciones excluidas durante el proceso ETL por incumplimiento de los criterios de aceptación.';


--
-- Name: COLUMN control_etl_runs.pending_count; Type: COMMENT; Schema: clean; Owner: -
--

COMMENT ON COLUMN clean.control_etl_runs.pending_count IS 'Número de observaciones cuyo tratamiento queda pendiente de resolución o revisión al finalizar la ejecución ETL.';


--
-- Name: etl_daily_prices; Type: TABLE; Schema: clean; Owner: -
--

CREATE TABLE clean.etl_daily_prices (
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
    downloaded_at timestamp with time zone NOT NULL
);


--
-- Name: TABLE etl_daily_prices; Type: COMMENT; Schema: clean; Owner: -
--

COMMENT ON TABLE clean.etl_daily_prices IS 'Datos diarios de Yahoo Finance validados y depurados.
Réplica estructural de raw.daily_prices.
Los registros originales permanecen intactos en RAW.';


--
-- Name: COLUMN etl_daily_prices.instrument_id; Type: COMMENT; Schema: clean; Owner: -
--

COMMENT ON COLUMN clean.etl_daily_prices.instrument_id IS 'Referencia al catálogo raw.instruments.';


--
-- Name: COLUMN etl_daily_prices.price_date; Type: COMMENT; Schema: clean; Owner: -
--

COMMENT ON COLUMN clean.etl_daily_prices.price_date IS 'Fecha extraída del índice Yahoo con su zona original; no es un instante UTC.';


--
-- Name: COLUMN etl_daily_prices.open; Type: COMMENT; Schema: clean; Owner: -
--

COMMENT ON COLUMN clean.etl_daily_prices.open IS 'Open recibido de Yahoo, convertido a double precision; auto_adjust=False en la solicitud.';


--
-- Name: COLUMN etl_daily_prices.high; Type: COMMENT; Schema: clean; Owner: -
--

COMMENT ON COLUMN clean.etl_daily_prices.high IS 'High recibido de Yahoo, convertido a double precision.';


--
-- Name: COLUMN etl_daily_prices.low; Type: COMMENT; Schema: clean; Owner: -
--

COMMENT ON COLUMN clean.etl_daily_prices.low IS 'Low recibido de Yahoo, convertido a double precision.';


--
-- Name: COLUMN etl_daily_prices.close; Type: COMMENT; Schema: clean; Owner: -
--

COMMENT ON COLUMN clean.etl_daily_prices.close IS 'Close recibido de Yahoo; no se recalcula su política de ajuste.';


--
-- Name: COLUMN etl_daily_prices.adjusted_close; Type: COMMENT; Schema: clean; Owner: -
--

COMMENT ON COLUMN clean.etl_daily_prices.adjusted_close IS 'Adj Close entregado por Yahoo; sujeto a revisiones del proveedor que este repositorio no sobrescribe.';


--
-- Name: COLUMN etl_daily_prices.volume; Type: COMMENT; Schema: clean; Owner: -
--

COMMENT ON COLUMN clean.etl_daily_prices.volume IS 'Volume convertido a entero exacto; ausentes a NULL, ceros conservados.';


--
-- Name: COLUMN etl_daily_prices.dividends; Type: COMMENT; Schema: clean; Owner: -
--

COMMENT ON COLUMN clean.etl_daily_prices.dividends IS 'Dividends recibido de Yahoo para esa fecha, sin transformación económica.';


--
-- Name: COLUMN etl_daily_prices.stock_splits; Type: COMMENT; Schema: clean; Owner: -
--

COMMENT ON COLUMN clean.etl_daily_prices.stock_splits IS 'Stock Splits recibido de Yahoo; se conserva su convención, no confundir con split_ratio WIKI.';


--
-- Name: COLUMN etl_daily_prices.capital_gains; Type: COMMENT; Schema: clean; Owner: -
--

COMMENT ON COLUMN clean.etl_daily_prices.capital_gains IS 'Capital Gains recibido de Yahoo cuando existe; NULL si no se recibió.';


--
-- Name: COLUMN etl_daily_prices.downloaded_at; Type: COMMENT; Schema: clean; Owner: -
--

COMMENT ON COLUMN clean.etl_daily_prices.downloaded_at IS 'Instante UTC tomado por el servicio después de recibir el histórico; persiste con zona.';


--
-- Name: etl_fred_observations; Type: TABLE; Schema: clean; Owner: -
--

CREATE TABLE clean.etl_fred_observations (
    download_id bigint NOT NULL,
    ordinal integer NOT NULL,
    observation_date date NOT NULL,
    value_original text NOT NULL,
    realtime_start date NOT NULL,
    realtime_end date NOT NULL,
    original jsonb NOT NULL
);


--
-- Name: TABLE etl_fred_observations; Type: COMMENT; Schema: clean; Owner: -
--

COMMENT ON TABLE clean.etl_fred_observations IS 'Observaciones de FRED validadas y depuradas.
Réplica estructural de raw.fred_observations.
Los registros originales permanecen intactos en RAW.';


--
-- Name: COLUMN etl_fred_observations.download_id; Type: COMMENT; Schema: clean; Owner: -
--

COMMENT ON COLUMN clean.etl_fred_observations.download_id IS 'Referencia a la instantánea raw.fred_downloads.';


--
-- Name: COLUMN etl_fred_observations.ordinal; Type: COMMENT; Schema: clean; Owner: -
--

COMMENT ON COLUMN clean.etl_fred_observations.ordinal IS 'Posición global desde cero dentro del archivo importado.';


--
-- Name: COLUMN etl_fred_observations.observation_date; Type: COMMENT; Schema: clean; Owner: -
--

COMMENT ON COLUMN clean.etl_fred_observations.observation_date IS 'Fecha de observación FRED; no equivale necesariamente a su fecha de publicación.';


--
-- Name: COLUMN etl_fred_observations.value_original; Type: COMMENT; Schema: clean; Owner: -
--

COMMENT ON COLUMN clean.etl_fred_observations.value_original IS 'Valor como texto sin transformación; el marcador de ausencia punto se conserva como texto, no como cero ni NULL.';


--
-- Name: COLUMN etl_fred_observations.realtime_start; Type: COMMENT; Schema: clean; Owner: -
--

COMMENT ON COLUMN clean.etl_fred_observations.realtime_start IS 'Inicio del intervalo de vigencia informado por FRED para la consulta.';


--
-- Name: COLUMN etl_fred_observations.realtime_end; Type: COMMENT; Schema: clean; Owner: -
--

COMMENT ON COLUMN clean.etl_fred_observations.realtime_end IS 'Fin del intervalo de vigencia informado por FRED; no sustituye una hora de disponibilidad.';


--
-- Name: COLUMN etl_fred_observations.original; Type: COMMENT; Schema: clean; Owner: -
--

COMMENT ON COLUMN clean.etl_fred_observations.original IS 'Objeto original completo de la observación en JSONB.';


--
-- Name: etl_wiki_prices; Type: TABLE; Schema: clean; Owner: -
--

CREATE TABLE clean.etl_wiki_prices (
    download_id text NOT NULL,
    page_number integer NOT NULL,
    ordinal integer NOT NULL,
    ticker text NOT NULL,
    price_date date NOT NULL,
    original jsonb NOT NULL
);


--
-- Name: TABLE etl_wiki_prices; Type: COMMENT; Schema: clean; Owner: -
--

COMMENT ON TABLE clean.etl_wiki_prices IS 'Datos de Wikipedia validados y depurados.
Réplica estructural de raw.wiki_prices.
Los registros originales permanecen intactos en RAW.';


--
-- Name: COLUMN etl_wiki_prices.download_id; Type: COMMENT; Schema: clean; Owner: -
--

COMMENT ON COLUMN clean.etl_wiki_prices.download_id IS 'Parte de la referencia compuesta a raw.wiki_pages.';


--
-- Name: COLUMN etl_wiki_prices.page_number; Type: COMMENT; Schema: clean; Owner: -
--

COMMENT ON COLUMN clean.etl_wiki_prices.page_number IS 'Página desde cero, parte de la referencia compuesta a raw.wiki_pages.';


--
-- Name: COLUMN etl_wiki_prices.ordinal; Type: COMMENT; Schema: clean; Owner: -
--

COMMENT ON COLUMN clean.etl_wiki_prices.ordinal IS 'Posición de fila desde cero dentro de la página.';


--
-- Name: COLUMN etl_wiki_prices.ticker; Type: COMMENT; Schema: clean; Owner: -
--

COMMENT ON COLUMN clean.etl_wiki_prices.ticker IS 'Símbolo original WIKI; no se normaliza ni se enlaza al catálogo Yahoo.';


--
-- Name: COLUMN etl_wiki_prices.price_date; Type: COMMENT; Schema: clean; Owner: -
--

COMMENT ON COLUMN clean.etl_wiki_prices.price_date IS 'Fecha ISO original WIKI convertida a date; no se aplica calendario de mercado.';


--
-- Name: COLUMN etl_wiki_prices.original; Type: COMMENT; Schema: clean; Owner: -
--

COMMENT ON COLUMN clean.etl_wiki_prices.original IS 'Todos los campos originales de la fila en JSONB: OHLCV, dividendos, splits y ajustes cuando están presentes; los nulos JSON se conservan.';


--
-- Name: map_fred_series; Type: TABLE; Schema: clean; Owner: -
--

CREATE TABLE clean.map_fred_series (
    series_id character varying(100) NOT NULL,
    instrument_id integer NOT NULL
);


--
-- Name: TABLE map_fred_series; Type: COMMENT; Schema: clean; Owner: -
--

COMMENT ON TABLE clean.map_fred_series IS 'Tabla de correspondencia entre los identificadores originales de las series económicas y financieras de FRED y los identificadores internos de instrumentos del esquema processed. Permite integrar las observaciones FRED en el modelo de datos procesados y mantener la trazabilidad de su procedencia.';


--
-- Name: COLUMN map_fred_series.series_id; Type: COMMENT; Schema: clean; Owner: -
--

COMMENT ON COLUMN clean.map_fred_series.series_id IS 'Identificador original de la serie económica o financiera en Federal Reserve Economic Data (FRED). Permite identificar la serie de origen y establecer su correspondencia con el instrumento procesado.';


--
-- Name: COLUMN map_fred_series.instrument_id; Type: COMMENT; Schema: clean; Owner: -
--

COMMENT ON COLUMN clean.map_fred_series.instrument_id IS 'Identificador numérico interno asignado a la serie FRED en el esquema processed. Permite relacionar las observaciones procesadas con su instrumento correspondiente.';


--
-- Name: fred_series_map_instrument_id_seq; Type: SEQUENCE; Schema: clean; Owner: -
--

ALTER TABLE clean.map_fred_series ALTER COLUMN instrument_id ADD GENERATED BY DEFAULT AS IDENTITY (
    SEQUENCE NAME clean.fred_series_map_instrument_id_seq
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1
);


--
-- Name: map_wiki_series; Type: TABLE; Schema: clean; Owner: -
--

CREATE TABLE clean.map_wiki_series (
    ticker character varying(100) NOT NULL,
    instrument_id integer NOT NULL
);


--
-- Name: TABLE map_wiki_series; Type: COMMENT; Schema: clean; Owner: -
--

COMMENT ON TABLE clean.map_wiki_series IS 'Tabla de correspondencias entre los símbolos de instrumentos financieros procedentes de WIKI y los identificadores internos del catálogo de instrumentos procesados. Facilita la integración y trazabilidad de las observaciones durante el proceso ETL.';


--
-- Name: COLUMN map_wiki_series.ticker; Type: COMMENT; Schema: clean; Owner: -
--

COMMENT ON COLUMN clean.map_wiki_series.ticker IS 'Símbolo identificador del instrumento financiero en la fuente WIKI. Constituye la clave primaria de la tabla.';


--
-- Name: COLUMN map_wiki_series.instrument_id; Type: COMMENT; Schema: clean; Owner: -
--

COMMENT ON COLUMN clean.map_wiki_series.instrument_id IS 'Identificador numérico interno del instrumento financiero en el catálogo procesado. Su restricción de unicidad garantiza que no se asigne a varios símbolos WIKI.';


--
-- Name: wiki_series_map_instrument_id_seq; Type: SEQUENCE; Schema: clean; Owner: -
--

ALTER TABLE clean.map_wiki_series ALTER COLUMN instrument_id ADD GENERATED BY DEFAULT AS IDENTITY (
    SEQUENCE NAME clean.wiki_series_map_instrument_id_seq
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1
);


--
-- Name: market_calendar; Type: TABLE; Schema: control; Owner: -
--

CREATE TABLE control.market_calendar (
    calendar_date date NOT NULL,
    status character varying(10) DEFAULT 'UNKNOWN'::character varying NOT NULL,
    session_type character varying(20),
    holiday_name text,
    closure_type character varying(20),
    source text,
    verified boolean DEFAULT false NOT NULL,
    notes text,
    CONSTRAINT chk_calendar_consistency CHECK (((((status)::text = 'OPEN'::text) AND (closure_type IS NULL)) OR (((status)::text = 'CLOSED'::text) AND (session_type IS NULL)) OR (((status)::text = 'UNKNOWN'::text) AND (session_type IS NULL) AND (closure_type IS NULL)))),
    CONSTRAINT chk_closure_type CHECK (((closure_type IS NULL) OR ((closure_type)::text = ANY ((ARRAY['WEEKEND'::character varying, 'HOLIDAY'::character varying, 'EXTRAORDINARY'::character varying])::text[])))),
    CONSTRAINT chk_market_status CHECK (((status)::text = ANY ((ARRAY['OPEN'::character varying, 'CLOSED'::character varying, 'UNKNOWN'::character varying])::text[]))),
    CONSTRAINT chk_session_type CHECK (((session_type IS NULL) OR ((session_type)::text = ANY ((ARRAY['FULL'::character varying, 'PARTIAL'::character varying])::text[]))))
);


--
-- Name: TABLE market_calendar; Type: COMMENT; Schema: control; Owner: -
--

COMMENT ON TABLE control.market_calendar IS 'Calendario histórico de sesiones de negociación de NYSE
para el periodo 1927-2026.
Referencia temporal para validar las observaciones de Yahoo Finance y FRED.';


--
-- Name: COLUMN market_calendar.calendar_date; Type: COMMENT; Schema: control; Owner: -
--

COMMENT ON COLUMN control.market_calendar.calendar_date IS 'Fecha natural del calendario estadounidense.';


--
-- Name: COLUMN market_calendar.status; Type: COMMENT; Schema: control; Owner: -
--

COMMENT ON COLUMN control.market_calendar.status IS 'OPEN: sesión confirmada; CLOSED: cierre confirmado;
UNKNOWN: estado pendiente de verificación.';


--
-- Name: COLUMN market_calendar.session_type; Type: COMMENT; Schema: control; Owner: -
--

COMMENT ON COLUMN control.market_calendar.session_type IS 'FULL: sesión completa; PARTIAL: sesión reducida.';


--
-- Name: COLUMN market_calendar.holiday_name; Type: COMMENT; Schema: control; Owner: -
--

COMMENT ON COLUMN control.market_calendar.holiday_name IS 'Denominación del festivo o acontecimiento que motivó el cierre.';


--
-- Name: COLUMN market_calendar.closure_type; Type: COMMENT; Schema: control; Owner: -
--

COMMENT ON COLUMN control.market_calendar.closure_type IS 'Clasificación del cierre: WEEKEND, HOLIDAY o EXTRAORDINARY.';


--
-- Name: COLUMN market_calendar.source; Type: COMMENT; Schema: control; Owner: -
--

COMMENT ON COLUMN control.market_calendar.source IS 'Fuente documental utilizada para verificar el estado de la fecha.';


--
-- Name: COLUMN market_calendar.verified; Type: COMMENT; Schema: control; Owner: -
--

COMMENT ON COLUMN control.market_calendar.verified IS 'Indica si la clasificación ha sido contrastada documentalmente.';


--
-- Name: COLUMN market_calendar.notes; Type: COMMENT; Schema: control; Owner: -
--

COMMENT ON COLUMN control.market_calendar.notes IS 'Observaciones históricas o metodológicas adicionales.';


--
-- Name: calendar_features; Type: TABLE; Schema: model; Owner: -
--

CREATE TABLE model.calendar_features (
    instrument_id integer NOT NULL,
    date date NOT NULL,
    weekday smallint NOT NULL,
    month smallint NOT NULL,
    CONSTRAINT calendar_features_month_check CHECK (((month >= 1) AND (month <= 12))),
    CONSTRAINT calendar_features_weekday_check CHECK (((weekday >= 1) AND (weekday <= 5)))
);


--
-- Name: catalog_feature_families; Type: TABLE; Schema: model; Owner: -
--

CREATE TABLE model.catalog_feature_families (
    family_id smallint NOT NULL,
    family_code character varying(50) NOT NULL,
    family_name character varying(100) NOT NULL,
    description text NOT NULL
);


--
-- Name: TABLE catalog_feature_families; Type: COMMENT; Schema: model; Owner: -
--

COMMENT ON TABLE model.catalog_feature_families IS 'Catálogo maestro de familias de características predictivas del TFM.';


--
-- Name: COLUMN catalog_feature_families.family_id; Type: COMMENT; Schema: model; Owner: -
--

COMMENT ON COLUMN model.catalog_feature_families.family_id IS 'Identificador único de la familia de características.';


--
-- Name: COLUMN catalog_feature_families.family_code; Type: COMMENT; Schema: model; Owner: -
--

COMMENT ON COLUMN model.catalog_feature_families.family_code IS 'Código único de la familia.';


--
-- Name: COLUMN catalog_feature_families.family_name; Type: COMMENT; Schema: model; Owner: -
--

COMMENT ON COLUMN model.catalog_feature_families.family_name IS 'Denominación de la familia de características.';


--
-- Name: COLUMN catalog_feature_families.description; Type: COMMENT; Schema: model; Owner: -
--

COMMENT ON COLUMN model.catalog_feature_families.description IS 'Descripción conceptual y financiera de la familia.';


--
-- Name: catalog_feature_instruments; Type: TABLE; Schema: model; Owner: -
--

CREATE TABLE model.catalog_feature_instruments (
    feature_id integer NOT NULL,
    instrument_id bigint NOT NULL
);


--
-- Name: catalog_features; Type: TABLE; Schema: model; Owner: -
--

CREATE TABLE model.catalog_features (
    feature_id integer NOT NULL,
    family_id smallint NOT NULL,
    code character varying(100) NOT NULL,
    description text NOT NULL,
    formula text NOT NULL,
    parameters jsonb DEFAULT '{}'::jsonb NOT NULL,
    price_field text,
    source_table text NOT NULL,
    destination_table text NOT NULL,
    destination_column character varying(100) NOT NULL,
    CONSTRAINT catalog_features_parameters_object_ck CHECK ((jsonb_typeof(parameters) = 'object'::text))
);


--
-- Name: TABLE catalog_features; Type: COMMENT; Schema: model; Owner: -
--

COMMENT ON TABLE model.catalog_features IS 'Catálogo unificado de características predictivas parametrizadas. Cada registro identifica una característica concreta, sus parámetros, fórmula matemática y ubicación de los resultados.';


--
-- Name: COLUMN catalog_features.feature_id; Type: COMMENT; Schema: model; Owner: -
--

COMMENT ON COLUMN model.catalog_features.feature_id IS 'Identificador único de la característica parametrizada.';


--
-- Name: COLUMN catalog_features.family_id; Type: COMMENT; Schema: model; Owner: -
--

COMMENT ON COLUMN model.catalog_features.family_id IS 'Identificador de la familia a la que pertenece la característica.';


--
-- Name: COLUMN catalog_features.code; Type: COMMENT; Schema: model; Owner: -
--

COMMENT ON COLUMN model.catalog_features.code IS 'Código único de la característica predictiva.';


--
-- Name: COLUMN catalog_features.description; Type: COMMENT; Schema: model; Owner: -
--

COMMENT ON COLUMN model.catalog_features.description IS 'Descripción de la característica y su interpretación.';


--
-- Name: COLUMN catalog_features.formula; Type: COMMENT; Schema: model; Owner: -
--

COMMENT ON COLUMN model.catalog_features.formula IS 'Expresión matemática utilizada para calcular la característica.';


--
-- Name: COLUMN catalog_features.parameters; Type: COMMENT; Schema: model; Owner: -
--

COMMENT ON COLUMN model.catalog_features.parameters IS 'Parámetros de cálculo expresados como objeto JSONB. Ejemplo: {"K":5,"N":20}.';


--
-- Name: COLUMN catalog_features.price_field; Type: COMMENT; Schema: model; Owner: -
--

COMMENT ON COLUMN model.catalog_features.price_field IS 'Campo de precio utilizado, cuando corresponda. Para los instrumentos actuales: adjusted_close en ETF y close en ^SP500TR (instrument_id=26).';


--
-- Name: COLUMN catalog_features.source_table; Type: COMMENT; Schema: model; Owner: -
--

COMMENT ON COLUMN model.catalog_features.source_table IS 'Tabla de origen utilizada para calcular la característica.';


--
-- Name: COLUMN catalog_features.destination_table; Type: COMMENT; Schema: model; Owner: -
--

COMMENT ON COLUMN model.catalog_features.destination_table IS 'Tabla donde se almacenan los resultados de la característica.';


--
-- Name: COLUMN catalog_features.destination_column; Type: COMMENT; Schema: model; Owner: -
--

COMMENT ON COLUMN model.catalog_features.destination_column IS 'Columna que contiene los valores calculados de la característica.';


--
-- Name: catalog_features_feature_id_seq; Type: SEQUENCE; Schema: model; Owner: -
--

ALTER TABLE model.catalog_features ALTER COLUMN feature_id ADD GENERATED BY DEFAULT AS IDENTITY (
    SEQUENCE NAME model.catalog_features_feature_id_seq
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1
);


--
-- Name: catalog_instruments; Type: TABLE; Schema: model; Owner: -
--

CREATE TABLE model.catalog_instruments (
    instrument_id bigint NOT NULL,
    ticker text NOT NULL,
    name text,
    source text NOT NULL,
    source_identifier text NOT NULL
);


--
-- Name: fred_dgs10_change; Type: TABLE; Schema: model; Owner: -
--

CREATE TABLE model.fred_dgs10_change (
    instrument_id integer NOT NULL,
    date date NOT NULL,
    dgs10_change double precision NOT NULL,
    CONSTRAINT chk_fred_dgs10_change_instrument CHECK ((instrument_id = 501))
);


--
-- Name: fred_t10y2y; Type: TABLE; Schema: model; Owner: -
--

CREATE TABLE model.fred_t10y2y (
    instrument_id integer NOT NULL,
    date date NOT NULL,
    t10y2y double precision NOT NULL
);


--
-- Name: fred_t10y2y_change; Type: TABLE; Schema: model; Owner: -
--

CREATE TABLE model.fred_t10y2y_change (
    instrument_id bigint NOT NULL,
    date date NOT NULL,
    t10y2y_change double precision NOT NULL
);


--
-- Name: fred_vix_change; Type: TABLE; Schema: model; Owner: -
--

CREATE TABLE model.fred_vix_change (
    instrument_id integer NOT NULL,
    date date NOT NULL,
    vix_change_1 double precision NOT NULL,
    vix_change_5 double precision NOT NULL,
    vix_change_20 double precision NOT NULL
);


--
-- Name: fred_vix_vxv_ratio; Type: TABLE; Schema: model; Owner: -
--

CREATE TABLE model.fred_vix_vxv_ratio (
    instrument_id integer NOT NULL,
    date date NOT NULL,
    vix_vxv_ratio double precision NOT NULL
);


--
-- Name: fred_vix_zscore; Type: TABLE; Schema: model; Owner: -
--

CREATE TABLE model.fred_vix_zscore (
    instrument_id integer NOT NULL,
    date date NOT NULL,
    vix_zscore_5 double precision NOT NULL,
    vix_zscore_20 double precision NOT NULL,
    vix_zscore_60 double precision NOT NULL,
    vix_zscore_125 double precision NOT NULL,
    vix_zscore_250 double precision NOT NULL
);


--
-- Name: fredyahoo_variance_risk_premium_aprox; Type: TABLE; Schema: model; Owner: -
--

CREATE TABLE model.fredyahoo_variance_risk_premium_aprox (
    instrument_id integer NOT NULL,
    date date NOT NULL,
    vrp_5 double precision,
    vrp_20 double precision,
    vrp_60 double precision
);


--
-- Name: wiki_breadth_ad_line; Type: TABLE; Schema: model; Owner: -
--

CREATE TABLE model.wiki_breadth_ad_line (
    instrument_id bigint NOT NULL,
    date date NOT NULL,
    ad_line double precision NOT NULL
);


--
-- Name: wiki_breadth_advance_decline; Type: TABLE; Schema: model; Owner: -
--

CREATE TABLE model.wiki_breadth_advance_decline (
    instrument_id bigint NOT NULL,
    date date NOT NULL,
    breadth_balance_5 double precision,
    breadth_balance_20 double precision,
    breadth_balance_50 double precision,
    breadth_balance_60 double precision,
    breadth_balance_125 double precision,
    breadth_balance_200 double precision,
    breadth_balance_250 double precision,
    breadth_balance_1 double precision
);


--
-- Name: wiki_breadth_daily; Type: TABLE; Schema: model; Owner: -
--

CREATE TABLE model.wiki_breadth_daily (
    date date NOT NULL,
    ticker_count integer NOT NULL,
    ticker_up_count integer NOT NULL,
    traded_value_total_usd numeric NOT NULL,
    traded_value_up_usd numeric NOT NULL,
    ticker_down_count integer NOT NULL,
    traded_value_down_usd numeric,
    trin double precision,
    trin_is_imputed boolean,
    new_high_252 integer DEFAULT 0 NOT NULL,
    new_low_252 integer DEFAULT 0 NOT NULL,
    eligible_252 integer DEFAULT 0 NOT NULL,
    nhnl_252 numeric,
    CONSTRAINT ck_wiki_breadth_daily_counts CHECK (((ticker_count > 0) AND (ticker_up_count >= 0) AND (ticker_up_count <= ticker_count))),
    CONSTRAINT ck_wiki_breadth_daily_values CHECK (((traded_value_total_usd > (0)::numeric) AND (traded_value_up_usd >= (0)::numeric) AND (traded_value_up_usd <= traded_value_total_usd)))
);


--
-- Name: TABLE wiki_breadth_daily; Type: COMMENT; Schema: model; Owner: -
--

COMMENT ON TABLE model.wiki_breadth_daily IS 'Agregación transversal diaria de amplitud WIKI. Incluye únicamente tickers con cotización válida en la sesión NYSE actual y en la inmediatamente anterior. Un ticker es alcista cuando adj_close actual > adj_close anterior.';


--
-- Name: COLUMN wiki_breadth_daily.ticker_count; Type: COMMENT; Schema: model; Owner: -
--

COMMENT ON COLUMN model.wiki_breadth_daily.ticker_count IS 'Número de tickers participantes en el cálculo transversal diario.';


--
-- Name: COLUMN wiki_breadth_daily.ticker_up_count; Type: COMMENT; Schema: model; Owner: -
--

COMMENT ON COLUMN model.wiki_breadth_daily.ticker_up_count IS 'Número de tickers cuyo cierre ajustado supera el de la sesión NYSE anterior.';


--
-- Name: COLUMN wiki_breadth_daily.traded_value_total_usd; Type: COMMENT; Schema: model; Owner: -
--

COMMENT ON COLUMN model.wiki_breadth_daily.traded_value_total_usd IS 'Importe monetario negociado total estimado: suma de close * volume.';


--
-- Name: COLUMN wiki_breadth_daily.traded_value_up_usd; Type: COMMENT; Schema: model; Owner: -
--

COMMENT ON COLUMN model.wiki_breadth_daily.traded_value_up_usd IS 'Importe monetario negociado estimado correspondiente a tickers alcistas.';


--
-- Name: wiki_breadth_equal_weight; Type: TABLE; Schema: model; Owner: -
--

CREATE TABLE model.wiki_breadth_equal_weight (
    instrument_id bigint NOT NULL,
    date date NOT NULL,
    breadth_count_5 double precision,
    breadth_count_20 double precision,
    breadth_count_50 double precision,
    breadth_count_60 double precision,
    breadth_count_125 double precision,
    breadth_count_200 double precision,
    breadth_count_250 double precision,
    breadth_count_1 double precision
);


--
-- Name: wiki_breadth_mcclellan; Type: TABLE; Schema: model; Owner: -
--

CREATE TABLE model.wiki_breadth_mcclellan (
    instrument_id bigint NOT NULL,
    date date NOT NULL,
    mcclellan_oscillator double precision
);


--
-- Name: wiki_breadth_nhnl; Type: TABLE; Schema: model; Owner: -
--

CREATE TABLE model.wiki_breadth_nhnl (
    instrument_id bigint NOT NULL,
    date date NOT NULL,
    nhnl_252 double precision
);


--
-- Name: wiki_breadth_traded_value; Type: TABLE; Schema: model; Owner: -
--

CREATE TABLE model.wiki_breadth_traded_value (
    instrument_id bigint NOT NULL,
    date date NOT NULL,
    breadth_value_5 double precision,
    breadth_value_20 double precision,
    breadth_value_50 double precision,
    breadth_value_60 double precision,
    breadth_value_125 double precision,
    breadth_value_200 double precision,
    breadth_value_250 double precision,
    breadth_value_1 double precision
);


--
-- Name: wiki_breadth_trin_wma; Type: TABLE; Schema: model; Owner: -
--

CREATE TABLE model.wiki_breadth_trin_wma (
    instrument_id bigint NOT NULL,
    date date NOT NULL,
    trin_wma_5 double precision,
    trin_wma_20 double precision,
    trin_wma_50 double precision,
    trin_wma_60 double precision,
    trin_wma_125 double precision,
    trin_wma_200 double precision,
    trin_wma_250 double precision,
    trin_wma_1 double precision
);


--
-- Name: wiki_daily_returns; Type: TABLE; Schema: model; Owner: -
--

CREATE TABLE model.wiki_daily_returns (
    ticker text NOT NULL,
    date date NOT NULL,
    adjusted_close numeric NOT NULL,
    previous_adjusted_close numeric,
    daily_return double precision,
    CONSTRAINT chk_wiki_daily_returns_adjusted_close CHECK ((adjusted_close > (0)::numeric)),
    CONSTRAINT chk_wiki_daily_returns_previous_close CHECK ((previous_adjusted_close > (0)::numeric))
);


--
-- Name: wiki_return_dispersion; Type: TABLE; Schema: model; Owner: -
--

CREATE TABLE model.wiki_return_dispersion (
    instrument_id integer NOT NULL,
    date date NOT NULL,
    ticker_count integer NOT NULL,
    dispersion double precision,
    CONSTRAINT chk_wiki_return_dispersion_count CHECK ((ticker_count >= 0)),
    CONSTRAINT chk_wiki_return_dispersion_null CHECK ((((ticker_count < 2) AND (dispersion IS NULL)) OR ((ticker_count >= 2) AND (dispersion IS NOT NULL)))),
    CONSTRAINT chk_wiki_return_dispersion_value CHECK (((dispersion IS NULL) OR (dispersion >= (0)::double precision)))
);


--
-- Name: yahoo_bull_bear_volume; Type: TABLE; Schema: model; Owner: -
--

CREATE TABLE model.yahoo_bull_bear_volume (
    instrument_id integer NOT NULL,
    date date NOT NULL,
    bv_5 double precision,
    bv_20 double precision,
    bv_50 double precision,
    bv_60 double precision,
    bv_125 double precision,
    bv_200 double precision,
    bv_250 double precision,
    CONSTRAINT chk_yahoo_bull_bear_volume_range CHECK (((((bv_5 >= ('-1'::integer)::double precision) AND (bv_5 <= (1)::double precision)) OR (bv_5 IS NULL)) AND (((bv_20 >= ('-1'::integer)::double precision) AND (bv_20 <= (1)::double precision)) OR (bv_20 IS NULL)) AND (((bv_50 >= ('-1'::integer)::double precision) AND (bv_50 <= (1)::double precision)) OR (bv_50 IS NULL)) AND (((bv_60 >= ('-1'::integer)::double precision) AND (bv_60 <= (1)::double precision)) OR (bv_60 IS NULL)) AND (((bv_125 >= ('-1'::integer)::double precision) AND (bv_125 <= (1)::double precision)) OR (bv_125 IS NULL)) AND (((bv_200 >= ('-1'::integer)::double precision) AND (bv_200 <= (1)::double precision)) OR (bv_200 IS NULL)) AND (((bv_250 >= ('-1'::integer)::double precision) AND (bv_250 <= (1)::double precision)) OR (bv_250 IS NULL))))
);


--
-- Name: yahoo_consumer_discretionary_staples; Type: TABLE; Schema: model; Owner: -
--

CREATE TABLE model.yahoo_consumer_discretionary_staples (
    instrument_id integer NOT NULL,
    date date NOT NULL,
    consumer_discretionary_staples_1 double precision,
    consumer_discretionary_staples_5 double precision,
    consumer_discretionary_staples_20 double precision,
    consumer_discretionary_staples_60 double precision,
    consumer_discretionary_staples_125 double precision,
    consumer_discretionary_staples_250 double precision
);


--
-- Name: yahoo_defensive_cyclical; Type: TABLE; Schema: model; Owner: -
--

CREATE TABLE model.yahoo_defensive_cyclical (
    instrument_id integer NOT NULL,
    date date NOT NULL,
    defensive_cyclical_1 double precision,
    defensive_cyclical_5 double precision,
    defensive_cyclical_20 double precision,
    defensive_cyclical_60 double precision,
    defensive_cyclical_125 double precision,
    defensive_cyclical_250 double precision
);


--
-- Name: yahoo_downside_variation_ratio; Type: TABLE; Schema: model; Owner: -
--

CREATE TABLE model.yahoo_downside_variation_ratio (
    instrument_id integer NOT NULL,
    date date NOT NULL,
    downside_ratio_5 double precision,
    downside_ratio_10 double precision,
    downside_ratio_20 double precision,
    CONSTRAINT chk_downside_ratio_10 CHECK (((downside_ratio_10 >= (0)::double precision) AND (downside_ratio_10 <= (1)::double precision))),
    CONSTRAINT chk_downside_ratio_20 CHECK (((downside_ratio_20 >= (0)::double precision) AND (downside_ratio_20 <= (1)::double precision))),
    CONSTRAINT chk_downside_ratio_5 CHECK (((downside_ratio_5 >= (0)::double precision) AND (downside_ratio_5 <= (1)::double precision)))
);


--
-- Name: yahoo_etf_breadth_sma; Type: TABLE; Schema: model; Owner: -
--

CREATE TABLE model.yahoo_etf_breadth_sma (
    instrument_id integer NOT NULL,
    date date NOT NULL,
    breadth_sma_5 double precision,
    breadth_sma_10 double precision,
    breadth_sma_20 double precision,
    breadth_sma_50 double precision,
    breadth_sma_60 double precision,
    breadth_sma_100 double precision,
    breadth_sma_200 double precision,
    breadth_sma_250 double precision,
    CONSTRAINT chk_yahoo_etf_breadth_sma_instrument_new CHECK ((instrument_id = 15)),
    CONSTRAINT chk_yahoo_etf_breadth_sma_values_new CHECK ((((breadth_sma_5 IS NULL) OR ((breadth_sma_5 >= (0)::double precision) AND (breadth_sma_5 <= (100)::double precision))) AND ((breadth_sma_10 IS NULL) OR ((breadth_sma_10 >= (0)::double precision) AND (breadth_sma_10 <= (100)::double precision))) AND ((breadth_sma_20 IS NULL) OR ((breadth_sma_20 >= (0)::double precision) AND (breadth_sma_20 <= (100)::double precision))) AND ((breadth_sma_50 IS NULL) OR ((breadth_sma_50 >= (0)::double precision) AND (breadth_sma_50 <= (100)::double precision))) AND ((breadth_sma_60 IS NULL) OR ((breadth_sma_60 >= (0)::double precision) AND (breadth_sma_60 <= (100)::double precision))) AND ((breadth_sma_100 IS NULL) OR ((breadth_sma_100 >= (0)::double precision) AND (breadth_sma_100 <= (100)::double precision))) AND ((breadth_sma_200 IS NULL) OR ((breadth_sma_200 >= (0)::double precision) AND (breadth_sma_200 <= (100)::double precision))) AND ((breadth_sma_250 IS NULL) OR ((breadth_sma_250 >= (0)::double precision) AND (breadth_sma_250 <= (100)::double precision)))))
);


--
-- Name: yahoo_hyg_ief_ratio; Type: TABLE; Schema: model; Owner: -
--

CREATE TABLE model.yahoo_hyg_ief_ratio (
    instrument_id integer NOT NULL,
    date date NOT NULL,
    hyg_ief_ratio double precision NOT NULL,
    CONSTRAINT chk_yahoo_hyg_ief_ratio_instrument CHECK ((instrument_id = 19)),
    CONSTRAINT chk_yahoo_hyg_ief_ratio_positive CHECK ((hyg_ief_ratio > (0)::double precision))
);


--
-- Name: yahoo_iwm_spy_ratio; Type: TABLE; Schema: model; Owner: -
--

CREATE TABLE model.yahoo_iwm_spy_ratio (
    instrument_id integer NOT NULL,
    date date NOT NULL,
    iwm_spy_ratio double precision,
    CONSTRAINT yahoo_iwm_spy_ratio_instrument_ck CHECK ((instrument_id = 18))
);


--
-- Name: yahoo_log_returns; Type: TABLE; Schema: model; Owner: -
--

CREATE TABLE model.yahoo_log_returns (
    instrument_id integer NOT NULL,
    date date NOT NULL,
    log_return_1 double precision,
    log_return_5 double precision,
    log_return_20 double precision,
    log_return_60 double precision,
    log_return_125 double precision,
    log_return_250 double precision
);


--
-- Name: TABLE yahoo_log_returns; Type: COMMENT; Schema: model; Owner: -
--

COMMENT ON TABLE model.yahoo_log_returns IS 'Retornos logarítmicos históricos de los 19 instrumentos financieros seleccionados, calculados a partir de model.returns para seis horizontes temporales.';


--
-- Name: COLUMN yahoo_log_returns.instrument_id; Type: COMMENT; Schema: model; Owner: -
--

COMMENT ON COLUMN model.yahoo_log_returns.instrument_id IS 'Identificador del instrumento financiero de origen.';


--
-- Name: COLUMN yahoo_log_returns.date; Type: COMMENT; Schema: model; Owner: -
--

COMMENT ON COLUMN model.yahoo_log_returns.date IS 'Fecha de la sesión bursátil de referencia.';


--
-- Name: COLUMN yahoo_log_returns.log_return_1; Type: COMMENT; Schema: model; Owner: -
--

COMMENT ON COLUMN model.yahoo_log_returns.log_return_1 IS 'Retorno logarítmico de 1 sesión: ln(1 + return_1).';


--
-- Name: COLUMN yahoo_log_returns.log_return_5; Type: COMMENT; Schema: model; Owner: -
--

COMMENT ON COLUMN model.yahoo_log_returns.log_return_5 IS 'Retorno logarítmico de 5 sesiones: ln(1 + return_5).';


--
-- Name: COLUMN yahoo_log_returns.log_return_20; Type: COMMENT; Schema: model; Owner: -
--

COMMENT ON COLUMN model.yahoo_log_returns.log_return_20 IS 'Retorno logarítmico de 20 sesiones: ln(1 + return_20).';


--
-- Name: COLUMN yahoo_log_returns.log_return_60; Type: COMMENT; Schema: model; Owner: -
--

COMMENT ON COLUMN model.yahoo_log_returns.log_return_60 IS 'Retorno logarítmico de 60 sesiones: ln(1 + return_60).';


--
-- Name: COLUMN yahoo_log_returns.log_return_125; Type: COMMENT; Schema: model; Owner: -
--

COMMENT ON COLUMN model.yahoo_log_returns.log_return_125 IS 'Retorno logarítmico de 125 sesiones: ln(1 + return_125).';


--
-- Name: COLUMN yahoo_log_returns.log_return_250; Type: COMMENT; Schema: model; Owner: -
--

COMMENT ON COLUMN model.yahoo_log_returns.log_return_250 IS 'Retorno logarítmico de 250 sesiones: ln(1 + return_250).';


--
-- Name: yahoo_long_term_volatility; Type: TABLE; Schema: model; Owner: -
--

CREATE TABLE model.yahoo_long_term_volatility (
    instrument_id integer NOT NULL,
    date date NOT NULL,
    volatility_60 double precision NOT NULL,
    volatility_125 double precision NOT NULL,
    volatility_250 double precision NOT NULL
);


--
-- Name: yahoo_lqd_ief_ratio; Type: TABLE; Schema: model; Owner: -
--

CREATE TABLE model.yahoo_lqd_ief_ratio (
    instrument_id integer NOT NULL,
    date date NOT NULL,
    lqd_ief_ratio double precision NOT NULL,
    CONSTRAINT chk_yahoo_lqd_ief_ratio_instrument CHECK ((instrument_id = 20)),
    CONSTRAINT chk_yahoo_lqd_ief_ratio_positive CHECK ((lqd_ief_ratio > (0)::double precision))
);


--
-- Name: yahoo_momentum; Type: TABLE; Schema: model; Owner: -
--

CREATE TABLE model.yahoo_momentum (
    instrument_id integer NOT NULL,
    date date NOT NULL,
    momentum_1_1 double precision,
    momentum_1_5 double precision,
    momentum_1_20 double precision,
    momentum_1_60 double precision,
    momentum_1_125 double precision,
    momentum_1_250 double precision,
    momentum_5_1 double precision,
    momentum_5_5 double precision,
    momentum_5_20 double precision,
    momentum_5_60 double precision,
    momentum_5_125 double precision,
    momentum_5_250 double precision,
    momentum_20_1 double precision,
    momentum_20_5 double precision,
    momentum_20_20 double precision,
    momentum_20_60 double precision,
    momentum_20_125 double precision,
    momentum_20_250 double precision
);


--
-- Name: TABLE yahoo_momentum; Type: COMMENT; Schema: model; Owner: -
--

COMMENT ON TABLE model.yahoo_momentum IS 'Características de momentum de los instrumentos Yahoo Finance. Contiene 18 combinaciones de desfase K y horizonte N, calculadas directamente a partir de clean.etl_daily_prices.';


--
-- Name: COLUMN yahoo_momentum.instrument_id; Type: COMMENT; Schema: model; Owner: -
--

COMMENT ON COLUMN model.yahoo_momentum.instrument_id IS 'Identificador del instrumento financiero.';


--
-- Name: COLUMN yahoo_momentum.date; Type: COMMENT; Schema: model; Owner: -
--

COMMENT ON COLUMN model.yahoo_momentum.date IS 'Fecha de la sesión bursátil de referencia.';


--
-- Name: COLUMN yahoo_momentum.momentum_1_1; Type: COMMENT; Schema: model; Owner: -
--

COMMENT ON COLUMN model.yahoo_momentum.momentum_1_1 IS 'Momentum con desfase K=1 y horizonte N=1 sesiones. Fórmula: P(t-K)/P(t-K-N)-1.';


--
-- Name: COLUMN yahoo_momentum.momentum_1_5; Type: COMMENT; Schema: model; Owner: -
--

COMMENT ON COLUMN model.yahoo_momentum.momentum_1_5 IS 'Momentum con desfase K=1 y horizonte N=5 sesiones. Fórmula: P(t-K)/P(t-K-N)-1.';


--
-- Name: COLUMN yahoo_momentum.momentum_1_20; Type: COMMENT; Schema: model; Owner: -
--

COMMENT ON COLUMN model.yahoo_momentum.momentum_1_20 IS 'Momentum con desfase K=1 y horizonte N=20 sesiones. Fórmula: P(t-K)/P(t-K-N)-1.';


--
-- Name: COLUMN yahoo_momentum.momentum_1_60; Type: COMMENT; Schema: model; Owner: -
--

COMMENT ON COLUMN model.yahoo_momentum.momentum_1_60 IS 'Momentum con desfase K=1 y horizonte N=60 sesiones. Fórmula: P(t-K)/P(t-K-N)-1.';


--
-- Name: COLUMN yahoo_momentum.momentum_1_125; Type: COMMENT; Schema: model; Owner: -
--

COMMENT ON COLUMN model.yahoo_momentum.momentum_1_125 IS 'Momentum con desfase K=1 y horizonte N=125 sesiones. Fórmula: P(t-K)/P(t-K-N)-1.';


--
-- Name: COLUMN yahoo_momentum.momentum_1_250; Type: COMMENT; Schema: model; Owner: -
--

COMMENT ON COLUMN model.yahoo_momentum.momentum_1_250 IS 'Momentum con desfase K=1 y horizonte N=250 sesiones. Fórmula: P(t-K)/P(t-K-N)-1.';


--
-- Name: COLUMN yahoo_momentum.momentum_5_1; Type: COMMENT; Schema: model; Owner: -
--

COMMENT ON COLUMN model.yahoo_momentum.momentum_5_1 IS 'Momentum con desfase K=5 y horizonte N=1 sesiones. Fórmula: P(t-K)/P(t-K-N)-1.';


--
-- Name: COLUMN yahoo_momentum.momentum_5_5; Type: COMMENT; Schema: model; Owner: -
--

COMMENT ON COLUMN model.yahoo_momentum.momentum_5_5 IS 'Momentum con desfase K=5 y horizonte N=5 sesiones. Fórmula: P(t-K)/P(t-K-N)-1.';


--
-- Name: COLUMN yahoo_momentum.momentum_5_20; Type: COMMENT; Schema: model; Owner: -
--

COMMENT ON COLUMN model.yahoo_momentum.momentum_5_20 IS 'Momentum con desfase K=5 y horizonte N=20 sesiones. Fórmula: P(t-K)/P(t-K-N)-1.';


--
-- Name: COLUMN yahoo_momentum.momentum_5_60; Type: COMMENT; Schema: model; Owner: -
--

COMMENT ON COLUMN model.yahoo_momentum.momentum_5_60 IS 'Momentum con desfase K=5 y horizonte N=60 sesiones. Fórmula: P(t-K)/P(t-K-N)-1.';


--
-- Name: COLUMN yahoo_momentum.momentum_5_125; Type: COMMENT; Schema: model; Owner: -
--

COMMENT ON COLUMN model.yahoo_momentum.momentum_5_125 IS 'Momentum con desfase K=5 y horizonte N=125 sesiones. Fórmula: P(t-K)/P(t-K-N)-1.';


--
-- Name: COLUMN yahoo_momentum.momentum_5_250; Type: COMMENT; Schema: model; Owner: -
--

COMMENT ON COLUMN model.yahoo_momentum.momentum_5_250 IS 'Momentum con desfase K=5 y horizonte N=250 sesiones. Fórmula: P(t-K)/P(t-K-N)-1.';


--
-- Name: COLUMN yahoo_momentum.momentum_20_1; Type: COMMENT; Schema: model; Owner: -
--

COMMENT ON COLUMN model.yahoo_momentum.momentum_20_1 IS 'Momentum con desfase K=20 y horizonte N=1 sesiones. Fórmula: P(t-K)/P(t-K-N)-1.';


--
-- Name: COLUMN yahoo_momentum.momentum_20_5; Type: COMMENT; Schema: model; Owner: -
--

COMMENT ON COLUMN model.yahoo_momentum.momentum_20_5 IS 'Momentum con desfase K=20 y horizonte N=5 sesiones. Fórmula: P(t-K)/P(t-K-N)-1.';


--
-- Name: COLUMN yahoo_momentum.momentum_20_20; Type: COMMENT; Schema: model; Owner: -
--

COMMENT ON COLUMN model.yahoo_momentum.momentum_20_20 IS 'Momentum con desfase K=20 y horizonte N=20 sesiones. Fórmula: P(t-K)/P(t-K-N)-1.';


--
-- Name: COLUMN yahoo_momentum.momentum_20_60; Type: COMMENT; Schema: model; Owner: -
--

COMMENT ON COLUMN model.yahoo_momentum.momentum_20_60 IS 'Momentum con desfase K=20 y horizonte N=60 sesiones. Fórmula: P(t-K)/P(t-K-N)-1.';


--
-- Name: COLUMN yahoo_momentum.momentum_20_125; Type: COMMENT; Schema: model; Owner: -
--

COMMENT ON COLUMN model.yahoo_momentum.momentum_20_125 IS 'Momentum con desfase K=20 y horizonte N=125 sesiones. Fórmula: P(t-K)/P(t-K-N)-1.';


--
-- Name: COLUMN yahoo_momentum.momentum_20_250; Type: COMMENT; Schema: model; Owner: -
--

COMMENT ON COLUMN model.yahoo_momentum.momentum_20_250 IS 'Momentum con desfase K=20 y horizonte N=250 sesiones. Fórmula: P(t-K)/P(t-K-N)-1.';


--
-- Name: yahoo_relative_volume; Type: TABLE; Schema: model; Owner: -
--

CREATE TABLE model.yahoo_relative_volume (
    instrument_id integer NOT NULL,
    date date NOT NULL,
    vr_5 double precision,
    vr_20 double precision,
    vr_50 double precision,
    vr_60 double precision,
    vr_125 double precision,
    vr_200 double precision,
    vr_250 double precision
);


--
-- Name: yahoo_return_vix_interaction; Type: TABLE; Schema: model; Owner: -
--

CREATE TABLE model.yahoo_return_vix_interaction (
    instrument_id integer NOT NULL,
    date date NOT NULL,
    interaction_1 double precision,
    interaction_5 double precision,
    interaction_20 double precision,
    interaction_60 double precision,
    interaction_125 double precision,
    interaction_250 double precision
);


--
-- Name: yahoo_returns; Type: TABLE; Schema: model; Owner: -
--

CREATE TABLE model.yahoo_returns (
    instrument_id integer NOT NULL,
    date date NOT NULL,
    return_1 double precision,
    return_5 double precision,
    return_20 double precision,
    return_60 double precision,
    return_125 double precision,
    return_250 double precision
);


--
-- Name: TABLE yahoo_returns; Type: COMMENT; Schema: model; Owner: -
--

COMMENT ON TABLE model.yahoo_returns IS 'Retornos históricos de los 19 instrumentos financieros seleccionados para el TFM, calculados para seis horizontes temporales.';


--
-- Name: COLUMN yahoo_returns.instrument_id; Type: COMMENT; Schema: model; Owner: -
--

COMMENT ON COLUMN model.yahoo_returns.instrument_id IS 'Identificador del instrumento financiero de origen.';


--
-- Name: COLUMN yahoo_returns.date; Type: COMMENT; Schema: model; Owner: -
--

COMMENT ON COLUMN model.yahoo_returns.date IS 'Fecha de la sesión bursátil de referencia.';


--
-- Name: COLUMN yahoo_returns.return_1; Type: COMMENT; Schema: model; Owner: -
--

COMMENT ON COLUMN model.yahoo_returns.return_1 IS 'Retorno simple correspondiente a 1 sesión bursátil.';


--
-- Name: COLUMN yahoo_returns.return_5; Type: COMMENT; Schema: model; Owner: -
--

COMMENT ON COLUMN model.yahoo_returns.return_5 IS 'Retorno simple correspondiente a 5 sesiones bursátiles.';


--
-- Name: COLUMN yahoo_returns.return_20; Type: COMMENT; Schema: model; Owner: -
--

COMMENT ON COLUMN model.yahoo_returns.return_20 IS 'Retorno simple correspondiente a 20 sesiones bursátiles.';


--
-- Name: COLUMN yahoo_returns.return_60; Type: COMMENT; Schema: model; Owner: -
--

COMMENT ON COLUMN model.yahoo_returns.return_60 IS 'Retorno simple correspondiente a 60 sesiones bursátiles.';


--
-- Name: COLUMN yahoo_returns.return_125; Type: COMMENT; Schema: model; Owner: -
--

COMMENT ON COLUMN model.yahoo_returns.return_125 IS 'Retorno simple correspondiente a 125 sesiones bursátiles.';


--
-- Name: COLUMN yahoo_returns.return_250; Type: COMMENT; Schema: model; Owner: -
--

COMMENT ON COLUMN model.yahoo_returns.return_250 IS 'Retorno simple correspondiente a 250 sesiones bursátiles.';


--
-- Name: yahoo_rsi; Type: TABLE; Schema: model; Owner: -
--

CREATE TABLE model.yahoo_rsi (
    instrument_id integer NOT NULL,
    date date NOT NULL,
    rsi_7 double precision,
    rsi_14 double precision,
    rsi_21 double precision,
    CONSTRAINT chk_yahoo_rsi_new_14 CHECK (((rsi_14 >= (0)::double precision) AND (rsi_14 <= (100)::double precision))),
    CONSTRAINT chk_yahoo_rsi_new_21 CHECK (((rsi_21 >= (0)::double precision) AND (rsi_21 <= (100)::double precision))),
    CONSTRAINT chk_yahoo_rsi_new_7 CHECK (((rsi_7 >= (0)::double precision) AND (rsi_7 <= (100)::double precision))),
    CONSTRAINT chk_yahoo_rsi_new_not_empty CHECK (((rsi_7 IS NOT NULL) OR (rsi_14 IS NOT NULL) OR (rsi_21 IS NOT NULL)))
);


--
-- Name: yahoo_rsp_spy_ratio; Type: TABLE; Schema: model; Owner: -
--

CREATE TABLE model.yahoo_rsp_spy_ratio (
    date date NOT NULL,
    rsp_spy_ratio double precision NOT NULL,
    instrument_id integer DEFAULT 1 NOT NULL,
    CONSTRAINT chk_rsp_spy_ratio_positive CHECK ((rsp_spy_ratio > (0)::double precision))
);


--
-- Name: yahoo_sectoral_return_dispersion; Type: TABLE; Schema: model; Owner: -
--

CREATE TABLE model.yahoo_sectoral_return_dispersion (
    instrument_id integer NOT NULL,
    date date NOT NULL,
    dispersion_1 double precision,
    dispersion_5 double precision,
    dispersion_20 double precision,
    dispersion_60 double precision,
    dispersion_125 double precision,
    dispersion_250 double precision,
    CONSTRAINT chk_sectoral_return_dispersion_1 CHECK ((dispersion_1 >= (0)::double precision)),
    CONSTRAINT chk_sectoral_return_dispersion_125 CHECK ((dispersion_125 >= (0)::double precision)),
    CONSTRAINT chk_sectoral_return_dispersion_20 CHECK ((dispersion_20 >= (0)::double precision)),
    CONSTRAINT chk_sectoral_return_dispersion_250 CHECK ((dispersion_250 >= (0)::double precision)),
    CONSTRAINT chk_sectoral_return_dispersion_5 CHECK ((dispersion_5 >= (0)::double precision)),
    CONSTRAINT chk_sectoral_return_dispersion_60 CHECK ((dispersion_60 >= (0)::double precision)),
    CONSTRAINT chk_sectoral_return_dispersion_instrument CHECK ((instrument_id = 15))
);


--
-- Name: yahoo_short_term_volatility; Type: TABLE; Schema: model; Owner: -
--

CREATE TABLE model.yahoo_short_term_volatility (
    instrument_id integer NOT NULL,
    date date NOT NULL,
    volatility_5 double precision NOT NULL,
    volatility_10 double precision NOT NULL,
    volatility_20 double precision NOT NULL
);


--
-- Name: yahoo_sma; Type: TABLE; Schema: model; Owner: -
--

CREATE TABLE model.yahoo_sma (
    instrument_id integer NOT NULL,
    date date NOT NULL,
    sma_10 double precision,
    sma_20 double precision,
    sma_50 double precision,
    sma_100 double precision,
    sma_200 double precision
);


--
-- Name: TABLE yahoo_sma; Type: COMMENT; Schema: model; Owner: -
--

COMMENT ON TABLE model.yahoo_sma IS 'Medias móviles simples de 10, 20, 50, 100 y 200 sesiones
para los instrumentos Yahoo seleccionados.
Fuente: clean.etl_daily_prices.';


--
-- Name: COLUMN yahoo_sma.instrument_id; Type: COMMENT; Schema: model; Owner: -
--

COMMENT ON COLUMN model.yahoo_sma.instrument_id IS 'Identificador del instrumento financiero.';


--
-- Name: COLUMN yahoo_sma.date; Type: COMMENT; Schema: model; Owner: -
--

COMMENT ON COLUMN model.yahoo_sma.date IS 'Fecha de la sesión bursátil de referencia.';


--
-- Name: COLUMN yahoo_sma.sma_10; Type: COMMENT; Schema: model; Owner: -
--

COMMENT ON COLUMN model.yahoo_sma.sma_10 IS 'Media móvil simple de 10 sesiones, incluida la actual. Fórmula: SMA_t(N) = (1/N) * SUM(P(t-i)), i=0,...,N-1.';


--
-- Name: COLUMN yahoo_sma.sma_20; Type: COMMENT; Schema: model; Owner: -
--

COMMENT ON COLUMN model.yahoo_sma.sma_20 IS 'Media móvil simple de 20 sesiones, incluida la actual. Fórmula: SMA_t(N) = (1/N) * SUM(P(t-i)), i=0,...,N-1.';


--
-- Name: COLUMN yahoo_sma.sma_50; Type: COMMENT; Schema: model; Owner: -
--

COMMENT ON COLUMN model.yahoo_sma.sma_50 IS 'Media móvil simple de 50 sesiones, incluida la actual. Fórmula: SMA_t(N) = (1/N) * SUM(P(t-i)), i=0,...,N-1.';


--
-- Name: COLUMN yahoo_sma.sma_100; Type: COMMENT; Schema: model; Owner: -
--

COMMENT ON COLUMN model.yahoo_sma.sma_100 IS 'Media móvil simple de 100 sesiones, incluida la actual. Fórmula: SMA_t(N) = (1/N) * SUM(P(t-i)), i=0,...,N-1.';


--
-- Name: COLUMN yahoo_sma.sma_200; Type: COMMENT; Schema: model; Owner: -
--

COMMENT ON COLUMN model.yahoo_sma.sma_200 IS 'Media móvil simple de 200 sesiones, incluida la actual. Fórmula: SMA_t(N) = (1/N) * SUM(P(t-i)), i=0,...,N-1.';


--
-- Name: yahoo_sma_distance; Type: TABLE; Schema: model; Owner: -
--

CREATE TABLE model.yahoo_sma_distance (
    instrument_id integer NOT NULL,
    date date NOT NULL,
    distance_5 double precision NOT NULL,
    distance_20 double precision NOT NULL,
    distance_60 double precision NOT NULL,
    distance_125 double precision NOT NULL,
    distance_250 double precision NOT NULL
);


--
-- Name: yahoo_sma_distance_volatility_adjusted; Type: TABLE; Schema: model; Owner: -
--

CREATE TABLE model.yahoo_sma_distance_volatility_adjusted (
    instrument_id integer NOT NULL,
    date date NOT NULL,
    distance_vol_5 double precision NOT NULL,
    distance_vol_20 double precision NOT NULL,
    distance_vol_60 double precision NOT NULL,
    distance_vol_125 double precision NOT NULL,
    distance_vol_250 double precision NOT NULL
);


--
-- Name: yahoo_spy_gld_corr; Type: TABLE; Schema: model; Owner: -
--

CREATE TABLE model.yahoo_spy_gld_corr (
    instrument_id integer NOT NULL,
    date date NOT NULL,
    corr_20 double precision,
    corr_60 double precision,
    corr_125 double precision,
    corr_250 double precision,
    CONSTRAINT chk_yahoo_spy_gld_corr_instrument CHECK ((instrument_id = 1)),
    CONSTRAINT chk_yahoo_spy_gld_corr_values CHECK ((((corr_20 IS NULL) OR ((corr_20 >= ('-1'::integer)::double precision) AND (corr_20 <= (1)::double precision))) AND ((corr_60 IS NULL) OR ((corr_60 >= ('-1'::integer)::double precision) AND (corr_60 <= (1)::double precision))) AND ((corr_125 IS NULL) OR ((corr_125 >= ('-1'::integer)::double precision) AND (corr_125 <= (1)::double precision))) AND ((corr_250 IS NULL) OR ((corr_250 >= ('-1'::integer)::double precision) AND (corr_250 <= (1)::double precision)))))
);


--
-- Name: yahoo_spy_tlt_corr; Type: TABLE; Schema: model; Owner: -
--

CREATE TABLE model.yahoo_spy_tlt_corr (
    instrument_id integer NOT NULL,
    date date NOT NULL,
    corr_20 double precision,
    corr_60 double precision,
    corr_125 double precision,
    corr_250 double precision,
    CONSTRAINT chk_yahoo_spy_tlt_corr_instrument CHECK ((instrument_id = 1)),
    CONSTRAINT chk_yahoo_spy_tlt_corr_values CHECK ((((corr_20 IS NULL) OR ((corr_20 >= ('-1'::integer)::double precision) AND (corr_20 <= (1)::double precision))) AND ((corr_60 IS NULL) OR ((corr_60 >= ('-1'::integer)::double precision) AND (corr_60 <= (1)::double precision))) AND ((corr_125 IS NULL) OR ((corr_125 >= ('-1'::integer)::double precision) AND (corr_125 <= (1)::double precision))) AND ((corr_250 IS NULL) OR ((corr_250 >= ('-1'::integer)::double precision) AND (corr_250 <= (1)::double precision)))))
);


--
-- Name: yahoo_spy_uup_corr; Type: TABLE; Schema: model; Owner: -
--

CREATE TABLE model.yahoo_spy_uup_corr (
    instrument_id integer NOT NULL,
    date date NOT NULL,
    corr_20 double precision,
    corr_60 double precision,
    corr_125 double precision,
    corr_250 double precision,
    CONSTRAINT chk_yahoo_spy_uup_corr_instrument CHECK ((instrument_id = 1)),
    CONSTRAINT chk_yahoo_spy_uup_corr_values CHECK ((((corr_20 IS NULL) OR ((corr_20 >= ('-1'::integer)::double precision) AND (corr_20 <= (1)::double precision))) AND ((corr_60 IS NULL) OR ((corr_60 >= ('-1'::integer)::double precision) AND (corr_60 <= (1)::double precision))) AND ((corr_125 IS NULL) OR ((corr_125 >= ('-1'::integer)::double precision) AND (corr_125 <= (1)::double precision))) AND ((corr_250 IS NULL) OR ((corr_250 >= ('-1'::integer)::double precision) AND (corr_250 <= (1)::double precision)))))
);


--
-- Name: yahoo_vix9d_vix_ratio; Type: TABLE; Schema: model; Owner: -
--

CREATE TABLE model.yahoo_vix9d_vix_ratio (
    instrument_id integer NOT NULL,
    date date NOT NULL,
    vix9d_vix_ratio double precision NOT NULL,
    CONSTRAINT chk_yahoo_vix9d_vix_ratio_instrument CHECK ((instrument_id = 25)),
    CONSTRAINT chk_yahoo_vix9d_vix_ratio_positive CHECK ((vix9d_vix_ratio > (0)::double precision))
);


--
-- Name: yahoo_volatility_short_long_ratio; Type: TABLE; Schema: model; Owner: -
--

CREATE TABLE model.yahoo_volatility_short_long_ratio (
    instrument_id integer NOT NULL,
    date date NOT NULL,
    ratio_5_60 double precision NOT NULL,
    ratio_10_60 double precision NOT NULL,
    ratio_10_125 double precision NOT NULL,
    ratio_20_60 double precision NOT NULL,
    ratio_20_125 double precision NOT NULL,
    ratio_20_250 double precision NOT NULL
);


--
-- Name: daily_prices; Type: TABLE; Schema: raw; Owner: -
--

CREATE TABLE raw.daily_prices (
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
    downloaded_at timestamp with time zone NOT NULL
);


--
-- Name: TABLE daily_prices; Type: COMMENT; Schema: raw; Owner: -
--

COMMENT ON TABLE raw.daily_prices IS 'Observaciones diarias Yahoo. Una fila por instrumento y fecha; las fechas existentes no se sobrescriben.';


--
-- Name: COLUMN daily_prices.instrument_id; Type: COMMENT; Schema: raw; Owner: -
--

COMMENT ON COLUMN raw.daily_prices.instrument_id IS 'Referencia al catálogo raw.instruments.';


--
-- Name: COLUMN daily_prices.price_date; Type: COMMENT; Schema: raw; Owner: -
--

COMMENT ON COLUMN raw.daily_prices.price_date IS 'Fecha extraída del índice Yahoo con su zona original; no es un instante UTC.';


--
-- Name: COLUMN daily_prices.open; Type: COMMENT; Schema: raw; Owner: -
--

COMMENT ON COLUMN raw.daily_prices.open IS 'Open recibido de Yahoo, convertido a double precision; auto_adjust=False en la solicitud.';


--
-- Name: COLUMN daily_prices.high; Type: COMMENT; Schema: raw; Owner: -
--

COMMENT ON COLUMN raw.daily_prices.high IS 'High recibido de Yahoo, convertido a double precision.';


--
-- Name: COLUMN daily_prices.low; Type: COMMENT; Schema: raw; Owner: -
--

COMMENT ON COLUMN raw.daily_prices.low IS 'Low recibido de Yahoo, convertido a double precision.';


--
-- Name: COLUMN daily_prices.close; Type: COMMENT; Schema: raw; Owner: -
--

COMMENT ON COLUMN raw.daily_prices.close IS 'Close recibido de Yahoo; no se recalcula su política de ajuste.';


--
-- Name: COLUMN daily_prices.adjusted_close; Type: COMMENT; Schema: raw; Owner: -
--

COMMENT ON COLUMN raw.daily_prices.adjusted_close IS 'Adj Close entregado por Yahoo; sujeto a revisiones del proveedor que este repositorio no sobrescribe.';


--
-- Name: COLUMN daily_prices.volume; Type: COMMENT; Schema: raw; Owner: -
--

COMMENT ON COLUMN raw.daily_prices.volume IS 'Volume convertido a entero exacto; ausentes a NULL, ceros conservados.';


--
-- Name: COLUMN daily_prices.dividends; Type: COMMENT; Schema: raw; Owner: -
--

COMMENT ON COLUMN raw.daily_prices.dividends IS 'Dividends recibido de Yahoo para esa fecha, sin transformación económica.';


--
-- Name: COLUMN daily_prices.stock_splits; Type: COMMENT; Schema: raw; Owner: -
--

COMMENT ON COLUMN raw.daily_prices.stock_splits IS 'Stock Splits recibido de Yahoo; se conserva su convención, no confundir con split_ratio WIKI.';


--
-- Name: COLUMN daily_prices.capital_gains; Type: COMMENT; Schema: raw; Owner: -
--

COMMENT ON COLUMN raw.daily_prices.capital_gains IS 'Capital Gains recibido de Yahoo cuando existe; NULL si no se recibió.';


--
-- Name: COLUMN daily_prices.downloaded_at; Type: COMMENT; Schema: raw; Owner: -
--

COMMENT ON COLUMN raw.daily_prices.downloaded_at IS 'Instante UTC tomado por el servicio después de recibir el histórico; persiste con zona.';


--
-- Name: fred_downloads; Type: TABLE; Schema: raw; Owner: -
--

CREATE TABLE raw.fred_downloads (
    download_id bigint NOT NULL,
    series_id text NOT NULL,
    content_sha256 text NOT NULL,
    source_file text NOT NULL,
    downloaded_at timestamp with time zone NOT NULL,
    imported_at timestamp with time zone DEFAULT now() NOT NULL,
    observation_count integer NOT NULL,
    metadata jsonb NOT NULL,
    request jsonb NOT NULL,
    page_metadata jsonb NOT NULL
);


--
-- Name: TABLE fred_downloads; Type: COMMENT; Schema: raw; Owner: -
--

COMMENT ON TABLE raw.fred_downloads IS 'Una instantánea FRED importada por archivo. Toda la importación del archivo es atómica.';


--
-- Name: COLUMN fred_downloads.download_id; Type: COMMENT; Schema: raw; Owner: -
--

COMMENT ON COLUMN raw.fred_downloads.download_id IS 'Identificador bigint generado por identidad para la instantánea.';


--
-- Name: COLUMN fred_downloads.series_id; Type: COMMENT; Schema: raw; Owner: -
--

COMMENT ON COLUMN raw.fred_downloads.series_id IS 'Referencia a raw.fred_series.';


--
-- Name: COLUMN fred_downloads.content_sha256; Type: COMMENT; Schema: raw; Owner: -
--

COMMENT ON COLUMN raw.fred_downloads.content_sha256 IS 'SHA-256 del JSON completo canonizado, incluida downloaded_at; identifica reimportaciones del mismo contenido, no igualdad de valores entre descargas.';


--
-- Name: COLUMN fred_downloads.source_file; Type: COMMENT; Schema: raw; Owner: -
--

COMMENT ON COLUMN raw.fred_downloads.source_file IS 'Ruta absoluta del JSON importado; no se actualiza al mover o borrar el archivo.';


--
-- Name: COLUMN fred_downloads.downloaded_at; Type: COMMENT; Schema: raw; Owner: -
--

COMMENT ON COLUMN raw.fred_downloads.downloaded_at IS 'Instante con zona extraído del archivo original.';


--
-- Name: COLUMN fred_downloads.imported_at; Type: COMMENT; Schema: raw; Owner: -
--

COMMENT ON COLUMN raw.fred_downloads.imported_at IS 'Instante de transacción PostgreSQL generado al insertar la descarga.';


--
-- Name: COLUMN fred_downloads.observation_count; Type: COMMENT; Schema: raw; Owner: -
--

COMMENT ON COLUMN raw.fred_downloads.observation_count IS 'Número de observaciones declarado y comprobado al importar.';


--
-- Name: COLUMN fred_downloads.metadata; Type: COMMENT; Schema: raw; Owner: -
--

COMMENT ON COLUMN raw.fred_downloads.metadata IS 'Respuesta original del endpoint FRED series, incluidos metadatos de versión.';


--
-- Name: COLUMN fred_downloads.request; Type: COMMENT; Schema: raw; Owner: -
--

COMMENT ON COLUMN raw.fred_downloads.request IS 'Parámetros de solicitud de observaciones sin clave API; contiene realtime_* solo cuando se pidió as_of.';


--
-- Name: COLUMN fred_downloads.page_metadata; Type: COMMENT; Schema: raw; Owner: -
--

COMMENT ON COLUMN raw.fred_downloads.page_metadata IS 'Lista de respuestas por página excluyendo observations; conserva información de paginación.';


--
-- Name: fred_downloads_download_id_seq; Type: SEQUENCE; Schema: raw; Owner: -
--

ALTER TABLE raw.fred_downloads ALTER COLUMN download_id ADD GENERATED BY DEFAULT AS IDENTITY (
    SEQUENCE NAME raw.fred_downloads_download_id_seq
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1
);


--
-- Name: fred_observations; Type: TABLE; Schema: raw; Owner: -
--

CREATE TABLE raw.fred_observations (
    download_id bigint NOT NULL,
    ordinal integer NOT NULL,
    observation_date date NOT NULL,
    value_original text NOT NULL,
    realtime_start date NOT NULL,
    realtime_end date NOT NULL,
    original jsonb NOT NULL
);


--
-- Name: TABLE fred_observations; Type: COMMENT; Schema: raw; Owner: -
--

COMMENT ON TABLE raw.fred_observations IS 'Observaciones FRED conservadas por instantánea y posición. Puede haber varias versiones de una fecha en descargas distintas.';


--
-- Name: COLUMN fred_observations.download_id; Type: COMMENT; Schema: raw; Owner: -
--

COMMENT ON COLUMN raw.fred_observations.download_id IS 'Referencia a la instantánea raw.fred_downloads.';


--
-- Name: COLUMN fred_observations.ordinal; Type: COMMENT; Schema: raw; Owner: -
--

COMMENT ON COLUMN raw.fred_observations.ordinal IS 'Posición global desde cero dentro del archivo importado.';


--
-- Name: COLUMN fred_observations.observation_date; Type: COMMENT; Schema: raw; Owner: -
--

COMMENT ON COLUMN raw.fred_observations.observation_date IS 'Fecha de observación FRED; no equivale necesariamente a su fecha de publicación.';


--
-- Name: COLUMN fred_observations.value_original; Type: COMMENT; Schema: raw; Owner: -
--

COMMENT ON COLUMN raw.fred_observations.value_original IS 'Valor como texto sin transformación; el marcador de ausencia punto se conserva como texto, no como cero ni NULL.';


--
-- Name: COLUMN fred_observations.realtime_start; Type: COMMENT; Schema: raw; Owner: -
--

COMMENT ON COLUMN raw.fred_observations.realtime_start IS 'Inicio del intervalo de vigencia informado por FRED para la consulta.';


--
-- Name: COLUMN fred_observations.realtime_end; Type: COMMENT; Schema: raw; Owner: -
--

COMMENT ON COLUMN raw.fred_observations.realtime_end IS 'Fin del intervalo de vigencia informado por FRED; no sustituye una hora de disponibilidad.';


--
-- Name: COLUMN fred_observations.original; Type: COMMENT; Schema: raw; Owner: -
--

COMMENT ON COLUMN raw.fred_observations.original IS 'Objeto original completo de la observación en JSONB.';


--
-- Name: fred_series; Type: TABLE; Schema: raw; Owner: -
--

CREATE TABLE raw.fred_series (
    series_id text NOT NULL
);


--
-- Name: TABLE fred_series; Type: COMMENT; Schema: raw; Owner: -
--

COMMENT ON TABLE raw.fred_series IS 'Catálogo mínimo de identificadores FRED. Los metadatos se conservan por instantánea en fred_downloads.';


--
-- Name: COLUMN fred_series.series_id; Type: COMMENT; Schema: raw; Owner: -
--

COMMENT ON COLUMN raw.fred_series.series_id IS 'Identificador de serie FRED, por ejemplo DGS10; clave primaria textual.';


--
-- Name: instruments; Type: TABLE; Schema: raw; Owner: -
--

CREATE TABLE raw.instruments (
    instrument_id integer NOT NULL,
    ticker character varying(20) NOT NULL,
    name text,
    instrument_type character varying(30),
    currency character varying(10),
    exchange character varying(100),
    timezone character varying(100),
    metadata jsonb,
    created_at timestamp with time zone DEFAULT CURRENT_TIMESTAMP NOT NULL
);


--
-- Name: TABLE instruments; Type: COMMENT; Schema: raw; Owner: -
--

COMMENT ON TABLE raw.instruments IS 'Catálogo de instrumentos Yahoo. Una fila por ticker normalizado; los metadatos no se actualizan al repetir la descarga.';


--
-- Name: COLUMN instruments.instrument_id; Type: COMMENT; Schema: raw; Owner: -
--

COMMENT ON COLUMN raw.instruments.instrument_id IS 'Identificador local entero generado por identidad; no es un identificador financiero permanente.';


--
-- Name: COLUMN instruments.ticker; Type: COMMENT; Schema: raw; Owner: -
--

COMMENT ON COLUMN raw.instruments.ticker IS 'Símbolo Yahoo normalizado a mayúsculas; único en este catálogo. No resuelve cambios o reutilización de símbolos.';


--
-- Name: COLUMN instruments.name; Type: COMMENT; Schema: raw; Owner: -
--

COMMENT ON COLUMN raw.instruments.name IS 'Nombre longName o shortName recibido de Yahoo; puede faltar.';


--
-- Name: COLUMN instruments.instrument_type; Type: COMMENT; Schema: raw; Owner: -
--

COMMENT ON COLUMN raw.instruments.instrument_type IS 'quoteType de Yahoo (por ejemplo ETF o INDEX); no es un catálogo SQL restringido.';


--
-- Name: COLUMN instruments.currency; Type: COMMENT; Schema: raw; Owner: -
--

COMMENT ON COLUMN raw.instruments.currency IS 'Código de moneda informado por Yahoo; no se realiza conversión de divisas.';


--
-- Name: COLUMN instruments.exchange; Type: COMMENT; Schema: raw; Owner: -
--

COMMENT ON COLUMN raw.instruments.exchange IS 'Mercado informado por Yahoo; no determina automáticamente el calendario.';


--
-- Name: COLUMN instruments.timezone; Type: COMMENT; Schema: raw; Owner: -
--

COMMENT ON COLUMN raw.instruments.timezone IS 'exchangeTimezoneName recibido de Yahoo, como texto descriptivo.';


--
-- Name: COLUMN instruments.metadata; Type: COMMENT; Schema: raw; Owner: -
--

COMMENT ON COLUMN raw.instruments.metadata IS 'Diccionario completo de metadatos al crear el instrumento, en JSONB.';


--
-- Name: COLUMN instruments.created_at; Type: COMMENT; Schema: raw; Owner: -
--

COMMENT ON COLUMN raw.instruments.created_at IS 'Instante de creación del registro generado por PostgreSQL.';


--
-- Name: instruments_instrument_id_seq; Type: SEQUENCE; Schema: raw; Owner: -
--

ALTER TABLE raw.instruments ALTER COLUMN instrument_id ADD GENERATED ALWAYS AS IDENTITY (
    SEQUENCE NAME raw.instruments_instrument_id_seq
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1
);


--
-- Name: wiki_downloads; Type: TABLE; Schema: raw; Owner: -
--

CREATE TABLE raw.wiki_downloads (
    download_id text NOT NULL,
    started_at timestamp with time zone NOT NULL,
    archive_directory text NOT NULL,
    complete boolean NOT NULL,
    row_count bigint NOT NULL
);


--
-- Name: TABLE wiki_downloads; Type: COMMENT; Schema: raw; Owner: -
--

COMMENT ON TABLE raw.wiki_downloads IS 'Una ejecución completa o parcial de WIKI. Para análisis seleccionar una instantánea completa y no sumar ejecuciones.';


--
-- Name: COLUMN wiki_downloads.download_id; Type: COMMENT; Schema: raw; Owner: -
--

COMMENT ON COLUMN raw.wiki_downloads.download_id IS 'UUID generado por el servicio, almacenado como texto; identifica carpeta e instantánea.';


--
-- Name: COLUMN wiki_downloads.started_at; Type: COMMENT; Schema: raw; Owner: -
--

COMMENT ON COLUMN raw.wiki_downloads.started_at IS 'Instante UTC de creación del manifiesto.';


--
-- Name: COLUMN wiki_downloads.archive_directory; Type: COMMENT; Schema: raw; Owner: -
--

COMMENT ON COLUMN raw.wiki_downloads.archive_directory IS 'Ruta absoluta de la carpeta del manifiesto y páginas; no se actualiza automáticamente al moverla.';


--
-- Name: COLUMN wiki_downloads.complete; Type: COMMENT; Schema: raw; Owner: -
--

COMMENT ON COLUMN raw.wiki_downloads.complete IS 'True solo cuando el servicio alcanza cursor final None; no acredita calidad ni cobertura económica.';


--
-- Name: COLUMN wiki_downloads.row_count; Type: COMMENT; Schema: raw; Owner: -
--

COMMENT ON COLUMN raw.wiki_downloads.row_count IS 'Número acumulado de filas confirmadas por import_page; actualización atómica con cada página.';


--
-- Name: wiki_pages; Type: TABLE; Schema: raw; Owner: -
--

CREATE TABLE raw.wiki_pages (
    download_id text NOT NULL,
    page_number integer NOT NULL,
    sha256 text NOT NULL,
    received_at timestamp with time zone NOT NULL,
    metadata jsonb NOT NULL
);


--
-- Name: TABLE wiki_pages; Type: COMMENT; Schema: raw; Owner: -
--

COMMENT ON TABLE raw.wiki_pages IS 'Registro de páginas WIKI confirmadas en PostgreSQL. Clave descarga/página para reanudación idempotente.';


--
-- Name: COLUMN wiki_pages.download_id; Type: COMMENT; Schema: raw; Owner: -
--

COMMENT ON COLUMN raw.wiki_pages.download_id IS 'Referencia a raw.wiki_downloads.';


--
-- Name: COLUMN wiki_pages.page_number; Type: COMMENT; Schema: raw; Owner: -
--

COMMENT ON COLUMN raw.wiki_pages.page_number IS 'Número de página desde cero; la terminal lo muestra desde uno.';


--
-- Name: COLUMN wiki_pages.sha256; Type: COMMENT; Schema: raw; Owner: -
--

COMMENT ON COLUMN raw.wiki_pages.sha256 IS 'SHA-256 de los bytes del archivo JSON de página, incluido el envoltorio; difiere de la canonización FRED.';


--
-- Name: COLUMN wiki_pages.received_at; Type: COMMENT; Schema: raw; Owner: -
--

COMMENT ON COLUMN raw.wiki_pages.received_at IS 'Instante UTC registrado tras recibir la respuesta de la página.';


--
-- Name: COLUMN wiki_pages.metadata; Type: COMMENT; Schema: raw; Owner: -
--

COMMENT ON COLUMN raw.wiki_pages.metadata IS 'Objeto con columns, meta y request_cursor; sin clave API.';


--
-- Name: wiki_prices; Type: TABLE; Schema: raw; Owner: -
--

CREATE TABLE raw.wiki_prices (
    download_id text NOT NULL,
    page_number integer NOT NULL,
    ordinal integer NOT NULL,
    ticker text NOT NULL,
    price_date date NOT NULL,
    original jsonb NOT NULL
);


--
-- Name: TABLE wiki_prices; Type: COMMENT; Schema: raw; Owner: -
--

COMMENT ON TABLE raw.wiki_prices IS 'Filas WIKI originales identificadas por descarga/página/posición. No hay restricción única ticker/fecha.';


--
-- Name: COLUMN wiki_prices.download_id; Type: COMMENT; Schema: raw; Owner: -
--

COMMENT ON COLUMN raw.wiki_prices.download_id IS 'Parte de la referencia compuesta a raw.wiki_pages.';


--
-- Name: COLUMN wiki_prices.page_number; Type: COMMENT; Schema: raw; Owner: -
--

COMMENT ON COLUMN raw.wiki_prices.page_number IS 'Página desde cero, parte de la referencia compuesta a raw.wiki_pages.';


--
-- Name: COLUMN wiki_prices.ordinal; Type: COMMENT; Schema: raw; Owner: -
--

COMMENT ON COLUMN raw.wiki_prices.ordinal IS 'Posición de fila desde cero dentro de la página.';


--
-- Name: COLUMN wiki_prices.ticker; Type: COMMENT; Schema: raw; Owner: -
--

COMMENT ON COLUMN raw.wiki_prices.ticker IS 'Símbolo original WIKI; no se normaliza ni se enlaza al catálogo Yahoo.';


--
-- Name: COLUMN wiki_prices.price_date; Type: COMMENT; Schema: raw; Owner: -
--

COMMENT ON COLUMN raw.wiki_prices.price_date IS 'Fecha ISO original WIKI convertida a date; no se aplica calendario de mercado.';


--
-- Name: COLUMN wiki_prices.original; Type: COMMENT; Schema: raw; Owner: -
--

COMMENT ON COLUMN raw.wiki_prices.original IS 'Todos los campos originales de la fila en JSONB: OHLCV, dividendos, splits y ajustes cuando están presentes; los nulos JSON se conservan.';


--
-- Name: audit_wiki_20171108 audit_wiki_20171108_pkey; Type: CONSTRAINT; Schema: clean; Owner: -
--

ALTER TABLE ONLY clean.audit_wiki_20171108
    ADD CONSTRAINT audit_wiki_20171108_pkey PRIMARY KEY (ticker);


--
-- Name: control_etl_audit etl_audit_pkey; Type: CONSTRAINT; Schema: clean; Owner: -
--

ALTER TABLE ONLY clean.control_etl_audit
    ADD CONSTRAINT etl_audit_pkey PRIMARY KEY (run_id, instrument_id, price_date);


--
-- Name: CONSTRAINT etl_audit_pkey ON control_etl_audit; Type: COMMENT; Schema: clean; Owner: -
--

COMMENT ON CONSTRAINT etl_audit_pkey ON clean.control_etl_audit IS 'Clave primaria compuesta por run_id, instrument_id y price_date. Garantiza una única entrada de auditoría por ejecución ETL, instrumento y fecha de negociación.';


--
-- Name: etl_daily_prices etl_daily_prices_pkey; Type: CONSTRAINT; Schema: clean; Owner: -
--

ALTER TABLE ONLY clean.etl_daily_prices
    ADD CONSTRAINT etl_daily_prices_pkey PRIMARY KEY (instrument_id, price_date);


--
-- Name: etl_fred_observations etl_fred_observations_pkey; Type: CONSTRAINT; Schema: clean; Owner: -
--

ALTER TABLE ONLY clean.etl_fred_observations
    ADD CONSTRAINT etl_fred_observations_pkey PRIMARY KEY (download_id, ordinal);


--
-- Name: control_etl_runs etl_runs_pkey; Type: CONSTRAINT; Schema: clean; Owner: -
--

ALTER TABLE ONLY clean.control_etl_runs
    ADD CONSTRAINT etl_runs_pkey PRIMARY KEY (run_id);


--
-- Name: CONSTRAINT etl_runs_pkey ON control_etl_runs; Type: COMMENT; Schema: clean; Owner: -
--

COMMENT ON CONSTRAINT etl_runs_pkey ON clean.control_etl_runs IS 'Clave primaria de la tabla de ejecuciones ETL. Garantiza la unicidad y obligatoriedad de run_id, identificador utilizado para relacionar cada ejecución con sus observaciones procesadas, auditorías e interpolaciones.';


--
-- Name: etl_wiki_prices etl_wiki_prices_pkey; Type: CONSTRAINT; Schema: clean; Owner: -
--

ALTER TABLE ONLY clean.etl_wiki_prices
    ADD CONSTRAINT etl_wiki_prices_pkey PRIMARY KEY (download_id, page_number, ordinal);


--
-- Name: map_fred_series fred_series_map_instrument_id_key; Type: CONSTRAINT; Schema: clean; Owner: -
--

ALTER TABLE ONLY clean.map_fred_series
    ADD CONSTRAINT fred_series_map_instrument_id_key UNIQUE (instrument_id);


--
-- Name: CONSTRAINT fred_series_map_instrument_id_key ON map_fred_series; Type: COMMENT; Schema: clean; Owner: -
--

COMMENT ON CONSTRAINT fred_series_map_instrument_id_key ON clean.map_fred_series IS 'Garantiza que cada identificador interno de instrumento (instrument_id) está asociado, como máximo, a una serie FRED.';


--
-- Name: map_fred_series fred_series_map_pkey; Type: CONSTRAINT; Schema: clean; Owner: -
--

ALTER TABLE ONLY clean.map_fred_series
    ADD CONSTRAINT fred_series_map_pkey PRIMARY KEY (series_id);


--
-- Name: CONSTRAINT fred_series_map_pkey ON map_fred_series; Type: COMMENT; Schema: clean; Owner: -
--

COMMENT ON CONSTRAINT fred_series_map_pkey ON clean.map_fred_series IS 'Clave primaria que garantiza que cada identificador de serie FRED (series_id) aparece una sola vez en la tabla de correspondencias.';


--
-- Name: catalog_instruments instruments_pkey; Type: CONSTRAINT; Schema: clean; Owner: -
--

ALTER TABLE ONLY clean.catalog_instruments
    ADD CONSTRAINT instruments_pkey PRIMARY KEY (source, instrument_id);


--
-- Name: CONSTRAINT instruments_pkey ON catalog_instruments; Type: COMMENT; Schema: clean; Owner: -
--

COMMENT ON CONSTRAINT instruments_pkey ON clean.catalog_instruments IS 'Clave primaria compuesta por source e instrument_id. Garantiza la identificación única de cada instrumento dentro de su fuente de procedencia.';


--
-- Name: map_wiki_series wiki_series_map_instrument_id_key; Type: CONSTRAINT; Schema: clean; Owner: -
--

ALTER TABLE ONLY clean.map_wiki_series
    ADD CONSTRAINT wiki_series_map_instrument_id_key UNIQUE (instrument_id);


--
-- Name: CONSTRAINT wiki_series_map_instrument_id_key ON map_wiki_series; Type: COMMENT; Schema: clean; Owner: -
--

COMMENT ON CONSTRAINT wiki_series_map_instrument_id_key ON clean.map_wiki_series IS 'Garantiza que cada identificador interno de instrumento (instrument_id) está asociado, como máximo, a un ticker de WIKI.';


--
-- Name: map_wiki_series wiki_series_map_pkey; Type: CONSTRAINT; Schema: clean; Owner: -
--

ALTER TABLE ONLY clean.map_wiki_series
    ADD CONSTRAINT wiki_series_map_pkey PRIMARY KEY (ticker);


--
-- Name: CONSTRAINT wiki_series_map_pkey ON map_wiki_series; Type: COMMENT; Schema: clean; Owner: -
--

COMMENT ON CONSTRAINT wiki_series_map_pkey ON clean.map_wiki_series IS 'Clave primaria que garantiza que cada ticker procedente de WIKI aparece una sola vez en la tabla de correspondencias.';


--
-- Name: market_calendar market_calendar_pkey; Type: CONSTRAINT; Schema: control; Owner: -
--

ALTER TABLE ONLY control.market_calendar
    ADD CONSTRAINT market_calendar_pkey PRIMARY KEY (calendar_date);


--
-- Name: calendar_features calendar_features_pkey; Type: CONSTRAINT; Schema: model; Owner: -
--

ALTER TABLE ONLY model.calendar_features
    ADD CONSTRAINT calendar_features_pkey PRIMARY KEY (instrument_id, date);


--
-- Name: catalog_feature_families catalog_feature_families_family_code_key; Type: CONSTRAINT; Schema: model; Owner: -
--

ALTER TABLE ONLY model.catalog_feature_families
    ADD CONSTRAINT catalog_feature_families_family_code_key UNIQUE (family_code);


--
-- Name: catalog_feature_families catalog_feature_families_pkey; Type: CONSTRAINT; Schema: model; Owner: -
--

ALTER TABLE ONLY model.catalog_feature_families
    ADD CONSTRAINT catalog_feature_families_pkey PRIMARY KEY (family_id);


--
-- Name: catalog_feature_instruments catalog_feature_instruments_pkey; Type: CONSTRAINT; Schema: model; Owner: -
--

ALTER TABLE ONLY model.catalog_feature_instruments
    ADD CONSTRAINT catalog_feature_instruments_pkey PRIMARY KEY (feature_id, instrument_id);


--
-- Name: catalog_features catalog_features_code_key; Type: CONSTRAINT; Schema: model; Owner: -
--

ALTER TABLE ONLY model.catalog_features
    ADD CONSTRAINT catalog_features_code_key UNIQUE (code);


--
-- Name: catalog_features catalog_features_pkey; Type: CONSTRAINT; Schema: model; Owner: -
--

ALTER TABLE ONLY model.catalog_features
    ADD CONSTRAINT catalog_features_pkey PRIMARY KEY (feature_id);


--
-- Name: fred_vix_vxv_ratio fred_vix_vxv_ratio_pkey; Type: CONSTRAINT; Schema: model; Owner: -
--

ALTER TABLE ONLY model.fred_vix_vxv_ratio
    ADD CONSTRAINT fred_vix_vxv_ratio_pkey PRIMARY KEY (instrument_id, date);


--
-- Name: fredyahoo_variance_risk_premium_aprox fredyahoo_variance_risk_premium_aprox_pkey; Type: CONSTRAINT; Schema: model; Owner: -
--

ALTER TABLE ONLY model.fredyahoo_variance_risk_premium_aprox
    ADD CONSTRAINT fredyahoo_variance_risk_premium_aprox_pkey PRIMARY KEY (instrument_id, date);


--
-- Name: catalog_instruments instruments_pkey; Type: CONSTRAINT; Schema: model; Owner: -
--

ALTER TABLE ONLY model.catalog_instruments
    ADD CONSTRAINT instruments_pkey PRIMARY KEY (instrument_id);


--
-- Name: catalog_instruments instruments_source_identifier_unique; Type: CONSTRAINT; Schema: model; Owner: -
--

ALTER TABLE ONLY model.catalog_instruments
    ADD CONSTRAINT instruments_source_identifier_unique UNIQUE (source, source_identifier);


--
-- Name: fred_dgs10_change pk_fred_dgs10_change; Type: CONSTRAINT; Schema: model; Owner: -
--

ALTER TABLE ONLY model.fred_dgs10_change
    ADD CONSTRAINT pk_fred_dgs10_change PRIMARY KEY (instrument_id, date);


--
-- Name: fred_t10y2y pk_fred_t10y2y; Type: CONSTRAINT; Schema: model; Owner: -
--

ALTER TABLE ONLY model.fred_t10y2y
    ADD CONSTRAINT pk_fred_t10y2y PRIMARY KEY (instrument_id, date);


--
-- Name: fred_t10y2y_change pk_fred_t10y2y_change; Type: CONSTRAINT; Schema: model; Owner: -
--

ALTER TABLE ONLY model.fred_t10y2y_change
    ADD CONSTRAINT pk_fred_t10y2y_change PRIMARY KEY (instrument_id, date);


--
-- Name: fred_vix_change pk_fred_vix_change; Type: CONSTRAINT; Schema: model; Owner: -
--

ALTER TABLE ONLY model.fred_vix_change
    ADD CONSTRAINT pk_fred_vix_change PRIMARY KEY (instrument_id, date);


--
-- Name: fred_vix_zscore pk_fred_vix_zscore; Type: CONSTRAINT; Schema: model; Owner: -
--

ALTER TABLE ONLY model.fred_vix_zscore
    ADD CONSTRAINT pk_fred_vix_zscore PRIMARY KEY (instrument_id, date);


--
-- Name: yahoo_log_returns pk_model_log_returns; Type: CONSTRAINT; Schema: model; Owner: -
--

ALTER TABLE ONLY model.yahoo_log_returns
    ADD CONSTRAINT pk_model_log_returns PRIMARY KEY (instrument_id, date);


--
-- Name: CONSTRAINT pk_model_log_returns ON yahoo_log_returns; Type: COMMENT; Schema: model; Owner: -
--

COMMENT ON CONSTRAINT pk_model_log_returns ON model.yahoo_log_returns IS 'Clave primaria compuesta que garantiza una única observación por instrumento y fecha.';


--
-- Name: wiki_breadth_daily pk_wiki_breadth_daily; Type: CONSTRAINT; Schema: model; Owner: -
--

ALTER TABLE ONLY model.wiki_breadth_daily
    ADD CONSTRAINT pk_wiki_breadth_daily PRIMARY KEY (date);


--
-- Name: wiki_breadth_equal_weight pk_wiki_breadth_equal_weight_new; Type: CONSTRAINT; Schema: model; Owner: -
--

ALTER TABLE ONLY model.wiki_breadth_equal_weight
    ADD CONSTRAINT pk_wiki_breadth_equal_weight_new PRIMARY KEY (instrument_id, date);


--
-- Name: wiki_breadth_traded_value pk_wiki_breadth_traded_value_new; Type: CONSTRAINT; Schema: model; Owner: -
--

ALTER TABLE ONLY model.wiki_breadth_traded_value
    ADD CONSTRAINT pk_wiki_breadth_traded_value_new PRIMARY KEY (instrument_id, date);


--
-- Name: wiki_breadth_trin_wma pk_wiki_breadth_trin_wma; Type: CONSTRAINT; Schema: model; Owner: -
--

ALTER TABLE ONLY model.wiki_breadth_trin_wma
    ADD CONSTRAINT pk_wiki_breadth_trin_wma PRIMARY KEY (instrument_id, date);


--
-- Name: wiki_daily_returns pk_wiki_daily_returns; Type: CONSTRAINT; Schema: model; Owner: -
--

ALTER TABLE ONLY model.wiki_daily_returns
    ADD CONSTRAINT pk_wiki_daily_returns PRIMARY KEY (ticker, date);


--
-- Name: wiki_return_dispersion pk_wiki_return_dispersion; Type: CONSTRAINT; Schema: model; Owner: -
--

ALTER TABLE ONLY model.wiki_return_dispersion
    ADD CONSTRAINT pk_wiki_return_dispersion PRIMARY KEY (instrument_id, date);


--
-- Name: yahoo_returns pk_work_returns; Type: CONSTRAINT; Schema: model; Owner: -
--

ALTER TABLE ONLY model.yahoo_returns
    ADD CONSTRAINT pk_work_returns PRIMARY KEY (instrument_id, date);


--
-- Name: CONSTRAINT pk_work_returns ON yahoo_returns; Type: COMMENT; Schema: model; Owner: -
--

COMMENT ON CONSTRAINT pk_work_returns ON model.yahoo_returns IS 'Clave primaria compuesta por instrument_id y date. Impide duplicar registros de un mismo instrumento y sesión bursátil.';


--
-- Name: yahoo_bull_bear_volume pk_yahoo_bull_bear_volume; Type: CONSTRAINT; Schema: model; Owner: -
--

ALTER TABLE ONLY model.yahoo_bull_bear_volume
    ADD CONSTRAINT pk_yahoo_bull_bear_volume PRIMARY KEY (instrument_id, date);


--
-- Name: yahoo_downside_variation_ratio pk_yahoo_downside_variation_ratio; Type: CONSTRAINT; Schema: model; Owner: -
--

ALTER TABLE ONLY model.yahoo_downside_variation_ratio
    ADD CONSTRAINT pk_yahoo_downside_variation_ratio PRIMARY KEY (instrument_id, date);


--
-- Name: yahoo_etf_breadth_sma pk_yahoo_etf_breadth_sma_new; Type: CONSTRAINT; Schema: model; Owner: -
--

ALTER TABLE ONLY model.yahoo_etf_breadth_sma
    ADD CONSTRAINT pk_yahoo_etf_breadth_sma_new PRIMARY KEY (instrument_id, date);


--
-- Name: yahoo_hyg_ief_ratio pk_yahoo_hyg_ief_ratio; Type: CONSTRAINT; Schema: model; Owner: -
--

ALTER TABLE ONLY model.yahoo_hyg_ief_ratio
    ADD CONSTRAINT pk_yahoo_hyg_ief_ratio PRIMARY KEY (instrument_id, date);


--
-- Name: yahoo_long_term_volatility pk_yahoo_long_term_volatility; Type: CONSTRAINT; Schema: model; Owner: -
--

ALTER TABLE ONLY model.yahoo_long_term_volatility
    ADD CONSTRAINT pk_yahoo_long_term_volatility PRIMARY KEY (instrument_id, date);


--
-- Name: yahoo_lqd_ief_ratio pk_yahoo_lqd_ief_ratio; Type: CONSTRAINT; Schema: model; Owner: -
--

ALTER TABLE ONLY model.yahoo_lqd_ief_ratio
    ADD CONSTRAINT pk_yahoo_lqd_ief_ratio PRIMARY KEY (instrument_id, date);


--
-- Name: yahoo_relative_volume pk_yahoo_relative_volume; Type: CONSTRAINT; Schema: model; Owner: -
--

ALTER TABLE ONLY model.yahoo_relative_volume
    ADD CONSTRAINT pk_yahoo_relative_volume PRIMARY KEY (instrument_id, date);


--
-- Name: yahoo_return_vix_interaction pk_yahoo_return_vix_interaction; Type: CONSTRAINT; Schema: model; Owner: -
--

ALTER TABLE ONLY model.yahoo_return_vix_interaction
    ADD CONSTRAINT pk_yahoo_return_vix_interaction PRIMARY KEY (instrument_id, date);


--
-- Name: yahoo_rsi pk_yahoo_rsi_new; Type: CONSTRAINT; Schema: model; Owner: -
--

ALTER TABLE ONLY model.yahoo_rsi
    ADD CONSTRAINT pk_yahoo_rsi_new PRIMARY KEY (instrument_id, date);


--
-- Name: yahoo_rsp_spy_ratio pk_yahoo_rsp_spy_ratio; Type: CONSTRAINT; Schema: model; Owner: -
--

ALTER TABLE ONLY model.yahoo_rsp_spy_ratio
    ADD CONSTRAINT pk_yahoo_rsp_spy_ratio PRIMARY KEY (instrument_id, date);


--
-- Name: yahoo_sectoral_return_dispersion pk_yahoo_sectoral_return_dispersion; Type: CONSTRAINT; Schema: model; Owner: -
--

ALTER TABLE ONLY model.yahoo_sectoral_return_dispersion
    ADD CONSTRAINT pk_yahoo_sectoral_return_dispersion PRIMARY KEY (instrument_id, date);


--
-- Name: yahoo_sma_distance pk_yahoo_sma_distance; Type: CONSTRAINT; Schema: model; Owner: -
--

ALTER TABLE ONLY model.yahoo_sma_distance
    ADD CONSTRAINT pk_yahoo_sma_distance PRIMARY KEY (instrument_id, date);


--
-- Name: yahoo_sma_distance_volatility_adjusted pk_yahoo_sma_distance_volatility_adjusted; Type: CONSTRAINT; Schema: model; Owner: -
--

ALTER TABLE ONLY model.yahoo_sma_distance_volatility_adjusted
    ADD CONSTRAINT pk_yahoo_sma_distance_volatility_adjusted PRIMARY KEY (instrument_id, date);


--
-- Name: yahoo_spy_gld_corr pk_yahoo_spy_gld_corr; Type: CONSTRAINT; Schema: model; Owner: -
--

ALTER TABLE ONLY model.yahoo_spy_gld_corr
    ADD CONSTRAINT pk_yahoo_spy_gld_corr PRIMARY KEY (instrument_id, date);


--
-- Name: yahoo_spy_tlt_corr pk_yahoo_spy_tlt_corr; Type: CONSTRAINT; Schema: model; Owner: -
--

ALTER TABLE ONLY model.yahoo_spy_tlt_corr
    ADD CONSTRAINT pk_yahoo_spy_tlt_corr PRIMARY KEY (instrument_id, date);


--
-- Name: yahoo_spy_uup_corr pk_yahoo_spy_uup_corr; Type: CONSTRAINT; Schema: model; Owner: -
--

ALTER TABLE ONLY model.yahoo_spy_uup_corr
    ADD CONSTRAINT pk_yahoo_spy_uup_corr PRIMARY KEY (instrument_id, date);


--
-- Name: yahoo_vix9d_vix_ratio pk_yahoo_vix9d_vix_ratio; Type: CONSTRAINT; Schema: model; Owner: -
--

ALTER TABLE ONLY model.yahoo_vix9d_vix_ratio
    ADD CONSTRAINT pk_yahoo_vix9d_vix_ratio PRIMARY KEY (instrument_id, date);


--
-- Name: yahoo_volatility_short_long_ratio pk_yahoo_volatility_short_long_ratio; Type: CONSTRAINT; Schema: model; Owner: -
--

ALTER TABLE ONLY model.yahoo_volatility_short_long_ratio
    ADD CONSTRAINT pk_yahoo_volatility_short_long_ratio PRIMARY KEY (instrument_id, date);


--
-- Name: wiki_breadth_ad_line wiki_breadth_ad_line_pk; Type: CONSTRAINT; Schema: model; Owner: -
--

ALTER TABLE ONLY model.wiki_breadth_ad_line
    ADD CONSTRAINT wiki_breadth_ad_line_pk PRIMARY KEY (instrument_id, date);


--
-- Name: wiki_breadth_advance_decline wiki_breadth_advance_decline_pk; Type: CONSTRAINT; Schema: model; Owner: -
--

ALTER TABLE ONLY model.wiki_breadth_advance_decline
    ADD CONSTRAINT wiki_breadth_advance_decline_pk PRIMARY KEY (instrument_id, date);


--
-- Name: wiki_breadth_mcclellan wiki_breadth_mcclellan_pk; Type: CONSTRAINT; Schema: model; Owner: -
--

ALTER TABLE ONLY model.wiki_breadth_mcclellan
    ADD CONSTRAINT wiki_breadth_mcclellan_pk PRIMARY KEY (instrument_id, date);


--
-- Name: wiki_breadth_nhnl wiki_breadth_nhnl_pkey; Type: CONSTRAINT; Schema: model; Owner: -
--

ALTER TABLE ONLY model.wiki_breadth_nhnl
    ADD CONSTRAINT wiki_breadth_nhnl_pkey PRIMARY KEY (instrument_id, date);


--
-- Name: yahoo_consumer_discretionary_staples yahoo_consumer_discretionary_staples_pkey; Type: CONSTRAINT; Schema: model; Owner: -
--

ALTER TABLE ONLY model.yahoo_consumer_discretionary_staples
    ADD CONSTRAINT yahoo_consumer_discretionary_staples_pkey PRIMARY KEY (instrument_id, date);


--
-- Name: yahoo_defensive_cyclical yahoo_defensive_cyclical_pkey; Type: CONSTRAINT; Schema: model; Owner: -
--

ALTER TABLE ONLY model.yahoo_defensive_cyclical
    ADD CONSTRAINT yahoo_defensive_cyclical_pkey PRIMARY KEY (instrument_id, date);


--
-- Name: yahoo_iwm_spy_ratio yahoo_iwm_spy_ratio_pkey; Type: CONSTRAINT; Schema: model; Owner: -
--

ALTER TABLE ONLY model.yahoo_iwm_spy_ratio
    ADD CONSTRAINT yahoo_iwm_spy_ratio_pkey PRIMARY KEY (instrument_id, date);


--
-- Name: yahoo_momentum yahoo_momentum_pkey; Type: CONSTRAINT; Schema: model; Owner: -
--

ALTER TABLE ONLY model.yahoo_momentum
    ADD CONSTRAINT yahoo_momentum_pkey PRIMARY KEY (instrument_id, date);


--
-- Name: yahoo_short_term_volatility yahoo_short_term_volatility_pkey; Type: CONSTRAINT; Schema: model; Owner: -
--

ALTER TABLE ONLY model.yahoo_short_term_volatility
    ADD CONSTRAINT yahoo_short_term_volatility_pkey PRIMARY KEY (instrument_id, date);


--
-- Name: yahoo_sma yahoo_sma_pkey; Type: CONSTRAINT; Schema: model; Owner: -
--

ALTER TABLE ONLY model.yahoo_sma
    ADD CONSTRAINT yahoo_sma_pkey PRIMARY KEY (instrument_id, date);


--
-- Name: daily_prices daily_prices_pkey; Type: CONSTRAINT; Schema: raw; Owner: -
--

ALTER TABLE ONLY raw.daily_prices
    ADD CONSTRAINT daily_prices_pkey PRIMARY KEY (instrument_id, price_date);


--
-- Name: CONSTRAINT daily_prices_pkey ON daily_prices; Type: COMMENT; Schema: raw; Owner: -
--

COMMENT ON CONSTRAINT daily_prices_pkey ON raw.daily_prices IS 'Garantiza una única observación por instrumento y fecha de sesión.';


--
-- Name: fred_downloads fred_downloads_content_sha256_key; Type: CONSTRAINT; Schema: raw; Owner: -
--

ALTER TABLE ONLY raw.fred_downloads
    ADD CONSTRAINT fred_downloads_content_sha256_key UNIQUE (content_sha256);


--
-- Name: CONSTRAINT fred_downloads_content_sha256_key ON fred_downloads; Type: COMMENT; Schema: raw; Owner: -
--

COMMENT ON CONSTRAINT fred_downloads_content_sha256_key ON raw.fred_downloads IS 'Unicidad sobre content_sha256.';


--
-- Name: fred_downloads fred_downloads_pkey; Type: CONSTRAINT; Schema: raw; Owner: -
--

ALTER TABLE ONLY raw.fred_downloads
    ADD CONSTRAINT fred_downloads_pkey PRIMARY KEY (download_id);


--
-- Name: CONSTRAINT fred_downloads_pkey ON fred_downloads; Type: COMMENT; Schema: raw; Owner: -
--

COMMENT ON CONSTRAINT fred_downloads_pkey ON raw.fred_downloads IS 'Clave primaria sobre download_id.';


--
-- Name: fred_observations fred_observations_pkey; Type: CONSTRAINT; Schema: raw; Owner: -
--

ALTER TABLE ONLY raw.fred_observations
    ADD CONSTRAINT fred_observations_pkey PRIMARY KEY (download_id, ordinal);


--
-- Name: CONSTRAINT fred_observations_pkey ON fred_observations; Type: COMMENT; Schema: raw; Owner: -
--

COMMENT ON CONSTRAINT fred_observations_pkey ON raw.fred_observations IS 'Clave primaria sobre download_id, ordinal.';


--
-- Name: fred_series fred_series_pkey; Type: CONSTRAINT; Schema: raw; Owner: -
--

ALTER TABLE ONLY raw.fred_series
    ADD CONSTRAINT fred_series_pkey PRIMARY KEY (series_id);


--
-- Name: CONSTRAINT fred_series_pkey ON fred_series; Type: COMMENT; Schema: raw; Owner: -
--

COMMENT ON CONSTRAINT fred_series_pkey ON raw.fred_series IS 'Clave primaria sobre series_id.';


--
-- Name: instruments instruments_pkey; Type: CONSTRAINT; Schema: raw; Owner: -
--

ALTER TABLE ONLY raw.instruments
    ADD CONSTRAINT instruments_pkey PRIMARY KEY (instrument_id);


--
-- Name: CONSTRAINT instruments_pkey ON instruments; Type: COMMENT; Schema: raw; Owner: -
--

COMMENT ON CONSTRAINT instruments_pkey ON raw.instruments IS 'Clave primaria que garantiza la identificación única de cada instrumento financiero mediante instrument_id.';


--
-- Name: instruments instruments_ticker_key; Type: CONSTRAINT; Schema: raw; Owner: -
--

ALTER TABLE ONLY raw.instruments
    ADD CONSTRAINT instruments_ticker_key UNIQUE (ticker);


--
-- Name: CONSTRAINT instruments_ticker_key ON instruments; Type: COMMENT; Schema: raw; Owner: -
--

COMMENT ON CONSTRAINT instruments_ticker_key ON raw.instruments IS 'Garantiza que cada símbolo de Yahoo Finance aparezca una sola vez en el catálogo de instrumentos.';


--
-- Name: wiki_downloads wiki_downloads_pkey; Type: CONSTRAINT; Schema: raw; Owner: -
--

ALTER TABLE ONLY raw.wiki_downloads
    ADD CONSTRAINT wiki_downloads_pkey PRIMARY KEY (download_id);


--
-- Name: CONSTRAINT wiki_downloads_pkey ON wiki_downloads; Type: COMMENT; Schema: raw; Owner: -
--

COMMENT ON CONSTRAINT wiki_downloads_pkey ON raw.wiki_downloads IS 'Clave primaria sobre download_id.';


--
-- Name: wiki_pages wiki_pages_pkey; Type: CONSTRAINT; Schema: raw; Owner: -
--

ALTER TABLE ONLY raw.wiki_pages
    ADD CONSTRAINT wiki_pages_pkey PRIMARY KEY (download_id, page_number);


--
-- Name: CONSTRAINT wiki_pages_pkey ON wiki_pages; Type: COMMENT; Schema: raw; Owner: -
--

COMMENT ON CONSTRAINT wiki_pages_pkey ON raw.wiki_pages IS 'Clave primaria sobre download_id, page_number.';


--
-- Name: wiki_prices wiki_prices_pkey; Type: CONSTRAINT; Schema: raw; Owner: -
--

ALTER TABLE ONLY raw.wiki_prices
    ADD CONSTRAINT wiki_prices_pkey PRIMARY KEY (download_id, page_number, ordinal);


--
-- Name: CONSTRAINT wiki_prices_pkey ON wiki_prices; Type: COMMENT; Schema: raw; Owner: -
--

COMMENT ON CONSTRAINT wiki_prices_pkey ON raw.wiki_prices IS 'Clave primaria sobre download_id, page_number, ordinal.';


--
-- Name: INDEX etl_audit_pkey; Type: COMMENT; Schema: clean; Owner: -
--

COMMENT ON INDEX clean.etl_audit_pkey IS 'Índice único B-tree asociado a la clave primaria de auditoría. Garantiza la unicidad de (run_id, instrument_id, price_date) y facilita las consultas por estas columnas.';


--
-- Name: etl_fred_observations_observation_date_idx; Type: INDEX; Schema: clean; Owner: -
--

CREATE INDEX etl_fred_observations_observation_date_idx ON clean.etl_fred_observations USING btree (observation_date);


--
-- Name: INDEX etl_fred_observations_observation_date_idx; Type: COMMENT; Schema: clean; Owner: -
--

COMMENT ON INDEX clean.etl_fred_observations_observation_date_idx IS 'Índice no único sobre observation_date.';


--
-- Name: INDEX etl_runs_pkey; Type: COMMENT; Schema: clean; Owner: -
--

COMMENT ON INDEX clean.etl_runs_pkey IS 'Índice único B-tree asociado a la clave primaria run_id. Garantiza la unicidad del identificador de ejecución ETL y facilita las búsquedas y relaciones referenciales con las tablas de datos procesados y control.';


--
-- Name: etl_wiki_prices_ticker_idx; Type: INDEX; Schema: clean; Owner: -
--

CREATE INDEX etl_wiki_prices_ticker_idx ON clean.etl_wiki_prices USING btree (ticker);


--
-- Name: INDEX etl_wiki_prices_ticker_idx; Type: COMMENT; Schema: clean; Owner: -
--

COMMENT ON INDEX clean.etl_wiki_prices_ticker_idx IS 'Índice no único sobre ticker.';


--
-- Name: INDEX fred_series_map_instrument_id_key; Type: COMMENT; Schema: clean; Owner: -
--

COMMENT ON INDEX clean.fred_series_map_instrument_id_key IS 'Índice único B-tree que respalda la restricción de unicidad sobre instrument_id y facilita las búsquedas por identificador interno.';


--
-- Name: INDEX fred_series_map_pkey; Type: COMMENT; Schema: clean; Owner: -
--

COMMENT ON INDEX clean.fred_series_map_pkey IS 'Índice único B-tree asociado a la clave primaria sobre series_id. Permite localizar eficientemente las correspondencias mediante el identificador de serie FRED.';


--
-- Name: INDEX instruments_pkey; Type: COMMENT; Schema: clean; Owner: -
--

COMMENT ON INDEX clean.instruments_pkey IS 'Índice único B-tree asociado a la clave primaria compuesta (source, instrument_id). Permite garantizar la unicidad y optimizar las búsquedas por la clave del instrumento.';


--
-- Name: INDEX wiki_series_map_instrument_id_key; Type: COMMENT; Schema: clean; Owner: -
--

COMMENT ON INDEX clean.wiki_series_map_instrument_id_key IS 'Índice único B-tree que respalda la restricción de unicidad sobre instrument_id y facilita las búsquedas por identificador interno.';


--
-- Name: INDEX wiki_series_map_pkey; Type: COMMENT; Schema: clean; Owner: -
--

COMMENT ON INDEX clean.wiki_series_map_pkey IS 'Índice único B-tree asociado a la clave primaria sobre ticker. Permite localizar eficientemente las correspondencias mediante el símbolo del instrumento de WIKI.';


--
-- Name: catalog_features_destination_params_uq; Type: INDEX; Schema: model; Owner: -
--

CREATE UNIQUE INDEX catalog_features_destination_params_uq ON model.catalog_features USING btree (destination_table, destination_column, parameters);


--
-- Name: idx_catalog_features_family; Type: INDEX; Schema: model; Owner: -
--

CREATE INDEX idx_catalog_features_family ON model.catalog_features USING btree (family_id);


--
-- Name: INDEX pk_model_log_returns; Type: COMMENT; Schema: model; Owner: -
--

COMMENT ON INDEX model.pk_model_log_returns IS 'Índice B-tree único sobre instrument_id y date, generado por la clave primaria.';


--
-- Name: INDEX pk_work_returns; Type: COMMENT; Schema: model; Owner: -
--

COMMENT ON INDEX model.pk_work_returns IS 'Índice B-tree único compuesto por instrument_id y date, asociado a la clave primaria de la tabla de retornos.';


--
-- Name: INDEX fred_downloads_content_sha256_key; Type: COMMENT; Schema: raw; Owner: -
--

COMMENT ON INDEX raw.fred_downloads_content_sha256_key IS 'Índice único sobre content_sha256.';


--
-- Name: INDEX instruments_pkey; Type: COMMENT; Schema: raw; Owner: -
--

COMMENT ON INDEX raw.instruments_pkey IS 'Índice único creado automáticamente para garantizar la clave primaria instrument_id y acelerar las búsquedas por identificador.';


--
-- Name: INDEX instruments_ticker_key; Type: COMMENT; Schema: raw; Owner: -
--

COMMENT ON INDEX raw.instruments_ticker_key IS 'Índice único sobre ticker.';


--
-- Name: ix_raw_fred_observations_observation_date; Type: INDEX; Schema: raw; Owner: -
--

CREATE INDEX ix_raw_fred_observations_observation_date ON raw.fred_observations USING btree (observation_date);


--
-- Name: INDEX ix_raw_fred_observations_observation_date; Type: COMMENT; Schema: raw; Owner: -
--

COMMENT ON INDEX raw.ix_raw_fred_observations_observation_date IS 'Índice no único sobre observation_date.';


--
-- Name: ix_raw_wiki_prices_ticker; Type: INDEX; Schema: raw; Owner: -
--

CREATE INDEX ix_raw_wiki_prices_ticker ON raw.wiki_prices USING btree (ticker);


--
-- Name: INDEX ix_raw_wiki_prices_ticker; Type: COMMENT; Schema: raw; Owner: -
--

COMMENT ON INDEX raw.ix_raw_wiki_prices_ticker IS 'Índice no único sobre ticker.';


--
-- Name: control_etl_audit etl_audit_run_id_fkey; Type: FK CONSTRAINT; Schema: clean; Owner: -
--

ALTER TABLE ONLY clean.control_etl_audit
    ADD CONSTRAINT etl_audit_run_id_fkey FOREIGN KEY (run_id) REFERENCES clean.control_etl_runs(run_id);


--
-- Name: CONSTRAINT etl_audit_run_id_fkey ON control_etl_audit; Type: COMMENT; Schema: clean; Owner: -
--

COMMENT ON CONSTRAINT etl_audit_run_id_fkey ON clean.control_etl_audit IS 'Clave foránea que vincula cada registro de auditoría con una ejecución existente en processed.control_etl_runs mediante run_id. Garantiza la integridad referencial y la trazabilidad de las operaciones ETL.';


--
-- Name: etl_daily_prices etl_daily_prices_instrument_fk; Type: FK CONSTRAINT; Schema: clean; Owner: -
--

ALTER TABLE ONLY clean.etl_daily_prices
    ADD CONSTRAINT etl_daily_prices_instrument_fk FOREIGN KEY (instrument_id) REFERENCES raw.instruments(instrument_id);


--
-- Name: etl_fred_observations etl_fred_observations_download_fk; Type: FK CONSTRAINT; Schema: clean; Owner: -
--

ALTER TABLE ONLY clean.etl_fred_observations
    ADD CONSTRAINT etl_fred_observations_download_fk FOREIGN KEY (download_id) REFERENCES raw.fred_downloads(download_id);


--
-- Name: etl_wiki_prices etl_wiki_prices_page_fk; Type: FK CONSTRAINT; Schema: clean; Owner: -
--

ALTER TABLE ONLY clean.etl_wiki_prices
    ADD CONSTRAINT etl_wiki_prices_page_fk FOREIGN KEY (download_id, page_number) REFERENCES raw.wiki_pages(download_id, page_number);


--
-- Name: catalog_feature_instruments catalog_feature_instruments_feature_fk; Type: FK CONSTRAINT; Schema: model; Owner: -
--

ALTER TABLE ONLY model.catalog_feature_instruments
    ADD CONSTRAINT catalog_feature_instruments_feature_fk FOREIGN KEY (feature_id) REFERENCES model.catalog_features(feature_id);


--
-- Name: catalog_feature_instruments catalog_feature_instruments_instrument_fk; Type: FK CONSTRAINT; Schema: model; Owner: -
--

ALTER TABLE ONLY model.catalog_feature_instruments
    ADD CONSTRAINT catalog_feature_instruments_instrument_fk FOREIGN KEY (instrument_id) REFERENCES model.catalog_instruments(instrument_id);


--
-- Name: catalog_features catalog_features_family_fk; Type: FK CONSTRAINT; Schema: model; Owner: -
--

ALTER TABLE ONLY model.catalog_features
    ADD CONSTRAINT catalog_features_family_fk FOREIGN KEY (family_id) REFERENCES model.catalog_feature_families(family_id);


--
-- Name: daily_prices daily_prices_instrument_fkey; Type: FK CONSTRAINT; Schema: raw; Owner: -
--

ALTER TABLE ONLY raw.daily_prices
    ADD CONSTRAINT daily_prices_instrument_fkey FOREIGN KEY (instrument_id) REFERENCES raw.instruments(instrument_id);


--
-- Name: CONSTRAINT daily_prices_instrument_fkey ON daily_prices; Type: COMMENT; Schema: raw; Owner: -
--

COMMENT ON CONSTRAINT daily_prices_instrument_fkey ON raw.daily_prices IS 'Garantiza que cada observación corresponda a un instrumento existente en raw.instruments. Impide eliminar un instrumento mientras tenga precios asociados.';


--
-- Name: fred_downloads fred_downloads_series_id_fkey; Type: FK CONSTRAINT; Schema: raw; Owner: -
--

ALTER TABLE ONLY raw.fred_downloads
    ADD CONSTRAINT fred_downloads_series_id_fkey FOREIGN KEY (series_id) REFERENCES raw.fred_series(series_id);


--
-- Name: CONSTRAINT fred_downloads_series_id_fkey ON fred_downloads; Type: COMMENT; Schema: raw; Owner: -
--

COMMENT ON CONSTRAINT fred_downloads_series_id_fkey ON raw.fred_downloads IS 'Referencia (series_id) a raw.fred_series (series_id). Opciones: {}.';


--
-- Name: fred_observations fred_observations_download_id_fkey; Type: FK CONSTRAINT; Schema: raw; Owner: -
--

ALTER TABLE ONLY raw.fred_observations
    ADD CONSTRAINT fred_observations_download_id_fkey FOREIGN KEY (download_id) REFERENCES raw.fred_downloads(download_id);


--
-- Name: CONSTRAINT fred_observations_download_id_fkey ON fred_observations; Type: COMMENT; Schema: raw; Owner: -
--

COMMENT ON CONSTRAINT fred_observations_download_id_fkey ON raw.fred_observations IS 'Referencia (download_id) a raw.fred_downloads (download_id). Opciones: {}.';


--
-- Name: wiki_pages wiki_pages_download_id_fkey; Type: FK CONSTRAINT; Schema: raw; Owner: -
--

ALTER TABLE ONLY raw.wiki_pages
    ADD CONSTRAINT wiki_pages_download_id_fkey FOREIGN KEY (download_id) REFERENCES raw.wiki_downloads(download_id);


--
-- Name: CONSTRAINT wiki_pages_download_id_fkey ON wiki_pages; Type: COMMENT; Schema: raw; Owner: -
--

COMMENT ON CONSTRAINT wiki_pages_download_id_fkey ON raw.wiki_pages IS 'Referencia (download_id) a raw.wiki_downloads (download_id). Opciones: {}.';


--
-- Name: wiki_prices wiki_prices_download_id_page_number_fkey; Type: FK CONSTRAINT; Schema: raw; Owner: -
--

ALTER TABLE ONLY raw.wiki_prices
    ADD CONSTRAINT wiki_prices_download_id_page_number_fkey FOREIGN KEY (download_id, page_number) REFERENCES raw.wiki_pages(download_id, page_number);


--
-- Name: CONSTRAINT wiki_prices_download_id_page_number_fkey ON wiki_prices; Type: COMMENT; Schema: raw; Owner: -
--

COMMENT ON CONSTRAINT wiki_prices_download_id_page_number_fkey ON raw.wiki_prices IS 'Referencia (download_id, page_number) a raw.wiki_pages (download_id, page_number). Opciones: {}.';


-- Metadatos de reproducción y muestras utilizadas
-- por cada corrección del proceso ETL.

CREATE TABLE clean.etl_manifests (
    run_id varchar PRIMARY KEY
        REFERENCES clean.control_etl_runs(run_id),
    details jsonb NOT NULL
);

CREATE TABLE clean.etl_rule_details (
    run_id varchar
        REFERENCES clean.control_etl_runs(run_id)
        DEFERRABLE INITIALLY DEFERRED,
    instrument_id integer NOT NULL,
    price_date date NOT NULL,
    details jsonb NOT NULL,
    PRIMARY KEY (run_id, instrument_id, price_date)
);


--
-- PostgreSQL database dump complete
--

