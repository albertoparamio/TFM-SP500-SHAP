"""ETL orientado a objetos para reproducir el paso RAW → CLEAN del TFM."""

from .config import Settings
from .service import ETLService

__all__ = ["ETLService", "Settings"]
