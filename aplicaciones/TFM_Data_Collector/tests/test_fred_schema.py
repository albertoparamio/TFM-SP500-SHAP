"""Migración FRED real en PostgreSQL aislado; nunca lee .env ni consulta FRED."""

import os
from pathlib import Path

import pytest
from sqlalchemy import create_engine, text
from sqlalchemy.exc import DBAPIError

SQL = (
    Path(__file__).resolve().parents[1] / "migrations/004_fred_current_download.sql"
).read_text()


@pytest.fixture
def engine():
    dsn = os.environ.get("FRED_SCHEMA_TEST_DSN")
    if not dsn:
        pytest.skip("Requiere PostgreSQL desechable explícito")
    engine = create_engine(dsn)
    owned = False
    try:
        with engine.begin() as c:
            c.execute(text("CREATE SCHEMA raw"))
        owned = True
        with engine.begin() as c:
            c.exec_driver_sql(
                (Path(__file__).parent / "fixtures/fred_legacy_schema.sql").read_text()
            )
        yield engine
    finally:
        if owned:
            with engine.begin() as c:
                c.execute(text("DROP SCHEMA raw CASCADE"))
        engine.dispose()


def migrate(engine):
    with engine.connect().execution_options(isolation_level="AUTOCOMMIT") as c:
        try:
            c.exec_driver_sql(SQL)
        except DBAPIError:
            c.exec_driver_sql("ROLLBACK")
            raise


def columns(engine):
    with engine.connect() as c:
        return set(
            c.execute(
                text(
                    "SELECT column_name FROM information_schema.columns WHERE table_schema='raw' AND table_name='fred_downloads' "
                )
            ).scalars()
        )


def insert_download(c, legacy=False):
    c.execute(
        text("INSERT INTO raw.fred_series VALUES ('DGS10') ON CONFLICT DO NOTHING")
    )
    extra_columns = ",content_sha256" if legacy else ""
    extra_values = ",'old-digest'" if legacy else ""
    return c.execute(
        text(f"""INSERT INTO raw.fred_downloads
        (series_id, source_file, downloaded_at, observation_count, metadata, request, page_metadata{extra_columns})
        VALUES ('DGS10','original.json','2026-10-29T00:00:00Z',1,'{{}}','{{}}','[]'{extra_values}) RETURNING download_id""")
    ).scalar_one()


def test_empty_schema_migration_repeat(engine):
    migrate(engine)
    migrate(engine)
    assert "content_sha256" not in columns(engine)
    assert "previous_backup" in columns(engine)


def test_one_current_download_and_original_values(engine):
    migrate(engine)
    with engine.begin() as c:
        identifier = insert_download(c)
        c.execute(
            text("""INSERT INTO raw.fred_observations VALUES
            (:id,0,'2026-10-28','.','2026-10-29','2026-10-29','{"value":"."}')"""),
            {"id": identifier},
        )
    with pytest.raises(DBAPIError), engine.begin() as c:
        insert_download(c)
    migrate(engine)  # Nueva estructura con datos: repetición no destructiva.
    with engine.connect() as c:
        assert (
            c.execute(
                text("SELECT value_original FROM raw.fred_observations")
            ).scalar_one()
            == "."
        )
        assert (
            c.execute(text("SELECT count(*) FROM raw.fred_downloads")).scalar_one() == 1
        )
        assert (
            c.execute(
                text("SELECT previous_backup FROM raw.fred_downloads")
            ).scalar_one()
            is None
        )


def test_legacy_data_blocks_migration_without_loss(engine):
    with engine.begin() as c:
        insert_download(c, legacy=True)
    with pytest.raises(DBAPIError, match="instantáneas antiguas"):
        migrate(engine)
    assert "content_sha256" in columns(engine)
    assert "previous_backup" not in columns(engine)
    with engine.connect() as c:
        assert (
            c.execute(
                text("SELECT content_sha256 FROM raw.fred_downloads")
            ).scalar_one()
            == "old-digest"
        )


def test_external_dependency_rolls_back_all_schema_changes(engine):
    with engine.begin() as c:
        c.execute(
            text(
                "CREATE VIEW raw.consumer AS SELECT content_sha256 FROM raw.fred_downloads"
            )
        )
    with pytest.raises(DBAPIError):
        migrate(engine)
    assert "content_sha256" in columns(engine)
    assert "previous_backup" not in columns(engine)
    with engine.connect() as c:
        assert (
            c.execute(text("SELECT to_regclass('raw.consumer')")).scalar_one()
            == "raw.consumer"
        )


def test_observation_foreign_key_remains_enforced(engine):
    migrate(engine)
    with pytest.raises(DBAPIError), engine.begin() as c:
        c.execute(
            text("""INSERT INTO raw.fred_observations VALUES
                (999,0,'2026-10-28','1','2026-10-29','2026-10-29','{}')""")
        )
