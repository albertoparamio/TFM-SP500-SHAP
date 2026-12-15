
"""Conexiones PostgreSQL de lectura mediante Psycopg y configuración libpq.

La resolución de servidor, base de datos y credenciales se delega a libpq
(variables PG*, servicios y archivos de configuración). No se abre ninguna
conexión al importar el módulo. Las consultas no modifican datos.
"""

from typing import Any

import psycopg


class DatabaseConnection:
    """Configura y abre conexiones independientes con transacciones de lectura.

    Attributes:
        connect_timeout (int): Tiempo de espera de conexión en segundos, remitido
            a Psycopg sin validación local. No es un límite para las consultas.
    """

    def __init__(self, connect_timeout: int = 10) -> None:
        """Guarda el tiempo de espera sin establecer una conexión.

        Args:
            connect_timeout (int): Tiempo de espera de libpq en segundos; por defecto 10.
                Su interpretación y validación corresponden al controlador.
        """
        self.connect_timeout = connect_timeout

    def connect(self) -> psycopg.Connection[tuple[Any, ...]]:
        """Abre una conexión con default_transaction_read_only activado.

        Returns:
            psycopg.Connection: Conexión abierta con filas de tipo tupla por defecto.
                El llamador debe cerrarla o utilizarla como gestor de contexto.

        Raises:
            ConnectionError: Psycopg no puede conectar. Sustituye psycopg.Error por
                un mensaje genérico y oculta su encadenamiento en la traza.
        """
        try:
            return psycopg.connect(
                connect_timeout=self.connect_timeout,
                options="-c default_transaction_read_only=on",
            )
        except psycopg.Error as exc:
            raise ConnectionError(
                "No se ha podido establecer la conexión con PostgreSQL. "
                "Comprueba el servidor, las credenciales y la configuración."
            ) from None

    def test_connection(self) -> dict[str, str]:
        """Consulta la identidad del servidor y cierra la conexión al terminar.

        Returns:
            dict[str, str]: Claves database, user y server_version obtenidas mediante
                current_database(), current_user y current_setting().

        Raises:
            ConnectionError: No se puede establecer la conexión.
            psycopg.Error: Falla la consulta o la gestión de la transacción.
        """
        with self.connect() as conn:
            with conn.cursor() as cursor:
                cursor.execute(
                    """
                    SELECT
                        current_database(),
                        current_user,
                        current_setting('server_version')
                    """
                )
                database, user, version = cursor.fetchone()

        return {
            "database": database,
            "user": user,
            "server_version": version,
        }
