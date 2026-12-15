"""Construcción y ciclo de vida del motor SQLAlchemy para PostgreSQL.

Lee .env sin interpolación; crea la URL sin concatenar contraseñas.
La conexión efectiva se abre cuando un consumidor utiliza el motor."""

from pathlib import Path

from dotenv import dotenv_values
from sqlalchemy import URL, Engine, create_engine, text

from tfm_data_collector.paths import application_path


class Database:
    """Gestiona la conexión del proyecto con PostgreSQL."""

    def __init__(self, env_path: Path) -> None:
        """Prepara el motor con las variables DB_* del archivo env_path.

        Args:
            env_path: Path al .env; DB_HOST, DB_PORT, DB_NAME, DB_USER y
                DB_PASSWORD son obligatorias. No se interpola el contenido.

        Raises:
            FileNotFoundError: falta el archivo.
            ValueError: falta configuración o el puerto no es entero.

        El motor usa pool_pre_ping y timeout de conexión de 10 segundos. No crea
        la base de datos, roles ni tablas; la conexión se establece bajo demanda."""
        env_path = application_path(env_path)
        if not env_path.is_file():
            raise FileNotFoundError("No se encuentra el archivo de configuración.")

        config = dotenv_values(env_path, interpolate=False)
        required = (
            "DB_HOST",
            "DB_PORT",
            "DB_NAME",
            "DB_USER",
            "DB_PASSWORD",
        )
        missing = [key for key in required if not config.get(key)]

        if missing:
            raise ValueError(f"Faltan variables de configuración: {', '.join(missing)}")

        url = URL.create(
            drivername="postgresql+psycopg",
            username=config["DB_USER"],
            password=config["DB_PASSWORD"],
            host=config["DB_HOST"],
            port=int(config["DB_PORT"]),
            database=config["DB_NAME"],
        )

        self._engine = create_engine(
            url,
            pool_pre_ping=True,
            connect_args={"connect_timeout": 10},
        )

    @property
    def engine(self) -> Engine:
        """Devuelve el Engine compartido por los repositorios.

        El llamante no recibe una conexión abierta ni una transacción. La propiedad
        no comprueba por sí sola que PostgreSQL esté accesible."""
        return self._engine

    def check_connection(self) -> dict[str, str]:
        """Abre una conexión y devuelve database_name y username efectivos.

        Returns:
            dict[str, str]: nombres obtenidos del servidor.

        Raises:
            SQLAlchemyError: conexión o consulta fallida.

        No modifica datos. No devuelve contraseña ni URL de conexión."""
        query = text(
            "SELECT current_database() AS database_name, current_user AS username"
        )

        with self._engine.connect() as connection:
            row = connection.execute(query).mappings().one()
            return dict(row)

    def close(self) -> None:
        """Libera las conexiones del pool mediante Engine.dispose().

        Returns:
            None. No elimina la base ni los archivos y no confirma transacciones
            abiertas de otros consumidores."""
        self._engine.dispose()
