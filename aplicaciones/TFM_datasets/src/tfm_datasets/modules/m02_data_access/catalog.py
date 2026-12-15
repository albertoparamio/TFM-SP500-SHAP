
"""Acceso de lectura al catálogo, las series financieras y el calendario.

Consulta los catálogos de características e instrumentos de model,
clean.etl_daily_prices y control.market_calendar. Los nombres de destino
procedentes del catálogo se componen con sql.Identifier; los filtros de
valores usan parámetros SQL. Cada consulta abre y cierra su propia conexión:
las lecturas sucesivas no constituyen una instantánea transaccional conjunta.
No imputa, transforma ni valida metodológicamente las series extraídas.
"""

from typing import Any
from datetime import date

from tfm_datasets.infrastructure.database.connection import DatabaseConnection

from psycopg import sql
from psycopg.rows import dict_row


class FeatureCatalog:
    """Consulta metadatos y observaciones almacenados en PostgreSQL.

    Attributes:
        database (DatabaseConnection): Servicio que proporciona conexiones de
            lectura; se conserva la instancia recibida.
    """

    def __init__(self, database: DatabaseConnection) -> None:
        """Asocia el proveedor de conexiones sin consultar PostgreSQL.

        Args:
            database (DatabaseConnection): Servicio usado en todas las consultas.
        """
        self.database = database

    def list_features(self) -> list[dict[str, Any]]:
        """Recupera todas las columnas del catálogo de características.

        Returns:
            list[dict[str, Any]]: Filas de model.catalog_features ordenadas por
                feature_id; lista vacía si no hay filas. Conserva tipos y nulos de SQL.

        Raises:
            ConnectionError: No se puede conectar con PostgreSQL.
            psycopg.Error: Falla una consulta o la gestión de la conexión.
        """
        query = """
            SELECT *
            FROM model.catalog_features
            ORDER BY feature_id
        """

        with self.database.connect() as conn:
            with conn.cursor(row_factory=dict_row) as cursor:
                cursor.execute(query)
                return cursor.fetchall()

    def get_feature(self, feature_id: int) -> dict[str, Any] | None:
        """Busca una característica por su identificador parametrizado.

        Args:
            feature_id (int): Identificador a comparar con feature_id, sin validación
                local de positividad.

        Returns:
            dict[str, Any] | None: Fila completa del catálogo, o None si no existe.

        Raises:
            ConnectionError: No se puede conectar con PostgreSQL.
            psycopg.Error: Falla una consulta o la gestión de la conexión.
        """
        query = """
            SELECT *
            FROM model.catalog_features
            WHERE feature_id = %s
        """

        with self.database.connect() as conn:
            with conn.cursor(row_factory=dict_row) as cursor:
                cursor.execute(query, (feature_id,))
                return cursor.fetchone()

    def validate_destination(self, feature_id: int) -> bool:
        """Comprueba que la columna de destino figure en information_schema.

        Args:
            feature_id (int): Identificador de la característica consultada.

        Returns:
            bool: True si destination_table tiene exactamente dos componentes
                separados por punto y destination_column existe en ese esquema y
                tabla. False si falta la característica, los nombres no son cadenas
                o el destino no existe. No comprueba tipos, contenido ni permisos
                de lectura sobre la tabla destino.

        Raises:
            KeyError: La fila del catálogo carece de las claves de destino.
            ConnectionError: No se puede conectar con PostgreSQL.
            psycopg.Error: Falla una consulta o la gestión de la conexión.
        """
        feature = self.get_feature(feature_id)

        if feature is None:
            return False

        destination_table = feature["destination_table"]
        destination_column = feature["destination_column"]

        if not isinstance(destination_table, str):
            return False

        if not isinstance(destination_column, str):
            return False

        parts = destination_table.split(".")

        if len(parts) != 2:
            return False

        schema_name, table_name = parts

        query = """
            SELECT EXISTS (
                SELECT 1
                FROM information_schema.columns
                WHERE table_schema = %s
                  AND table_name = %s
                  AND column_name = %s
            )
        """

        with self.database.connect() as conn:
            with conn.cursor() as cursor:
                cursor.execute(
                    query,
                    (schema_name, table_name, destination_column),
                )
                return cursor.fetchone()[0]

    def load_catalog(self) -> list[dict[str, Any]]:
        """Carga características con los metadatos de su familia.

        Returns:
            list[dict[str, Any]]: Filas ordenadas por family_id y feature_id con
                identificadores, family_code, family_name, code, description, formula,
                parameters, price_field, source_table, destination_table y
                destination_column. El INNER JOIN excluye características sin familia
                coincidente. Las fórmulas se recuperan como metadatos; no se evalúan.

        Raises:
            ConnectionError: No se puede conectar con PostgreSQL.
            psycopg.Error: Falla una consulta o la gestión de la conexión.
        """

        query = """
                SELECT f.feature_id, \
                       f.family_id, \
                       fa.family_code, \
                       fa.family_name, \
                       f.code, \
                       f.description, \
                       f.formula, \
                       f.parameters, \
                       f.price_field, \
                       f.source_table, \
                       f.destination_table, \
                       f.destination_column
                FROM model.catalog_features AS f
                         JOIN model.catalog_feature_families AS fa
                              ON f.family_id = fa.family_id
                ORDER BY f.family_id, f.feature_id \
                """

        with self.database.connect() as conn:
            with conn.cursor(row_factory=dict_row) as cursor:
                cursor.execute(query)
                return cursor.fetchall()

    def list_available_instruments(self, feature_id: int) -> list[dict[str, Any]]:
        """Agrupa las filas del destino por instrumento registrado.

        Args:
            feature_id (int): Característica cuyo destino se consulta.

        Returns:
            list[dict[str, Any]]: Instrumentos ordenados por ticker con instrument_id,
                ticker, name, available_observations, first_date y last_date. El conteo
                incluye todas las filas del destino, incluso valores predictores
                nulos; no filtra por destination_column. Devuelve [] si la
                característica no existe o no hay instrumentos coincidentes.

        Raises:
            ValueError: La tabla o columna de destino no es válida.
            KeyError: Faltan metadatos de destino.
            ConnectionError: No se puede conectar con PostgreSQL.
            psycopg.Error: Falla una consulta o la gestión de la conexión.
        """

        feature = self.get_feature(feature_id)

        if feature is None:
            return []

        if not self.validate_destination(feature_id):
            raise ValueError(
                f"Destino no válido para feature_id={feature_id}"
            )

        destination_table = feature["destination_table"]
        destination_column = feature["destination_column"]

        schema_name, table_name = destination_table.split(".")

        query = sql.SQL("""
                        SELECT m.instrument_id,
                               i.ticker,
                               i.name,
                               COUNT(*)    AS available_observations,
                               MIN(m.date) AS first_date,
                               MAX(m.date) AS last_date
                        FROM {}.{} AS m
                        JOIN model.catalog_feature_instruments AS fi
                          ON fi.instrument_id = m.instrument_id
                         AND fi.feature_id = %s
                        JOIN model.catalog_instruments AS i
                          ON i.instrument_id = fi.instrument_id
                        GROUP BY
                            m.instrument_id,
                            i.ticker,
                            i.name
                        ORDER BY i.ticker
                        """).format(
            sql.Identifier(schema_name),
            sql.Identifier(table_name),
        )

        with self.database.connect() as conn:
            with conn.cursor(row_factory=dict_row) as cursor:
                cursor.execute(query, (feature_id,))
                return cursor.fetchall()

    def extract_feature(
        self,
        feature_id: int,
        instrument_id: int,
    ) -> list[dict[str, Any]]:
        """Extrae la serie completa de una característica y un instrumento.

        Args:
            feature_id (int): Característica que determina tabla y columna destino.
            instrument_id (int): Instrumento usado como filtro SQL.

        Returns:
            list[dict[str, Any]]: Filas con date y feature_value, ordenadas por date.
                Conserva nulos y duplicados. Puede estar vacía; no exige que el
                instrumento figure en model.catalog_instruments.

        Raises:
            ValueError: No existe la característica o el destino no es válido.
            KeyError: Faltan metadatos de destino.
            ConnectionError: No se puede conectar con PostgreSQL.
            psycopg.Error: Falla una consulta o la gestión de la conexión.
        """

        feature = self.get_feature(feature_id)

        if feature is None:
            raise ValueError(
                f"Característica inexistente: {feature_id}"
            )

        if not self.validate_destination(feature_id):
            raise ValueError(
                f"Destino no válido para feature_id={feature_id}"
            )

        destination_table = feature["destination_table"]
        destination_column = feature["destination_column"]

        schema_name, table_name = destination_table.split(".")

        query = sql.SQL("""
            SELECT
                date,
                {} AS feature_value
            FROM {}.{}
            WHERE instrument_id = %s
            ORDER BY date
        """).format(
            sql.Identifier(destination_column),
            sql.Identifier(schema_name),
            sql.Identifier(table_name),
            sql.Identifier(destination_column),
        )

        with self.database.connect() as conn:
            with conn.cursor(row_factory=dict_row) as cursor:
                cursor.execute(query, (instrument_id,))
                return cursor.fetchall()


    def extract_prices(
        self,
        instrument_id: int,
        start_date: date | None=None,
        end_date: date | None=None,
    ) -> list[dict[str, Any]]:
        """Lee cierres ajustados del instrumento desde clean.etl_daily_prices.

        Args:
            instrument_id (int): Identificador filtrado en la consulta.
            start_date (date | None): Límite inferior inclusivo; None no lo restringe.
            end_date (date | None): Límite superior inclusivo; None no lo restringe.

        Returns:
            list[dict[str, Any]]: Filas date y adjusted_close ordenadas por price_date,
                sin conversión ni exclusión de nulos. Un rango sin filas devuelve [].
                No se incluye automáticamente una sesión anterior al límite inicial.

        Raises:
            ConnectionError: No se puede conectar con PostgreSQL.
            psycopg.Error: Falla una consulta o la gestión de la conexión.
        """

        query = """
            SELECT
                price_date AS date,
                adjusted_close AS adjusted_close
            FROM clean.etl_daily_prices
            WHERE instrument_id = %s
              AND (%s::date IS NULL OR price_date >= %s::date)
              AND (%s::date IS NULL OR price_date <= %s::date)
            ORDER BY price_date
        """

        with self.database.connect() as conn:
            with conn.cursor(row_factory=dict_row) as cursor:
                cursor.execute(
                    query,
                    (
                        instrument_id,
                        start_date,
                        start_date,
                        end_date,
                        end_date,
                    ),
                )
                return cursor.fetchall()

    def extract_calendar(
        self,
        start_date: date | None=None,
        end_date: date | None=None,
    ) -> list[dict[str, Any]]:
        """Lee el calendario de control dentro de límites inclusivos.

        Args:
            start_date (date | None): Primera fecha permitida; None omite el límite.
            end_date (date | None): Última fecha permitida; None omite el límite.

        Returns:
            list[dict[str, Any]]: Filas date, status, session_type y verified ordenadas
                por calendar_date. Conserva todos los estados y valores de verified.
                El flujo interpreta la tabla como calendario NYSE, pero la consulta
                no filtra por mercado ni verifica esa procedencia.

        Raises:
            ConnectionError: No se puede conectar con PostgreSQL.
            psycopg.Error: Falla una consulta o la gestión de la conexión.
        """

        query = """
            SELECT
                calendar_date AS date,
                status,
                session_type,
                verified
            FROM control.market_calendar
            WHERE (%s::date IS NULL OR calendar_date >= %s::date)
              AND (%s::date IS NULL OR calendar_date <= %s::date)
            ORDER BY calendar_date
        """

        with self.database.connect() as conn:
            with conn.cursor(row_factory=dict_row) as cursor:
                cursor.execute(
                    query,
                    (
                        start_date,
                        start_date,
                        end_date,
                        end_date,
                    ),
                )
                return cursor.fetchall()

