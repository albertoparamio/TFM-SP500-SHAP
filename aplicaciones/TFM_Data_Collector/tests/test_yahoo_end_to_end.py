"""Regresión del servicio histórico interno, fuera de la CLI de carga inicial."""

import pytest
from sqlalchemy import text
from test_yahoo_replacement import engine as database_fixture
from test_yahoo_replacement import read, sample, service

engine = database_fixture


def test_interrupt_after_delete_rolls_back_unlocks_and_retries(
    engine, tmp_path, monkeypatch
):
    service(engine, tmp_path, sample()).execute()
    before = read(engine)
    runner = service(engine, tmp_path, sample(4))
    original = runner.repository.read_current

    def interrupted(connection, symbol):
        state = original(connection, symbol)
        # Se invoca al releer después de INSERT, antes del commit.
        if state is not None and len(state["rows"]) == 4:
            raise KeyboardInterrupt("interrupción antes de confirmar")
        return state

    monkeypatch.setattr(runner.repository, "read_current", interrupted)
    with pytest.raises(KeyboardInterrupt):
        runner.execute()
    assert read(engine) == before  # También comprueba liberación del bloqueo.
    assert list((tmp_path / "temp").rglob("download.zip"))
    assert list((tmp_path / "history").rglob("*.zip"))
    result = service(engine, tmp_path, sample(4)).execute()
    assert result.rows == 4
    with engine.connect() as connection:
        count, distinct = connection.execute(
            text("SELECT count(*), count(DISTINCT price_date) FROM raw.daily_prices")
        ).one()
    assert count == distinct == 4
