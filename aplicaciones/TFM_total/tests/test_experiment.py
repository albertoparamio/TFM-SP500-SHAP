
"""Pruebas de creación y trazabilidad de experimentos de la fase 6."""

import hashlib
import json

from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

import pytest

from tfm_total.experiment import Experiment
from tfm_total.pipeline import ApplicationRunner, Pipeline


TIMESTAMP = "20261214T042523408981Z"
RUN_ID = "b2c831751be54e719f42ce0524bc8e1a"

DATASET_ID = f"datasets_{TIMESTAMP}_{RUN_ID}"
EXPERIMENT_ID = f"experimento_{TIMESTAMP}_{RUN_ID}"


@pytest.fixture
def context(tmp_path):
    """Construye una estructura temporal equivalente al proyecto TFM."""

    project_root = tmp_path / "TFM"

    application_root = (
        project_root / "aplicaciones" / "TFM_total"
    )

    reports_dir = application_root / "reports"
    datasets_root = project_root / "datasets"
    datasets_dir = datasets_root / DATASET_ID
    experiments_dir = project_root / "experimentos"

    for directory in (
        reports_dir,
        datasets_dir,
        experiments_dir,
    ):
        directory.mkdir(parents=True, exist_ok=True)

    # Crear dos datasets de prueba.
    for name in ("dataset_01.csv", "dataset_02.csv"):
        (datasets_dir / name).write_text(
            "fecha,X,y\n2020-01-06,0.25,0.01\n",
            encoding="utf-8",
        )

    report_path = reports_dir / f"{RUN_ID}.json"

    report = {
        "level": 5,
        "from_level": 5,
        "to_level": 5,
        "requested_stages": ["tfm-datasets"],
        "status": "COMPLETED",
        "stages": [
            {
                "name": "tfm-datasets",
                "status": "COMPLETED",
                "seconds": 1.5,
                "datasets_archive": {
                    "run_id": RUN_ID,
                    "timestamp": TIMESTAMP,
                    "source": (
                        "../TFM_datasets/results/datasets"
                    ),
                    "destination": (
                        f"../../datasets/{DATASET_ID}"
                    ),
                    "status": "VERIFIED",
                    "cleanup_status": "COMPLETED",
                },
            }
        ],
        "seconds": 1.5,
    }

    report_path.write_text(
        json.dumps(report, indent=2),
        encoding="utf-8",
    )

    experiment = Experiment(
        project_root=project_root,
        application_root=application_root,
        datasets_dir=datasets_dir,
        experiments_dir=experiments_dir,
        report_path=report_path,
    )

    settings = SimpleNamespace(
        datasets_archive_dir=datasets_root,
        experiments_dir=experiments_dir,
        reports_dir=reports_dir,
        collector=None,
        etl=None,
        motor=None,
    )

    return SimpleNamespace(
        project_root=project_root,
        application_root=application_root,
        reports_dir=reports_dir,
        datasets_root=datasets_root,
        datasets_dir=datasets_dir,
        experiments_dir=experiments_dir,
        report_path=report_path,
        report=report,
        experiment=experiment,
        settings=settings,
    )


def save_report(context):
    """Persiste el informe temporal utilizado en las pruebas."""

    context.report_path.write_text(
        json.dumps(context.report, indent=2),
        encoding="utf-8",
    )


def load_experiment(path):
    """Carga el archivo maestro generado."""

    return json.loads(
        path.read_text(encoding="utf-8")
    )


def test_create_experiment(context):
    """Comprueba la creación y estructura inicial del archivo maestro."""

    path = context.experiment.create()

    assert path.is_file()

    record = load_experiment(path)

    assert record["schema_version"] == "1.0.0"
    assert record["status"] == "INITIALIZED"
    assert record["path_base"] == "TFM_ROOT"
    assert record["notebooks"] == {}

    assert record["datasets"]["csv_count"] == 2
    assert record["datasets"]["file_count"] == 2

    assert set(record["phases"]) == {"5", "6"}

    assert record["phases"]["5"]["status"] == "COMPLETED"
    assert record["phases"]["6"]["status"] == "COMPLETED"

    execution = record["phases"]["5"]["executions"][0]

    assert execution["parameters"] is None
    assert execution["traceability_status"] == "PARTIAL"


def test_experiment_identifiers(context):
    """Comprueba la correspondencia entre los identificadores."""

    path = context.experiment.create()
    record = load_experiment(path)

    assert path.name == f"{EXPERIMENT_ID}.json"

    assert record["experiment_id"] == EXPERIMENT_ID
    assert record["datasets"]["dataset_id"] == DATASET_ID
    assert record["datasets"]["run_id"] == RUN_ID
    assert record["datasets"]["timestamp"] == TIMESTAMP


def test_relative_paths(context):
    """Comprueba que las rutas persistidas son relativas al TFM."""

    path = context.experiment.create()
    record = load_experiment(path)

    assert record["datasets"]["path"] == (
        f"datasets/{DATASET_ID}"
    )

    execution = record["phases"]["5"]["executions"][0]

    assert execution["report"]["path"] == (
        f"aplicaciones/TFM_total/reports/{RUN_ID}.json"
    )

    for item in record["datasets"]["files"]:
        relative_path = Path(item["path"])

        assert not relative_path.is_absolute()
        assert ".." not in relative_path.parts

        assert (
            context.project_root / relative_path
        ).is_file()

    execution_6 = record["phases"]["6"]["executions"][0]

    for item in (
        execution_6["inputs"] + execution_6["outputs"]
    ):
        relative_path = Path(item["path"])

        assert not relative_path.is_absolute()
        assert ".." not in relative_path.parts

        assert (
            context.project_root / relative_path
        ).exists()


def test_datasets_sha256(context):
    """Verifica las huellas SHA256 de todos los datasets."""

    path = context.experiment.create()
    record = load_experiment(path)

    for item in record["datasets"]["files"]:
        dataset_path = (
            context.project_root / item["path"]
        )

        expected = hashlib.sha256(
            dataset_path.read_bytes()
        ).hexdigest()

        assert item["sha256"] == expected


def test_stage_sha256(context):
    """Verifica la integridad del registro de generación de datasets."""

    path = context.experiment.create()
    record = load_experiment(path)

    report_record = (
        record["phases"]["5"]["executions"][0]["report"]
    )

    stage = context.report["stages"][0]

    expected = hashlib.sha256(
        json.dumps(
            stage,
            ensure_ascii=False,
            sort_keys=True,
            separators=(",", ":"),
            allow_nan=False,
        ).encode("utf-8")
    ).hexdigest()

    assert report_record["stage"] == "tfm-datasets"

    assert (
        report_record["sha256_scope"]
        == "canonical_stage_json"
    )

    assert report_record["sha256"] == expected

    # Ampliar el informe sin modificar la etapa original.
    context.report["stages"].append({
        "name": "experiment_creation",
        "status": "COMPLETED",
        "seconds": 0.5,
    })

    save_report(context)

    assert (
        Experiment._sha256_stage(
            context.report["stages"][0]
        )
        == expected
    )

    # Alterar la etapa original.
    context.report["stages"][0]["seconds"] += 1

    assert (
        Experiment._sha256_stage(
            context.report["stages"][0]
        )
        != expected
    )


def test_duplicate_experiment(context):
    """Impide sobrescribir un experimento existente."""

    path = context.experiment.create()

    original = path.read_bytes()

    with pytest.raises(FileExistsError):
        context.experiment.create()

    assert path.read_bytes() == original


def test_missing_datasets(context):
    """Rechaza un conjunto de datasets inexistente."""

    context.datasets_dir.rename(
        context.datasets_dir.with_name("datasets_removed")
    )

    with pytest.raises(FileNotFoundError):
        context.experiment.create()

    assert not context.experiment.experiment_path.exists()


def test_missing_report(context):
    """Rechaza un conjunto sin informe de procedencia."""

    context.report_path.unlink()

    with pytest.raises(FileNotFoundError):
        context.experiment.create()

    assert not context.experiment.experiment_path.exists()


@pytest.mark.parametrize(
    "field,value",
    [
        ("run_id", "0" * 32),
        ("timestamp", "20260101T000000000000Z"),
        ("destination", "../../datasets/incorrecto"),
    ],
)
def test_inconsistent_report(context, field, value):
    """Rechaza inconsistencias entre el informe y los datasets."""

    context.report["stages"][0]["datasets_archive"][
        field
    ] = value

    save_report(context)

    with pytest.raises(ValueError):
        context.experiment.create()

    assert not context.experiment.experiment_path.exists()


def test_unverified_archive(context):
    """Rechaza datasets cuyo archivado no está verificado."""

    context.report["stages"][0]["datasets_archive"][
        "status"
    ] = "COPYING"

    save_report(context)

    with pytest.raises(ValueError):
        context.experiment.create()

    assert not context.experiment.experiment_path.exists()


def test_incomplete_cleanup(context):
    """Rechaza datasets cuya limpieza no ha finalizado."""

    context.report["stages"][0]["datasets_archive"][
        "cleanup_status"
    ] = "RUNNING"

    save_report(context)

    with pytest.raises(ValueError):
        context.experiment.create()

    assert not context.experiment.experiment_path.exists()


def test_missing_csv_files(context):
    """Rechaza conjuntos que no contienen archivos CSV."""

    for path in context.datasets_dir.glob("*.csv"):
        path.unlink()

    (context.datasets_dir / "README.txt").write_text(
        "Sin datasets CSV.",
        encoding="utf-8",
    )

    with pytest.raises(ValueError):
        context.experiment.create()

    assert not context.experiment.experiment_path.exists()


def test_validation_is_read_only(context):
    """Comprueba que la validación no modifica archivos."""

    original_report = context.report_path.read_bytes()

    original_datasets = {
        path.name: path.read_bytes()
        for path in context.datasets_dir.glob("*.csv")
    }

    validated = context.experiment.validate()

    assert len(validated["csv_files"]) == 2

    assert not context.experiment.experiment_path.exists()

    assert (
        context.report_path.read_bytes()
        == original_report
    )

    assert {
        path.name: path.read_bytes()
        for path in context.datasets_dir.glob("*.csv")
    } == original_datasets


def test_standalone_phase_6(context):
    """Ejecuta exclusivamente la fase 6 sin PostgreSQL."""

    runner = ApplicationRunner(
        settings=context.settings,
        credentials=None,
        dataset_id=DATASET_ID,
    )

    # Reubicar temporalmente la referencia al módulo para
    # reproducir la raíz de TFM_total dentro de tmp_path.
    module_path = (
        context.application_root
        / "src"
        / "tfm_total"
        / "pipeline.py"
    )

    with patch(
        "tfm_total.pipeline.__file__",
        str(module_path),
    ):
        runner.check(level=6, from_level=6)

        stages = runner.stages(
            database=None,
            level=6,
            from_level=6,
        )

        assert [stage.name for stage in stages] == [
            "experiment_creation"
        ]

        pipeline = Pipeline(
            stages=stages,
            reports_dir=context.reports_dir,
            level=6,
            from_level=6,
        )

        report_path = pipeline.run()

    assert context.experiment.experiment_path.is_file()

    report = load_experiment(report_path)

    assert report["status"] == "COMPLETED"
    assert report["stages"][0]["status"] == "COMPLETED"

    assert runner.credentials is None


def test_consecutive_phases_5_and_6(context):
    """Comprueba la selección automática y la integridad final."""

    runner = ApplicationRunner(
        settings=context.settings,
        credentials=None,
        dataset_id=None,
    )

    def simulated_motor():
        """Simula exclusivamente la generación y archivado."""

        timestamp = runner.datasets_record["timestamp"]
        run_id = runner.datasets_record["run_id"]

        dataset_id = f"datasets_{timestamp}_{run_id}"

        destination = context.datasets_root / dataset_id

        destination.mkdir()

        (destination / "dataset.csv").write_text(
            "fecha,X,y\n2020-01-06,0.25,0.01\n",
            encoding="utf-8",
        )

        runner.datasets_record.update({
            "source": (
                "../TFM_datasets/results/datasets"
            ),
            "destination": (
                f"../../datasets/{dataset_id}"
            ),
            "status": "VERIFIED",
            "cleanup_status": "COMPLETED",
        })

    module_path = (
        context.application_root
        / "src"
        / "tfm_total"
        / "pipeline.py"
    )

    with patch(
        "tfm_total.pipeline.__file__",
        str(module_path),
    ), patch.object(
        runner,
        "motor",
        side_effect=simulated_motor,
    ):
        stages = runner.stages(
            database=None,
            level=6,
            from_level=5,
        )

        assert [stage.name for stage in stages] == [
            "tfm-datasets",
            "experiment_creation",
        ]

        pipeline = Pipeline(
            stages=stages,
            reports_dir=context.reports_dir,
            level=6,
            from_level=5,
        )

        report_path = pipeline.run()

    timestamp = runner.datasets_record["timestamp"]
    run_id = runner.datasets_record["run_id"]

    experiment_id = f"experimento_{timestamp}_{run_id}"

    experiment_path = (
        context.experiments_dir
        / f"{experiment_id}.json"
    )

    assert experiment_path.is_file()

    record = load_experiment(experiment_path)
    final_report = load_experiment(report_path)

    assert record["experiment_id"] == experiment_id

    assert record["datasets"]["dataset_id"] == (
        f"datasets_{timestamp}_{run_id}"
    )

    assert record["datasets"]["csv_count"] == 1

    assert final_report["status"] == "COMPLETED"

    assert [
        stage["status"]
        for stage in final_report["stages"]
    ] == ["COMPLETED", "COMPLETED"]

    # Verificar la huella contra el informe definitivo,
    # después de que Pipeline haya terminado de escribirlo.
    registered_hash = (
        record["phases"]["5"]["executions"][0]
        ["report"]["sha256"]
    )

    final_hash = Experiment._sha256_stage(
        final_report["stages"][0]
    )

    assert registered_hash == final_hash
