
"""Creación del archivo maestro de trazabilidad de un experimento.

La fase 6 vincula un conjunto de datasets generado en la fase 5
con los procesos de análisis posteriores del TFM.

El archivo de experimento registra los archivos de entrada, los
archivos de salida y los parámetros utilizados por cada proceso.

Este módulo no ejecuta análisis, no establece parámetros de los
notebooks y no realiza operaciones sobre PostgreSQL.
"""

import hashlib
import json
import re

from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from .datasets import inventory


class Experiment:
    """Gestiona la creación del archivo maestro de un experimento.

    Cada experimento se identifica mediante la fecha, hora y UUID
    del conjunto de datasets del que procede.

    Las rutas persistidas en el archivo JSON son relativas a la
    raíz del proyecto TFM.

    Attributes:
        project_root: Directorio raíz del proyecto TFM.
        application_root: Directorio raíz de TFM_total.
        datasets_dir: Directorio del conjunto de datasets.
        experiments_dir: Directorio de archivos de experimentos.
        report_path: Informe de ejecución de la fase 5.
        experiment_id: Identificador único del experimento.
        experiment_path: Ruta del archivo maestro JSON.
    """

    DATASETS_PATTERN = re.compile(
        r"datasets_(?P<timestamp>\d{8}T\d{12}Z)"
        r"_(?P<run_id>[0-9a-f]{32})"
    )

    SCHEMA_VERSION = "1.0.0"

    def __init__(
        self,
        project_root: Path,
        application_root: Path,
        datasets_dir: Path,
        experiments_dir: Path,
        report_path: Path,
    ) -> None:
        """Inicializa las rutas y el identificador del experimento.

        Args:
            project_root: Raíz del proyecto TFM.
            application_root: Raíz de la aplicación TFM_total.
            datasets_dir: Conjunto de datasets seleccionado.
            experiments_dir: Directorio de experimentos.
            report_path: Informe correspondiente a la fase 5.

        Raises:
            ValueError: Si el nombre del conjunto de datasets
                no cumple la nomenclatura establecida.
        """
        self.project_root = project_root.resolve()

        self.application_root = self._resolve_path(
            application_root
        )
        self.datasets_dir = self._resolve_path(datasets_dir)
        self.experiments_dir = self._resolve_path(
            experiments_dir
        )
        self.report_path = self._resolve_path(report_path)

        # Extraer los identificadores originales de la fase 5.
        match = self.DATASETS_PATTERN.fullmatch(
            self.datasets_dir.name
        )

        if match is None:
            raise ValueError(
                "El nombre del conjunto de datasets no cumple "
                "el formato datasets_FECHAHORA_UUID: "
                f"{self.datasets_dir.name}"
            )

        self.timestamp = match.group("timestamp")
        self.run_id = match.group("run_id")

        # El experimento conserva la fecha y el UUID originales.
        self.experiment_id = (
            f"experimento_{self.timestamp}_{self.run_id}"
        )

        self.experiment_path = (
            self.experiments_dir
            / f"{self.experiment_id}.json"
        )

    def _resolve_path(self, path: Path) -> Path:
        """Resuelve una ruta respecto a la raíz del proyecto.

        Las rutas relativas no dependen del directorio de trabajo
        desde el que se ejecuta la aplicación.

        Args:
            path: Ruta absoluta o relativa al proyecto.

        Returns:
            Ruta absoluta resuelta.
        """
        if not path.is_absolute():
            path = self.project_root / path

        return path.resolve()

    def _relative_path(self, path: Path) -> str:
        """Obtiene una ruta relativa a la raíz del proyecto TFM.

        Args:
            path: Ruta que se desea registrar.

        Returns:
            Ruta relativa en formato POSIX.

        Raises:
            ValueError: Si la ruta está fuera del proyecto TFM.
        """
        resolved_path = path.resolve()

        if not resolved_path.is_relative_to(self.project_root):
            raise ValueError(
                "La ruta está fuera del proyecto TFM: "
                f"{resolved_path}"
            )

        return resolved_path.relative_to(
            self.project_root
        ).as_posix()

    @staticmethod
    def _utc_now() -> str:
        """Devuelve la fecha y hora actuales en formato ISO UTC."""
        return datetime.now(timezone.utc).isoformat()

    @staticmethod
    def _sha256(path: Path) -> str:
        """Calcula la huella SHA256 de un archivo.

        Args:
            path: Archivo cuya integridad se desea registrar.

        Returns:
            Huella SHA256 en formato hexadecimal.
        """
        with path.open("rb") as stream:
            return hashlib.file_digest(
                stream, "sha256"
            ).hexdigest()

    @staticmethod
    def _sha256_stage(stage: dict[str, Any]) -> str:
        """Calcula la huella SHA256 del contenido de una etapa.

        La serialización determinista garantiza que la huella
        no dependa de la indentación, del orden de las claves
        ni de la incorporación de otras etapas al informe.

        Args:
            stage: Registro de la etapa cuya integridad
                se desea verificar.

        Returns:
            Huella SHA256 en formato hexadecimal.
        """
        content = json.dumps(
            stage,
            ensure_ascii=False,
            sort_keys=True,
            separators=(",", ":"),
            allow_nan=False,
        ).encode("utf-8")

        return hashlib.sha256(content).hexdigest()

    def _load_report(self) -> dict[str, Any]:
        """Carga el informe de ejecución de la fase 5.

        Returns:
            Contenido del informe JSON.

        Raises:
            FileNotFoundError: Si el informe no existe.
            ValueError: Si el contenido no es un objeto JSON.
        """
        if not self.report_path.is_file():
            raise FileNotFoundError(
                "No existe el informe de ejecución: "
                f"{self.report_path}"
            )

        with self.report_path.open(
            "r", encoding="utf-8"
        ) as stream:
            report = json.load(stream)

        if not isinstance(report, dict):
            raise ValueError(
                "El informe de ejecución no contiene "
                "un objeto JSON válido."
            )

        return report

    def _get_datasets_stage(
        self,
        report: dict[str, Any],
    ) -> dict[str, Any]:
        """Localiza la etapa de generación de datasets.

        Args:
            report: Informe de ejecución de TFM_total.

        Returns:
            Información de la etapa tfm-datasets.

        Raises:
            ValueError: Si la etapa no existe, está duplicada
                o no ha finalizado correctamente.
        """
        stages = report.get("stages", [])

        if not isinstance(stages, list):
            raise ValueError(
                "El informe no contiene una lista de etapas."
            )

        matches = [
            stage
            for stage in stages
            if isinstance(stage, dict)
            and stage.get("name") == "tfm-datasets"
        ]

        if len(matches) != 1:
            raise ValueError(
                "El informe debe contener exactamente una "
                "etapa tfm-datasets."
            )

        stage = matches[0]

        if stage.get("status") != "COMPLETED":
            raise ValueError(
                "La etapa de generación de datasets "
                "no ha finalizado correctamente."
            )

        return stage

    def _validate_archive(
        self,
        stage: dict[str, Any],
    ) -> dict[str, Any]:
        """Comprueba la correspondencia entre informe y datasets.

        Args:
            stage: Etapa de generación de datasets.

        Returns:
            Registro de archivado validado.

        Raises:
            ValueError: Si el archivado no está verificado,
                la limpieza no ha finalizado o el identificador
                y la ubicación no coinciden.
        """
        archive = stage.get("datasets_archive")

        if not isinstance(archive, dict):
            raise ValueError(
                "La etapa no contiene el registro "
                "de archivado de datasets."
            )

        if archive.get("status") != "VERIFIED":
            raise ValueError(
                "El archivado de datasets no está verificado."
            )

        if archive.get("cleanup_status") != "COMPLETED":
            raise ValueError(
                "La limpieza del directorio de generación "
                "no ha finalizado correctamente."
            )

        if archive.get("run_id") != self.run_id:
            raise ValueError(
                "El UUID del informe no coincide "
                "con el conjunto de datasets."
            )

        if archive.get("timestamp") != self.timestamp:
            raise ValueError(
                "La fecha y hora del informe no coinciden "
                "con el conjunto de datasets."
            )

        destination = archive.get("destination")

        if not isinstance(destination, str) or not destination:
            raise ValueError(
                "El informe no contiene un destino válido."
            )

        # El informe original registra sus rutas respecto
        # a la raíz de TFM_total, no a la raíz global del TFM.
        archived_path = (
            self.application_root / destination
        ).resolve()

        if archived_path != self.datasets_dir:
            raise ValueError(
                "El destino registrado en el informe "
                "no coincide con los datasets seleccionados."
            )

        return archive

    def validate(self) -> dict[str, Any]:
        """Valida los requisitos previos de creación.

        Esta operación es exclusivamente de lectura y no crea
        ni modifica archivos.

        Returns:
            Información validada del informe y del inventario
            de datasets.

        Raises:
            FileNotFoundError: Si falta algún directorio
                o informe necesario.
            FileExistsError: Si el experimento ya existe.
            ValueError: Si se incumple algún requisito.
        """
        if not self.project_root.is_dir():
            raise FileNotFoundError(
                "No existe la raíz del proyecto TFM."
            )

        if not self.application_root.is_dir():
            raise FileNotFoundError(
                "No existe el directorio de TFM_total."
            )

        if not self.datasets_dir.is_dir():
            raise FileNotFoundError(
                "No existe el conjunto de datasets: "
                f"{self.datasets_dir}"
            )

        if not self.experiments_dir.is_dir():
            raise FileNotFoundError(
                "No existe el directorio de experimentos: "
                f"{self.experiments_dir}"
            )

        # Comprobar que todas las rutas pertenecen al proyecto.
        for path in (
            self.application_root,
            self.datasets_dir,
            self.experiments_dir,
            self.report_path,
        ):
            self._relative_path(path)

        # Nunca sobrescribir un experimento existente.
        if (
            self.experiment_path.exists()
            or self.experiment_path.is_symlink()
        ):
            raise FileExistsError(
                "El experimento ya existe: "
                f"{self.experiment_path.name}"
            )

        # Verificar la procedencia del conjunto seleccionado.
        report = self._load_report()
        stage = self._get_datasets_stage(report)
        archive = self._validate_archive(stage)

        # Reutilizar el mecanismo de inventario existente.
        datasets_inventory = inventory(self.datasets_dir)

        csv_files = [
            name
            for name, digest in datasets_inventory.items()
            if digest != "directory"
            and Path(name).suffix.lower() == ".csv"
        ]

        if not csv_files:
            raise ValueError(
                "El conjunto seleccionado no contiene "
                "archivos CSV de datasets."
            )

        return {
            "report": report,
            "stage": stage,
            "archive": archive,
            "inventory": datasets_inventory,
            "csv_files": csv_files,
        }

    def _build_record(
        self,
        validated: dict[str, Any],
    ) -> dict[str, Any]:
        """Construye el registro maestro inicial del experimento.

        No atribuye parámetros ni ejecuciones anteriores cuya
        relación con los datasets no esté acreditada.

        Args:
            validated: Información obtenida mediante validate().

        Returns:
            Registro maestro preparado para persistir en JSON.
        """
        stage = validated["stage"]
        archive = validated["archive"]
        datasets_inventory = validated["inventory"]

        # Registrar individualmente todos los archivos existentes
        # mediante rutas relativas y huellas SHA256.
        files = [
            {
                "path": self._relative_path(
                    self.datasets_dir / name
                ),
                "sha256": digest,
            }
            for name, digest in datasets_inventory.items()
            if digest != "directory"
        ]

        directories = [
            self._relative_path(self.datasets_dir / name)
            for name, digest in datasets_inventory.items()
            if digest == "directory"
        ]

        created_utc = self._utc_now()

        return {
            "schema_version": self.SCHEMA_VERSION,
            "experiment_id": self.experiment_id,
            "created_utc": created_utc,
            "updated_utc": created_utc,
            "status": "INITIALIZED",
            "path_base": "TFM_ROOT",

            # Conjunto de datos que identifica el experimento.
            "datasets": {
                "dataset_id": self.datasets_dir.name,
                "path": self._relative_path(
                    self.datasets_dir
                ),
                "run_id": self.run_id,
                "timestamp": self.timestamp,
                "csv_count": len(validated["csv_files"]),
                "file_count": len(files),
                "files": files,
                "directories": directories,
            },

            # Registro de los procesos asociados al experimento.
            "phases": {
                "5": {
                    "name": "dataset_generation",
                    "status": "COMPLETED",
                    "executions": [
                        {
                            "run_id": self.run_id,
                            "timestamp": self.timestamp,
                            "status": "COMPLETED",
                            "seconds": stage.get("seconds"),
                            "report": {
                                "path": self._relative_path(
                                    self.report_path
                                ),
                                "stage": "tfm-datasets",
                                "sha256_scope": "canonical_stage_json",
                                "sha256": self._sha256_stage(
                                    stage
                                ),
                            },
                            "archive_status": archive["status"],
                            "cleanup_status": archive[
                                "cleanup_status"
                            ],
                            "inputs": [],
                            "outputs": files,
                            "parameters": None,
                            "traceability_status": "PARTIAL",
                        }
                    ],
                },
                "6": {
                    "name": "experiment_creation",
                    "status": "COMPLETED",
                    "executions": [
                        {
                            "timestamp": created_utc,
                            "status": "COMPLETED",
                            "inputs": [
                                {
                                    "path": self._relative_path(
                                        self.datasets_dir
                                    ),
                                    "type": "directory",
                                },
                                {
                                    "path": self._relative_path(
                                        self.report_path
                                    ),
                                    "type": "execution_report",
                                },
                            ],
                            "outputs": [
                                {
                                    "path": self._relative_path(
                                        self.experiment_path
                                    ),
                                    "type": "experiment",
                                }
                            ],
                            "parameters": {
                                "dataset_id": (
                                    self.datasets_dir.name
                                ),
                            },
                        }
                    ],
                },
            },

            # Los notebooks incorporarán sus ejecuciones
            # cuando se integren con el archivo de experimento.
            "notebooks": {},
        }

    def create(self) -> Path:
        """Crea y persiste el archivo maestro del experimento.

        La apertura exclusiva mediante el modo 'x' impide
        sobrescribir un archivo existente, incluso si aparece
        después de la validación previa.

        Returns:
            Ruta del archivo JSON generado.

        Raises:
            FileExistsError: Si el experimento ya existe.
            OSError: Si no se puede persistir el archivo.
            ValueError: Si la validación previa falla.
        """
        validated = self.validate()
        record = self._build_record(validated)

        # Serializar antes de abrir el archivo de destino.
        content = json.dumps(
            record,
            ensure_ascii=False,
            indent=4,
            allow_nan=False,
        )

        # Creación exclusiva: nunca sobrescribir trazabilidad.
        with self.experiment_path.open(
            "x", encoding="utf-8"
        ) as stream:
            stream.write(content)
            stream.write("\n")

        return self.experiment_path
