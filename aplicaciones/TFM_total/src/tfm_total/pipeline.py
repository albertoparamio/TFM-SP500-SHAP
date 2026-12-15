"""Ejecución secuencial con entornos separados, parada ante fallos e informe de tiempos."""

import json
import os
import signal
import subprocess
import tempfile
import time
from collections.abc import Callable
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from uuid import uuid4

from .config import Application, Credentials, Settings
from .database import ModelDatabase
from .datasets import archive_datasets, inventory
from .experiment import Experiment
from .messages import StageProgress, announce


@dataclass(frozen=True)
class Stage:
    """Etapa identificada y operación ejecutable; no se ejecuta durante su construcción."""

    name: str
    action: Callable[[], None]
    details: dict[str, str] | None = None


class Pipeline:
    """Coordina etapas en orden y conserva un informe incluso si se interrumpe el proceso."""

    def __init__(
        self, stages: list[Stage], reports_dir: Path, level: int = 5, from_level: int = 1
    ) -> None:
        """Recibe operaciones desacopladas, sustituibles por dobles en las pruebas."""
        self.from_level = from_level
        self.level = level
        self.stages = stages
        self.reports_dir = reports_dir

    def run(self) -> Path:
        """Ejecuta una sola vez cada etapa; no reintenta ni continúa tras un error."""
        self.reports_dir.mkdir(parents=True, exist_ok=True)
        report_path = self.reports_dir / f"{uuid4().hex}.json"
        records: list[dict[str, object]] = []
        report: dict[str, object] = {
            "started_utc": datetime.now(UTC).isoformat(),
            "level": self.level,
            "from_level": self.from_level,
            "to_level": self.level,
            "requested_stages": [stage.name for stage in self.stages],
            "status": "RUNNING",
            "stages": records,
        }
        started = time.monotonic()
        announce(
            f"INICIO TFM_total | {len(self.stages)} etapas | Fases {self.from_level}–{self.level}"
        )
        try:
            for position, stage in enumerate(self.stages, start=1):
                announce(f"ETAPA {position}/{len(self.stages)} | INICIO | {stage.name}")
                record: dict[str, object] = {"name": stage.name, "status": "RUNNING"}
                if stage.details is not None:
                    stage.details.clear()
                    stage.details.update(
                        run_id=report_path.stem,
                        timestamp=datetime.fromisoformat(str(report["started_utc"])).strftime(
                            "%Y%m%dT%H%M%S%fZ"
                        ),
                    )
                    record["datasets_archive"] = stage.details
                records.append(record)
                begin = time.monotonic()
                try:
                    with StageProgress(stage.name):
                        stage.action()
                except BaseException as error:
                    record["status"] = (
                        "INTERRUPTED" if isinstance(error, KeyboardInterrupt) else "FAILED"
                    )
                    record["error_type"] = type(error).__name__
                    status = "CANCELADA" if isinstance(error, KeyboardInterrupt) else "ERROR"
                    announce(
                        f"{status} | {stage.name} | {type(error).__name__}. No se iniciarán las etapas siguientes."
                    )
                    raise
                else:
                    record["status"] = "COMPLETED"
                finally:
                    record["seconds"] = round(time.monotonic() - begin, 3)
                    report_path.write_text(json.dumps(report, indent=2), encoding="utf-8")
                announce(
                    f"ETAPA {position}/{len(self.stages)} | COMPLETADA | {stage.name} | {record['seconds']:.2f} s"
                )
            report["status"] = "COMPLETED"
        except BaseException as error:
            report["status"] = "INTERRUPTED" if isinstance(error, KeyboardInterrupt) else "FAILED"
            raise
        finally:
            report["seconds"] = round(time.monotonic() - started, 3)
            report_path.write_text(json.dumps(report, indent=2), encoding="utf-8")
            labels = {"COMPLETED": "COMPLETADO", "FAILED": "FALLIDO", "INTERRUPTED": "CANCELADO"}
            announce(
                f"FIN TFM_total | {labels[str(report['status'])]} | Tiempo total: {report['seconds']:.2f} s"
            )
            for record in records:
                announce(
                    f"RESUMEN | {record['name']} | {labels.get(str(record['status']), str(record['status']))} | {record['seconds']:.2f} s"
                )
            announce(f"Informe: {report_path}")
        return report_path


class ApplicationRunner:
    """Ejecuta las aplicaciones sin mezclarlas en un mismo intérprete ni cambiar sus archivos."""


    def __init__(
        self,
        settings: Settings,
        credentials: Credentials | None = None,
        dataset_id: str | None = None,
    ) -> None:
        """Conserva la configuración y las credenciales sin iniciar procesos.

        Args:
            settings: Configuración general del coordinador.
            credentials: Credenciales de conexión a PostgreSQL.
                No son necesarias para ejecutar exclusivamente
                la fase 6.
            dataset_id: Identificador del conjunto de datasets
                seleccionado explícitamente para la fase 6.
        """
        self.settings = settings
        self.credentials = credentials
        self.dataset_id = dataset_id
        self.datasets_record: dict[str, str] = {}


    def environment(self, app: Application) -> dict[str, str]:
        """Fija el código y la conexión; elimina variables PG heredadas que podrían desviarla."""
        if self.credentials is None:
            raise ValueError(
                "Se requieren credenciales para ejecutar "
                f"la aplicación {app.module}."
            )

        env = {k: v for k, v in os.environ.items() if not k.startswith("PG")}
        env.update(self.credentials.pg_environment())
        env["PYTHONPATH"] = str(app.project / "src")
        env["PYTHONUNBUFFERED"] = "1"

        if app.module == "tfm_data_collector":
            env["TFM_COLLECTOR_ENV_FILE"] = str(self.settings.env_file.resolve())
            env["TFM_COLLECTOR_ROOT"] = str(app.project.resolve())

        return env


    def check(self, level: int = 5, from_level: int = 1) -> None:
        """Comprueba intérpretes, paquetes y CSV antes de permitir la primera carga."""
        announce(f"Comprobando los entornos solicitados de la fase {from_level} a la {level}...")
        for minimum, app, version, imports in (
            (
                2,
                self.settings.collector,
                (3, 13),
                "tfm_data_collector, sqlalchemy, yfinance, dotenv, psycopg",
            ),
            (3, self.settings.etl, None, "tfm_etl_raw_to_clean, dotenv, psycopg"),
            (5, self.settings.motor, (3, 12), "tfm_datasets, typer, psycopg"),
        ):
            if not from_level <= minimum <= level:
                continue
            announce(f"Comprobando entorno: {app.module}")
            if not app.python.is_file() or not (app.project / "src" / app.module).is_dir():
                raise ValueError(f"Falta el proyecto o intérprete de {app.module}.")
            code = f"import sys; import {imports}; print(f'{{sys.version_info.major}}.{{sys.version_info.minor}}')"
            probe = subprocess.run(
                [str(app.python), "-c", code],
                env=self.environment(app),
                cwd=app.project,
                capture_output=True,
                text=True,
                timeout=30,
                check=False,
            )
            if probe.returncode:
                raise ValueError(f"Faltan dependencias en el entorno de {app.module}.")
            if version and probe.stdout.strip() != f"{version[0]}.{version[1]}":
                raise ValueError(f"Versión de Python incorrecta para {app.module}.")
        if from_level <= 2 <= level:
            references = json.loads(
                (self.settings.resources_dir / "reference_ids.json").read_text()
            )
            catalog = json.loads(
                (
                    self.settings.collector.project / "src/tfm_data_collector/download_catalog.json"
                ).read_text()
            )["sources"]
            for source, key in (("yahoo", "instruments"), ("fred", "series")):
                symbols = [item["symbol"] for item in catalog[source][key] if item["enabled"]]
                if not catalog[source]["enabled"] or symbols != [
                    item["symbol"] for item in references[source]
                ]:
                    raise ValueError(f"El catálogo de {source} difiere de la referencia auditada.")
            if not catalog["wiki"]["enabled"]:
                raise ValueError("La reproducción requiere el universo WIKI completo.")

        # Comprobar el motor únicamente cuando se solicita la fase 5.
        if from_level <= 5 <= level:
            if not (self.settings.motor.python.parent / "tfm-datasets").is_file():
                raise ValueError(
                    "Falta el comando tfm-datasets en su entorno."
                )

            if (
                self.settings.motor_mode == "batch"
                and not self.settings.motor_csv.is_file()
            ):
                raise ValueError(
                    "No existe el CSV del lote tfm-datasets."
                )

        # Comprobar los requisitos específicos de la fase 6.
        if from_level <= 6 <= level:
            self._experiment_configuration()

            if from_level == 6:
                # En ejecución independiente, validar los datasets
                # seleccionados sin crear el archivo maestro.
                announce(
                    "EXPERIMENTO | Validando los datasets seleccionados..."
                )

                self._build_experiment().validate()

            elif self.dataset_id is not None:
                raise ValueError(
                    "La selección explícita de datasets solo se admite "
                    "cuando se ejecuta exclusivamente la fase 6."
                )


    def execute(
        self, app: Application, args: list[str], cwd: Path | None = None, console: bool = False
    ) -> None:
        """Espera al hijo y propaga fallos; una cancelación también detiene su grupo de procesos."""
        command = (
            [str(app.python.parent / "tfm-datasets")]
            if console
            else [str(app.python), "-m", app.module]
        ) + args
        process = subprocess.Popen(
            command, cwd=cwd or app.project, env=self.environment(app), start_new_session=True
        )
        try:
            status = process.wait()
        except BaseException:
            if process.poll() is None:
                os.killpg(process.pid, signal.SIGTERM)
                try:
                    process.wait(timeout=10)
                except subprocess.TimeoutExpired:
                    os.killpg(process.pid, signal.SIGKILL)
                    process.wait()
            raise
        if status:
            raise RuntimeError(f"{app.module} terminó con código {status}; se detiene el proceso.")

    def collector(self) -> None:
        """Adapta el .env fijo del cargador con una copia temporal privada, eliminada al salir."""
        # La configuración efectiva se pasa por TFM_COLLECTOR_ENV_FILE.
        # Se conserva el directorio temporal privado del adaptador, sin depender de cwd.
        with tempfile.TemporaryDirectory(prefix="tfm-total-") as temporary:
            cwd = Path(temporary)
            env_file = cwd / ".env"
            descriptor = os.open(env_file, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
            with os.fdopen(descriptor, "wb") as stream:
                stream.write(self.settings.env_file.read_bytes())
            references = json.loads(
                (self.settings.resources_dir / "reference_ids.json").read_text()
            )
            database = ModelDatabase(self.credentials, self.credentials.values["DB_NAME"])
            # Cada unidad conserva su ID aunque la secuencia original tuviera huecos.
            total = sum(len(references[source]) for source in ("yahoo", "fred")) + 1
            position = 0
            for source in ("yahoo", "fred"):
                for item in references[source]:
                    position += 1
                    announce(
                        f"RAW {position}/{total} | Descargando {source.upper()} {item['symbol']}"
                    )
                    database.prepare_identifier(source, item["symbol"], item["id"])
                    self.execute(
                        self.settings.collector,
                        ["download", "--source", source, "--symbols", item["symbol"]],
                        cwd,
                    )
                    database.verify_identifier(source, item["symbol"], item["id"])
                    announce(
                        f"RAW {position}/{total} | Carga verificada: {source.upper()} {item['symbol']}"
                    )
            database.finish_identifiers()
            announce(
                f"RAW {total}/{total} | Descargando WIKI completo; puede tardar varios minutos."
            )
            self.execute(self.settings.collector, ["download", "--source", "wiki"], cwd)
            announce("RAW | Carga WIKI completada.")

    def etl(self) -> None:
        """Ejecuta RAW → CLEAN con la misma configuración y destino explícito."""
        self.execute(
            self.settings.etl,
            [
                "run",
                "--env-file",
                str(self.settings.env_file),
                "--expect-database",
                self.credentials.values["DB_NAME"],
            ],
        )

    def motor(self) -> None:
        """Invoca tfm-datasets batch con el CSV o el modo interactivo configurado."""
        args = (
            ["batch", str(self.settings.motor_csv)]
            if self.settings.motor_mode == "batch"
            else ["run"]
        )
        announce(
            "MOTOR | "
            + (
                f"Ejecutando lote: {self.settings.motor_csv.name}"
                if self.settings.motor_mode == "batch"
                else "Modo interactivo"
            )
        )
        source = self.settings.motor.project / "results" / "datasets"
        interactive_archive = (
            self.settings.motor_mode == "interactive"
            and self.settings.datasets_archive_dir is not None
        )
        before = inventory(source) if interactive_archive and source.exists() else {}
        self.execute(self.settings.motor, args, console=True)
        if interactive_archive and inventory(source) == before:
            raise RuntimeError("El motor interactivo no generó datasets; no se copiará ni borrará.")
        if self.settings.datasets_archive_dir is not None:
            self.datasets_record.setdefault("run_id", uuid4().hex)
            self.datasets_record.setdefault(
                "timestamp", datetime.now(UTC).strftime("%Y%m%dT%H%M%S%fZ")
            )
            name = f"datasets_{self.datasets_record['timestamp']}_{self.datasets_record['run_id']}"
            archive_datasets(
                self.settings.motor.project / "results" / "datasets",
                self.settings.datasets_archive_dir / name,
                self.datasets_record,
            )


    def _experiment_configuration(self) -> tuple[Path, Path]:
        """Comprueba la configuración de directorios de la fase 6.

        Returns:
            Directorios absolutos de datasets y experimentos.

        Raises:
            ValueError: Si falta alguna ruta de configuración.
            FileNotFoundError: Si no existe algún directorio.
        """
        if self.settings.datasets_archive_dir is None:
            raise ValueError(
                "Falta motor.datasets_archive_dir en la configuración."
            )

        if self.settings.experiments_dir is None:
            raise ValueError(
                "Falta experiments_dir en la configuración."
            )

        datasets_root = self.settings.datasets_archive_dir.resolve()
        experiments_root = self.settings.experiments_dir.resolve()

        if not datasets_root.is_dir():
            raise FileNotFoundError(
                f"No existe el directorio de datasets: {datasets_root}"
            )

        if not experiments_root.is_dir():
            raise FileNotFoundError(
                f"No existe el directorio de experimentos: {experiments_root}"
            )

        return datasets_root, experiments_root


    def _build_experiment(self) -> Experiment:
        """Construye el gestor del experimento sin persistir archivos.

        Si se ha ejecutado la fase 5 dentro del mismo proceso,
        utiliza automáticamente los datasets recién archivados.

        En una ejecución independiente de la fase 6, utiliza
        exclusivamente el identificador seleccionado.

        Returns:
            Instancia de Experiment preparada para su validación
            o creación.

        Raises:
            ValueError: Si la selección de datasets no es válida.
        """
        datasets_root, experiments_root = (
            self._experiment_configuration()
        )

        # La raíz de TFM_total se obtiene desde el propio módulo,
        # independientemente del directorio de trabajo actual.
        application_root = Path(__file__).resolve().parents[2]

        # El directorio de experimentos depende directamente
        # de la raíz global del proyecto TFM.
        project_root = experiments_root.parent

        if self.datasets_record:
            # Ejecución consecutiva de las fases 5 y 6.
            if self.dataset_id is not None:
                raise ValueError(
                    "No se admite una selección explícita de datasets "
                    "cuando se ejecutan conjuntamente las fases 5 y 6."
                )

            if self.datasets_record.get("status") != "VERIFIED":
                raise ValueError(
                    "Los datasets recién generados no están verificados."
                )

            if self.datasets_record.get("cleanup_status") != "COMPLETED":
                raise ValueError(
                    "La limpieza de los datasets no ha finalizado."
                )

            run_id = self.datasets_record["run_id"]
            timestamp = self.datasets_record["timestamp"]

            dataset_id = f"datasets_{timestamp}_{run_id}"

        else:
            # Ejecución independiente de la fase 6.
            if self.dataset_id is None:
                raise ValueError(
                    "La fase 6 requiere seleccionar explícitamente "
                    "un conjunto de datasets existente."
                )

            dataset_id = self.dataset_id

            match = Experiment.DATASETS_PATTERN.fullmatch(
                dataset_id
            )

            if match is None:
                raise ValueError(
                    f"Identificador de datasets no válido: {dataset_id}"
                )

            run_id = match.group("run_id")

        # El informe original comparte UUID con los datasets.
        report_path = (
            self.settings.reports_dir / f"{run_id}.json"
        )

        return Experiment(
            project_root=project_root,
            application_root=application_root,
            datasets_dir=datasets_root / dataset_id,
            experiments_dir=experiments_root,
            report_path=report_path,
        )


    def experiment(self) -> None:
        """Crea el archivo maestro de trazabilidad del experimento.

        No accede a PostgreSQL ni modifica los datasets, los
        informes originales o los resultados de fases anteriores.

        Los errores se propagan al coordinador para conservar
        su mecanismo habitual de parada e informe de ejecución.
        """
        announce(
            "EXPERIMENTO | Identificando el conjunto de datasets..."
        )

        experiment = self._build_experiment()

        announce(
            f"EXPERIMENTO | Identificador: {experiment.experiment_id}"
        )

        announce(
            "EXPERIMENTO | Validando procedencia e integridad "
            "de los archivos..."
        )

        experiment_path = experiment.create()

        announce(
            f"EXPERIMENTO | Archivo maestro creado: {experiment_path}"
        )



    def stages(
        self,
        database: ModelDatabase | None = None,
        level: int = 5,
        from_level: int = 1,
    ) -> list[Stage]:
        """Devuelve únicamente las etapas solicitadas.

        La fase 6 puede ejecutarse sin una instancia de
        ModelDatabase y sin credenciales de PostgreSQL.

        Args:
            database: Gestor de operaciones sobre PostgreSQL.
            level: Última fase solicitada.
            from_level: Primera fase solicitada.

        Returns:
            Lista ordenada de etapas ejecutables.

        Raises:
            ValueError: Si se solicita la fase 4 sin disponer
                de una instancia de ModelDatabase.
        """
        stages: list[Stage] = []

        if from_level <= 2 <= level:
            stages.append(
                Stage("TFM_Data_Collector", self.collector)
            )

        if from_level <= 3 <= level:
            stages.append(
                Stage("TFM_ETL_RawToClean", self.etl)
            )

        if from_level <= 4 <= level:
            if database is None:
                raise ValueError(
                    "La fase 4 requiere una instancia de ModelDatabase."
                )

            stages.append(
                Stage(
                    "calculate_all_model_schema",
                    database.calculate,
                )
            )

        if from_level <= 5 <= level:
            stages.append(
                Stage(
                    "tfm-datasets",
                    self.motor,
                    self.datasets_record,
                )
            )

        if from_level <= 6 <= level:
            stages.append(
                Stage(
                    "experiment_creation",
                    self.experiment,
                )
            )

        return stages

