"""Intervalos y protecciones de destino, sin PostgreSQL ni procesos externos."""

import json
from dataclasses import replace
from unittest.mock import MagicMock, Mock, patch

import psycopg
import pytest
from test_pipeline import credentials, settings

from tfm_total.cli import main
from tfm_total.config import Credentials, Settings
from tfm_total.database import ModelDatabase
from tfm_total.pipeline import ApplicationRunner

RANGES = [(start, end) for start in range(1, 6) for end in range(start, 6)]


@pytest.fixture(autouse=True)
def no_external_operations():
    with (
        patch("psycopg.connect", side_effect=AssertionError("Conexión real prohibida")),
        patch("subprocess.Popen", side_effect=AssertionError("Proceso real prohibido")),
    ):
        yield


@pytest.mark.parametrize("start,end", RANGES)
@pytest.mark.parametrize("command", ["plan", "check", "run"])
def test_cli_interval(start, end, command, tmp_path, capsys):
    config = settings(tmp_path)
    events = []
    with (
        patch("tfm_total.cli.Settings.load", return_value=config),
        patch("tfm_total.cli.Credentials.load", return_value=credentials()) as load,
        patch("tfm_total.cli.DatabaseBootstrap") as boot,
        patch("tfm_total.cli.ModelDatabase") as database,
        patch.object(ApplicationRunner, "check") as check,
        patch.object(ApplicationRunner, "collector", side_effect=lambda: events.append(2)),
        patch.object(ApplicationRunner, "etl", side_effect=lambda: events.append(3)),
        patch.object(ApplicationRunner, "motor", side_effect=lambda: events.append(5)),
    ):
        admin = boot.return_value.connect_admin.return_value.__enter__.return_value
        admin.execute.return_value.fetchone.return_value = (True,)
        boot.return_value.create.side_effect = lambda _: events.append(1)
        database.return_value.calculate.side_effect = lambda: events.append(4)
        assert (
            main([command, "--expect-database", "test", "--from", str(start), "--to", str(end)])
            == 0
        )
        if command == "plan":
            lines = capsys.readouterr().out.splitlines()
            assert [int(line[0]) for line in lines if line[:1].isdigit()] == list(
                range(start, end + 1)
            )
            load.assert_not_called()
            check.assert_not_called()
            boot.return_value.connect_admin.assert_not_called()
            database.return_value.check_existing.assert_not_called()
        else:
            check.assert_called_once_with(level=end, from_level=start)
            if start == 1:
                database.return_value.check_existing.assert_not_called()
            else:
                database.return_value.check_existing.assert_called_once_with(
                    start, end, resources_dir=config.resources_dir
                )
                boot.return_value.check.assert_not_called()
                boot.return_value.create.assert_not_called()
            if command == "check":
                assert events == []
                if start > 1:
                    boot.return_value.connect_admin.assert_not_called()
                assert not config.reports_dir.exists()
            else:
                assert events == list(range(start, end + 1))
                assert admin.execute.call_args.args[1] == ("test",)
                report = json.loads(next(config.reports_dir.glob("*.json")).read_text())
                assert report["status"] == "COMPLETED"
                assert (report["from_level"], report["to_level"], report["level"]) == (
                    start,
                    end,
                    end,
                )
                assert len(report["stages"]) == end - start + 1


@pytest.mark.parametrize("command", ["plan", "check", "run"])
@pytest.mark.parametrize(
    "args",
    [
        ["--from", "0"],
        ["--from", "7"],
        ["--from", "abc"],
        ["--from", "1.5"],
        ["--from"],
        ["--to", "0"],
        ["--to", "7"],
        ["--to", "1.5"],
        ["--to"],
        ["--from", "4", "--to", "3"],
        ["--from", "4", "--level", "2"],
        ["--to", "3", "--level", "4"],
        ["--level", "4", "--to", "3"],
    ],
)
def test_invalid_interval_before_side_effects(command, args):
    with patch("tfm_total.cli.Settings.load") as load, pytest.raises(SystemExit) as error:
        main([command, *args])
    assert error.value.code == 2
    load.assert_not_called()


@pytest.mark.parametrize(
    "args", [[], ["--to", "5"], ["--level", "5"], ["--to", "5", "--level", "5"]]
)
def test_aliases_and_defaults(args, capsys):
    assert main(["plan", *args]) == 0
    assert "Fases solicitadas: 1–5" in capsys.readouterr().out


@pytest.mark.parametrize("start", [2, 3, 4, 5])
@pytest.mark.parametrize("failure", ["lock", "preflight", "missing_database"])
def test_existing_failure_before_any_stage(start, failure, tmp_path):
    with (
        patch("tfm_total.cli.Settings.load", return_value=settings(tmp_path)),
        patch("tfm_total.cli.Credentials.load", return_value=credentials()),
        patch("tfm_total.cli.DatabaseBootstrap") as boot,
        patch("tfm_total.cli.ModelDatabase") as database,
        patch.object(ApplicationRunner, "check"),
        patch.object(ApplicationRunner, "stages") as stages,
    ):
        admin = boot.return_value.connect_admin.return_value.__enter__.return_value
        admin.execute.return_value.fetchone.return_value = (failure != "lock",)
        if failure != "lock":
            database.return_value.check_existing.side_effect = (
                psycopg.OperationalError("Base inexistente")
                if failure == "missing_database"
                else ValueError("Destino no preparado")
            )
        assert main(["run", "--expect-database", "test", "--from", str(start)]) == (
            3 if failure == "missing_database" else 1
        )
        boot.return_value.create.assert_not_called()
        stages.assert_not_called()
        if failure == "lock":
            database.return_value.check_existing.assert_not_called()


@pytest.mark.parametrize("start,end", RANGES)
def test_only_requested_config_and_credentials(start, end, tmp_path):
    config = tmp_path / "config.toml"
    content = 'env_file=".env"\nreports_dir="reports"\n'
    for phase, name in [(2, "collector"), (3, "etl"), (5, "motor")]:
        if start <= phase <= end:
            content += f'[{name}]\nproject="{name}"\npython="{name}/python"\n'
            if phase == 5:
                content += 'csv="batch.csv"\nmode="batch"\n'
    config.write_text(content)
    loaded = Settings.load(config, level=end, from_level=start)
    env = tmp_path / ".env"
    env.write_text("\n".join(f"{key}={value}" for key, value in credentials().values.items()))
    if start <= 2 <= end:
        with pytest.raises(ValueError, match="FRED_API_KEY"):
            Credentials.load(env, level=end, from_level=start)
    else:
        assert Credentials.load(env, level=end, from_level=start).values["DB_NAME"] == "test"
    # Build only the applications in the interval; all other paths remain absent.
    for phase, app in [(2, loaded.collector), (3, loaded.etl), (5, loaded.motor)]:
        if start <= phase <= end:
            (app.project / "src" / app.module).mkdir(parents=True)
            app.python.touch()
    if start <= 2 <= end:
        (tmp_path / "reference_ids.json").write_text('{"yahoo": [], "fred": []}')
        (loaded.collector.project / "src/tfm_data_collector/download_catalog.json").write_text(
            '{"sources": {"yahoo": {"enabled": true, "instruments": []}, '
            '"fred": {"enabled": true, "series": []}, "wiki": {"enabled": true}}}'
        )
    if end == 5:
        (loaded.motor.python.parent / "tfm-datasets").touch()
        loaded.motor_csv.touch()
    with patch(
        "subprocess.run",
        side_effect=lambda cmd, **kw: Mock(
            returncode=0, stdout="3.13" if cmd[0] == str(loaded.collector.python) else "3.12"
        ),
    ) as probe:
        ApplicationRunner(replace(loaded, resources_dir=tmp_path), credentials()).check(end, start)
        assert probe.call_count == sum(start <= phase <= end for phase in (2, 3, 5))


RAW = {
    "daily_prices",
    "fred_downloads",
    "fred_observations",
    "fred_series",
    "instruments",
    "wiki_downloads",
    "wiki_pages",
    "wiki_prices",
}
CLEAN = {
    "audit_wiki_20171108",
    "catalog_instruments",
    "control_etl_audit",
    "control_etl_runs",
    "etl_daily_prices",
    "etl_fred_observations",
    "etl_manifests",
    "etl_rule_details",
    "etl_wiki_prices",
    "map_fred_series",
    "map_wiki_series",
}
CATALOGS = {
    "catalog_instruments",
    "catalog_features",
    "catalog_feature_families",
    "catalog_feature_instruments",
}


class ReadOnlyDatabase:
    """Servidor simulado que rechaza cualquier consulta no SELECT."""

    def __init__(self, start):
        self.tables = {
            "raw": RAW.copy(),
            "clean": CLEAN.copy(),
            "model": CATALOGS | {f"data_{i}" for i in range(44)},
        }
        self.rows = {("model", name) for name in CATALOGS}
        if start == 3:
            self.rows.update(
                ("raw", t) for t in ("daily_prices", "fred_observations", "wiki_prices")
            )
        if start == 4:
            self.rows.update(
                ("clean", t)
                for t in ("etl_daily_prices", "etl_fred_observations", "etl_wiki_prices")
            )
        if start == 5:
            self.rows.add(("model", "data_0"))
        self.identity = "test"
        self.version = 160000
        self.function = "model.calculate_all_model_schema()"
        self.calendar = "2026-10-21"
        self.schemas_queried = []

    def execute(self, query, params=None):
        query = query if isinstance(query, str) else query.as_string()
        assert query.startswith("SELECT ")
        result = Mock()
        if query == "SELECT current_database()":
            result.fetchone.return_value = (self.identity,)
        elif "server_version_num" in query:
            result.fetchone.return_value = (self.version,)
        elif "pg_tables" in query:
            self.schemas_queried.append(params[0])
            return [(t,) for t in sorted(self.tables[params[0]])]
        elif "max(calendar_date)" in query:
            result.fetchone.return_value = (self.calendar,)
        elif "to_regprocedure" in query:
            result.fetchone.return_value = (self.function,)
        else:
            assert query.startswith('SELECT EXISTS(SELECT 1 FROM "')
            schema, table = query.split('"')[1::2]
            result.fetchone.return_value = ((schema, table) in self.rows,)
        return result


def validate_existing(fake, start, end):
    db = ModelDatabase(credentials(), "test")
    context = MagicMock()
    context.__enter__.return_value = fake
    with (
        patch.object(db, "connect", return_value=context) as connect,
        patch.object(db, "_check_raw_complete"),
    ):
        db.check_existing(start, end)
        connect.assert_called_once_with(readonly=True)


@pytest.mark.parametrize("start,end", [(s, e) for s, e in RANGES if s > 1])
def test_existing_readonly_success(start, end):
    fake = ReadOnlyDatabase(start)
    validate_existing(fake, start, end)
    if start == 5:
        assert fake.schemas_queried == ["model"]
    if (start, end) == (3, 3):
        assert fake.schemas_queried == ["raw", "clean", "model"]


@pytest.mark.parametrize(
    "start,schema,table",
    [
        (2, "raw", "instruments"),
        (3, "clean", "control_etl_runs"),
        (4, "model", "data_0"),
    ],
)
def test_nonempty_target_rejected(start, schema, table):
    fake = ReadOnlyDatabase(start)
    fake.rows.add((schema, table))
    with pytest.raises(ValueError, match="no se vaciará"):
        validate_existing(fake, start, start)


@pytest.mark.parametrize(
    "start,schema,table",
    [
        (3, "raw", "wiki_prices"),
        (4, "clean", "etl_daily_prices"),
        (5, "model", "data_0"),
    ],
)
def test_missing_inputs_rejected(start, schema, table):
    fake = ReadOnlyDatabase(start)
    fake.rows.remove((schema, table))
    with pytest.raises(ValueError, match="Faltan datos"):
        validate_existing(fake, start, start)


@pytest.mark.parametrize(
    "change,match",
    [
        ("identity", "base esperada"),
        ("version", "PostgreSQL 16"),
        ("calendar", "calendario"),
        ("function", "calculate_all"),
        ("schema", "tablas requeridas"),
        ("catalog", "Falta cargar"),
        ("model_table", "44 tablas"),
    ],
)
def test_invalid_existing_structure(change, match):
    fake = ReadOnlyDatabase(4)
    if change == "identity":
        fake.identity = "other"
    elif change == "version":
        fake.version = 150000
    elif change == "calendar":
        fake.calendar = None
    elif change == "function":
        fake.function = None
    elif change == "schema":
        fake.tables["clean"].clear()
    elif change == "catalog":
        fake.rows.remove(("model", "catalog_features"))
    else:
        fake.tables["model"].remove("data_0")
    with pytest.raises(ValueError, match=match):
        validate_existing(fake, 4, 4)


@pytest.mark.parametrize("name", ["postgres", "template0", "template1", "tfm_sp500_shap", "x" * 64])
@pytest.mark.parametrize("command", ["plan", "check", "run"])
def test_reserved_database_still_rejected(name, command, tmp_path):
    with (
        patch("tfm_total.cli.Settings.load", return_value=settings(tmp_path)),
        patch("tfm_total.cli.Credentials.load", return_value=Credentials({"DB_NAME": name})),
        patch.object(ApplicationRunner, "check") as check,
    ):
        assert main([command, "--database", name, "--from", "3", "--to", "3"]) == 1
        check.assert_not_called()


@pytest.mark.parametrize(
    "error,code,status", [(RuntimeError, 1, "FAILED"), (KeyboardInterrupt, 130, "INTERRUPTED")]
)
def test_range_failure_report(error, code, status, tmp_path):
    with (
        patch("tfm_total.cli.Settings.load", return_value=settings(tmp_path)),
        patch("tfm_total.cli.Credentials.load", return_value=credentials()),
        patch("tfm_total.cli.DatabaseBootstrap") as boot,
        patch("tfm_total.cli.ModelDatabase") as database,
        patch.object(ApplicationRunner, "check"),
        patch.object(ApplicationRunner, "etl", side_effect=error("secret")),
        patch.object(ApplicationRunner, "motor") as motor,
    ):
        admin = boot.return_value.connect_admin.return_value.__enter__.return_value
        admin.execute.return_value.fetchone.return_value = (True,)
        assert main(["run", "--expect-database", "test", "--from", "3"]) == code
        database.return_value.calculate.assert_not_called()
        motor.assert_not_called()
        report_text = next((tmp_path / "reports").glob("*.json")).read_text()
        report = json.loads(report_text)
        assert report["status"] == status
        assert report["from_level"] == 3
        assert report["to_level"] == 5
        assert len(report["stages"]) == 1
        assert "secret" not in report_text


@pytest.mark.parametrize(
    "start,end,schema,table",
    [
        (2, 2, "clean", "control_etl_runs"),
        (2, 2, "model", "data_0"),
        (3, 3, "model", "data_0"),
    ],
)
def test_downstream_destinations_must_be_empty(start, end, schema, table):
    fake = ReadOnlyDatabase(start)
    fake.rows.add((schema, table))
    with pytest.raises(ValueError, match="no se vaciará"):
        validate_existing(fake, start, end)


@pytest.mark.parametrize(
    "problem",
    [
        None,
        "yahoo",
        "fred",
        "prices",
        "observations",
        "wiki_partial",
        "wiki_multiple",
        "wiki_count",
    ],
)
def test_raw_completeness(tmp_path, problem):
    (tmp_path / "reference_ids.json").write_text(
        json.dumps({"yahoo": [{"id": 1, "symbol": "SPY"}], "fred": [{"id": 2, "symbol": "FRED"}]})
    )
    conn = Mock()

    def execute(query):
        result = Mock()
        if query == "SELECT instrument_id,ticker FROM raw.instruments":
            result.fetchall.return_value = [] if problem == "yahoo" else [(1, "SPY")]
        elif query == "SELECT download_id,series_id FROM raw.fred_downloads":
            result.fetchall.return_value = [] if problem == "fred" else [(2, "FRED")]
        elif "FROM raw.instruments i" in query:
            result.fetchone.return_value = (problem == "prices",)
        elif "FROM raw.fred_downloads d" in query:
            result.fetchone.return_value = (problem == "observations",)
        elif "FROM raw.wiki_downloads" in query:
            result.fetchall.return_value = [("id", problem != "wiki_partial", 10)] * (
                2 if problem == "wiki_multiple" else 1
            )
        else:
            assert query == "SELECT count(*) FROM raw.wiki_prices"
            result.fetchone.return_value = (9 if problem == "wiki_count" else 10,)
        return result

    conn.execute.side_effect = execute
    db = ModelDatabase(credentials(), "test")
    if problem:
        with pytest.raises(ValueError, match="RAW"):
            db._check_raw_complete(conn, tmp_path)
    else:
        db._check_raw_complete(conn, tmp_path)
