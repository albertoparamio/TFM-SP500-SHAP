"""Selección CLI y cierre de recursos; sin archivos .env ni conexión real."""

from types import SimpleNamespace

import pytest

from tfm_data_collector import __main__ as cli


@pytest.fixture
def calls(monkeypatch):
    events = []
    monkeypatch.setattr(
        cli,
        "load_catalog",
        lambda: {
            "sources": {
                "yahoo": {
                    "enabled": True,
                    "instruments": [
                        {"symbol": "SPY", "enabled": True},
                        {"symbol": "^VIX", "enabled": True},
                    ],
                },
                "fred": {
                    "enabled": True,
                    "series": [{"symbol": "DGS10", "enabled": True}],
                },
                "wiki": {"enabled": True},
            }
        },
    )
    monkeypatch.setattr(
        cli,
        "dotenv_values",
        lambda *a, **k: {"FRED_API_KEY": "test", "NASDAQ_DATA_LINK_API_KEY": "test"},
    )
    monkeypatch.setattr(
        cli,
        "Database",
        lambda _: SimpleNamespace(engine=None, close=lambda: events.append("closed")),
    )
    monkeypatch.setattr(
        cli,
        "InitialLoadRepository",
        lambda _: SimpleNamespace(assert_empty=lambda *a: None),
    )
    monkeypatch.setattr(cli, "YFinanceInstrumentProvider", lambda symbol: symbol)
    monkeypatch.setattr(cli, "FredProvider", lambda _: object())
    monkeypatch.setattr(cli, "WikiProvider", lambda _: object())

    def loaded(name, symbol=None):
        events.append((name, symbol))
        return 2

    monkeypatch.setattr(
        cli,
        "InitialLoadService",
        lambda _: SimpleNamespace(
            yahoo=lambda symbol: loaded("yahoo", symbol),
            fred=lambda provider, symbol: loaded("fred", symbol),
            wiki=lambda provider: loaded("wiki"),
        ),
    )
    return events


@pytest.mark.parametrize(
    "arguments,expected",
    [
        (["--source", "yahoo", "--symbols", "spy", "SPY"], [("yahoo", "SPY")]),
        (["--source", "fred"], [("fred", "DGS10")]),
        (["--source", "wiki"], [("wiki", None)]),
        ([], [("yahoo", "SPY"), ("yahoo", "^VIX"), ("fred", "DGS10"), ("wiki", None)]),
    ],
)
def test_selects_initial_loads(monkeypatch, calls, arguments, expected):
    monkeypatch.setattr("sys.argv", ["program", "download", *arguments])
    cli.DownloadCommand().run()
    assert calls == [*expected, "closed"]


@pytest.mark.parametrize(
    "argv",
    [
        [],
        ["restore"],
        ["download", "--source", "wiki", "--symbols", "AAA"],
        ["download", "--source", "yahoo", "--end", "2026-10-22"],
    ],
)
def test_rejected_routes_do_not_connect(monkeypatch, calls, argv):
    monkeypatch.setattr("sys.argv", ["program", *argv])
    with pytest.raises(SystemExit) as exc:
        cli.DownloadCommand().run()
    assert exc.value.code == 2
    assert calls == []


def test_failure_stops_and_closes(monkeypatch, calls):
    def fail(_):
        raise ValueError("destino ocupado")

    monkeypatch.setattr(
        cli, "InitialLoadService", lambda _: SimpleNamespace(yahoo=fail)
    )
    monkeypatch.setattr("sys.argv", ["program", "download", "--source", "yahoo"])
    with pytest.raises(SystemExit) as exc:
        cli.DownloadCommand().run()
    assert exc.value.code == 1 and calls == ["closed"]


def test_disabled_source_rejected_before_connection(monkeypatch, calls):
    monkeypatch.setattr(
        cli, "load_catalog", lambda: {"sources": {"wiki": {"enabled": False}}}
    )
    monkeypatch.setattr("sys.argv", ["program", "download", "--source", "wiki"])
    with pytest.raises(SystemExit) as exc:
        cli.DownloadCommand().run()
    assert exc.value.code == 2 and calls == []


def test_configuration_path_is_shared_and_ignores_cwd(monkeypatch, calls, tmp_path):
    root = tmp_path / "application"
    root.mkdir()
    elsewhere = tmp_path / "cwd"
    elsewhere.mkdir()
    (elsewhere / ".env").write_text("DECOY=must-not-be-read\n")
    config = tmp_path / "external.env"
    monkeypatch.setenv("TFM_COLLECTOR_ROOT", str(root))
    monkeypatch.setenv("TFM_COLLECTOR_ENV_FILE", str(config))
    monkeypatch.chdir(elsewhere)
    observed = []
    monkeypatch.setattr(
        cli, "dotenv_values", lambda path, **kw: observed.append(path) or {}
    )
    monkeypatch.setattr(
        cli,
        "Database",
        lambda path: (
            observed.append(path) or SimpleNamespace(engine=None, close=lambda: None)
        ),
    )
    monkeypatch.setattr("sys.argv", ["program", "download", "--source", "yahoo"])
    cli.DownloadCommand().run()
    assert observed == [config, config]
