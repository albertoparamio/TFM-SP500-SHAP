"""Descarga el histórico diario completo Yahoo a ZIP, sin calendario ni ETL.

Conserva todas las columnas recibidas de yfinance y su precisión original.
No implementa descargas incrementales ni archivo pickle.
"""

from datetime import date, timedelta
from pathlib import Path
from typing import Any

import pandas as pd
import yfinance as yf

from tfm_data_collector.infrastructure.yahoo_temporary_archive import (
    YahooTemporaryArchive,
)


class YFinanceInstrumentProvider:
    """Obtiene metadatos e históricos tal como los devuelve Yahoo."""

    def __init__(self, symbol: str) -> None:
        """Normaliza el símbolo y crea Ticker sin descargar el histórico."""
        normalized_symbol = symbol.strip().upper()

        if not normalized_symbol:
            raise ValueError("El símbolo del instrumento no puede estar vacío.")

        self._symbol = normalized_symbol
        self._ticker = yf.Ticker(normalized_symbol)

    @property
    def symbol(self) -> str:
        """Devuelve el símbolo normalizado empleado por el proveedor."""
        return self._symbol

    def fetch_metadata(self) -> dict[str, Any]:
        """Consulta get_info() y devuelve el diccionario original Yahoo.

        ValueError si no hay metadatos; los errores externos se propagan. No
        archiva este diccionario aquí: lo guarda YahooReplacementRepository al sustituir."""
        metadata = self._ticker.get_info()

        if not metadata:
            raise ValueError(f"No se han recibido metadatos para {self._symbol}.")

        return metadata

    def download_to_temporary(
        self,
        archive: YahooTemporaryArchive | None = None,
        *,
        cutoff: date | None = None,
    ) -> Path:
        """Descarga el histórico diario y devuelve un ZIP temporal verificado.

        cutoff limita la fecha local de cotización de forma inclusiva. Se pide
        end al día siguiente (exclusivo en yfinance) y se comprueba la respuesta.
        None conserva el contrato histórico de los componentes anteriores.

        No consulta metadatos ni PostgreSQL y no utiliza la última fecha guardada.
        Conserva todas las columnas del DataFrame entregado por yfinance, sin
        seleccionar instrumentos por tipo ni aplicar calendarios. Desactiva los
        ajustes, reparaciones y redondeos opcionales de la biblioteca. No es una
        copia del cuerpo HTTP bruto de Yahoo. Una respuesta vacía o un error
        remoto no se publica como descarga válida. La comprobación contra raw
        y la sustitución pertenecen a ReplaceYahooService.
        """
        request = {
            "period": "max",
            "interval": "1d",
            "prepost": False,
            "auto_adjust": False,
            "back_adjust": False,
            "repair": False,
            "rounding": False,
            "actions": True,
            "keepna": True,
            "timeout": 30,
        }
        if cutoff is not None:
            request["end"] = (cutoff + timedelta(days=1)).isoformat()
        previous = yf.config.debug.hide_exceptions
        try:
            yf.config.debug.hide_exceptions = False
            history = self._ticker.history(**request)
        finally:
            yf.config.debug.hide_exceptions = previous
        if not isinstance(history, pd.DataFrame):
            raise TypeError("Yahoo no devolvió una tabla de histórico.")
        if cutoff is not None:
            if not isinstance(history.index, pd.DatetimeIndex) or history.index.hasnans:
                raise ValueError("Yahoo devolvió un índice de fechas inválido.")
            history = history.loc[history.index.date <= cutoff].copy()
        if history.empty:
            raise ValueError(f"Yahoo devolvió un histórico vacío para {self._symbol}.")
        store = archive if archive is not None else YahooTemporaryArchive()
        return store.save(self._symbol, history, request)
