"""Ejecuta toda la suite en PostgreSQL desechable sin leer el .env del proyecto.

Requiere initdb/pg_ctl de PostgreSQL 16 y dependencias dev del proyecto.
Solo usa socket Unix privado; detiene el servidor incluso si pytest falla.
Las fuentes remotas se simulan en las pruebas. No utiliza bases existentes.
"""

import getpass
import os
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
# Ruta estándar PGDG en Debian/Ubuntu; otros sistemas pueden configurarla.
PG_BIN = Path(os.environ.get("TFM_PG_BIN", "/usr/lib/postgresql/16/bin")).expanduser()
if not PG_BIN.is_absolute():
    PG_BIN = ROOT / PG_BIN


def main() -> int:
    """Crea configuración exclusiva, ejecuta pytest y devuelve su código de salida."""
    with tempfile.TemporaryDirectory(prefix="tfm-tests-") as directory:
        folder = Path(directory)
        cluster, socket = folder / "pg", folder / "socket"
        socket.mkdir(mode=0o700)
        subprocess.run(
            [
                str(PG_BIN / "initdb"),
                "-D",
                str(cluster),
                "--encoding=UTF8",
                "--no-locale",
                "--auth=trust",
            ],
            check=True,
            capture_output=True,
        )
        started = False
        try:
            subprocess.run(
                [
                    str(PG_BIN / "pg_ctl"),
                    "-D",
                    str(cluster),
                    "-l",
                    str(folder / "postgres.log"),
                    "-o",
                    f"-k {socket} -p 55488 -c listen_addresses=''",
                    "start",
                ],
                check=True,
            )
            started = True
            user = getpass.getuser()
            env_file = folder / "test.env"
            env_file.write_text(
                f"DB_HOST={socket}\nDB_PORT=55488\nDB_NAME=postgres\nDB_USER={user}\nDB_PASSWORD=unused-test-only\n"
            )
            dsn = f"postgresql+psycopg://{user}@/postgres?host={socket}&port=55488"
            environment = dict(
                os.environ,
                PYTHONPATH=str(ROOT / "src"),
                TFM_COLLECTOR_ROOT=str(ROOT),
                TFM_COLLECTOR_ENV_FILE=str(env_file),
                PYTEST_DISABLE_PLUGIN_AUTOLOAD="1",
                YAHOO_REPLACEMENT_TEST_DSN=dsn,
                YAHOO_SNAPSHOT_TEST_DSN=dsn,
                FRED_SCHEMA_TEST_DSN=dsn,
                INITIAL_LOAD_TEST_DSN=dsn,
                WIKI_TEST_ENV=str(env_file),
            )
            return subprocess.run(
                [sys.executable, "-m", "pytest", "-q", "tests"],
                cwd=ROOT,
                env=environment,
                check=False,
            ).returncode
        finally:
            if started:
                subprocess.run(
                    [str(PG_BIN / "pg_ctl"), "-D", str(cluster), "stop", "-m", "fast"],
                    check=True,
                )


if __name__ == "__main__":
    raise SystemExit(main())
