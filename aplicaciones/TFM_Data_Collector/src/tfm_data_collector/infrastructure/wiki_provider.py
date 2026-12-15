"""Cliente de páginas Nasdaq Data Link WIKI/PRICES y validación estructural.

Páginas de hasta 10.000 filas. Reintenta errores de transporte tres veces
con esperas de 2 y 4 segundos; los errores HTTP y JSON no se reintentan.
No transforma valores ni comprueba la pertenencia histórica a un índice."""

import json
import time
from datetime import date
from http.client import HTTPException
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import urlopen


class WikiProvider:
    """Consulta WIKI/PRICES sin exponer credenciales en los errores."""

    def __init__(self, api_key: str):
        """Conserva api_key sin espacios; rechaza clave vacía con ValueError.

        No realiza una petición de autenticación durante la construcción."""
        self.key = api_key.strip()
        if not self.key:
            raise ValueError("Falta NASDAQ_DATA_LINK_API_KEY en .env.")

    def fetch_page(self, cursor=None):
        """Solicita una página de WIKI/PRICES con el cursor indicado.

        Args:
            cursor: token de continuación; None pide la primera página sin filtros.

        Returns:
            dict: JSON recibido, todavía sin validación de estructura.

        Pide 10.000 filas y timeout de 60 segundos. Repite la misma petición hasta
        tres intentos si falla el transporte, incluidas lecturas HTTP incompletas,
        con pausas de 2 y 4 segundos. Los HTTPError (incluido 429) y errores JSON
        producen RuntimeError sin reintento. No incluye claves ni URL en errores."""
        params = {"api_key": self.key, "qopts.per_page": 10000}
        if cursor is not None:
            params["qopts.cursor_id"] = cursor
        url = "https://data.nasdaq.com/api/v3/datatables/WIKI/PRICES.json?"
        for attempt in range(3):
            try:
                with urlopen(url + urlencode(params), timeout=60) as response:
                    return json.load(response)
            except HTTPError as error:
                raise RuntimeError(f"Nasdaq respondió HTTP {error.code}.") from None
            except (HTTPException, URLError, TimeoutError, OSError):
                if attempt == 2:
                    raise RuntimeError(
                        "No se pudo recibir la página completa tras 3 intentos. "
                        "Las páginas anteriores se conservan."
                    ) from None
                time.sleep(2 ** (attempt + 1))
            except ValueError:
                raise RuntimeError("Nasdaq no devolvió JSON válido.") from None


def validate_page(payload):
    """Comprueba la estructura de una respuesta WIKI sin limpiar sus valores.

    Args:
        payload: JSON con datatable.columns, datatable.data y meta.next_cursor_id.

    Returns:
        tuple: nombres de columnas, filas originales y siguiente cursor o None.

    Exige columnas únicas, ticker y date, longitud coherente de filas,
    ticker no vacío y fechas ISO. Un cursor de continuación requiere filas.
    Propaga KeyError, TypeError o ValueError ante estructura inválida.
    No valida OHLC, unicidad ticker/fecha ni calendario bursátil."""
    table = payload["datatable"]
    columns = [item["name"] for item in table["columns"]]
    if len(columns) != len(set(columns)) or not {"ticker", "date"} <= set(columns):
        raise ValueError("Columnas WIKI inválidas.")
    rows = table["data"]
    if not isinstance(rows, list):
        raise TypeError("Datos WIKI inválidos.")
    for row in rows:
        if not isinstance(row, list) or len(row) != len(columns):
            raise ValueError("Fila WIKI incompleta.")
        record = dict(zip(columns, row, strict=True))
        if not isinstance(record["ticker"], str) or not record["ticker"]:
            raise ValueError("Ticker WIKI ausente.")
        date.fromisoformat(record["date"])
    cursor = payload["meta"]["next_cursor_id"]
    if cursor is not None and (not isinstance(cursor, str) or not cursor or not rows):
        raise ValueError("Paginación WIKI inválida.")
    return columns, rows, cursor
