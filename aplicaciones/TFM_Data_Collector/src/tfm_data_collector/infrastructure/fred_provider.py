"""Cliente HTTP FRED API v1: metadatos y observaciones paginadas.

Conserva valores como texto y no convierte el marcador de ausencia punto.
Sin as_of deja que FRED seleccione su fecha de consulta, evitando depender
del cambio de día en la zona horaria local."""

import json
import re
from datetime import date
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import urlopen


class FredProvider:
    """Obtiene metadatos y observaciones originales mediante FRED API v1."""

    def __init__(self, api_key: str) -> None:
        """Valida y conserva api_key sin espacios exteriores.

        Raises:
            ValueError: clave vacía. No comprueba autenticación contra la red."""
        if not api_key or not api_key.strip():
            raise ValueError("Falta FRED_API_KEY en el archivo .env.")
        self._api_key = api_key.strip()

    def _request(self, endpoint: str, params: dict) -> dict:
        """Solicita endpoint de FRED con params y formato JSON.

        Returns:
            dict: respuesta original del servidor.

        Añade la clave solo a la petición, con timeout de 30 segundos. Ante error
        HTTP intenta leer hasta 16 KiB de detalle, oculta clave/URLs y limita el
        mensaje a 600 caracteres. RuntimeError representa los errores controlados
        de HTTP, conexión, JSON o respuesta de error. No implementa reintentos."""
        query = urlencode({**params, "api_key": self._api_key, "file_type": "json"})
        try:
            with urlopen(
                f"https://api.stlouisfed.org/fred/{endpoint}?{query}", timeout=30
            ) as response:
                result = json.load(response)
        except HTTPError as error:
            detail = "No se recibió un detalle JSON del error."
            try:
                body = json.loads(error.read(16384))
                if isinstance(body, dict) and isinstance(
                    body.get("error_message"), str
                ):
                    detail = body["error_message"]
            except (ValueError, OSError, AttributeError):
                pass
            detail = detail.replace(self._api_key, "[CLAVE OCULTA]")
            detail = re.sub(r"https?://\S+", "[URL OCULTA]", detail)
            detail = re.sub(
                r"(?i)(api_key\s*[=:]\s*)[^\s&]+", r"\1[CLAVE OCULTA]", detail
            )
            detail = " ".join(detail.split())[:600]
            series = params.get("series_id", "desconocida")
            raise RuntimeError(
                f"FRED respondió HTTP {error.code} ({endpoint}, {series}): {detail}"
            ) from None
        except (URLError, TimeoutError, OSError):
            raise RuntimeError("No se pudo conectar con FRED.") from None
        except (ValueError, UnicodeError):
            raise RuntimeError("FRED devolvió una respuesta JSON inválida.") from None
        if not isinstance(result, dict) or "error_code" in result:
            raise RuntimeError("FRED devolvió una respuesta de error.")
        return result

    def fetch(
        self, series_id: str, start: date, end: date, as_of: date | None = None
    ) -> dict:
        """Obtiene metadatos y todas las páginas de observaciones de una serie.

        Args:
            series_id: código alfanumérico con guion bajo, normalizado a mayúsculas.
            start: fecha de observación inicial inclusiva.
            end: fecha de observación final inclusiva; debe ser >= start.
            as_of: versión histórica opcional; se envía como ambos realtime_*.

        Returns:
            dict: source, series_id, request sin clave, metadata, pages y recuento.

        Raises:
            ValueError: identificador, intervalo o as_of futuro inválidos.
            RuntimeError: fallo externo, metadatos ausentes o paginación inconsistente.

        Pide unidades originales (lin), orden ascendente y hasta 100.000 filas por
        página. Mantiene todas las páginas en memoria. No descarga todas las
        revisiones históricas al omitir as_of y no transforma valores ausentes."""
        series_id = series_id.strip().upper()
        if not re.fullmatch(r"[A-Z0-9_]+", series_id):
            raise ValueError("Identificador FRED inválido.")
        if start > end:
            raise ValueError("La fecha inicial es posterior a la final.")
        if as_of is not None and as_of > date.today():
            raise ValueError("La fecha de consulta histórica no puede ser futura.")
        common = {"series_id": series_id}
        if as_of is not None:
            common["realtime_start"] = as_of.isoformat()
            common["realtime_end"] = as_of.isoformat()
        metadata = self._request("series", common)
        if not metadata.get("seriess"):
            raise RuntimeError("FRED no devolvió metadatos de la serie.")
        params = {
            **common,
            "observation_start": start.isoformat(),
            "observation_end": end.isoformat(),
            "units": "lin",
            "sort_order": "asc",
            "limit": 100000,
            "output_type": 1,
        }
        pages = []
        offset = 0
        expected = None
        while True:
            page = self._request("series/observations", {**params, "offset": offset})
            rows = page.get("observations")
            count = page.get("count")
            if not isinstance(rows, list) or not isinstance(count, int) or count < 0:
                raise RuntimeError("Respuesta de observaciones FRED incompleta.")
            if expected is not None and count != expected:
                raise RuntimeError(
                    "El número de observaciones cambió durante la descarga."
                )
            expected = count
            if offset + len(rows) > count or (not rows and offset < count):
                raise RuntimeError("Paginación FRED incoherente.")
            pages.append(page)
            offset += len(rows)
            if offset == count:
                break
        return {
            "source": "FRED",
            "series_id": series_id,
            "request": params,
            "metadata": metadata,
            "pages": pages,
            "observation_count": offset,
        }

    def fetch_initial(self, series_id: str, cutoff: date) -> dict:
        """Obtiene la serie desde su primera observación hasta cutoff incluido.

        Usa observation_start de los metadatos para evitar una fecha inicial
        arbitraria. Rechaza una respuesta fuera del intervalo solicitado; no
        oculta páginas incoherentes mediante recortes. No pide una versión as_of.
        """
        series_id = series_id.strip().upper()
        if not re.fullmatch(r"[A-Z0-9_]+", series_id):
            raise ValueError("Identificador FRED inválido.")
        metadata = self._request("series", {"series_id": series_id})
        entries = metadata.get("seriess", [])
        if len(entries) != 1 or entries[0].get("id") != series_id:
            raise ValueError("Metadatos FRED ausentes o de otra serie.")
        start = date.fromisoformat(entries[0]["observation_start"])
        if start > cutoff:
            raise ValueError("La serie FRED comienza después del límite autorizado.")
        payload = self.fetch(series_id, start, cutoff)
        for page in payload["pages"]:
            for row in page["observations"]:
                if not start <= date.fromisoformat(row["date"]) <= cutoff:
                    raise ValueError("FRED devolvió observaciones fuera del intervalo.")
        return payload
