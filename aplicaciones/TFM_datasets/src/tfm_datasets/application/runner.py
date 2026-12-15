
"""Orquestación de M02, M03 y M04 con trazabilidad JSON y exportación CSV.

El flujo actual termina en el dataset de intervalos; no ejecuta entrenamiento,
SHAP, señales ni operaciones de inversión. Lee PostgreSQL, valida las series
completas y recorta después los predictores. Persiste diagnósticos y metadatos
en results/temp y datasets en results/datasets, bajo la raíz calculada desde
la ubicación de este archivo. Las consultas independientes no congelan la
base de datos durante la ejecución.
"""

from typing import Any
from datetime import date

from tfm_datasets.infrastructure.database.connection import DatabaseConnection
from tfm_datasets.modules.m02_data_access.catalog import FeatureCatalog
from tfm_datasets.modules.m03_data_validation.validator import DataValidator
from tfm_datasets.modules.m04_datasets.builder import SupervisedDatasetBuilder
from tfm_datasets.modules.m04_datasets.interval_builder import IntervalDatasetBuilder
from pathlib import Path
from tfm_datasets.paths import relative_path
from tfm_datasets.modules.m04_datasets.exporter import IntervalDatasetExporter

from tfm_datasets.domain.entities.temporal import TemporalConfiguration
from tfm_datasets.modules.m04_datasets.temporal_grid import MasterTemporalGridBuilder
from tfm_datasets.infrastructure.configuration.temporal_anchor import TemporalAnchorStore

class MotorTFMRunner:
    """Coordina servicios de consulta, diagnóstico y generación de datasets.

    Attributes:
        database (DatabaseConnection): Proveedor de conexiones PostgreSQL de lectura.
        catalog (FeatureCatalog): Consulta de características, series y calendario.
        validator (DataValidator): Diagnóstico y autorización de continuidad M03.
        dataset_builder (SupervisedDatasetBuilder): Selección y dataset diario.
        interval_builder (IntervalDatasetBuilder): Intervalos y objetivo normalizado.
        interval_exporter (IntervalDatasetExporter): Persistencia CSV por ejecución.
    """

    def __init__(self) -> None:
        """Instancia los servicios usados por el flujo sin conectar ni escribir archivos.

        Los servicios se guardan como atributos públicos de la instancia; no se carga
        el catálogo ni se valida la disponibilidad de PostgreSQL en este punto.
        """
        self.database = DatabaseConnection()
        self.catalog = FeatureCatalog(self.database)
        self.validator = DataValidator()
        self.dataset_builder = SupervisedDatasetBuilder()
        self.interval_builder = IntervalDatasetBuilder()
        self.interval_exporter = IntervalDatasetExporter()
        self.temporal_grid_builder = MasterTemporalGridBuilder()
        self.temporal_anchor_store = TemporalAnchorStore(
            Path(__file__).resolve().parents[3] / "config" / "temporal_anchor.json"
        )

    def initialize(self) -> list[dict[str, Any]]:
        """Comprueba PostgreSQL y exige un catálogo con al menos una característica.

        Returns:
            list[dict[str, Any]]: Catálogo con metadatos de familias, ordenado por
                family_id y feature_id según FeatureCatalog.load_catalog.

        Raises:
            RuntimeError: El catálogo unido con sus familias está vacío.
            ConnectionError: No se puede conectar con PostgreSQL.
            psycopg.Error: Falla una consulta o la gestión de la conexión.
        """

        self.database.test_connection()

        features = self.catalog.load_catalog()

        if not features:
            raise RuntimeError(
                "No hay características disponibles en el catálogo."
            )

        return features

    def get_available_instruments(self, feature_id: int) -> list[dict[str, Any]]:
        """Obtiene los instrumentos presentes en el destino de una característica.

        Args:
            feature_id (int): Identificador consultado en el catálogo.

        Returns:
            list[dict[str, Any]]: instrument_id, ticker, name, available_observations,
                first_date y last_date por instrumento, ordenados por ticker. El
                conteo incluye filas predictoras nulas. [] si no existe característica
                o no hay instrumentos coincidentes.

        Raises:
            ValueError: El destino de la característica no es válido.
            ConnectionError: No se puede conectar con PostgreSQL.
            psycopg.Error: Falla una consulta o la gestión de la conexión.
        """
        return self.catalog.list_available_instruments(feature_id)

    def validate_selection(
        self,
        feature_id: int,
        instrument_id: int,
    ) -> dict[str, Any]:
        """Exige que característica e instrumento estén disponibles conjuntamente.

        Args:
            feature_id (int): Identificador buscado en el catálogo con familias.
            instrument_id (int): Identificador buscado entre instrumentos del destino.

        Returns:
            dict[str, Any]: Claves feature e instrument con sus filas completas.
                No incluye el objetivo, que se valida por separado.

        Raises:
            ValueError: Característica inexistente, destino inválido o instrumento
                no disponible para esa característica.
            ConnectionError: No se puede conectar con PostgreSQL.
            psycopg.Error: Falla una consulta o la gestión de la conexión.
        """

        features = self.catalog.load_catalog()

        feature = next(
            (f for f in features if f["feature_id"] == feature_id),
            None,
        )

        if feature is None:
            raise ValueError("Característica no válida.")

        instruments = self.get_available_instruments(feature_id)

        instrument = next(
            (
                i for i in instruments
                if i["instrument_id"] == instrument_id
            ),
            None,
        )

        if instrument is None:
            raise ValueError(
                "Instrumento no disponible para esta característica."
            )

        return {
            "feature": feature,
            "instrument": instrument,
        }


    def extract_feature(
        self,
        feature_id: int,
        instrument_id: int,
    ) -> list[dict[str, Any]]:
        """Extrae la selección y contrasta su número de filas con el conteo disponible.

        Args:
            feature_id (int): Característica que se valida antes de extraer.
            instrument_id (int): Instrumento predictor seleccionado.

        Returns:
            list[dict[str, Any]]: Filas date y feature_value en orden de fecha,
                incluidos nulos. No realiza todavía el diagnóstico M03.

        Raises:
            ValueError: Selección inválida, destino inválido o discrepancia entre el
                conteo de disponibilidad y el número de filas extraídas. Las lecturas
                separadas pueden observar cambios concurrentes de la base de datos.
            ConnectionError: No se puede conectar con PostgreSQL.
            psycopg.Error: Falla una consulta o la gestión de la conexión.
        """

        selection = self.validate_selection(
            feature_id,
            instrument_id,
        )

        observations = self.catalog.extract_feature(
            feature_id,
            instrument_id,
        )

        expected = selection["instrument"]["available_observations"]

        if len(observations) != expected:
            raise ValueError(
                "Inconsistencia en el número de observaciones: "
                f"esperadas={expected}, extraídas={len(observations)}"
            )

        return observations


    def extract_prices(
        self,
        instrument_id: int,
        start_date: date | None=None,
        end_date: date | None=None,
    ) -> list[dict[str, Any]]:
        """Delega la lectura de cierres ajustados del instrumento objetivo.

        Args:
            instrument_id (int): Instrumento que aporta los precios.
            start_date (date | None): Límite inferior inclusivo; None sin límite.
            end_date (date | None): Límite superior inclusivo; None sin límite.

        Returns:
            list[dict[str, Any]]: Filas date y adjusted_close ordenadas por fecha,
                con sus nulos originales. No incorpora una sesión previa adicional.

        Raises:
            ConnectionError: No se puede conectar con PostgreSQL.
            psycopg.Error: Falla una consulta o la gestión de la conexión.
        """
        return self.catalog.extract_prices(
            instrument_id,
            start_date,
            end_date,
        )

    def extract_calendar(
        self,
        start_date: date | None=None,
        end_date: date | None=None,
    ) -> list[dict[str, Any]]:
        """Delega la lectura del calendario de control interpretado como NYSE.

        Args:
            start_date (date | None): Límite inferior inclusivo; None sin límite.
            end_date (date | None): Límite superior inclusivo; None sin límite.

        Returns:
            list[dict[str, Any]]: Filas date, status, session_type y verified
                ordenadas por fecha, sin filtrar por estado ni por mercado.

        Raises:
            ConnectionError: No se puede conectar con PostgreSQL.
            psycopg.Error: Falla una consulta o la gestión de la conexión.
        """
        return self.catalog.extract_calendar(
            start_date,
            end_date,
        )

    def validate_reference_instrument(
            self,
            reference_instrument_id: int,
    ) -> dict[str, Any]:
        """Exige un instrumento registrado con al menos una fila de precios fechada.

        Args:
            reference_instrument_id (int): Identificador del instrumento objetivo.

        Returns:
            dict[str, Any]: instrument_id, ticker, name, available_observations,
                first_date y last_date. El conteo incluye precios adjusted_close nulos:
                la validez de esos valores se comprueba posteriormente en M03.

        Raises:
            ValueError: No existe el instrumento o no tiene filas de precio fechadas.
            ConnectionError: No se puede conectar con PostgreSQL.
            psycopg.Error: Falla una consulta o la gestión de la conexión.
        """

        query = """
                SELECT i.instrument_id, \
                       i.ticker, \
                       i.name, \
                       COUNT(p.price_date) AS available_observations, \
                       MIN(p.price_date)   AS first_date, \
                       MAX(p.price_date)   AS last_date
                FROM raw.instruments AS i
                         LEFT JOIN clean.etl_daily_prices AS p
                                   ON i.instrument_id = p.instrument_id
                WHERE i.instrument_id = %s
                GROUP BY i.instrument_id, i.ticker, i.name \
                """

        from psycopg.rows import dict_row

        with self.database.connect() as conn:
            with conn.cursor(row_factory=dict_row) as cursor:
                cursor.execute(query, (reference_instrument_id,))
                instrument = cursor.fetchone()

        if instrument is None:
            raise ValueError(
                f"Instrumento de referencia inexistente: "
                f"{reference_instrument_id}"
            )

        if instrument["available_observations"] == 0:
            raise ValueError(
                "El instrumento de referencia no dispone de precios."
            )

        return instrument

    def run(
            self,
            feature_id: int,
            instrument_id: int,
            target_instrument_id: int,
            start_date: date | None = None,
            end_date: date | None = None,
            horizon_h: int = 5,
            temporal_configuration: TemporalConfiguration | None = None,
    ) -> dict[str, Any]:
        """Ejecuta el flujo completo disponible y escribe diagnóstico y dataset.

        Args:
            feature_id (int): Característica del catálogo para la variable predictora.
            instrument_id (int): Instrumento que aporta feature_value.
            target_instrument_id (int): Instrumento que aporta cierres y volatilidad;
                puede diferir del predictor.
            start_date (date | None): Límite inicial inclusivo. Aunque la firma
                permite None por defecto, la ejecución exige type(value) is date.
            end_date (date | None): Límite final inclusivo, no anterior a start_date;
                tampoco admite None, datetime ni cadenas en la ejecución.
            horizon_h (int): Horizonte positivo en transiciones de sesiones, por
                defecto 5; rechaza bool. Requiere h+1 sesiones por intervalo.
            temporal_configuration (TemporalConfiguration | None): Criterio de inicio.
                None utiliza NINGUNO. La referencia es la primera sesión del calendario
                guardada en config/temporal_anchor.json; no depende de la característica.

        Returns:
            dict[str, Any]: Resumen sin las filas completas: conteos feature_observations,
                price_observations, calendar_observations; execution_id; identificadores
                feature_instrument_id y target_instrument_id; validez y errores por
                M03, estado/autorización M03.5; conteos y fechas de selección M04.1 y
                dataset diario M04.2; horizonte, intervalos, objetivos válidos, datos
                inválidos y ruta m04_3_csv_path de M04.3. Un m04_3_valid verdadero indica
                construcción completada, no que todos los objetivos sean calculables.

        Raises:
            ValueError: Horizonte, selección o fechas inválidas; conteos inconsistentes;
                consolidación M03 fallida; calendario incompleto o desconocido;
                datos incompatibles con M04 o ausencia de intervalos completos.
            ConnectionError: No se puede conectar con PostgreSQL.
            psycopg.Error: Falla alguna lectura de la base de datos.
            OSError: Falla la persistencia JSON/CSV, incluido un CSV ya existente.
            KeyError: Los servicios devuelven registros sin claves requeridas.
            TypeError: Datos incompatibles con operaciones de validación o serialización.
            OverflowError: Un cálculo numérico excede el rango admitido.

        Notes:
            Genera execution_id con fecha/hora UTC y ocho caracteres de UUID. Lee los
            historiales completos y valida M03 antes del recorte temporal. Guarda el
            diagnóstico M03 antes de comprobar su éxito, por lo que un fallo posterior
            puede dejar registro JSON sin dataset. EWMA usa lambda=0.94 y el historial
            completo; los intervalos normalizan el retorno simple por sigma_inicio*sqrt(h).
            Tras exportar CSV, actualiza el JSON con M04. No hay transacción conjunta
            entre ambos archivos ni rollback de resultados si falla un paso posterior.
        """

        from datetime import date, datetime, timezone
        from uuid import uuid4

        if (
            not isinstance(horizon_h, int)
            or isinstance(horizon_h, bool)
            or horizon_h <= 0
        ):
            raise ValueError(
                "M04: horizon_h debe ser un entero positivo."
            )

        temporal_configuration = TemporalConfiguration() if temporal_configuration is None else temporal_configuration
        if not isinstance(temporal_configuration, TemporalConfiguration):
            raise ValueError("Configuración temporal no válida.")

        # 1. Validar característica, instrumento predictor
        # e instrumento objetivo.
        selection = self.validate_selection(
            feature_id,
            instrument_id,
        )

        target_instrument = self.validate_reference_instrument(
            target_instrument_id
        )

        # 2. Extraer datos mediante M02.
        observations = self.extract_feature(
            feature_id,
            instrument_id,
        )

        # Los precios corresponden exclusivamente al
        # instrumento objetivo seleccionado.
        prices = self.extract_prices(target_instrument_id)
        calendar = self.extract_calendar()

        # 3. Construir registro temporal de procedencia M02.
        record = self.register_data_provenance(
            selection,
            observations,
            prices,
            calendar,
            target_instrument_id,
        )

        # Identificar explícitamente ambos instrumentos.
        record["chapters"]["m02_data_access"]["target_instrument"] = {
            "instrument_id": target_instrument["instrument_id"],
            "ticker": target_instrument["ticker"],
        }

        # 4. Identificar la ejecución.
        execution_id = (
            datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
            + "_"
            + uuid4().hex[:8]
        )

        record["execution"]["execution_id"] = execution_id

        # 5. M03.1 — Validación de estructuras y tipos de datos.
        structure = self.validator.validate_structure(
            observations,
            prices,
            calendar,
        )

        validation_chapter = {
            "m03_1_structure": structure,
        }

        record["chapters"]["m03_data_validation"] = validation_chapter

        # 6. M03.2 — Validación de nulos, duplicados
        # y valores anómalos.
        values = None

        if structure["valid"]:
            values = self.validator.validate_values(
                observations,
                prices,
                calendar,
                selection["feature"]["parameters"],
                selection["feature"]["code"],
            )

            validation_chapter["m03_2_values"] = values

        # 7. M03.3 — Validación de cobertura
        # y alineación temporal.
        temporal = None

        if values is not None and values["valid"]:
            temporal = self.validator.validate_temporal_coverage(
                observations,
                prices,
                calendar,
            )

            validation_chapter["m03_3_temporal_coverage"] = temporal

        # 8. M03.4 — Verificación de coherencia
        # entre instrumentos y fechas.
        coherence = None

        if temporal is not None and temporal["valid"]:
            coherence = self.validator.validate_instrument_coherence(
                selection["instrument"],
                target_instrument,
                temporal,
            )

            validation_chapter["m03_4_instrument_coherence"] = coherence

        # 9. M03.5 — Consolidación de resultados de validación
        # y autorización de continuidad.
        consolidation = self.validator.consolidate_validations(
            structure,
            values,
            temporal,
            coherence,
        )

        validation_chapter["m03_5_consolidation"] = consolidation

        record["chapters"]["m04_temporal_grid"] = {
            "status": "PENDING", **temporal_configuration.to_dict(), "horizon_h": horizon_h,
        }
        # Conservar el diagnóstico aunque falle una validación.
        self.save_execution_record(record)

        if not consolidation["valid"]:
            failed = [
                module
                for module, status in consolidation["checks"].items()
                if status == "INVALID"
            ]

            not_executed = [
                module
                for module, status in consolidation["checks"].items()
                if status == "NOT_EXECUTED"
            ]

            raise ValueError(
                "M03.5 — Consolidación de resultados de validación "
                "y autorización de continuidad: NO SUPERADO. "
                f"Validaciones fallidas: {failed}. "
                f"Validaciones no ejecutadas: {not_executed}. "
                f"Errores detectados: {consolidation['total_errors']}. "
                f"Execution ID: {execution_id}"
            )

        try:
            # 10. M04.1 — Selección de variables predictoras.
            # Validación estricta del intervalo temporal.
            if (
                type(start_date) is not date
                or type(end_date) is not date
            ):
                raise ValueError(
                    "M04.1: las fechas deben ser objetos datetime.date "
                    "válidos. No se admiten cadenas ni valores nulos."
                )

            if start_date > end_date:
                raise ValueError(
                    "M04.1: la fecha inicial no puede ser posterior "
                    "a la fecha final."
                )

            # 10. Plantilla independiente de características e instrumentos.
            grid_calendar = [row for row in calendar if row["date"] <= end_date]
            if not grid_calendar or end_date > calendar[-1]["date"]:
                raise ValueError("Rejilla NYSE: el fin solicitado no está cubierto por el calendario.")
            anchor = self.temporal_anchor_store.resolve(grid_calendar)
            grid = self.temporal_grid_builder.build(
                grid_calendar, horizon_h, temporal_configuration, anchor,
            )
            requested_intervals = grid.select(start_date, end_date)
            grid_metadata = {
                **grid.metadata, "status": "PENDING",
                "requested_start": start_date.isoformat(), "requested_end": end_date.isoformat(),
                "requested_interval_count": len(requested_intervals),
                "excluded_outside_range": len(grid.intervals) - len(requested_intervals),
                "master_intervals": [i.key for i in grid.intervals],
            }
            record["chapters"]["m04_temporal_grid"] = grid_metadata
            if not requested_intervals:
                raise ValueError(
                    "M04: no hay intervalos completos compatibles con el criterio de inicio, "
                    f"H={horizon_h} y el rango seleccionado. Amplía el rango o revisa la selección."
                )

            # Fechas con predictor calculado y precio objetivo.
            feature_dates = {
                row["date"]
                for row in observations
                if row["feature_value"] is not None
            }

            price_dates = {
                row["date"]
                for row in prices
                if row["adjusted_close"] is not None
            }

            common_dates = feature_dates & price_dates

            if not common_dates:
                raise ValueError(
                    "M04.1: no existen fechas coincidentes entre "
                    "el instrumento predictor y el instrumento objetivo."
                )

            first_date = min(common_dates)
            last_date = max(common_dates)

            # 11. Aplicar la plantilla: excluir cobertura, nunca regenerar fronteras.
            selected_intervals = tuple(i for i in requested_intervals
                                       if first_date <= i.start and i.end <= last_date)
            grid_metadata.update({
                "selected_interval_count": len(selected_intervals),
                "excluded_outside_coverage": len(requested_intervals) - len(selected_intervals),
                "intervals": [i.key for i in selected_intervals],
            })
            if not selected_intervals:
                raise ValueError("M04: la característica y el objetivo no cubren ningún intervalo completo de la plantilla.")
            effective_start = max(start_date, first_date)
            effective_end = min(end_date, last_date)

            dataset_selection = self.dataset_builder.select_predictors(
                observations=observations,
                selection=selection,
                consolidation=consolidation,
                start_date=effective_start,
                end_date=effective_end,
            )

            # 11. M04.2 — Construcción del dataset diario.
            daily_dataset = self.dataset_builder.build_daily_dataset(
                predictors=dataset_selection["predictors"],
                prices=prices,
            )

            # Incorporar volatilidad EWMA (lambda=0.94) utilizando el historial
            # completo de precios del instrumento objetivo.
            daily_dataset = self.dataset_builder.add_ewma_volatility(
                daily_dataset=daily_dataset,
                prices=prices,
                decay=0.94,
            )

            # 12. M04 — Construcción del dataset de trabajo por intervalos.
            interval_rows = self.interval_builder.build_intervals(
                master_intervals=selected_intervals,
                daily_rows=daily_dataset["observations"],
                horizon_h=horizon_h,
                feature_id=feature_id,
            )

            if not interval_rows:
                raise ValueError(
                    "M04: no existen suficientes observaciones diarias "
                    f"para construir un intervalo completo de h={horizon_h}."
                )

            # M04.2.10 — Exportación del dataset de trabajo.
            project_root = Path(__file__).resolve().parents[3]

            csv_path = self.interval_exporter.export(
                interval_rows=interval_rows,
                feature_id=feature_id,
                feature_code=selection["feature"]["code"],
                target_ticker=target_instrument["ticker"],
                predictor_ticker=selection["instrument"]["ticker"],
                horizon_h=horizon_h,
                execution_id=execution_id,
                project_root=project_root,
            )

            # 12. M04 — Registro de la construcción del dataset diario.
            # Las señales y operaciones quedan fuera de este flujo.

            m04_chapter = {
                "m04_1_predictor_selection": dataset_selection["metadata"],
                "m04_2_daily_dataset": daily_dataset["metadata"],
                "m04_3_interval_dataset": {
                    "status": "VALID",
                    "feature_id": feature_id,
                    "horizon_h": horizon_h,
                    "interval_count": len(interval_rows),
                    "first_date": str(interval_rows[0]["fecha_inicio"]),
                    "last_date": str(interval_rows[-1]["fecha_fin"]),
                    "valid_targets": sum(
                        row["estado_objetivo"] == "VALIDO"
                        for row in interval_rows
                    ),
                    "invalid_targets": sum(
                        row["estado_objetivo"] != "VALIDO"
                        for row in interval_rows
                    ),
                    "invalid_data": sum(
                        row["estado_datos"] != "VALIDO"
                        for row in interval_rows
                    ),
                    "csv_path": relative_path(csv_path),
                },
            }

            grid_metadata["status"] = "VALID"
            record["chapters"]["m04_supervised_dataset"] = m04_chapter

            self.save_execution_record(record)

            # 14. Devolver resultados a la CLI.
            return {
                "feature_observations": len(observations),
                "price_observations": len(prices),
                "calendar_observations": len(calendar),
                "execution_id": execution_id,

                "feature_instrument_id": instrument_id,
                "target_instrument_id": target_instrument_id,

                # M03.1 — Validación de estructuras y tipos de datos.
                "m03_1_valid": structure["valid"],
                "m03_1_errors": len(structure["errors"]),

                # M03.2 — Validación de nulos, duplicados
                # y valores anómalos.
                "m03_2_valid": values["valid"],
                "m03_2_errors": len(values["errors"]),

                # M03.3 — Validación de cobertura
                # y alineación temporal.
                "m03_3_valid": temporal["valid"],
                "m03_3_errors": len(temporal["errors"]),

                # M03.4 — Verificación de coherencia
                # entre instrumentos y fechas.
                "m03_4_valid": coherence["valid"],
                "m03_4_errors": len(coherence["errors"]),

                # M03.5 — Consolidación de resultados de validación
                # y autorización de continuidad.
                "m03_5_valid": consolidation["valid"],
                "m03_5_status": consolidation["status"],
                "m03_5_total_errors": consolidation["total_errors"],
                "m03_5_authorized_next_module": (
                    consolidation["authorized_next_module"]
                ),

                # M04.1 — Selección de variables predictoras.
                "m04_1_valid": True,
                "m04_1_selected_observations": len(
                    dataset_selection["predictors"]
                ),
                "m04_1_start_date": str(start_date),
                "m04_1_end_date": str(end_date),

                # M04.2 — Construcción del dataset diario.
                "m04_2_valid": (
                    daily_dataset["metadata"]["status"] == "VALID"
                ),
                "m04_2_daily_observations": len(
                    daily_dataset["observations"]
                ),
                "m04_2_first_date": (
                    daily_dataset["metadata"]["first_date"]
                ),
                "m04_2_last_date": (
                    daily_dataset["metadata"]["last_date"]
                ),
                # M04.3 — Dataset de trabajo por intervalos.
                "m04_temporal_grid": grid_metadata,
                "m04_3_valid": True,
                "m04_3_horizon_h": horizon_h,
                "m04_3_interval_count": len(interval_rows),
                "m04_3_valid_targets": sum(
                    row["estado_objetivo"] == "VALIDO"
                    for row in interval_rows
                ),
                "m04_3_invalid_data": sum(
                    row["estado_datos"] != "VALIDO"
                    for row in interval_rows
                ),
                "m04_3_csv_path": relative_path(csv_path),
            }
        except Exception as exc:
            record["chapters"]["m04_temporal_grid"].update({
                "status": "INVALID", "error": str(exc), "error_type": type(exc).__name__,
            })
            self.save_execution_record(record)
            if isinstance(exc, ValueError):
                raise ValueError(f"{exc} Execution ID: {execution_id}") from exc
            raise

    def register_data_provenance(
            self,
            selection: dict[str, Any],
            observations: list[dict[str, Any]],
            prices: list[dict[str, Any]],
            calendar: list[dict[str, Any]],
            reference_instrument_id: int,
    ) -> dict[str, Any]:
        """Construye en memoria el capítulo M02 y las huellas de los datos extraídos.

        Args:
            selection (dict[str, Any]): feature con feature_id, code, parameters,
                source_table, destination_table y destination_column; instrument con
                instrument_id y ticker.
            observations (list[dict[str, Any]]): Serie predictora con date.
            prices (list[dict[str, Any]]): Serie objetivo con date.
            calendar (list[dict[str, Any]]): Calendario con date.
            reference_instrument_id (int): Identificador asociado a la fuente de precios.

        Returns:
            dict[str, Any]: execution.started_at en ISO UTC y chapters.m02_data_access
                con feature, instrument y data_sources. Cada fuente incluye records,
                sha256 y fechas de primera/última fila (None si está vacía); precios
                y calendario incluyen tabla y precios el identificador de referencia.
                No añade execution_id ni escribe archivos. Las fechas extremas
                proceden del orden recibido, no de un cálculo min/max.

        Raises:
            KeyError: Faltan metadatos o fechas requeridas.
            ValueError: La serialización para el hash encuentra NaN, infinito o ciclos.
            TypeError: Los datos no pueden serializarse con las reglas del hash.

        Notes:
            La huella conserva el orden de filas y no prueba que PostgreSQL permaneciera
            invariable entre consultas. Los metadatos anidados no se copian profundamente.
        """

        from datetime import datetime, timezone

        feature = selection["feature"]
        instrument = selection["instrument"]

        return {
            "execution": {
                "started_at": datetime.now(timezone.utc).isoformat()
            },
            "chapters": {
                "m02_data_access": {
                    "feature": {
                        "feature_id": feature["feature_id"],
                        "code": feature["code"],
                        "parameters": feature["parameters"],
                        "source_table": feature["source_table"],
                        "destination_table": feature["destination_table"],
                        "destination_column": feature["destination_column"],
                    },
                    "instrument": {
                        "instrument_id": instrument["instrument_id"],
                        "ticker": instrument["ticker"],
                    },
                    "data_sources": {
                        "feature": {
                            "records": len(observations),
                            "sha256": self.calculate_data_hash(observations),
                            "first_date": (
                                str(observations[0]["date"])
                                if observations else None
                            ),
                            "last_date": (
                                str(observations[-1]["date"])
                                if observations else None
                            ),
                        },
                        "prices": {
                            "table": "clean.etl_daily_prices",
                            "records": len(prices),
                            "sha256": self.calculate_data_hash(prices),
                            "first_date": (
                                str(prices[0]["date"])
                                if prices else None
                            ),
                            "last_date": (
                                str(prices[-1]["date"])
                                if prices else None
                            ),
                            "reference_instrument_id": reference_instrument_id,
                        },
                        "calendar": {
                            "table": "control.market_calendar",
                            "records": len(calendar),
                            "sha256": self.calculate_data_hash(calendar),
                            "first_date": (
                                str(calendar[0]["date"])
                                if calendar else None
                            ),
                            "last_date": (
                                str(calendar[-1]["date"])
                                if calendar else None
                            ),
                        },
                    },
                }
            },
        }

    def save_execution_record(self, record: dict[str, Any]) -> None:
        """Escribe y reemplaza el registro JSON de una ejecución mediante un temporal.

        Args:
            record (dict[str, Any]): Registro con execution.execution_id, utilizado
                directamente como componente del nombre; se presupone un identificador
                seguro generado por run. No lo valida ni lo sanea.

        Raises:
            KeyError: Falta execution o execution_id.
            OSError: No se puede crear, escribir, reemplazar o eliminar el temporal.
            ValueError: El registro contiene referencias circulares al serializar.
            TypeError: El registro contiene claves no serializables como JSON.

        Notes:
            Guarda results/temp/{execution_id}.json bajo la raíz derivada de __file__.
            Escribe UTF-8, indentación de cuatro espacios, Unicode sin escapes,
            default=str y un salto final. Usa .json.tmp y Path.replace, sobrescribiendo
            el registro de esa ejecución; finally intenta borrar el temporal. No
            bloquea escrituras concurrentes ni fuerza fsync; un error de limpieza
            puede reemplazar la excepción original. El JSON permite NaN por defecto.
        """

        import json
        from pathlib import Path

        execution_id = record["execution"]["execution_id"]

        project_root = Path(__file__).resolve().parents[3]
        output_dir = project_root / "results" / "temp"
        output_dir.mkdir(parents=True, exist_ok=True)

        output_file = output_dir / f"{execution_id}.json"
        temporary_file = output_dir / f"{execution_id}.json.tmp"

        try:
            with temporary_file.open("w", encoding="utf-8") as file:
                json.dump(
                    record,
                    file,
                    ensure_ascii=False,
                    indent=4,
                    default=str,
                )
                file.write("\n")

            temporary_file.replace(output_file)

        finally:
            temporary_file.unlink(missing_ok=True)


    @staticmethod
    def calculate_data_hash(data: list[dict[str, Any]]) -> str:
        """Calcula SHA-256 de una serialización JSON determinista para los datos dados.

        Args:
            data (list[dict[str, Any]]): Filas cuyo orden se conserva. Las claves de
                diccionarios se ordenan; los valores no soportados se convierten con str.

        Returns:
            str: Huella hexadecimal de 64 caracteres del JSON UTF-8, sin espacios
                separadores y con Unicode sin escapes. Cambiar el orden de filas
                cambia la huella; el orden original de claves no influye.

        Raises:
            ValueError: Hay NaN, infinito o referencias circulares (allow_nan=False).
            TypeError: Claves incompatibles con JSON o no ordenables entre sí.

        Notes:
            La reproducibilidad requiere representaciones str estables para los tipos
            no nativos; no es una normalización semántica universal de objetos Python.
        """

        import hashlib
        import json

        serialized = json.dumps(
            data,
            sort_keys=True,
            ensure_ascii=False,
            separators=(",", ":"),
            default=str,
            allow_nan=False,
        )

        return hashlib.sha256(
            serialized.encode("utf-8")
        ).hexdigest()


    def get_available_target_instruments(self) -> list[dict[str, Any]]:
        """Lista instrumentos registrados con cierres ajustados no nulos.

        Returns:
            list[dict[str, Any]]: Filas ordenadas por ticker con instrument_id, ticker,
                name, available_observations, first_date y last_date. Las estadísticas
                solo incluyen adjusted_close no nulos y COUNT cuenta fechas no nulas.
                No exige precios positivos ni finitos; M03 los diagnostica después.

        Raises:
            ConnectionError: No se puede conectar con PostgreSQL.
            psycopg.Error: Falla una consulta o la gestión de la conexión.
        """

        from psycopg.rows import dict_row

        query = """
            SELECT
                i.instrument_id,
                i.ticker,
                i.name,
                COUNT(p.price_date) AS available_observations,
                MIN(p.price_date) AS first_date,
                MAX(p.price_date) AS last_date
            FROM raw.instruments AS i
            INNER JOIN clean.etl_daily_prices AS p
                ON p.instrument_id = i.instrument_id
            WHERE p.adjusted_close IS NOT NULL
            GROUP BY i.instrument_id, i.ticker, i.name
            HAVING COUNT(p.price_date) > 0
            ORDER BY i.ticker
        """

        with self.database.connect() as conn:
            with conn.cursor(row_factory=dict_row) as cursor:
                cursor.execute(query)
                return cursor.fetchall()


