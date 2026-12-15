
"""M04 — Generación masiva de datasets mediante configuraciones CSV.

Este módulo permite ejecutar secuencialmente múltiples configuraciones
experimentales reutilizando el flujo de generación individual del motor TFM.

Responsabilidades:
    - Lectura e interpretación del archivo CSV de configuraciones.
    - Validación estructural y semántica de las configuraciones.
    - Resolución de instrumentos mediante el catálogo existente.
    - Ejecución independiente de cada configuración.
    - Gestión de errores y detección de duplicados.
    - Persistencia de resultados y trazabilidad del lote.

No modifica los cálculos financieros, las validaciones M03, la construcción
de intervalos ni los procedimientos de exportación individual existentes.
"""

from __future__ import annotations

import csv
import hashlib
import io
import json
import re

from collections import Counter
from dataclasses import dataclass
from datetime import date, datetime, timezone
from enum import Enum
from pathlib import Path
from time import perf_counter
from typing import Any, Callable, ClassVar, TYPE_CHECKING
from uuid import uuid4

from tfm_datasets.paths import resolve_path, relative_path
from tfm_datasets.domain.entities.temporal import TemporalConfiguration

from psycopg import InterfaceError, OperationalError


if TYPE_CHECKING:
    from tfm_datasets.application.runner import MotorTFMRunner


# ============================================================
# ESTADOS DE EJECUCIÓN
# ============================================================


class BatchStatus(str, Enum):
    """Representa el estado final de una configuración del lote."""

    SUCCESS = "SUCCESS"
    INVALID_CONFIGURATION = "INVALID_CONFIGURATION"
    DUPLICATE = "DUPLICATE"
    VALIDATION_FAILED = "VALIDATION_FAILED"
    EXECUTION_FAILED = "EXECUTION_FAILED"
    NOT_EXECUTED = "NOT_EXECUTED"


# ============================================================
# CONFIGURACIÓN INDIVIDUAL
# ============================================================


@dataclass(frozen=True)
class BatchConfiguration:
    """Representa una configuración experimental individual e inmutable.

    Attributes:
        feature_id (int):
            Identificador de la característica predictiva.
        feature_code (str):
            Código de la característica predictiva.
        predictor_ticker (str):
            Ticker del instrumento predictor.
        target_ticker (str):
            Ticker del instrumento objetivo.
        start_date (date):
            Fecha inicial inclusiva solicitada.
        end_date (date):
            Fecha final inclusiva solicitada.
        horizon_h (int):
            Horizonte del intervalo en sesiones bursátiles.
    """

    feature_id: int
    feature_code: str
    predictor_ticker: str
    target_ticker: str
    start_date: date
    end_date: date
    horizon_h: int
    temporal_configuration: TemporalConfiguration

    CSV_HEADERS: ClassVar[tuple[str, ...]] = (
        "ID",
        "Código",
        "Instrumento predictor",
        "Instrumento objetivo",
        "Desde",
        "Hasta",
        "H",
        "Intervalo",
        "N_intervalo",
    )

    def to_dict(self) -> dict[str, Any]:
        """Convierte la configuración en un diccionario serializable.

        Returns:
            dict[str, Any]:
                Configuración con nombres de atributos Python y fechas
                representadas mediante cadenas ISO 8601.
        """

        return {
            "feature_id": self.feature_id,
            "feature_code": self.feature_code,
            "predictor_ticker": self.predictor_ticker,
            "target_ticker": self.target_ticker,
            "start_date": self.start_date.isoformat(),
            "end_date": self.end_date.isoformat(),
            "horizon_h": self.horizon_h,
            "temporal_configuration": self.temporal_configuration.to_dict(),
        }

    def to_csv_row(self) -> dict[str, Any]:
        """Convierte la configuración al formato original del CSV.

        Returns:
            dict[str, Any]:
                Diccionario con los nueve encabezados del archivo
                de configuraciones.
        """

        return {
            "ID": self.feature_id,
            "Código": self.feature_code,
            "Instrumento predictor": self.predictor_ticker,
            "Instrumento objetivo": self.target_ticker,
            "Desde": self.start_date.isoformat(),
            "Hasta": self.end_date.isoformat(),
            "H": self.horizon_h,
            "Intervalo": int(self.temporal_configuration.criterion),
            "N_intervalo": self.temporal_configuration.value if self.temporal_configuration.value is not None else "",
        }


# ============================================================
# RESULTADO INDIVIDUAL
# ============================================================


@dataclass(frozen=True)
class BatchResult:
    """Representa el resultado individual de una fila del lote.

    Attributes:
        row_number (int):
            Número de línea inicial de la configuración en el CSV.
        raw_row (dict[str, str]):
            Valores originales de la fila, conservados para auditoría.
        status (BatchStatus):
            Estado final de la configuración.
        configuration (BatchConfiguration | None):
            Configuración interpretada, si pudo construirse.
        execution_id (str | None):
            Identificador individual generado por el motor.
        predictor_instrument_id (int | None):
            Identificador interno del instrumento predictor.
        target_instrument_id (int | None):
            Identificador interno del instrumento objetivo.
        csv_path (str | None):
            Ruta del dataset generado.
        interval_count (int | None):
            Número de intervalos construidos.
        valid_targets (int | None):
            Número de objetivos calculables.
        invalid_data (int | None):
            Número de intervalos con datos inválidos.
        m03_status (str | None):
            Estado de consolidación de las validaciones M03.
        error_type (str | None):
            Tipo de excepción producida.
        error_message (str | None):
            Descripción de la incidencia.
        duration_seconds (float):
            Duración de la ejecución individual.
    """

    row_number: int
    raw_row: dict[str, str]
    status: BatchStatus

    configuration: BatchConfiguration | None = None

    execution_id: str | None = None

    predictor_instrument_id: int | None = None
    target_instrument_id: int | None = None

    csv_path: str | None = None

    interval_count: int | None = None
    valid_targets: int | None = None
    invalid_data: int | None = None

    m03_status: str | None = None

    error_type: str | None = None
    error_message: str | None = None

    temporal_grid: dict | None = None
    duration_seconds: float = 0.0

    @property
    def successful(self) -> bool:
        """Indica si el dataset fue generado correctamente.

        Returns:
            bool:
                True exclusivamente para el estado SUCCESS.
        """

        return self.status == BatchStatus.SUCCESS

    @property
    def invalid_targets(self) -> int | None:
        """Calcula el número de objetivos no calculables.

        Returns:
            int | None:
                Diferencia entre intervalos y objetivos válidos,
                o None cuando no existen resultados disponibles.
        """

        if self.interval_count is None or self.valid_targets is None:
            return None

        return self.interval_count - self.valid_targets

    def to_dict(self) -> dict[str, Any]:
        """Construye la representación serializable del resultado.

        Returns:
            dict[str, Any]:
                Resultado completo para persistencia JSON.
        """

        return {
            "temporal_grid": self.temporal_grid,
            "row_number": self.row_number,
            "raw_row": dict(self.raw_row),
            "configuration": (
                self.configuration.to_dict()
                if self.configuration is not None
                else None
            ),
            "status": self.status.value,
            "execution_id": self.execution_id,
            "predictor_instrument_id": self.predictor_instrument_id,
            "target_instrument_id": self.target_instrument_id,
            "csv_path": relative_path(self.csv_path) if self.csv_path else None,
            "interval_count": self.interval_count,
            "valid_targets": self.valid_targets,
            "invalid_targets": self.invalid_targets,
            "invalid_data": self.invalid_data,
            "m03_status": self.m03_status,
            "error_type": self.error_type,
            "error_message": self.error_message,
            "duration_seconds": self.duration_seconds,
        }

    def to_csv_row(self) -> dict[str, Any]:
        """Construye una fila plana para el informe consolidado CSV.

        Returns:
            dict[str, Any]:
                Configuración original y resultados individuales.
        """

        row = {
            header: self.raw_row.get(header, "")
            for header in BatchConfiguration.CSV_HEADERS
        }

        row.update({
            "Fila CSV": self.row_number,
            "Estado": self.status.value,
            "Execution ID": self.execution_id,
            "ID predictor": self.predictor_instrument_id,
            "ID objetivo": self.target_instrument_id,
            "Ruta dataset": relative_path(self.csv_path) if self.csv_path else None,
            "Intervalos": self.interval_count,
            "Objetivos válidos": self.valid_targets,
            "Objetivos no calculables": self.invalid_targets,
            "Intervalos con datos inválidos": self.invalid_data,
            "Estado M03": self.m03_status,
            "Tipo error": self.error_type,
            "Mensaje error": self.error_message,
            "Duración segundos": self.duration_seconds,
        })

        return row


# ============================================================
# LECTOR DEL ARCHIVO CSV
# ============================================================


class BatchConfigurationReader:
    """Lee e interpreta archivos CSV de configuraciones experimentales.

    Admite archivos UTF-8 con o sin BOM y separadores de coma o punto
    y coma. Los encabezados son obligatorios y su orden es indiferente.

    Los errores estructurales invalidan el archivo completo. Los errores
    de interpretación de los valores se gestionan individualmente.
    """

    def __init__(self, csv_path: str | Path) -> None:
        """Inicializa el lector sin realizar operaciones de lectura.

        Args:
            csv_path (str | Path):
                Ruta del archivo CSV de configuraciones.
        """

        self.csv_path = resolve_path(csv_path)

        self.delimiter: str | None = None
        self.sha256: str | None = None
        self.source_bytes: bytes | None = None

    def read(self) -> list[tuple[int, dict[str, str]]]:
        """Lee y valida estructuralmente el archivo completo.

        Returns:
            list[tuple[int, dict[str, str]]]:
                Filas originales junto con sus números de línea.

        Raises:
            FileNotFoundError:
                El archivo no existe.
            ValueError:
                Extensión, codificación, encabezados o estructura
                incorrectos, o ausencia de configuraciones.
            OSError:
                El archivo no puede leerse.
        """

        if not self.csv_path.is_file():
            raise FileNotFoundError(
                f"Archivo CSV inexistente: {self.csv_path}"
            )

        if self.csv_path.suffix.lower() != ".csv":
            raise ValueError(
                "El archivo de configuraciones debe tener extensión .csv."
            )

        source_bytes = self.csv_path.read_bytes()

        self.source_bytes = source_bytes
        self.sha256 = hashlib.sha256(source_bytes).hexdigest()

        try:
            content = source_bytes.decode("utf-8-sig")
        except UnicodeDecodeError as exc:
            raise ValueError(
                "El archivo CSV debe utilizar codificación UTF-8."
            ) from exc

        if not content.strip():
            raise ValueError(
                "El archivo CSV está vacío."
            )

        self.delimiter = self._detect_delimiter(content)

        reader = csv.reader(
            io.StringIO(content, newline=""),
            delimiter=self.delimiter,
            strict=True,
        )

        rows: list[tuple[int, dict[str, str]]] = []

        try:
            headers = self._validate_headers(next(reader))

            while True:
                row_number = reader.line_num + 1

                try:
                    values = next(reader)
                except StopIteration:
                    break

                if not values or all(
                    not value.strip() for value in values
                ):
                    continue

                if len(values) != len(headers):
                    raise ValueError(
                        f"Fila {row_number}: número incorrecto de columnas. "
                        f"Esperadas={len(headers)}, "
                        f"encontradas={len(values)}."
                    )

                raw_row = dict(zip(headers, values))

                rows.append((row_number, raw_row))

        except csv.Error as exc:
            raise ValueError(
                f"Estructura CSV incorrecta: {exc}"
            ) from exc

        except StopIteration as exc:
            raise ValueError(
                "No se encontraron encabezados CSV."
            ) from exc

        if not rows:
            raise ValueError(
                "El archivo no contiene configuraciones experimentales."
            )

        return rows

    def _detect_delimiter(self, content: str) -> str:
        """Detecta el separador comprobando los encabezados esperados.

        Args:
            content (str):
                Contenido completo del archivo CSV.

        Returns:
            str:
                Separador de coma o punto y coma.

        Raises:
            ValueError:
                No puede determinarse un separador inequívoco.
        """

        candidates: list[str] = []

        for delimiter in (";", ","):
            try:
                reader = csv.reader(
                    io.StringIO(content, newline=""),
                    delimiter=delimiter,
                    strict=True,
                )

                headers = next(reader)

                self._validate_headers(headers)

                candidates.append(delimiter)

            except (ValueError, StopIteration, csv.Error):
                continue

        if len(candidates) != 1:
            raise ValueError(
                "No se ha podido identificar un separador CSV válido. "
                "Comprueba los nueve encabezados obligatorios y utiliza "
                "coma o punto y coma."
            )

        return candidates[0]

    @staticmethod
    def _validate_headers(headers: list[str]) -> list[str]:
        """Comprueba los encabezados del archivo CSV.

        Args:
            headers (list[str]):
                Encabezados originales.

        Returns:
            list[str]:
                Encabezados sin espacios exteriores.

        Raises:
            ValueError:
                Existen encabezados ausentes, adicionales o duplicados.
        """

        normalized = [
            "N_intervalo" if header.strip() == "N_Intervalo" else header.strip()
            for header in headers
        ]

        expected = set(BatchConfiguration.CSV_HEADERS)

        if len(normalized) != len(set(normalized)):
            raise ValueError(
                "El archivo contiene encabezados duplicados."
            )

        missing = expected - set(normalized)
        unexpected = set(normalized) - expected

        if missing or unexpected:
            raise ValueError(
                "Encabezados CSV incorrectos. "
                f"Ausentes={sorted(missing)}. "
                f"No esperados={sorted(unexpected)}."
            )

        return normalized

    def parse_row(
        self,
        raw_row: dict[str, str],
    ) -> BatchConfiguration:
        """Convierte una fila original en una configuración tipada.

        Args:
            raw_row (dict[str, str]):
                Valores originales de una fila del CSV.

        Returns:
            BatchConfiguration:
                Configuración experimental inmutable.

        Raises:
            ValueError:
                Algún campo está vacío o no puede interpretarse.
        """

        values = {
            header: raw_row.get(header, "").strip()
            for header in BatchConfiguration.CSV_HEADERS
        }

        for header, value in values.items():
            if not value and header != "N_intervalo":
                raise ValueError(
                    f"El campo '{header}' es obligatorio."
                )

        temporal = self._parse_temporal(values["Intervalo"], values["N_intervalo"])

        return BatchConfiguration(
            temporal_configuration=temporal,
            feature_id=self._parse_integer(
                values["ID"],
                "ID",
            ),
            feature_code=values["Código"],
            predictor_ticker=values["Instrumento predictor"],
            target_ticker=values["Instrumento objetivo"],
            start_date=self._parse_date(
                values["Desde"],
                "Desde",
            ),
            end_date=self._parse_date(
                values["Hasta"],
                "Hasta",
            ),
            horizon_h=self._parse_integer(
                values["H"],
                "H",
            ),
        )

    @staticmethod
    def _parse_temporal(criterion: str, value: str) -> TemporalConfiguration:
        """Valida cada fila; NINGUNO admite vacío o 0; FECHAAÑO conserva mm-dd."""
        if criterion not in {"0", "1", "2", "3", "4"}:
            raise ValueError("Intervalo debe ser 0, 1, 2, 3 o 4.")
        number = int(criterion)
        if number == 0:
            if value not in {"", "0"}:
                raise ValueError("N_intervalo debe estar vacío o ser 0 para Intervalo=0 (NINGUNO).")
            return TemporalConfiguration(0)
        if number == 4:
            return TemporalConfiguration(4, value)
        if not re.fullmatch(r"[0-9]+", value):
            raise ValueError("N_intervalo debe ser un entero para DIASEM, DIAMES o DIAAÑO.")
        return TemporalConfiguration(number, int(value))

    @staticmethod
    def _parse_integer(value: str, field: str) -> int:
        """Interpreta un campo como entero decimal positivo.

        Args:
            value (str):
                Valor textual original.
            field (str):
                Nombre del campo para los mensajes de error.

        Returns:
            int:
                Entero positivo.

        Raises:
            ValueError:
                El valor no es un entero decimal positivo.
        """

        if not re.fullmatch(r"[0-9]+", value):
            raise ValueError(
                f"El campo '{field}' debe ser un entero positivo."
            )

        number = int(value)

        if number <= 0:
            raise ValueError(
                f"El campo '{field}' debe ser mayor que cero."
            )

        return number

    @staticmethod
    def _parse_date(value: str, field: str) -> date:
        """Interpreta una fecha estrictamente en formato ISO.

        Args:
            value (str):
                Fecha textual.
            field (str):
                Nombre del campo.

        Returns:
            date:
                Fecha interpretada.

        Raises:
            ValueError:
                Formato incorrecto o fecha inexistente.
        """

        if not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", value):
            raise ValueError(
                f"El campo '{field}' debe utilizar formato YYYY-MM-DD."
            )

        try:
            return date.fromisoformat(value)

        except ValueError as exc:
            raise ValueError(
                f"Fecha inválida en el campo '{field}': {value}."
            ) from exc


# ============================================================
# VALIDADOR DE CONFIGURACIONES
# ============================================================


class BatchConfigurationValidator:
    """Valida configuraciones utilizando los servicios existentes.

    No realiza consultas SQL propias ni duplica las validaciones
    metodológicas de M03 y M04.
    """

    def __init__(
        self,
        runner: MotorTFMRunner,
        features: list[dict[str, Any]],
        target_instruments: list[dict[str, Any]],
    ) -> None:
        """Inicializa el validador mediante inyección de dependencias.

        Args:
            runner (MotorTFMRunner):
                Motor existente.
            features (list[dict[str, Any]]):
                Catálogo obtenido mediante runner.initialize().
            target_instruments (list[dict[str, Any]]):
                Instrumentos objetivo disponibles.
        """

        self.runner = runner

        self.features = {
            feature["feature_id"]: feature
            for feature in features
        }

        self.target_instruments = target_instruments

        self._predictor_cache: dict[
            int, list[dict[str, Any]]
        ] = {}

    def validate(
        self,
        configuration: BatchConfiguration,
    ) -> tuple[int, int]:
        """Valida una configuración y resuelve ambos instrumentos.

        Args:
            configuration (BatchConfiguration):
                Configuración experimental.

        Returns:
            tuple[int, int]:
                Identificadores del predictor y del objetivo.

        Raises:
            ValueError:
                Configuración incompatible con el catálogo o con
                las restricciones básicas del motor.
            ConnectionError:
                No se puede conectar con PostgreSQL.
            psycopg.Error:
                Falla una consulta del catálogo.
        """

        self._validate_feature(configuration)
        self._validate_dates(configuration)
        self._validate_horizon(configuration)

        predictor_id = self._validate_predictor(configuration)
        target_id = self._validate_target(configuration)

        return predictor_id, target_id

    def _validate_feature(
        self,
        configuration: BatchConfiguration,
    ) -> None:
        """Comprueba la correspondencia exacta entre ID y código.

        Args:
            configuration (BatchConfiguration):
                Configuración que se desea validar.

        Raises:
            ValueError:
                La característica no existe o su código no coincide.
        """

        feature = self.features.get(
            configuration.feature_id
        )

        if feature is None:
            raise ValueError(
                "Característica inexistente: "
                f"ID={configuration.feature_id}."
            )

        expected_code = feature["code"]

        if configuration.feature_code != expected_code:
            raise ValueError(
                "El ID y el código no identifican la misma característica. "
                f"ID={configuration.feature_id}, "
                f"código recibido={configuration.feature_code}, "
                f"código esperado={expected_code}."
            )

    def _validate_predictor(
        self,
        configuration: BatchConfiguration,
    ) -> int:
        """Resuelve el instrumento predictor mediante el motor.

        Args:
            configuration (BatchConfiguration):
                Configuración que contiene el ticker predictor.

        Returns:
            int:
                Identificador interno del instrumento predictor.

        Raises:
            ValueError:
                El instrumento no está disponible o es ambiguo.
        """

        feature_id = configuration.feature_id

        if feature_id not in self._predictor_cache:
            self._predictor_cache[feature_id] = (
                self.runner.get_available_instruments(
                    feature_id
                )
            )

        instruments = self._predictor_cache[feature_id]

        matches = [
            instrument
            for instrument in instruments
            if instrument["ticker"] == configuration.predictor_ticker
        ]

        if not matches:
            raise ValueError(
                "Instrumento predictor no disponible para "
                f"{configuration.feature_code}: "
                f"{configuration.predictor_ticker}."
            )

        if len(matches) != 1:
            raise ValueError(
                "Ticker predictor ambiguo: "
                f"{configuration.predictor_ticker}."
            )

        return int(matches[0]["instrument_id"])

    def _validate_target(
        self,
        configuration: BatchConfiguration,
    ) -> int:
        """Resuelve independientemente el instrumento objetivo.

        Args:
            configuration (BatchConfiguration):
                Configuración que contiene el ticker objetivo.

        Returns:
            int:
                Identificador interno del instrumento objetivo.

        Raises:
            ValueError:
                El instrumento objetivo no está disponible o es ambiguo.
        """

        matches = [
            instrument
            for instrument in self.target_instruments
            if instrument["ticker"] == configuration.target_ticker
        ]

        if not matches:
            raise ValueError(
                "Instrumento objetivo no disponible: "
                f"{configuration.target_ticker}."
            )

        if len(matches) != 1:
            raise ValueError(
                "Ticker objetivo ambiguo: "
                f"{configuration.target_ticker}."
            )

        return int(matches[0]["instrument_id"])

    @staticmethod
    def _validate_dates(
        configuration: BatchConfiguration,
    ) -> None:
        """Comprueba los tipos y el orden de las fechas solicitadas.

        La disponibilidad efectiva de ambas fechas se delega al
        método run() del motor existente.

        Args:
            configuration (BatchConfiguration):
                Configuración experimental.

        Raises:
            ValueError:
                Fechas inválidas o intervalo cronológico incorrecto.
        """

        if (
            type(configuration.start_date) is not date
            or type(configuration.end_date) is not date
        ):
            raise ValueError(
                "Las fechas deben ser objetos datetime.date."
            )

        if configuration.start_date > configuration.end_date:
            raise ValueError(
                "La fecha inicial no puede ser posterior a la final."
            )

    @staticmethod
    def _validate_horizon(
        configuration: BatchConfiguration,
    ) -> None:
        """Comprueba que el horizonte sea un entero positivo.

        Args:
            configuration (BatchConfiguration):
                Configuración experimental.

        Raises:
            ValueError:
                Horizonte inválido.
        """

        horizon_h = configuration.horizon_h

        if type(horizon_h) is not int or horizon_h <= 0:
            raise ValueError(
                "El horizonte H debe ser un entero positivo."
            )


# ============================================================
# INFORME CONSOLIDADO DEL LOTE
# ============================================================


class BatchReport:
    """Gestiona la trazabilidad y persistencia de una ejecución masiva.

    Cada lote dispone de un directorio independiente. Los registros
    individuales generados por el motor permanecen en sus ubicaciones
    habituales.
    """

    RESULT_HEADERS: ClassVar[tuple[str, ...]] = (
        *BatchConfiguration.CSV_HEADERS,
        "Fila CSV",
        "Estado",
        "Execution ID",
        "ID predictor",
        "ID objetivo",
        "Ruta dataset",
        "Intervalos",
        "Objetivos válidos",
        "Objetivos no calculables",
        "Intervalos con datos inválidos",
        "Estado M03",
        "Tipo error",
        "Mensaje error",
        "Duración segundos",
    )

    def __init__(
        self,
        csv_path: Path,
        source_bytes: bytes,
        source_sha256: str,
        delimiter: str,
        total_configurations: int,
        output_root: Path,
    ) -> None:
        """Inicializa el informe y conserva una copia del CSV original.

        Args:
            csv_path (Path):
                Ruta del archivo original.
            source_bytes (bytes):
                Contenido exacto utilizado por el lector.
            source_sha256 (str):
                Huella SHA-256 del archivo de entrada.
            delimiter (str):
                Separador detectado.
            total_configurations (int):
                Número de configuraciones solicitadas.
            output_root (Path):
                Directorio raíz de los informes masivos.

        Raises:
            OSError:
                No puede crearse el directorio o persistirse la entrada.
        """

        self.batch_id = (
            datetime.now(timezone.utc).strftime(
                "%Y%m%dT%H%M%S%fZ"
            )
            + "_"
            + uuid4().hex[:8]
        )

        self.csv_path = csv_path
        self.source_sha256 = source_sha256
        self.delimiter = delimiter

        self.total_configurations = total_configurations

        self.started_at = datetime.now(timezone.utc)
        self.finished_at: datetime | None = None

        self._started_counter = perf_counter()
        self.duration_seconds: float | None = None

        self.temporal_configuration: dict = {"source": "CSV_ROW", "columns": ["Intervalo", "N_intervalo"]}
        self.status = "RUNNING"
        self.error_message: str | None = None

        self.results: list[BatchResult] = []

        self.output_dir = output_root / self.batch_id

        self.output_dir.mkdir(
            parents=True,
            exist_ok=False,
        )

        self.input_copy_path = (
            self.output_dir / "batch_entrada.csv"
        )

        self.manifest_path = (
            self.output_dir / "batch_manifest.json"
        )

        self.results_path = (
            self.output_dir / "batch_resultados.csv"
        )

        self.failed_path = (
            self.output_dir / "batch_fallidos.csv"
        )

        self.input_copy_path.write_bytes(source_bytes)

        self.save()

    def add_result(self, result: BatchResult) -> None:
        """Incorpora un resultado y actualiza los registros persistidos.

        Args:
            result (BatchResult):
                Resultado individual que se desea registrar.

        Raises:
            OSError:
                No pueden actualizarse los archivos de auditoría.
        """

        self.results.append(result)

        self.save()

    def get_summary(self) -> dict[str, Any]:
        """Calcula las estadísticas consolidadas del lote.

        Returns:
            dict[str, Any]:
                Conteos por estado, configuraciones pendientes y
                estadísticas de los datasets generados.
        """

        counts = Counter(
            result.status
            for result in self.results
        )

        successful = [
            result
            for result in self.results
            if result.successful
        ]

        return {
            "total_configurations": self.total_configurations,
            "total_registered": len(self.results),
            "total_successful": counts[BatchStatus.SUCCESS],
            "total_invalid_configurations": (
                counts[BatchStatus.INVALID_CONFIGURATION]
            ),
            "total_duplicates": counts[BatchStatus.DUPLICATE],
            "total_validation_failed": (
                counts[BatchStatus.VALIDATION_FAILED]
            ),
            "total_execution_failed": (
                counts[BatchStatus.EXECUTION_FAILED]
            ),
            "total_not_executed": (
                counts[BatchStatus.NOT_EXECUTED]
            ),
            "total_pending": (
                self.total_configurations - len(self.results)
            ),
            "total_failed": sum(
                counts[status]
                for status in (
                    BatchStatus.INVALID_CONFIGURATION,
                    BatchStatus.VALIDATION_FAILED,
                    BatchStatus.EXECUTION_FAILED,
                )
            ),
            "total_intervals": sum(
                result.interval_count or 0
                for result in successful
            ),
            "total_valid_targets": sum(
                result.valid_targets or 0
                for result in successful
            ),
            "total_invalid_targets": sum(
                result.invalid_targets or 0
                for result in successful
            ),
            "total_invalid_data": sum(
                result.invalid_data or 0
                for result in successful
            ),
        }

    def finalize(
        self,
        status: str,
        error_message: str | None = None,
    ) -> None:
        """Finaliza el informe y persiste su estado definitivo.

        Args:
            status (str):
                Estado global del lote.
            error_message (str | None):
                Motivo de cancelación o error general.
        """

        self.status = status
        self.error_message = error_message

        self.finished_at = datetime.now(timezone.utc)

        self.duration_seconds = round(
            perf_counter() - self._started_counter,
            6,
        )

        self.save()

    def save(self) -> None:
        """Actualiza los tres artefactos principales del lote.

        Cada archivo se sustituye individualmente mediante un temporal.
        No existe una transacción conjunta entre los tres archivos.

        Raises:
            OSError:
                Falla alguna operación de persistencia.
        """

        self.save_manifest()
        self.save_results()
        self.save_failed()

    def save_manifest(self) -> None:
        """Persiste el registro central JSON del lote."""

        manifest = {
            "temporal_configuration": self.temporal_configuration,
            "batch_id": self.batch_id,
            "status": self.status,
            "error_message": self.error_message,
            "started_at": self.started_at.isoformat(),
            "finished_at": (
                self.finished_at.isoformat()
                if self.finished_at is not None
                else None
            ),
            "duration_seconds": self.duration_seconds,
            "input": {
                "original_path": relative_path(self.csv_path),
                "copy_path": relative_path(self.input_copy_path),
                "sha256": self.source_sha256,
                "delimiter": self.delimiter,
            },
            "artifacts": {
                "manifest": relative_path(self.manifest_path),
                "results": relative_path(self.results_path),
                "failed": relative_path(self.failed_path),
            },
            "summary": self.get_summary(),
            "results": [
                result.to_dict()
                for result in self.results
            ],
        }

        temporary_path = self.manifest_path.with_suffix(
            ".json.tmp"
        )

        try:
            with temporary_path.open(
                "w",
                encoding="utf-8",
            ) as file:
                json.dump(
                    manifest,
                    file,
                    ensure_ascii=False,
                    indent=4,
                    default=str,
                    allow_nan=False,
                )

                file.write("\n")

            temporary_path.replace(self.manifest_path)

        finally:
            temporary_path.unlink(missing_ok=True)

    def save_results(self) -> None:
        """Persiste el informe CSV de resultados individuales."""

        self._write_csv(
            path=self.results_path,
            headers=self.RESULT_HEADERS,
            rows=[
                result.to_csv_row()
                for result in self.results
            ],
        )

    def save_failed(self) -> None:
        """Persiste las configuraciones fallidas o no ejecutadas.

        Conserva los nueve encabezados originales para permitir
        corregir las configuraciones y volver a ejecutar el archivo.

        Las configuraciones duplicadas se excluyen de los reintentos.
        """

        retry_statuses = {
            BatchStatus.INVALID_CONFIGURATION,
            BatchStatus.VALIDATION_FAILED,
            BatchStatus.EXECUTION_FAILED,
            BatchStatus.NOT_EXECUTED,
        }

        rows = [
            {
                header: result.raw_row.get(header, "")
                for header in BatchConfiguration.CSV_HEADERS
            }
            for result in self.results
            if result.status in retry_statuses
        ]

        self._write_csv(
            path=self.failed_path,
            headers=BatchConfiguration.CSV_HEADERS,
            rows=rows,
        )

    def _write_csv(
        self,
        path: Path,
        headers: tuple[str, ...],
        rows: list[dict[str, Any]],
    ) -> None:
        """Escribe un archivo CSV mediante sustitución de un temporal.

        Args:
            path (Path):
                Ruta definitiva del archivo.
            headers (tuple[str, ...]):
                Encabezados en el orden de exportación.
            rows (list[dict[str, Any]]):
                Filas que se desean persistir.

        Raises:
            OSError:
                No puede escribirse o sustituirse el archivo.
        """

        temporary_path = path.with_suffix(
            ".csv.tmp"
        )

        try:
            with temporary_path.open(
                "w",
                encoding="utf-8",
                newline="",
            ) as file:

                writer = csv.DictWriter(
                    file,
                    fieldnames=headers,
                    delimiter=self.delimiter,
                )

                writer.writeheader()
                writer.writerows(rows)

            temporary_path.replace(path)

        finally:
            temporary_path.unlink(missing_ok=True)


# ============================================================
# EJECUTOR DE CONFIGURACIONES MASIVAS
# ============================================================


class BatchExecutor:
    """Coordina la generación secuencial de datasets.

    Reutiliza MotorTFMRunner.run() como único punto de entrada
    para la generación efectiva de cada dataset.

    No depende de Typer ni realiza preguntas interactivas.
    """

    def __init__(
        self,
        runner: MotorTFMRunner,
        csv_path: str | Path,
        output_root: str | Path | None = None,
        progress_callback: (
            Callable[[int, int, BatchResult], None] | None
        ) = None,
    ) -> None:
        """Inicializa el ejecutor mediante inyección de dependencias.

        Args:
            runner (MotorTFMRunner):
                Instancia del motor de generación individual.
            csv_path (str | Path):
                Ruta del archivo CSV de configuraciones.
            output_root (str | Path | None):
                Directorio de informes masivos. Si es None, utiliza
                results/batch bajo la raíz del proyecto.
            progress_callback (Callable | None):
                Función opcional de notificación de progreso. Recibe
                posición, total de configuraciones y resultado.
        """

        self.runner = runner
        self.reader = BatchConfigurationReader(csv_path)

        self.output_root = (
            resolve_path(output_root)
            if output_root is not None
            else (
                Path(__file__).resolve().parents[4]
                / "results"
                / "batch"
            )
        )

        self.progress_callback = progress_callback

        self.report: BatchReport | None = None

    def execute(self) -> BatchReport:
        """Ejecuta el lote completo y devuelve su informe consolidado.

        Returns:
            BatchReport:
                Informe final de la ejecución masiva.

        Raises:
            ValueError:
                El archivo presenta errores estructurales.
            OSError:
                Falla la lectura o persistencia de archivos.
            ConnectionError:
                Se produce un fallo general de conexión.
            psycopg.Error:
                Falla la inicialización del catálogo.
            KeyboardInterrupt:
                El usuario interrumpe la ejecución.

        Notes:
            Los errores individuales se registran y no interrumpen
            el procesamiento de las configuraciones restantes.
            Los fallos generales de conexión cancelan el lote.
        """

        rows = self.reader.read()

        if (
            self.reader.source_bytes is None
            or self.reader.sha256 is None
            or self.reader.delimiter is None
        ):
            raise RuntimeError(
                "No se ha inicializado correctamente el lector CSV."
            )

        report = BatchReport(
            csv_path=self.reader.csv_path,
            source_bytes=self.reader.source_bytes,
            source_sha256=self.reader.sha256,
            delimiter=self.reader.delimiter,
            total_configurations=len(rows),
            output_root=self.output_root,
        )

        self.report = report

        seen: set[BatchConfiguration] = set()

        try:
            features = self.runner.initialize()

            target_instruments = (
                self.runner.get_available_target_instruments()
            )

            if not target_instruments:
                raise RuntimeError(
                    "No hay instrumentos objetivo disponibles."
                )

            validator = BatchConfigurationValidator(
                runner=self.runner,
                features=features,
                target_instruments=target_instruments,
            )

            for position, (row_number, raw_row) in enumerate(
                rows,
                start=1,
            ):

                result = self._execute_configuration(
                    row_number=row_number,
                    raw_row=raw_row,
                    validator=validator,
                    seen=seen,
                )

                report.add_result(result)

                if self.progress_callback is not None:
                    self.progress_callback(
                        position,
                        len(rows),
                        result,
                    )

        except KeyboardInterrupt:

            self._register_pending(
                report=report,
                rows=rows,
                reason="Ejecución interrumpida por el usuario.",
            )

            report.finalize(
                status="INTERRUPTED",
                error_message="Ejecución interrumpida por el usuario.",
            )

            raise

        except Exception as exc:

            self._register_pending(
                report=report,
                rows=rows,
                reason=f"Lote cancelado: {exc}",
            )

            report.finalize(
                status="ABORTED",
                error_message=str(exc),
            )

            raise

        summary = report.get_summary()

        if (
            summary["total_failed"] > 0
            or summary["total_duplicates"] > 0
        ):
            final_status = "COMPLETED_WITH_ERRORS"
        else:
            final_status = "COMPLETED"

        report.finalize(status=final_status)

        return report

    def _execute_configuration(
        self,
        row_number: int,
        raw_row: dict[str, str],
        validator: BatchConfigurationValidator,
        seen: set[BatchConfiguration],
    ) -> BatchResult:
        """Procesa una configuración individual de manera independiente.

        Args:
            row_number (int):
                Número de línea de la configuración.
            raw_row (dict[str, str]):
                Valores originales de la fila.
            validator (BatchConfigurationValidator):
                Validador del catálogo.
            seen (set[BatchConfiguration]):
                Configuraciones interpretadas previamente.

        Returns:
            BatchResult:
                Resultado individual de la configuración.

        Raises:
            ConnectionError:
                Fallo general de conexión.
            psycopg.OperationalError:
                Error operativo de PostgreSQL.
            psycopg.InterfaceError:
                Error de interfaz con PostgreSQL.
        """

        started = perf_counter()

        configuration: BatchConfiguration | None = None

        predictor_id: int | None = None
        target_id: int | None = None

        phase = "CONFIGURATION"

        try:
            configuration = self.reader.parse_row(raw_row)

            if configuration in seen:
                return BatchResult(
                    row_number=row_number,
                    raw_row=dict(raw_row),
                    configuration=configuration,
                    status=BatchStatus.DUPLICATE,
                    error_message=(
                        "Configuración experimental duplicada."
                    ),
                    duration_seconds=round(
                        perf_counter() - started,
                        6,
                    ),
                )

            seen.add(configuration)

            predictor_id, target_id = validator.validate(
                configuration
            )

            phase = "EXECUTION"

            results = self.runner.run(
                feature_id=configuration.feature_id,
                instrument_id=predictor_id,
                target_instrument_id=target_id,
                start_date=configuration.start_date,
                end_date=configuration.end_date,
                horizon_h=configuration.horizon_h,
                temporal_configuration=configuration.temporal_configuration,
            )

            if (
                results["m03_5_valid"] is not True
                or results["m04_3_valid"] is not True
            ):
                raise ValueError(
                    "El motor no ha confirmado la validez "
                    "de la generación del dataset."
                )

            csv_path = resolve_path(
                results["m04_3_csv_path"]
            )

            if not csv_path.is_file():
                raise FileNotFoundError(
                    f"No se encuentra el dataset exportado: {csv_path}"
                )

            return BatchResult(
                row_number=row_number,
                raw_row=dict(raw_row),
                configuration=configuration,
                status=BatchStatus.SUCCESS,
                execution_id=results["execution_id"],
                temporal_grid=results["m04_temporal_grid"],
                predictor_instrument_id=predictor_id,
                target_instrument_id=target_id,
                csv_path=relative_path(csv_path),
                interval_count=results["m04_3_interval_count"],
                valid_targets=results["m04_3_valid_targets"],
                invalid_data=results["m04_3_invalid_data"],
                m03_status=results["m03_5_status"],
                duration_seconds=round(
                    perf_counter() - started,
                    6,
                ),
            )

        except (
            ConnectionError,
            OperationalError,
            InterfaceError,
        ):
            # Los fallos de conexión o interfaz no se consideran
            # incidencias aisladas de una configuración.
            raise

        except Exception as exc:

            error_message = str(exc)

            execution_id = self._extract_execution_id(
                error_message
            )

            m03_status = None

            if phase == "CONFIGURATION" and isinstance(
                exc,
                ValueError,
            ):
                status = BatchStatus.INVALID_CONFIGURATION

            elif phase == "EXECUTION" and isinstance(
                exc,
                ValueError,
            ):
                status = BatchStatus.VALIDATION_FAILED

                if error_message.startswith("M03.5"):
                    m03_status = "INVALID"

            else:
                status = BatchStatus.EXECUTION_FAILED

            return BatchResult(
                row_number=row_number,
                raw_row=dict(raw_row),
                configuration=configuration,
                status=status,
                execution_id=execution_id,
                predictor_instrument_id=predictor_id,
                target_instrument_id=target_id,
                m03_status=m03_status,
                error_type=type(exc).__name__,
                error_message=error_message,
                duration_seconds=round(
                    perf_counter() - started,
                    6,
                ),
            )

    @staticmethod
    def _extract_execution_id(
        error_message: str,
    ) -> str | None:
        """Recupera el identificador incluido en errores de M03.5.

        Args:
            error_message (str):
                Mensaje original de la excepción del motor.

        Returns:
            str | None:
                Identificador individual, si está presente.

        Notes:
            El runner actual comunica el identificador de una ejecución
            fallida en M03.5 mediante el texto de la excepción.
        """

        match = re.search(
            r"Execution ID:\s*"
            r"([0-9]{8}T[0-9]{12}Z_[0-9a-f]{8})",
            error_message,
        )

        return match.group(1) if match else None

    @staticmethod
    def _register_pending(
        report: BatchReport,
        rows: list[tuple[int, dict[str, str]]],
        reason: str,
    ) -> None:
        """Registra las configuraciones pendientes tras cancelar el lote.

        Args:
            report (BatchReport):
                Informe consolidado.
            rows (list[tuple[int, dict[str, str]]]):
                Configuraciones originales del CSV.
            reason (str):
                Motivo de cancelación o interrupción.
        """

        registered_rows = {
            result.row_number
            for result in report.results
        }

        for row_number, raw_row in rows:

            if row_number in registered_rows:
                continue

            report.results.append(
                BatchResult(
                    row_number=row_number,
                    raw_row=dict(raw_row),
                    status=BatchStatus.NOT_EXECUTED,
                    error_message=reason,
                )
            )

        report.save()
