"""Lanzador de PyCharm; instalar primero el proyecto con pip install -e '.[dev]'."""

from tfm_etl_raw_to_clean.cli import main

if __name__ == "__main__":
    raise SystemExit(main())
