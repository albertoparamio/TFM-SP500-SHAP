import json
from pathlib import Path
from unittest.mock import patch
from typer.testing import CliRunner
from tfm_datasets.paths import ROOT, resolve_path
from tfm_datasets.cli.app import app
from tfm_datasets.modules.m04_datasets.batch import BatchConfigurationReader, BatchReport


def test_relative_input_ignores_cwd(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    reader = BatchConfigurationReader('SPY_H5_caracteristicas.csv')
    assert reader.csv_path == ROOT / 'SPY_H5_caracteristicas.csv'
    assert reader.read()


def test_manifest_relative_references_resolve(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    source = ROOT / 'SPY_H5_caracteristicas.csv'
    import hashlib
    data = source.read_bytes()
    report = BatchReport(source, data, hashlib.sha256(data).hexdigest(), ',', 1, tmp_path/'batch')
    manifest = json.loads(report.manifest_path.read_text())
    for value in [manifest['input']['original_path'], manifest['input']['copy_path'], *manifest['artifacts'].values()]:
        assert not Path(value).is_absolute()
        assert resolve_path(value).is_file()
    assert resolve_path(manifest['input']['copy_path']).read_bytes() == data


def test_external_service_file_does_not_connect(tmp_path, monkeypatch):
    import os
    service = tmp_path/'services.conf'
    service.write_text('[test]\nhost=localhost\n')
    with patch('tfm_datasets.cli.app.MotorTFMRunner') as runner:
        result = CliRunner().invoke(app, ['--credentials-file', str(service), 'batch', 'missing.csv'])
    assert os.environ['PGSERVICEFILE'] == str(service)
    # Configurar un archivo no persiste credenciales en artefactos.
    monkeypatch.delenv('PGSERVICEFILE')
