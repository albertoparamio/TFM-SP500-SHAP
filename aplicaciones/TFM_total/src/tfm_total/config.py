
"""Configuración explícita de rutas, intérpretes y conexión común a las etapas."""

import tomllib
from dataclasses import dataclass, field
from pathlib import Path

from dotenv import dotenv_values
from psycopg.conninfo import make_conninfo


@dataclass(frozen=True)
class Application:
    """Ubicación del código y del intérprete propio de una aplicación."""

    project: Path
    python: Path
    module: str


@dataclass(frozen=True)
class Settings:
    """Configuración del coordinador, sin credenciales cargadas durante el plan."""

    env_file: Path
    reports_dir: Path
    collector: Application
    etl: Application
    motor: Application
    motor_mode: str
    motor_csv: Path
    resources_dir: Path = Path("resources")
    maintenance_database: str = "postgres"
    datasets_archive_dir: Path | None = None

    # Directorio de archivos maestros de experimentos de la fase 6.
    experiments_dir: Path | None = None

    @classmethod
    def load(cls, path: Path, level: int = 5, from_level: int = 1) -> "Settings":
        """Lee TOML y resuelve rutas respecto a su ubicación, no al directorio actual."""
        path = path.resolve()
        with path.open("rb") as stream:
            data = tomllib.load(stream)

        def resolve(value: str) -> Path:
            """Expande el directorio personal y ancla rutas relativas al TOML."""
            return (
                Path(value).expanduser()
                if Path(value).expanduser().is_absolute()
                else path.parent / value
            )

        def app(name: str, module: str, minimum: int) -> Application:
            """Construye una aplicación sin importar su código ni iniciar procesos."""
            if not from_level <= minimum <= level:
                return Application(path.parent, path.parent, module)
            return Application(
                resolve(data[name]["project"]), resolve(data[name]["python"]), module
            )

        mode = data["motor"].get("mode", "batch") if level >= 5 else "batch"
        if mode not in {"batch", "interactive"}:
            raise ValueError("motor.mode debe ser batch o interactive")
        return cls(
            resolve(data["env_file"]),
            resolve(data["reports_dir"]),
            app("collector", "tfm_data_collector", 2),
            app("etl", "tfm_etl_raw_to_clean", 3),
            app("motor", "tfm_datasets", 5),
            mode,
            resolve(data["motor"]["csv"]) if level >= 5 else path.parent,
            resolve(data.get("resources_dir", "resources")),
            data.get("maintenance_database", "postgres"),
            resolve(data["motor"]["datasets_archive_dir"])
            if level >= 5 and "datasets_archive_dir" in data["motor"]
            else None,

            # La configuración de experimentos es opcional para
            # mantener la compatibilidad con los TOML anteriores.
            resolve(data["experiments_dir"])
            if "experiments_dir" in data
            else None,
        )


@dataclass(frozen=True)
class Credentials:
    """Conexión y claves de proveedores; su representación nunca muestra secretos."""

    values: dict[str, str] = field(repr=False)

    @classmethod
    def load(
        cls, path: Path, level: int = 5, database: str | None = None, from_level: int = 1
    ) -> "Credentials":
        """Exige conexión completa y claves de proveedores solo cuando se solicita RAW."""
        if not path.is_file():
            raise ValueError("Falta .env; configura una base vacía de reproducción.")
        values = {k: v for k, v in dotenv_values(path, interpolate=False).items() if v is not None}
        if database is not None:
            values["DB_NAME"] = database
        required: tuple[str, ...] = (
            "DB_HOST",
            "DB_PORT",
            "DB_NAME",
            "DB_USER",
            "DB_PASSWORD",
        )
        if from_level <= 2 <= level:
            required += ("FRED_API_KEY", "NASDAQ_DATA_LINK_API_KEY")
        missing = [k for k in required if not values.get(k)]
        if missing:
            raise ValueError("Faltan parámetros en .env: " + ", ".join(missing))
        return cls(values)

    @property
    def dsn(self) -> str:
        """Construye la conexión sin concatenación ni exposición de contraseñas."""
        names = {
            "host": "DB_HOST",
            "port": "DB_PORT",
            "dbname": "DB_NAME",
            "user": "DB_USER",
            "password": "DB_PASSWORD",
        }
        return make_conninfo(**{k: self.values[v] for k, v in names.items()})

    def pg_environment(self) -> dict[str, str]:
        """Traduce la conexión común al formato que utiliza tfm-datasets."""
        return {
            pg: self.values[db]
            for pg, db in {
                "PGHOST": "DB_HOST",
                "PGPORT": "DB_PORT",
                "PGDATABASE": "DB_NAME",
                "PGUSER": "DB_USER",
                "PGPASSWORD": "DB_PASSWORD",
            }.items()
        }
