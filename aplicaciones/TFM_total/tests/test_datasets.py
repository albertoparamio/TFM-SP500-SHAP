"""Copias y fallos con archivos temporales; nunca ejecuta el motor ni conecta a BD."""

import json
from dataclasses import replace
from pathlib import Path
from unittest.mock import Mock, patch

import pytest
from test_pipeline import credentials, settings

from tfm_total.config import Settings
from tfm_total.datasets import archive_datasets
from tfm_total.pipeline import ApplicationRunner, Pipeline


def source_tree(tmp_path):
    source = tmp_path / "motor/results/datasets"
    (source / "nested/empty").mkdir(parents=True)
    (source / "nested/data.csv").write_bytes(b"x,y\n1,2\n")
    (source / ".metadata").write_text("metadata")
    return source


def test_copy_verify_cleanup(tmp_path):
    source = source_tree(tmp_path)
    destination = tmp_path / "archive/datasets_run"
    record = {}
    archive_datasets(source, destination, record)
    assert source.is_dir() and not list(source.iterdir())
    assert (destination / "nested/data.csv").read_bytes() == b"x,y\n1,2\n"
    assert (destination / "nested/empty").is_dir()
    assert (destination / ".metadata").read_text() == "metadata"
    assert record["status"] == "VERIFIED"
    assert record["cleanup_status"] == "COMPLETED"


@pytest.mark.parametrize("problem", ["collision", "copy", "corruption", "interrupt"])
def test_copy_failure_preserves_source(tmp_path, problem):
    source = source_tree(tmp_path)
    destination = tmp_path / "archive/run"
    record = {}
    import shutil

    real_copy = shutil.copytree

    def copy(src, dst, *args, **kwargs):
        if problem == "copy":
            raise OSError("disk full")
        if problem == "interrupt":
            raise KeyboardInterrupt
        result = real_copy(src, dst, *args, **kwargs)
        if Path(dst) == destination:
            (destination / ".metadata").write_text("corrupt")
        return result

    if problem == "collision":
        destination.mkdir(parents=True)
        (destination / "keep").write_text("old")
        with pytest.raises(FileExistsError):
            archive_datasets(source, destination, record)
        assert (destination / "keep").read_text() == "old"
    else:
        with (
            patch("tfm_total.datasets.shutil.copytree", side_effect=copy),
            pytest.raises((OSError, RuntimeError, KeyboardInterrupt)),
        ):
            archive_datasets(source, destination, record)
    assert (source / ".metadata").read_text() == "metadata"
    assert (source / "nested/data.csv").exists()
    assert record["status"] == "FAILED"
    assert record["cleanup_status"] == "NOT_STARTED"


def test_cleanup_failure_keeps_verified_copy(tmp_path):
    source = source_tree(tmp_path)
    destination = tmp_path / "archive/run"
    record = {}
    with (
        patch.object(Path, "unlink", side_effect=PermissionError),
        pytest.raises(PermissionError),
    ):
        archive_datasets(source, destination, record)
    assert (destination / "nested/data.csv").exists()
    assert record["status"] == "VERIFIED"
    assert record["cleanup_status"] == "FAILED"


@pytest.mark.parametrize("problem", ["missing", "empty", "link", "nested"])
def test_unsafe_or_empty_source(tmp_path, problem):
    source = tmp_path / "source"
    destination = tmp_path / "archive/run"
    if problem != "missing":
        source.mkdir()
    if problem == "link":
        (source / "link").symlink_to(tmp_path / "elsewhere")
    if problem == "nested":
        (source / "data").write_text("safe")
        destination = source / "archive/run"
    with pytest.raises(ValueError):
        archive_datasets(source, destination, {})
    assert not destination.exists()


@pytest.mark.parametrize("failure", [False, True])
def test_motor_integration_and_report(tmp_path, failure):
    config = replace(settings(tmp_path), datasets_archive_dir=tmp_path / "archive")
    source = config.motor.project / "results/datasets"
    source.mkdir(parents=True)
    (source / "data.csv").write_text("data")
    runner = ApplicationRunner(config, credentials())
    pipeline = Pipeline(runner.stages(Mock(), 5, 5), config.reports_dir, 5, 5)
    with patch.object(runner, "execute", side_effect=RuntimeError if failure else None):
        if failure:
            with pytest.raises(RuntimeError):
                pipeline.run()
        else:
            pipeline.run()
    report_path = next(config.reports_dir.glob("*.json"))
    report = json.loads(report_path.read_text())
    if failure:
        assert not config.datasets_archive_dir.exists()
        assert (source / "data.csv").exists()
        assert report["status"] == "FAILED"
    else:
        details = report["stages"][0]["datasets_archive"]
        destination = Path(__file__).resolve().parents[1] / details["destination"]
        assert destination.name == f"datasets_{details['timestamp']}_{report_path.stem}"
        assert (destination / "data.csv").read_text() == "data"
        assert not list(source.iterdir())
        assert report["status"] == "COMPLETED"


def test_configuration_relative_path(tmp_path):
    path = tmp_path / "config.toml"
    path.write_text(
        'env_file=".env"\nreports_dir="reports"\n[motor]\n'
        'project="motor"\npython="python"\ncsv="batch.csv"\n'
        'datasets_archive_dir="archive"\n'
    )
    assert Settings.load(path, 5, 5).datasets_archive_dir == tmp_path / "archive"


def test_interactive_cancel_preserves_previous_datasets(tmp_path):
    config = replace(
        settings(tmp_path), datasets_archive_dir=tmp_path / "archive", motor_mode="interactive"
    )
    source = config.motor.project / "results/datasets"
    source.mkdir(parents=True)
    (source / "old.csv").write_text("old")
    runner = ApplicationRunner(config, credentials())
    with patch.object(runner, "execute"), pytest.raises(RuntimeError, match="no generó"):
        runner.motor()
    assert (source / "old.csv").read_text() == "old"
    assert not config.datasets_archive_dir.exists()


def test_copy_error_is_recorded(tmp_path):
    config = replace(settings(tmp_path), datasets_archive_dir=tmp_path / "archive")
    source = config.motor.project / "results/datasets"
    source.mkdir(parents=True)
    (source / "data.csv").write_text("data")
    runner = ApplicationRunner(config, credentials())
    with (
        patch.object(runner, "execute"),
        patch("tfm_total.datasets.shutil.copytree", side_effect=OSError),
        pytest.raises(OSError),
    ):
        Pipeline(runner.stages(Mock(), 5, 5), config.reports_dir, 5, 5).run()
    report = json.loads(next(config.reports_dir.glob("*.json")).read_text())
    details = report["stages"][0]["datasets_archive"]
    assert report["status"] == "FAILED"
    assert details["status"] == "FAILED"
    assert details["cleanup_status"] == "NOT_STARTED"
    assert (Path(__file__).resolve().parents[1] / details["destination"]).resolve().parent == config.datasets_archive_dir
    assert (source / "data.csv").read_text() == "data"
